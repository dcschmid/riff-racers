# Offene Punkte und Entscheidungen (Phase H/I)

Stand: 2026-11-11 (Abend, nach der Abarbeitung von FR-1…FR-7). **Gesamtstatus: abgeschlossen, mit offenen Owner-Entscheidungen.** Es ist nichts mehr technisch blockiert; was offen ist, sind Entscheidungen, die bewusst nicht automatisch getroffen wurden.

## A. Entscheidungen und Aktionen des Owners (A1/A2 am 2026-11-12 erledigt)

| # | Entscheidung / Aktion | Empfehlung | Stand / Hinweis |
|---|---|---|---|
| **A1** | ~~Sprint-Branch `sprint/blender-5.3-pipeline` mergen und pushen~~ | **erledigt am 2026-11-12** | auf Anweisung des Owners in `main` gemergt und nach `origin/main` gepusht (Fast-Forward, `main` war seit dem Sprintstart unverändert); der Worktree `../riff-racers-blender53` ist entfernt. Push-Größe: dünnes Pack ≈ 17 MB (gemessen, `git pack-objects --thin`); Validierung: siehe C1 |
| **A2** | ~~Stack-Release v3.15.1 im Repo `dev-setup/frontend-ai-optimized-stack` pushen/mergen~~ | **erledigt am 2026-11-12** | Fast-Forward-Push `f0851a0..dea04a3` auf `origin/main`, der lokale Branch ist gelöscht. Die Laufzeitdateien waren schon umgestellt; ein künftiges Stack-Setup von `main` erzwingt jetzt ebenfalls den Pin 2.2.7 |
| **A3** | **FR-1: Skybox-Texture-Profile aktivieren?** | **nein** (Details im Bericht) | gemessen, `texture-profile.md`; Opt-in-Patch `patches/0002-skybox-texture-profile-opt-in.patch` (`git apply`, Rückbau `git apply -R`). Entscheidungsgrundlage: −21 MiB VRAM (RSS/PSS/GTT unverändert), −4,6 MiB Archiv, aber +46…+211 ms Ladearbeit und Kantenabweichung bis 108/255 an Einzelpixeln; vorab festgelegte Grenze bei Iron Day (1,05 %) und knapp bei Razorline Dusk (0,507 %) verfehlt |
| **A4** | **FR-3: Meshopt für Quelldateien übernehmen?** | nein | gemessen (`gltf-defold-validation.md` §4): verlustfrei −70 % Quelldatei, Bild identisch, **kein** Laufzeitgewinn; wäre ein zusätzlicher Nicht-Blender-Schritt mit unsigniertem externem Binary. Nur falls die Repository-Größe wichtig wird, dann nur die verlustfreie Variante |
| **A5** | **FR-6: Streckenchunks inhaltlich verkleinern** (verdeckte Flächen, Teilung, Vereinfachung) | nur als eigener Auftrag mit Sichtvergleich je Strecke | verlustfrei beweisbar entfernbar: 0,26 % der Vertices (`resource-profiling.md` §5a); alles darüber ändert Geometrie/Generator |
| **A6** | Aus dem Vorgängersprint weiter offen (nicht Teil dieses Sprints, `game.project`/Skin-Eingriffe): `particle_fx.max_emitter_count` explizit setzen, `create_go_bones: false` für die Renn-Fahrer, Vektor-Fonts | je nach Bedarf | `../defold-1.14.1/09-open-issues.md` F1–F3; **kein** `game.project`-Eintrag wurde in diesem Sprint geändert |
| **A7** | Laufende Claude-Code-/Codex-/OMP-Sitzungen **neu starten** | beim nächsten Start | ein Client behält seinen alten (2.2.0-)MCP-Serverprozess bis zum Neustart (`expected_protocol_version: 13`); die neue Konfiguration gilt erst danach. OMP wurde nicht live befragt (Pin per Datei und Stack-Verifikation belegt) |

## B. Stand der sieben Folgepunkte (Details im jeweiligen Bericht)

