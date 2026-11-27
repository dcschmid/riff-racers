# Sprint 4 (Game Audio Forge und Immersive Racing Audio) — S4-01: Arbeitsumgebung, Schutzgrenzen, Übergabeschnittstellen

Stand: 2026-11-22. Paket S4-01 (Teilbereich A, Audit und Schutz). **Dieses Paket ändert keine Laufzeitdatei, keine Audiodatei, kein `game.project` und kein App Manifest.** Es besteht nur aus diesem Dokument.

Alle Zahlen stammen aus Befehlen, die in diesem Paket gelaufen sind (Abschnitt 8), oder tragen eine Herkunft (Dokument, Datum). Was nicht gemessen wurde, steht als `NOT MEASURED`, `NOT TESTED`, `NOT RUN`, `NOT VERIFIED` oder `NOT INVENTORIED`.

Vorlage des Auftrags: `S4-01-worktree-projektregeln-übergabeschnittstellen.md` und `00-GEMEINSAME-REGELN.md` des Sprint-4-Pakets (liegen außerhalb des Repositorys, im Download-Ordner des Inhabers).

## 1. Git- und Arbeitsbaumstand

### 1.1 Riff-Racers-Repository (`/home/danielschmid/dev/github/riff-racers`)

| Punkt | Befund |
|---|---|
| Branch | `feat/sprint4-audio-forge`, **nur lokal** (`git ls-remote --heads origin` kennt nur `demo` und `main`) |
| Entstehung | Reflog: `branch: Created from HEAD` auf `f4e953f`, danach `rebase (finish)` auf `118b04c` |
| `HEAD` | `118b04c68a819a10eb5abe35d1a94b5723a0a4fc` („Sprint 3: Particle FX & Living Tracks (AP-01 to AP-24) (#1)“) |
| `demo`, `origin/demo` | beide `118b04c` (= `HEAD`, Sprint 3 ist in `demo`) |
| `main`, `origin/main` | beide `f4e953f` (UI-Sprint 2; **Sprint 3 ist nicht in `main`**) |
| Arbeitsbaum | `git status --short`: leer; ignorierte Dateien siehe 1.3. Keine fremden uncommitteten Änderungen |
| Stashes | keine (`git stash list` leer) |
| Tags | genau einer: `checkpoint/pre-mika-hardrock` |
| Worktrees | genau einer (`git worktree list`): das Hauptverzeichnis |
| `game.project` | SHA-256 `ce8129984f02d4da6fa7926b4be492596cfdf477d59c45fa14be8f373bcf56ce` (gleich dem Wert im Sprint-3-Bericht; **unverändert seit Sprint 3**) |
| `game/render/desktop.appmanifest` | SHA-256 `1679d4bc33c4364a70c145d0d67c2abc62f00c928b37eece188f5a1723e695f7` (in `game.project` `[native_extension] app_manifest`) |
| `game/render/opengl.appmanifest` | SHA-256 `f6656db91729e7cdf5b0fe7dd8f0c44edd15f547d5d73a03135fefac005f0927` (eigener OpenGL-Build) |
| Getrackte Audiodateien | 198 unter `assets/audio/` (`git ls-files`); Inventar mit Pfad, Codec, Dauer usw. ist **S4-02**, nicht dieses Paket |

**Abweichung vom Paketwortlaut („Sprint-4-Worktree“):** Der Branch `feat/sprint4-audio-forge` existierte bereits, als dieses Paket begann, und ist der ausgecheckte Branch. Es wurde **kein weiterer Branch und kein Worktree angelegt**. Begründung: Der Inhaber hat für Sprint 3 festgelegt „direkt auf dem Sprint-Branch, keine weiteren Branches, keine Worktrees“; für Sprint 4 liegt keine gegenteilige Anweisung vor, und der Branch trennt die Arbeit bereits von `demo`/`main`. Wünscht der Inhaber einen echten Worktree, ist das ein Befehl (`git worktree add`), der keine Datei verändert. Die Isolation gegen die anderen Sprints entsteht über die Pfadregeln in Abschnitt 4 und die Prüfung in Abschnitt 5.

Paralleles Arbeiten anderer Sprints ist im Repository **nicht sichtbar**: kein Branch, Worktree oder Stash von Sprint 1 (Blender), Sprint 2 (UI) oder Sprint 3 außer dem lokalen Branch `sprint3-particle-fx-living-tracks` (bereits in `demo` aufgegangen). Ob außerhalb dieses Klons gleichzeitig gearbeitet wird, ist `NOT VERIFIED`; die Matrix in Abschnitt 4 schützt deshalb vorsorglich.

### 1.2 Game-Audio-Forge-Repository (`/home/danielschmid/dev/github/game-audio-forge`)

| Punkt | Befund |
|---|---|
| Remote | `git@github.com:dcschmid/game-audio-forge.git` |
| Branch | `main` (einziger lokaler Branch; `origin/main` einziger Remote-Zweig) |
| `HEAD` | `88ce28a81eff66c45f7c0e49db1be1de3a0cc745`, 2026-11-13 14:41 +01:00, „Relocate tools/ and bin/ into the repo, gitignored“ |
| Arbeitsbaum | **ein ungetracktes Verzeichnis `riff-racers-music/`** (3 Dateien: `gaf_riff_racers_generate.sh`, `RIFF_RACERS_ACE_STEP_PROMPTS.md`, `riff_racers_ace_step_world01.json`). Es ist **nicht** in der `.gitignore` des GAF-Repos. Herkunft/Besitz: **unklar, wahrscheinlich Vorarbeit der Musik-Lieferung vom 2026-11-08** (`docs/AUDIO_SOUNDTRACK_INTEGRATION.md`); `NOT VERIFIED` |
| Regel | **nicht anfassen, nicht committen, nicht löschen.** Es gehört nicht zu S4-01 und ist kein Sprint-4-Bestand |
| Ausgabe | `output/` und alle Audioformate stehen in der `.gitignore`: erzeugte Audiodateien werden **nie** im GAF-Repo committet; die Übernahme ins Spiel läuft über `assets/audio/` im Riff-Racers-Repo (Pipeline und Lizenzen: S4-04, S4-06, S4-09) |
| Dokumentation | `README.md`, `docs/{LICENSES,PROMPTING,SETUP}.md`. GAF-Preflight (Dienst, Modelle, Doctor, Lizenzlage) ist **S4-04**, nicht dieses Paket (`NOT TESTED` hier) |

### 1.3 Fremd- und Arbeitsbestände im Riff-Racers-Verzeichnis (nicht zu berühren)

| Pfad | Befund | Regel für Sprint 4 |
|---|---|---|
| `.delta/` (774 MB) | ignoriert; eigener Git-Klon mit alten Kopien aller Dateien (u. a. `.delta/worktrees/…/game/core/audio/*.lua`), Besitzer unklar | nicht ändern/löschen; **bei `grep`/`find` ausschließen** (`--exclude-dir=.delta`), sonst doppelte Treffer |
| ` audio-handoff/` (**Verzeichnisname beginnt mit einem Leerzeichen**) | getrackt, Übergabe der Musik-Lieferung v2 (`MASTERPROMPT.md`, Bibel, `riff-racers-music-v2/…`) | nicht ändern; Pfade in Skripten immer quoten |
| `build/` (60 GB), `.cache/` (479 MB), `.internal/`, `.pytest_cache/` | ignoriert, lokal erzeugt; `build/` enthält Arbeitsdateien, die nicht gelöscht werden dürfen (Projektnotiz „Validation speed + build/ cleanup“) | nicht aufräumen; Probe-Ausgaben nur unter `build/` |
| `assets/audio/source/gaf/*-v2.wav` (12 Dateien, `git status --ignored` gezählt; `.gitignore` Zeile 56 u. a.) | ignoriert (große Musik-Quell-WAVs der Lieferung vom 2026-11-08); die unveränderlichen Rohdaten liegen in `../game-audio-forge/output/riff-racers-v2` | nicht ändern, nicht in Git aufnehmen |
| `assets/blender/*.blend1`, `.agents/**/__pycache__` | ignoriert, Sprint 1 | nicht berühren |

## 2. Engine- und Rechnerstand

| Punkt | Befund | Herkunft |
|---|---|---|
| Defold-Pin | **1.14.1**, SHA `ee283d4dad9fa451dd6399d83602e1dc25133681` | `tools/defold-version.json` |
| `bob.jar` | `bob.jar version: 1.14.1  sha1: ee283d4dad9fa451dd6399d83602e1dc25133681  built: 2026-11-10 10:43:16  channel: stable`; SHA-256 `f47e0d21fe…10b45` **stimmt mit dem Pin überein** | `java -jar .cache/defold/bob.jar --version`, `sha256sum` in diesem Paket |
| Java | OpenJDK 25.0.5 | `java -version` in diesem Paket |
| Engine-Binary | `build/engines/debug/combined/x86_64-linux/dmengine`, 7 512 832 Byte, 2026-11-22 11:34; enthält die Zeichenkette `1.14.1` (`strings`). **Nicht gestartet** | in diesem Paket |
| Build-Ausführung | **`./tools/defold build` NOT RUN** in S4-01: es ändert sich keine Laufzeit-/Inhaltsdatei. Das Build-Gate gehört in jedes Paket, das Code/Inhalte ändert (`AGENTS.md`) | Entscheidung dieses Pakets |
| Rechner | Fedora 44, Kernel 7.3.4-200, Wayland-Sitzung (Xwayland `:0`); Ryzen AI 9 HX 370 mit Radeon 890M (Referenz für Spielmessungen) und RTX 5070 Laptop (nur Offline-Erzeugung, **nie** Referenz für Spielperformance) | Regel aus `00-GEMEINSAME-REGELN.md`; Messungen mit GPU-Beleg erst in S4-03/S4-39 |
| Audio-Konfiguration heute | `[sound]` in `game.project`: `stream_enabled = 0`, `stream_cache_size = 4194304`, `stream_preload_size = 262144`, `stream_chunk_size = 262144`, `use_linear_gain = 1`, `max_component_count = 192`, `max_sound_instances = 48` | `game.project` Zeilen 58–65 |
| Streaming-Beschluss | Der Inhaber hat in einer eigenen Intro-Freigabe `sound.stream_enabled=0` festgelegt; **nicht aufgrund früherer Streaming-Freigaben wieder einschalten** | Projektnotiz zur Audio-Lieferung 2026-11-08, `docs/AUDIO_SOUNDTRACK_INTEGRATION.md` |
| Capacity-Lage | Das Capacity-Modell nennt `sound.max_sound_instances` **UNKNOWN** (hängt von der Gleichzeitigkeit zur Laufzeit ab, kein FAIL); `docs/engineering/vfx-sprint-3/11-open-issues.md` M-03 | Dokument, nicht neu gemessen |

## 3. Vorhandene Audio-Verkabelung auf einen Blick (nur Ortung, kein Inventar)

Das vollständige Inventar mit Codec, Dauer, Lautheit, Loop, Quelle, Lizenz und Reviewstatus ist **S4-02**. Hier steht nur, was für die Besitzgrenzen gebraucht wird.

| Bereich | Dateien (gefunden mit `grep`/`ls`, `NOT INVENTORIED`) |
|---|---|
| Dienst, Kategorien, Stimmen | `game/core/audio/service.lua` (111 Zeilen), `voices.lua` (68), `session.lua` (59), `events.lua` (13: Ereignisbus je Rennen, `on`/`emit`), `clock.lua` (18) |
| Fahrzeug- und Streckenklang | `engine.lua`, `tyres.lua`, `contact.lua`, `feedback.lua`, `pit.lua`, `weather.lua`, `ambience.lua` |
| Musik | `music.lua` (198), `music_player.lua` (142), `music_banks.lua`, `music_scene.lua`, `music_debug.lua`; Bänke in `game/content/audio/banks.lua` und `game/content/audio/banks/*.sound` |
| Einhängepunkte in Haupt-Skripten | `game/main/bootstrap.script`, `game/main/shell.lua`, `game/app/{audio_startup,pause_flow,flow,music_menu_probe}.lua` (rufen `sound.*`/den Dienst) |
| **Kein Audio trotz Ordnername** | `game/core/audio/presentation.lua` (25 Zeilen) ist die **Shader-Palette** für den Konzertlook (Energie/Puls); Sprint 3 hat sie als benannte Ausnahme E-1 geändert (`vfx-sprint-3/11-open-issues.md` §2.4). Kein Audio- oder Musikmodul liest sie. Sie gilt für Sprint 4 als **Sprint-3-Datei, nur lesen** |
| Werkzeuge/Tests | `tools/audio` (Python-Skript, **kein** Verzeichnis), `tools/audio_pipeline/{bell,content,dsp,music,music_dsp,music_review,skid,vorbis}.py`, `tools/soundtrack/{prepare,production,quality}.py` und `produce/`, `tools/defold_audio.py`; Tests `tests/{audio,audio_tyres,music,rewind_music,weather_audio}.lua`, `tests/test_{audio_pipeline,audio_pit,defold_audio,music,soundtrack_catalog,tyre_sounds}.py` |
| Messbefehl | `./tools/defold audio-smoke --mode race` (Sprint-3-Messung: 264,5 s, Peak −12,07 dB, 0 übersteuerte Samples, RMS gegenüber Basis −0,12 dB, offener Befund F-13) |
| Dokumentation | `docs/audio.md` (nennt noch „Defold 1.14.0“; Etikett, Pin ist 1.14.1), `docs/music.md`, `docs/AUDIO_SOUNDTRACK_INTEGRATION.md`, `docs/audio-production/**` (u. a. `protected-files.json`, `preserved-processed-audio.json`, `baseline-hashes.json`), `docs/engineering/sprint-6/08-audio-capture.md` |

**Ereignisse (erster Blick, kein Inventar):** `grep` nach `events.emit(<bus>, "<name>"` findet in `game/` 31 verschiedene Ereignisnamen an 16 Dateien (u. a. `jump`, `jump_landing`, `significant_collision`, `hazard_hit`, `tyre_damage`, `tyres_fitted`, `pit_stop_done`, `pit_release`, `weather_change`, `puddle_splash`, `hydroplane`, `boost_pad`, `groove_gain`, `remix_*`, `rivalry_*`, `recovery`, `section_enter`, `music_section`, `beat`). Andere Emit-Formen, Nutzdaten und Auslöser sind **NOT INVENTORIED**: sie zu erfassen ist **S4-02** (Inventar) und **S4-10** (read-only Fahrdaten-Adapter).

## 4. Besitzmatrix (wer besitzt welche Pfade)

Grundlage: die Konfliktmatrix aus `docs/engineering/vfx-sprint-3/01-repository-guardrails.md` §5 (Stand Sprint 3) und die tatsächlich geänderten Dateien von `f4e953f` (UI-Sprint 2) und `118b04c` (Sprint 3); Zuordnung nach Pfad und Besitz in den Projektunterlagen, **nicht** nach sichtbaren parallelen Branches. „S1“ = 3D/Blender/Assets, „S2“ = UI/Controller/Accessibility, „S3“ = Partikel/Living Tracks, „S4“ = Audio. Wo Sprint 3 `game/core/audio/**` und `assets/audio/**` als Gameplay-Freeze führte, ist ab Sprint 4 **S4 der Besitzer**; die Freeze-Regel gilt dort für alles, was nicht Audio ist.

| # | Pfad / Bereich | Besitzer | Risiko | Regel für Sprint 4 |
|---|---|---|---|---|
| 1 | `game/core/audio/**` **außer** `presentation.lua`; `game/content/audio/**`; `assets/audio/**` (neue Dateien ja, **freigegebene bestehende nicht ersetzen**); `tools/audio` (Datei), `tools/audio_pipeline/`, `tools/soundtrack/`, `tools/defold_audio.py`; Audiotests (Abschnitt 3); `docs/{audio,music,AUDIO_SOUNDTRACK_INTEGRATION}.md`, `docs/audio-production/**`; `docs/engineering/audio-sprint-4/**` | **S4** | mittel: bestehende Musikzuordnung, Crossfades und Rewind/UI-Pfade sind Schutzbestand (Abschnitt 6) | erweitern, nicht duplizieren (`docs/qwen-rules.md`); Änderungen nur additiv und mit Test |
| 2 | `game/main/{bootstrap.script,shell.lua}` (Audio-Hooks: Banken binden/lösen, Pause, Musikarbeit) | **gemeinsam** (Besitz S2/Engine-Schleife) | **hoch**: berührt jede Szene und Pause/Neustart | nur kleine additive Einhängepunkte, vorher im Paketbericht benannt; kein geänderter Ablauf. Sprint 3 hat dort `step`-Aufrufe ergänzt (`e7a1e0b`, `65c423f`, `d3ce638`), Sprint 2 `shell.lua` |
| 3 | `game/app/**` (u. a. `audio_startup.lua`, `pause_flow.lua`, `flow.lua`, `music_menu_probe.lua`), `game/ui/**`, `game/core/preferences/**`, `native/riff_window/**`, `game/main/{controls.input_binding,gamepads.gamepads}` | **S2** | mittel–hoch | **nicht ändern.** Neue Audio-Optionen (Regler, Untertitel/Mono) nur als **Übergabespezifikation** (S4-35). `preferences/schema.lua` hat heute die Audio-Schlüssel `master`, `music`, `sfx`, `ambience`, `ui`, `menu_music`, `dynamic_music`, `mute_unfocused`: **lesen** erlaubt |
| 4 | `game/content/fx/**`, `game/core/environment/**` (u. a. `cheer.lua`, `crowd.lua`, `viewers.lua`, `passes.lua`, `life.lua`, `fx.lua`), `game/render/**`, `game/core/racers/{start_fx,tyres,view}.lua`, `game/core/feedback/effects.lua`, `game/core/audio/presentation.lua` (Shader-Palette), `game/worlds/**/life.json` (mit S1), `tools/vfx_*`, `tools/vfx_*_probe/`, `docs/engineering/vfx-sprint-3/**` | **S3** | mittel | **nicht ändern.** Publikums- und Eventreaktionen werden **gelesen** (Zustand `session.cheer`, Gruppenreaktionen aus `crowd.lua`; kein Listener, schreibt nichts ins Rennen, Quelle: Kopfkommentar `cheer.lua`). Audio hängt sich nur über dokumentierte Verträge an (S4-27) |
| 5 | `game/core/{ai,kart,pit,weather,championship,rewind,race,scoring,progression,groove,remix,track,camera,input,coop,results,reactions}/**`, `game/main/{runtime.lua,rewind.lua}` | **Gameplay-Freeze** | — | **nicht ändern**, auch nicht additiv ohne Freigabe (Abschnitt 7). Audio liest vorhandene Ereignisse/Zustände, schreibt nichts zurück und ist **nie** Quelle spielentscheidender Zustände. Hier liegen die Emit-Stellen der Ereignisse aus Abschnitt 3 |
| 6 | `game.project`, `game/render/*.appmanifest`, `native/**`, `tools/defold*`, `tools/defold-version.json`, `tools/riff_capacity/limits.json` | **Inhaber** | — | **schreibgeschützt.** Nur Freigabeanfrage nach Abschnitt 7 (Messung, minimaler Diff, Risiko, Alternativen) |
| 7 | `assets/blender/**`, `assets/processed/**` (außer Audio), `game/worlds/**/*.{model,collection}`, `game/content/{drivers,karts,wheels,environment,pit}/**`, `tools/blender*/`, `docs/3d-*.md`, `docs/blender-mcp.md`, `.claude/skills/riff-racers-3d` | **S1** | — | keine Änderung durch S4 |
| 8 | `docs/engineering/{blender-5.3,defold-1.14.1,sprint-6,ui-ux-sprint-2,vfx-sprint-3}/**` | jeweiliger Vorgänger | niedrig | nur lesen/zitieren |
| 9 | ` audio-handoff/**` (führendes Leerzeichen), `.delta/**` | Inhaber / unklar | — | nur lesen |
| 10 | `../game-audio-forge/**` (eigenes Repo) | **Inhaber, Werkzeug** | niedrig–mittel | **nur bei belegtem Bedarf ändern**, im eigenen Repo, mit eigenem kleinem Commit und Begründung im Paketbericht; sonst nur benutzen |
| 11 | `tools/riff_capacity/**` (außer `limits.json`), `tests/test_riff_capacity.py` | gemeinsam | mittel | nur nachführen, wenn ein neues `sound`/`factory`-Spawnmuster entsteht; mit Test |

**Dateien, die Sprint 2/3 in audio-nahen Pfaden berührt haben** (aus `git show --name-only`): UI-Sprint 2 (`f4e953f`): `game/app/flow.lua`, `game/core/preferences/{display,schema,wm_fullscreen}.lua`, `game/main/{runtime,shell}.lua`. Sprint 3 (`118b04c`): `game/core/audio/presentation.lua` (Shader-Palette, E-1) und `game/main/bootstrap.script`. **Kein `sound.*`-Aufruf wurde in Sprint 3 ergänzt** (Sprint-3-Bericht, Zeile „Gameplay freeze“); die Pegeldifferenz −0,12 dB RMS (F-13) ist offen und gehört zur Sprint-3-Übergabe an Sprint 4.

## 5. Freeze-Nachweis (wiederholbar)

Jedes Sprint-4-Paket belegt in seinem Bericht, dass nur eigene Pfade verändert wurden. Basis ist `118b04c` (Start von Sprint 4):

```bash
# Dateien, die Sprint 4 gegen den Start verändert hat, außerhalb der S4-Pfade
git diff --name-only 118b04c HEAD | grep -v -E '^(game/core/audio/|game/content/audio/|assets/audio/|tools/(audio_pipeline|soundtrack)/|tools/audio$|tools/defold_audio\.py|tools/validation/audio_probe\.py|game/main/(audio_probe|voice_probe|field_probe|contact_probe|group_probe)\.lua|tests/(audio|audio_drive_state|audio_engine_inputs|audio_engine_lifecycle|audio_engine_curves|audio_listener|audio_listener_replay|audio_spatial_engine|audio_voice_lifecycle|audio_hazard_cues|audio_field_relevance|audio_surface_matrix|audio_slide|audio_air|audio_rewind|audio_contact|audio_pit|audio_emitters|audio_arena|audio_crowd|music_state|music_final|music_chase|music_presentation|ui_cue|audio_group_stress|mix_plan|audio_forge|audio_world_budget|audio_frost|race_options_probe|audio_tyres|music|rewind_music|weather_audio)\.lua|tests/test_(voice_call_sites|voice_protocol|audio_field|audio_surface|audio_kerb|audio_slide|audio_air|audio_rewind|audio_contact|audio_pit_events|level_match|spatial_audio|engine_reference|engine_tuning|audio_pipeline|audio_pit|audio_inventory|audio_baseline|audio_gap_matrix|gaf_jobs|gaf_preflight|sfx_candidates|crowd_synth|recorded_sources|music_measure|music_candidates|asset_gate|audio_drive_state|gaf_smoke|defold_audio|music|soundtrack_catalog|tyre_sounds|world_mix|hall_render|audio_crowd|music_state|final_lap|music_chase|music_presentation|ui_cue|audio_buses|mix_plan)\.py|docs/(audio|music|AUDIO_SOUNDTRACK_INTEGRATION)\.md|docs/audio-production/|tests/fixtures/(audio_(drive_state|listener|field|contact)_[a-z_]*\.csv|voice_(protocol|restart)_[a-z0-9_]*\.json|(field_(probe|cost)|surface_trials|slide|air|contact|pit_stop|world_mix|pyro_strike_dry_run|cathedral|arena|forge|worlds_followup|frost|weather|crowd|music_state|final_lap|chase_mix|presentation_audio|ui_audio)_[a-z0-9_]*\.json)|docs/engineering/audio-sprint-4/)'
# Zusätzlich muss leer bleiben (Gameplay-Freeze, Inhaber, S3-Shader-Palette):
git diff --name-only 118b04c HEAD -- game.project game/render native game/core/audio/presentation.lua tools/defold tools/defold-version.json tools/riff_capacity/limits.json
git diff --name-only 118b04c HEAD -- game/core/ai game/core/kart game/core/pit game/core/weather game/core/championship game/core/rewind game/core/race game/core/scoring game/core/progression game/core/groove game/core/remix game/core/track game/core/camera game/core/input game/core/coop game/core/results game/core/reactions game/main/runtime.lua game/main/rewind.lua
```

Die erste Zeile listet **erlaubt zu ändernde, aber nicht eigene** Dateien (z. B. gemeinsame Hooks in `game/main/{bootstrap.script,shell.lua}`); jeder Treffer braucht eine Begründung im Paketbericht. Die beiden anderen müssen **leer** sein; **Ausnahmen seit 2026-11-24: `game.project` mit der einen Zeile `max_sound_data = 160` (Freigabe A-13) und in der dritten Zeile `game/core/rewind/audio.lua` (S4-E4).** **Dazu seit 2026-11-27 (S4-31) fünf Dateien der Oberfläche und des Ablaufs in der ersten Zeile, nur Audio-Hooks und die Bindung an die Uhr der Anzeige, keine Anzeige und kein Ergebnis: `game/app/flow.lua`, `game/app/results_flow.lua`, `game/ui/results/cues.lua`, `game/ui/championship/finish.lua`, `game/ui/championship/ceremony.lua` (Begründung: `presentation-audio-events.md` §4.2), dazu die erzeugte `game/app/app.collection` (die Bank `ui` der Shell bekommt zwei Komponenten für den Jubel des Podiums, wie schon bei S4-29 für die Musikbänke).

**Dazu seit 2026-11-27 (S4-32) vier Dateien der Oberfläche mit je einer Zeile, in einem eigenen Commit, zur Bestätigung durch den Inhaber: `game/ui/championship/audio.lua` (der Fahrerwechsel fragt `navigate` statt `confirm`: G-09), `game/ui/common/commands.lua` (vier Zurück-Befehle in der Tabelle `BACK`), `game/app/pause_flow.lua` (`exact=true` an der Lautstärkevorschau), `game/ui/championship/finish.lua` (der Ergebnis-Chime klingt nicht erneut bei der Rückkehr aus der Bibliothek: `not self.replay`). Begründung, Diff und Rücknahme: `ui-audio-handoff.md` §6.**

**Dazu seit 2026-11-27 (S4-33) keine Datei außerhalb der S4-Pfade.** Neu ist die Entwickler-Probe `game/main/group_probe.lua` (neben `audio_probe`, `voice_probe`, `field_probe`, `contact_probe`; im Regex oben), das Feld `bus` in `game/content/audio/sounds.json` (Inhalt der Registry, erlaubter Pfad) mit der Gruppe, die der Generator daraus in die `.sound`-Komponenten schreibt, und eine Zeile in `tools/audio_pipeline/world_mix.py` (Modus `group`). `game.project`, `game/ui/**`, `game/app/**` und `game/core/preferences/**` sind **nicht** berührt. Begründung und Rücknahme: `audio-bus-map.md` §5 und §10.

**Dazu seit 2026-11-27 (S4-34) keine Datei außerhalb der S4-Pfade:** `game/core/audio/mix_plan.lua` (neu), `music.lua` (die Ducks, die Befehlswarteschlange), `ambience.lua` (eine Zeile: die Ursache einer Warnung), Werkzeug (`mix_check.py`, drei Modi in `world_mix.py`), Tests. `game.project`, `game/ui/**`, `game/app/**`, `game/main/**`, `pit.lua` und jede Gameplay-Datei sind **nicht** berührt. Begründung und Rücknahme: `10-mixing.md` §13.

**Ergebnis zu Beginn (S4-01, `HEAD` = `118b04c`):** alle drei Befehle leer (0 Dateien; `git diff --name-only 118b04c HEAD` = 0 Zeilen). Dieses Dokument ist die einzige Änderung des Pakets und liegt im S4-Pfad `docs/engineering/audio-sprint-4/`.

## 6. Schutzbestand (nicht ohne Qualitätsgrund ersetzen)

Das vollständige Schutzverzeichnis entsteht in **S4-02** (Inventar, Schutzliste der Musikzuordnungen). Bis dahin gilt dieser Mindestschutz aus den vorhandenen Dokumenten:

* **Musik:** alle ACE-Step-Stücke der Lieferung vom 2026-11-08 und ihre Zuordnung zu Menü, Strecken (Iron Chorus, Razorline Riot, Into the Cathedral, Thunderforge, Frostfire Run), Garage, Results, Podium, Champion, Meisterschaft und Riff Rewind (`assets/audio/source/gaf/*-v2.wav` ignoriert, aufbereitete Fassungen unter `assets/audio/processed/` mit Manifesten `assets/audio/processed/manifest.json` und `…/music/manifest.json`). Schutzlisten: `docs/audio-production/{protected-files,preserved-processed-audio,baseline-hashes}.json`. Alle erzeugten Takes gelten laut Lieferbericht weiter als **vorläufig bis zum menschlichen Hörtest** (Vokal/Genre/Phrasenloop); es gibt **keine** Steam-Deck- und **keine** subjektive Hörfreigabe.
* **Routing und Crossfades:** Musikübergänge, UI-Bank, Renn-Bank, Pause-Verhalten (`docs/audio.md`), Kategorien Master/SFX/Ambience/UI/Music mit gespeicherten Pegeln 0..1 (`preferences/schema.lua`).
* **Riff Rewind:** Der Rewind-Cue ist laut Lieferbericht vorbereitet; Rewind-Logik bleibt unberührt (Gameplay-Freeze); einzige Ausnahme seit 2026-11-24: der Klang der Wiedergabe in `game/core/rewind/audio.lua` (S4-E4, mit Freigabe des Inhabers).
* **Rohdaten:** `../game-audio-forge/output/riff-racers-v2` (Roh- und Master-Archiv), nicht verändern.
* **Keine Fahrer-Voiceovers/Funksprüche.** Keine automatische Ersetzung guter ACE-Step-Musik.

## 7. Änderungs- und Freigabeprotokoll (vorbereitet, leer)

**Regel:** Nichts in dieser Liste wird angewendet, solange der Inhaber nicht ausdrücklich zugestimmt hat. Eine Anfrage enthält: Paket-ID, betroffene Datei und Schlüssel, **Ist-Wert**, **belegter Bedarf mit Messung** (nicht Annahme), **Vorschlag als minimaler Diff**, **strukturelle Alternativen, die zuerst geprüft wurden**, Risiko/Rollback und was bei Ablehnung geschieht. Der Status ist `OPEN` → `REQUESTED` → `APPROVED` | `DECLINED` | `WITHDRAWN`. Eine Freigabe gilt **nur** für die genannte Änderung, nicht für Folgepakete.

**Zum Start von Sprint 4 sind keine Freigaben beantragt, keine erteilt und keine Änderung vorgenommen.** Vorab erkennbare Themen (kein Bedarf belegt; sie stehen hier, damit spätere Pakete früh fragen):

| ID | Gegenstand | Ist-Wert | Bedarf heute | Zuerst prüfen (Alternative) | Zuständiges Paket | Status |
|---|---|---|---|---|---|---|
| A-01 | `game.project` `[sound] max_sound_instances` / `max_component_count` | 48 / 192 | **keiner belegt** (Capacity-Modell: UNKNOWN) | Stimmbudget und Relevanz (S4-15), Voice-Control (S4-14), Priorität/Peak-Schutz (S4-34); Messung in S4-39 | S4-14/15/39 | `OPEN` |
| A-02 | `game.project` `[sound] stream_enabled` und Cache-/Chunk-Größen | 0; 4 MiB / 256 KiB / 256 KiB | keiner; **Inhaberbeschluss: aus** | Bundlegröße über Formate/Loops (S4-36) | S4-36 | `OPEN` |
| A-03 | App Manifest / native Erweiterung für Audio | keine Audio-Erweiterung (`docs/audio.md`: „No FMOD or native extension is added“) | keiner | Defold-Bordmittel (Sound-Komponenten, Gruppen) | — | `OPEN` |
| A-04 | `game/core/preferences/schema.lua` (S2): neue Audio-Optionen | 8 Audio-Schlüssel (Abschnitt 4, Zeile 3) | keiner (S4-35 prüft) | Übergabespezifikation an S2 statt Eingriff | S4-35 | `OPEN` |
| A-05 | Gameplay-Dateien: zusätzliche Ereignisfelder oder neue Emit-Stellen | keine | keiner (S4-10 prüft, ob die vorhandenen Ereignisse genügen) | Zustände im Adapter ableiten (read-only), wie `cheer.lua` | S4-10/18/19/20 | `OPEN` |
| A-06 | S3-Dateien (`environment/*`, `render/*`): Hooks für Publikumsklang | keine | **keiner belegt** (S4-27, 2026-11-26): der Ton liest dieselben drei Rennzustände wie `cheer.lua`; ein Differenztest gegen die echten Sprint-3-Module hält die Kanten gleich | Zustand lesen, Verträge dokumentieren | S4-27 | **`DONE` (kein Hook)**: Vertrag und drei Anfragen H-1 bis H-3 an den Besitzer von Sprint 3 in `sprint3-audio-handoff.md` §6, nichts angewendet |
| A-07 | `game/main/{bootstrap.script,shell.lua}`: neue Audio-Hooks | Bestand aus Sprint 2/3 | keiner | vorhandene Bindung in `game/core/audio/session.lua` nutzen | je Paket | `OPEN` |
| A-08 | Eigenes GAF-Repo ändern | `88ce28a`, 1 ungetrackter Ordner | keiner (S4-04/06 prüfen) | vorhandene Presets/Queue nutzen | S4-04/06 | `OPEN` |
| A-09 | GAF-Dokumentation (README, `docs/LICENSES.md`) korrigieren: Registrierung der SA3-Gewichte schon unter 1 Mio. USD, Qwen3-Embedding, Gemma-Bedingungen | Dokument nennt die Registrierung nur „above that“ | belegt (`02-game-audio-forge.md` G-05, `14-licenses.md` L13) | nicht ändern, nur melden | S4-04 | `DONE (lokal)`: Inhaber-Anweisung 2026-11-22; GAF-Commit `96e6425`, nicht gepusht |
| A-10 | Stability-AI-Registrierung (kostenlos, durch den Inhaber) und Ablage der Bestätigung ohne Zugangsdaten | nicht belegt | belegt (`14-licenses.md` L13): schließt L13 und L21 (5 Ambience-Dateien im Spiel) | — | S4-04 | `REQUESTED`: nur der Inhaber kann sie ausführen (persönliche Angaben, verbindliche Annahme); Anleitung `14-licenses.md` §6; offen bis Sie das Datum melden |
| A-11 | „Powered by Stability AI“ im Abspann (Fläche Sprint 2, nur Übergabespezifikation) | nicht vorhanden | Reichweite der Namensnennung bei reinen Ausgaben unklar (`14-licenses.md` L13) | Entscheidung des Inhabers | S4-04/35 | `DONE`: auf Inhaber-Anweisung 2026-11-22 angewendet (`credits.json` dritter Chip „Powered by Stability AI“ und Notiz zu Stable Audio 3; `credits.lua` neu erzeugt; Details `14-licenses.md` §7) — eine Änderung in der Credits-Fläche von Sprint 2 mit ausdrücklicher Zustimmung des Inhabers |
| A-12 | Motorschleife `loop_0.wav` (OpenGameArt, L30): Restrisiko annehmen oder in S4-12 neu erzeugen | im Spiel (engine_low/high/opponent) | Herkunftskette nicht abschließend belegt (geringes Risiko) | annehmen | S4-04/12 | `OPEN`: Empfehlung „annehmen“ (`14-licenses.md` §8); Zustand unverändert |
| A-13 | `game.project` `[sound] max_sound_data` (verschiedene Klangdateien, die zugleich geladen sein können) | 128 (Standard, nicht gesetzt); Bedarf 113 (88,3 %, WARN) nach dem Kerb-Klang | Kapazitätswerkzeug schlug 128 vor (= heutiger Wert); S4-09 hatte 160 zur Freigabe genannt | Varianten streichen (verworfen: sie sind freigegeben) | S4-09/S4-16 | **`DONE`** 2026-11-24: Inhaber „freigegeben“; `./tools/riff-capacity apply --approve sound.max_sound_data=160 --write` (eine Zeile in `game.project`, Protokoll `build/capacity/changes.jsonl`, Rücknahme `riff-capacity rollback`); danach 113 von 160 (70,6 %), **OK** |
| A-14 | Ein Klang beim Rücksetzen des Karts (`recovery`, GM-CON-07) | kein Klang (HUD und Rewind zeigen es) | ein Signal wäre eine neue Spielerregel, kein Aufprall | kein Klang | S4-19 | `OPEN`: Entscheidung des Inhabers; ohne Wort bleibt es stumm |
| A-15 | Ein eigenes Kart-gegen-Kart-Sample (z. B. CC0 Kenney Impact Sounds `impactSoft_*` / `impactPlate_*`) | der Klassensatz der Wand mit Tonhöhe ×1,14 und Pegel ×0,9 (12 bis 15 % heller gemessen) | ein neues Asset braucht ein Gehör, das ich nicht habe | erst nach dem Hören von `demo.wav` | S4-19 | `OPEN`: Entscheidung des Inhabers |
| A-16 | Aufprall- und Schleifklang in der Riff-Rewind-Wiedergabe (`game/core/rewind`, Gameplay-Freeze) | stumm (die Sprint-3-Funken leiten die Berührungen dort selbst ab) | eine weitere benannte Ausnahme wie S4-E4 | nur auf ausdrückliches Wort | S4-19 | `OPEN`: nur der Inhaber kann freigeben |
| A-17 | Der Klang bei der Freigabe aus der Boxengasse (`groove_ready`, GM-PIT-09): Belohnungston des Groove-Systems als Signal „los“ beim Spieler | `groove_ready` 0,6 (Bestand, unverändert) | passt er, oder wünschst du einen eigenen Klang (das Schild geht hoch, `chief_release`)? | behalten | S4-20 | **`ENTSCHIEDEN` 2026-11-25 (Inhaber: „überlasse ich dir die entscheidung“): `groove_ready` bleibt.** Es gibt keinen freigegebenen oder freien Ersatz, der Ton fällt mit dem Schild zusammen (`pit_release` und der Beginn des Clips `chief_release` im selben Zustandswechsel), und ein neuer Klang bräuchte dein Gehör. Wieder offen, sobald du es sagst (07-pitstop-audio.md §18.2) |
| A-18 | Die Mannschaft des **zweiten Menschen** im Co-op im Bild zeigen (`game/core/racers/pit_service.lua` legt Mannschaften nur nahe dem verfolgten ersten Kart an; die Services aller Menschen zuerst, dann die nächsten Gegner, insgesamt weiter zwei) | der zweite Mensch sieht und hört seinen Service nur nahe dem ersten Kart | Sprint-1/Racers-Datei außerhalb des Audio-Pakets; der Ton folgt der Regel des Bildes von selbst (`pit.lua M.visible`, durch einen Differenztest gegen die echte Datei gehalten) | nur auf ausdrückliches Wort | S4-20 | **`ENTSCHIEDEN` und umgesetzt 2026-11-25 als benannte Ausnahme S4-E5** (Inhaber: „überlasse ich dir die entscheidung“; 07-pitstop-audio.md §18.1) |
| A-19 | Ein Klang für die Boxengasse selbst: der Boxenlimiter (rastet ein bei `PIT_SPEED_LIMITED`, löst sich bei `PIT_MERGE`; beide Zustände sind belegt, das Bild zeigt dazu nur das Abbremsen) und ggf. Druckluft/Garage (GM-PIT-02/10/12) | kein registrierter Klang; die Motorschleifen tragen Einfahrt und Ausfahrt (Engine: `engine_lost=0`, keine Abweisung, `denied=0`). **Stand 2026-11-25:** der Auslöser steht stumm bereit (`pit.lua`, in der Engine belegt: `PIT_SPEED_LIMITED` 2,467 s, `PIT_MERGE` 24,750 s), vier ungehörte CC0-Kandidaten liegen zum Anhören (`listening/pit-limiter-1`, 07-pitstop-audio.md §17) | ein Klang wäre ein **Fahrzeug**-Klang (kein Mannschaftsklang, keine erfundene Bewegung), braucht aber ein neues Asset und dein Gehör: zuerst freie Pakete (CC0), die Erzeugung mit GAF erst nach A-10 | kein Klang | S4-21 | `OPEN`: Hörentscheidung des Inhabers (passt einer von `pit_limiter_on_1/2`, `pit_limiter_off_1/2`?); ohne Wort bleibt es still |

**Benannte Freeze-Ausnahmen** (Sprint 3 hatte drei: E-1 `presentation.lua`, E-2 `kart/body.script`, E-3 `track/material.lua`). **Sprint 4 hat eine, mit ausdrücklicher Zustimmung des Inhabers:** **S4-E1** `game/content/credits.json` und das daraus erzeugte `game/content/credits.lua` (Credits-Fläche von Sprint 2): dritter Chip „Powered by Stability AI“ und Notiz zur Quelle der Ambience-Klänge, eigener Commit „S4-04: credits …“ im Git-Verlauf, Anweisung des Inhabers vom 2026-11-22 („mach das bitte“, A-11). Beleg „nichts liest/antwortet darauf“ entfällt: es sind reine Anzeigedaten (Test `tests/test_credits_parse.py`, Lua-Modul `credits_ui`, Screenshot `credits-03`). Die Freeze-Prüfung in §5 zeigt diese beiden Dateien in ihrer ersten Zeile an; jede weitere Datei dort bleibt ein Verstoß.

**S4-E2 (S4-09, 2026-11-23): erzeugte Dateien, die aus der Audio-Registry folgen.** Jeder neue Klang oder Musik-Cue verändert Dateien, die **erzeugt** werden und außerhalb der S4-Pfade liegen; sie wurden nicht von Hand bearbeitet, sondern mit den Werkzeugen des Projekts neu erzeugt (`tools/asset_import`: `presentation_assets.build()` und `shell_assets.build()`), und `./tools/validate` prüft ihre Aktualität: **`game/main/race_*.collection`** (je eine Zeile: die Stimmen der Bank `race`), **`game/main/main.collection`** und **`game/app/app.collection`** (die Fabriken der neuen Musikbänke), **`assets/licenses/registry.json`** (Pack-Einträge der neuen Quellen und Master), **`THIRD_PARTY_NOTICES.txt`** (aus dem Register erzeugt) sowie **`game/content/credits.json`/`credits.lua`** (der Eintrag „Crowd recordings“ in der Gruppe `crowd`; die Credits-Prüfung verlangt, dass jedes externe Pack dort steht, S4-E1-Fläche). **Nachtrag 2026-11-24 (Kerb-Klang, Nachtrag zu S4-16):** `credits.json` bekommt einen weiteren Eintrag `kerb` (die Aufnahme 62652, Register `audio-kerb-62652`, L37; die Credits-Prüfung verlangt ihn), erzeugt wurden wieder `credits.lua` und `THIRD_PARTY_NOTICES.txt`; dadurch zählt die **eine** Zeile in `tests/credits_ui.lua` („grouped external entries“) 11 statt 10 Einträge, das ist die einzige Änderung dieser Testdatei (sie steht in der ersten Zeile der Freeze-Prüfung und bleibt dort als Treffer sichtbar). Kein Lua-Code, kein `game.project`, kein App-Manifest, keine Gameplay-Datei. Die Freeze-Prüfung in §5 zeigt diese Dateien in ihrer ersten Zeile; **jede weitere dort bleibt ein Verstoß.**

**S4-E4 (S4-17/S4-18 Nachtrag, 2026-11-24): der Klang der Riff-Rewind-Wiedergabe.** `game/core/rewind/audio.lua` (Sprint 2, „Presentation-only remix“; der Pfad `game/core/rewind` liegt im Gameplay-Freeze). Grundlage: ausdrückliche Freigabe des Inhabers im Chat am 2026-11-24 („ja gebe ich frei“) auf meine Frage, nachdem ich gefunden hatte, dass die Wiedergabe eigene, einfachere Klänge spielt (die Drift-Schleife und die Flug-Schleife wurden im Bild an- und ausgeschaltet, **jedes** Aufsetzen spielte `landing_medium`). Geändert sind **nur** diese drei Klänge: sie benutzen jetzt `slide.lua` und `air.lua`; der Motor, der Boxenklang, der Cue eines Clips und das Anhalten sind unverändert, die Wiedergabe schreibt weiter nichts in die aufgezeichneten Karts. Test: `tests/audio_rewind.lua` (und `test_audio_rewind.py`). Rücknahme: `git revert` des Commits (die Datei war 45 Zeilen). Die Freeze-Prüfung in §5 zeigt diese Datei in der **dritten** Zeile an (bisher leer); jede weitere dort bleibt ein Verstoß.

**S4-E3 (S4-12, 2026-11-23): `audio_profile` der Karts.** `game/content/racers.json` (Feld `audio_profile` der zwölf Karts, sonst nichts) und das daraus erzeugte `game/content/racers.lua` (Neuerzeugung mit `presentation_assets.build()`). Grundlage: der Inhaber hat die Entscheidung über das Kart-Timbre ausdrücklich an Claude übergeben („wenn du da was selbständig entscheiden kannst dann mach das“, 2026-11-23); das Feld ist der in `tests/audio.lua` vorgesehene Haken („every kart names an existing engine profile“) und wird nur von `engine.lua` gelesen. Rücknahme: alle zwölf Felder wieder auf `standard`. Die Freeze-Prüfung in §5 zeigt diese beiden Dateien zusätzlich an; jede weitere bleibt ein Verstoß.

**S4-E5 (A-18, 2026-11-25): die Mannschaft des zweiten Menschen im Co-op.** `game/core/racers/pit_service.lua` (Sprint 1, Racers; liegt **nicht** in den Freeze-Pfaden der Zeilen 2 und 3, aber außerhalb der S4-Pfade, also in der **ersten** Zeile der Freeze-Prüfung). Geändert ist **eine Regel der Anzeige**: wo die Mannschaft eines Service gezeigt wird, wird die Nähe (90 m, die zwei nächsten Services) vom Kart **jeder Kamera** gemessen (`game/core/environment/viewers.lua`, die Regel, die Sprint 3 in AP-19 für die Umgebung eingeführt hat: Aufnahmeziel, sonst jeder menschliche Spieler, sonst Kart 1) statt nur vom ersten Kart. Allein oder mit Aufnahmeziel ist das genau das eine Kart von vorher; das Budget (zwei Services, acht Techniker, acht Ersatzräder) bleibt. Der Service selbst, seine Dauer, die Strategie, die Boxenregeln und alle Zahlen von `game/core/pit` sind **unverändert**: es ist reine Darstellung. Grundlage: der Inhaber hat die Entscheidung ausdrücklich an Claude übergeben („überlasse ich dir die entscheidung“, 2026-11-25, auf die Frage nach A-18 samt dem Hinweis, dass es eine benannte Freeze-Ausnahme wäre); das ist eine Übergabe, kein „ja“ auf eine Einzelfrage, wie bei S4-E3. Test: `tests/audio_pit.lua` (Differenztest gegen die echte Datei auf 600 Szenen, davon die Hälfte Co-op; sechs gezielte Fehler in beiden Dateien werden erkannt), Engine-Läufe in `07-pitstop-audio.md` §18.1. Rücknahme: `git revert` des Commits (die Änderung in der Datei sind 8 Zeilen); `pit.lua M.visible` ginge mit zurück. Die Freeze-Prüfung in §5 zeigt diese Datei in der **ersten** Zeile zusätzlich an; jede weitere Datei dort bleibt ein Verstoß.

**S4-E6 (S4-25/S4-26 Nachtrag, 2026-11-26): der Rennseed der Entwicklerproben mit Wetter.** `game/app/race_options.lua` (kein Audio-Pfad; liegt **nicht** in den Freeze-Pfaden der Zeilen 2 und 3, aber außerhalb der S4-Pfade, also in der **ersten** Zeile der Freeze-Prüfung). Geändert ist **eine Zeile des Probenpfads**: `runtime(true)` (nur für Proben: Rauch-, Runden-, Schnitt-, Box-, Kollisionsprobe) gibt, wenn die Probe Wetter verlangt, zusätzlich `seed` zurück (`racing.race_seed`, sonst 1). Bis dahin hatte `session.seed` hier keinen Wert, die Reifenwahl der Startaufstellung (`game/core/pit/choice.lua`, Vorhersage in `forecast.lua:40`) brach ab (`table index is nil`) und **jede Runden-, Renn- und Boxenprobe mit Wetter hielt beim Start an**: der Regen von S4-25 und der Schnee von S4-26 waren in der Engine nicht messbar. Eine Probe **ohne** Wetter gibt wie vorher `{}` zurück (ihre aufgezeichneten Grundwerte bewegen sich nicht), ein echtes Rennen (`probe` falsch) läuft nicht über diesen Pfad und liest den Seed seines Starts (`launch.seed`). Die Vorhersage, die Reifenwahl, die Strategie und alle Zahlen von `game/core/pit` sind **unverändert**. Grundlage: der Inhaber hat auf meine Frage nach der Korrektur („Dein Wort fehlt weiterhin für die Korrektur des Seed-Fehlers“) geantwortet: „falls du da was verbessern und fixen kannst, hast du meine Freigabe, ich vertraue dir“ (2026-11-26); das ist eine Übergabe der Entscheidung wie bei S4-E5. Test: `tests/race_options_probe.lua` (10 Prüfungen; stellt den Absturz mit dem echten Laufzeit-Modul auf Frostfire Run nach und zeigt den Start mit der Korrektur; zwei gezielte Fehler werden erkannt), Engine-Läufe mit Regen und Schnee in `08-metal-world-soundscapes.md` §16.7 und §17.

## 8. Tests und Nachweise dieses Pakets

| Prüfung | Befehl / Quelle | Ergebnis |
|---|---|---|
| Git-Stand Riff Racers | `git status --short`, `git stash list`, `git worktree list`, `git tag`, `git rev-parse main demo origin/main origin/demo`, `git ls-remote --heads origin` | vor Beginn sauber, keine Stashes, ein Worktree, ein Tag, Werte wie in 1.1 |
| Git-Stand GAF | `git status --short`, `git branch -a`, `git log`, `git remote -v` in `../game-audio-forge` | `main` `88ce28a`; **ungetrackt: `riff-racers-music/`** (nicht angefasst) |
| Pin/Version | `tools/defold-version.json`, `java -jar .cache/defold/bob.jar --version`, `sha256sum .cache/defold/bob.jar`, `strings …/dmengine` | **PASS**: Pin 1.14.1 = bob.jar 1.14.1 (SHA gleich); Engine-Binary enthält `1.14.1`; Engine **nicht gestartet** |
| Konfigurationsstand | `sha256sum game.project game/render/*.appmanifest` | `game.project` identisch mit dem Sprint-3-Wert; beide Manifeste erfasst (Abschnitt 1.1) |
| Freeze zu Beginn | drei Befehle aus Abschnitt 5 | **0 Treffer** |
| Validierung (Schnelllauf) | `./tools/validate --quick` mit dem neuen Dokument im Baum | **PASS** (kein Release-Gate): „VALIDATION PASS (QUICK …)“, 119 Lua-Module (253 s), 572 Python-Tests OK, 260 s Wand­zeit. Übersprungen laut Ausgabe: 17 langsame Simulationsmodule und 2 lange Testdateien |
| Build / Vollvalidierung | `./tools/defold build`, `./tools/validate` (voll) | **NOT RUN** (keine Laufzeit-/Inhaltsänderung; Begründung in Abschnitt 2). Die Vollvalidierung läuft erst, wenn Sprint-4-Code oder -Inhalte sich ändern |
| Engine-Start, Audio-Smoke, Hörtest | `./tools/defold audio-smoke` | **NOT TESTED** in S4-01 (Baseline ist **S4-03**) |

## 9. Übergabeschnittstellen (für die Folgepakete)

| Von → nach | Schnittstelle (heute vorhanden) | Richtung | Folgepaket |
|---|---|---|---|
| Gameplay → Audio | Ereignisbus je Rennen `game/core/audio/events.lua` (`on`/`emit`) und Sitzungsdaten (`session.karts[i]`, `session.race`, `session.tyres[i]`, …) | **lesend**; Audio schreibt nichts zurück | S4-10 (Adapter), S4-17–20 |
| S3 → Audio | Publikums-/Event-Reaktionen als **Zustand** (`session.cheer`, Gruppenreaktionen `crowd.lua`, Betrachter `viewers.lua`), `vfx.json` `tracks.<id>.atmosphere` | **lesend**, kein Listener | S4-22–27 |
| S2 → Audio | Optionen `audio.*` aus `preferences/schema.lua`/`runtime.lua`; Pausen- und Menüpfade in `game/app/**` | **lesend**; neue Optionen nur als Spezifikation | S4-32, S4-33, S4-35 |
| Audio → S2 | Übergabespezifikation für neue Audio-Optionen (Namen, Standardwerte, Texte, Speicherformat) | **Dokument**, kein Eingriff | S4-35 |
| Audio → S3 | Übergabe der Pegel-/Voice-Zahlen (F-13) und Hörbefunde | **Dokument** | S4-27, S4-40 |
| Audio ↔ Inhaber | Freigabeprotokoll Abschnitt 7 | Anfrage/Antwort | alle |

Die Verträge werden in den jeweiligen Paketen **gegen den echten Code** geprüft; diese Tabelle ist die Ausgangslage, kein Beleg für Vollständigkeit.

## 10. Risiken, offene Punkte, Rollback

**Risiken**

1. `demo` (`118b04c`, Sprint 3) ist weiter als `main` (`f4e953f`); wird später in `main` integriert, kann sich die Basis dieser Matrix verschieben (Rebase).
2. Der ungetrackte Ordner `riff-racers-music/` im GAF-Repo kann beim ersten GAF-Commit versehentlich mit aufgenommen werden → bei GAF-Commits **gezielt** stagen (`git add <Datei>`), nie `git add -A`.
3. `game/main/{bootstrap.script,shell.lua}` werden von drei Sprints angefasst; Audio-Hooks dort sind das größte Konfliktrisiko.
4. Offener Sprint-3-Befund F-13 (−0,12 dB RMS): Ursache unbekannt (`NOT MEASURED`), beeinflusst jede Pegelmessung der Baseline (S4-03).
5. Der Ereigniskatalog ist nicht inventarisiert; Abschnitt 3 ist ein `grep`-Blick.

**Rollback:** Dieses Paket fügt genau eine Datei hinzu (`docs/engineering/audio-sprint-4/00-scope-and-safety.md`). Zurück mit `git revert <Commit>` bzw. Löschen der Datei; es gibt keine Laufzeitfolge.

**Status S4-01:** siehe Abschlussbericht im Chat; das Paket hält nach der Dokumentlieferung an. Keine Folgepakete wurden begonnen.