| ID | Stand |
|---|---|
| FR-1 | gemessen, **nicht aktiviert** (A3) |
| FR-2 | **durchgeführt**, Stack-Release gepusht (A2) |
| FR-3 | **gemessen**, nicht übernommen (A4) |
| FR-4 | **erledigt**: nur 5.3.0 installiert, Live-Session 5.3.0 mit Add-on 2.2.7, Produktion über 5.3 |
| FR-5 | **erledigt** (Versionsangaben; Defold-MCP-Toolchain 1.14.1, siehe B1) |
| FR-6 | **gemessen**, nicht umgesetzt (A5) |
| FR-7 | **erledigt**: Patch angewendet, fünf Strecken neu gebaut, 110/110 BIN-bitgleich |

**B1 — Defold-MCP unter 1.14.1:** verifiziert sind `doctor --setup`, `defold_api_search`, `defold_build {archive: true}` über den MCP (40 s) und das Banner der stock-Engine (`Defold Engine 1.14.1 (ee283d4)`). **Nicht verifiziert:** `defold_run`, `defold_hot_reload`, Profiler, `defold_engine_*`. **Falle:** Der Engine-Service-Port **8001 gehört auf dieser Maschine `tinycontext`**; eine von Hand gestartete Engine meldet `Unable to create engine web-server (-1)`, und `defold_engine_info` antwortet 404. Die lokalen Client-Dateien (`.mcp.json`, `.codex/config.toml`, `.claude/settings.local.json`) fehlen im Haupt-Checkout; `doctor.sh` warnt, sie wurden nicht neu angelegt.

## C. Offene Prüfungen (aus dem Vorgängersprint übernommen, nicht verändert)

* **C1 — Validierung des Endstands:** `./tools/validate` auf dem Endstand (gestartet auf `d086933`; danach nur Berichte, die Korrektur an `verify_rebuild.py` und Nachweisdateien): **Exit 0**, **114 PASS-Blöcke** (dieselbe Menge wie im ersten Lauf auf dem Branch), **348 Unittests OK (2 übersprungen)**, keine „stale“-/„changed: run ./tools/assets build“-Meldung (die fünf Manifeste sind frisch). Die Zeilen `FAILED:`/`BLOCKED:` im Log sind Beispiel-Reports der QA-Workflow-Unittests in einem Temp-Verzeichnis. Wanduhrzeit nicht aussagekräftig (der Rechner war zwischendurch im Standby, gut 70 CPU-Minuten). `./tools/defold build`-Code (`defold_build.build`) für den Endstand: Exit 0, 0 Warnungen, 43 s. `smoke`/`input-smoke` wurden **nicht** ausgeführt: weder Render-, Physik-, Gameplay- noch Input-Code wurde geändert, und die kompilierten Modell-/Shader-/Texturdaten sind byte-identisch zur Baseline (`benchmarks/blender-5.3/track-rebuild/defold-build-final-vs-baseline.json`). Log: `benchmarks/blender-5.3/validate-final-sprint-branch.log`.
* **OPEN-9 — andere Plattformen:** macOS-, Windows-, iOS- und HTML5-Builds sind **nicht** getestet. Dieser Sprint macht **keine** plattformübergreifende Aussage; alle Messungen: Linux x86_64, Vulkan, Radeon 890M. Das Texture-Profile-Flag wäre ohnehin nur für `x86_64-linux` gesetzt.
* **OPEN-10 — Spielaudio:** `audio-smoke` wurde nicht ausgeführt (würde das Standard-Audiogerät beanspruchen); alle Läufe mit `ALSOFT_DRIVERS=null`/`sound.device=null`. **Keine** Aussage zu Musik, Effekten, ACE-Step-Crossfades.
* **`atmosphere`-Validierungsfehler** (`iron_chorus: bank overlaps a jump…`, Inhalt, vor der Migration vorhanden): **nicht angefasst**, nicht „repariert“. Auf diesem Stand meldet `./tools/validate` ihn nicht mehr; der Sprint hat Wetter/Atmosphäre/Streckendarstellung nicht berührt.
* **Kapazitäten/Factory-Limits:** unverändert; in den Profilläufen traten keine Kapazitätswarnungen auf, es wurde kein Limit erhöht.

## D. Nicht gemessen / Grenzen der Aussagen (`NOT MEASURED`)

| Punkt | Grund |
|---|---|
| Spiel-FPS/Frametimes einer *geänderten* Asset-Variante | kein Spielasset wurde inhaltlich geändert (alle Exporte und alle fünf Strecken bitgleich im Binärchunk) — FPS-Differenz wäre per Konstruktion 0. Die 4-s-Fenster in den Profilläufen (`performance-comparison.md`) sind nur Orientierung |
| FPS/Frametimes mit Skybox-Texture-Profile | nur Laden, Speicher und Bild gemessen (`texture-profile.md`); Sampling-Kosten komprimierter Cubemaps nicht untersucht |
| Hauptthread-Verzögerung durch die Preload-Stufe beim Laden der Rennszene | Frametime-Messung während des Ladens nicht ausgeführt (`resource-profiling.md` §5a) |
| Langzeit-Speicherwachstum im Rennen, GPU-Auslastung je Ressource | nur Momentaufnahme 1,5 s nach Rennstart |
| Menü↔Rennen-Collection-Wechsel | Benchmark-Start bootet direkt ins Rennen |
| Meshopt an Streckenchunks | nur an den vier Referenz-Assets gemessen |
| KTX2 an einem *echten* Projektasset | kein Projektasset hat Texturen; Fixture ist synthetisch (Rauschtexturen, 512²) |
| Transkodierziel des Texture-Profiles (BC1/BC7), 4K-Darstellung, Nachbearbeitung auf dem komprimierten Himmel, OpenGL-Rettungs-Engine | `texture-profile.md` §8 |
| Vorher-/Nachher-Qualitätsscore (Referenztreue ≥ 90) | kein neues Review: ausgelieferte Assets unverändert; Scores sind Review-Urteile des Owners, **nicht erfunden** |
| EEVEE-Material-Lighting-Nodes → Defold | EEVEE-only, nicht exportierbar; Defold nutzt eigene Shader (`lowpoly.fp`, `riff_stylized.fp`) |
| `defold_run`/`hot_reload`/Profiler des Defold-MCP unter 1.14.1 | siehe B1 (Port 8001) |

## E. Bekannte Eigenheiten (Test-Rezepte)

* **Blender 5.3 glTF-Importer:** legt für `COLOR_0` einen `Attribute`-Knoten an statt `Color Attribute`; `tools/blender/circuit_chunks.py` behandelt beide Knotentypen (Patch angewendet). Weitere Stellen mit „Knoten per Typ suchen + `layer_name`“ gibt es im Repo nicht (`grep`); die Kit-Builder erzeugen `ShaderNodeVertexColor` selbst.
* **Strecken-Rebuild prüfen:** `python3 tools/blender_upgrade/verify_rebuild.py --worktree <dir> [--only assets/processed]` (BIN-Chunk byte-gleich, JSON nur `asset.generator`, Manifest nur zwei erlaubte Schlüssel). Der Rebuild dauert je Strecke ≈ 14–25 min; fünf parallele Läufe (`nice 10`) brauchten 803–1509 s je Strecke.
* **`pkill -f`/`sleep`-Muster in Skripten:** ein `pkill -f <muster>` trifft auch die eigene Shell, wenn das Muster in deren Kommandozeile steht (zweimal passiert); per PID beenden.
* Der Headless-Re-Export des Mika-Meshes hat Stehen- statt Sitz-Bindpose; er dient nur dem versionsübergreifenden Vergleich und darf das ausgelieferte Mesh nicht ersetzen.
* `vsync = 1` im nested Xwayland kann den Engine-Swap blockieren → Probe-Projekte `vsync = 0`. Ein Himmels-/Fenstergrab im nested Xwayland ist nur mit Handshake und Marker verlässlich (`texture-profile.md` §4): Frames laufen sonst gegenüber den Labels auseinander.
* Externe QA-Skripte (`numpy`, Modul-Imports) laufen im Safe Mode nicht; ihre Methoden müssen als `bmesh`-/`mathutils`-Code neu formuliert werden (offen: z-fighting / schwebende / invertierte Inseln).
* `riff-racers-reference-to-3d`: nicht `install.sh --agent claude` erneut ausführen (ersetzt den Symlink durch eine Kopie).
