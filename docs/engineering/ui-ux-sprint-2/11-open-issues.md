# 11 — Offene Punkte, Risikoregister, Freigaben und Grenzen

Stand: 2026-11-13. Status-Wörter: `OPEN`, `BLOCKED` (braucht Inhalt oder Entscheidung), `NOT IMPLEMENTED`, `NOT TESTED`, `RAN-PASS` / `RAN-FAIL` (in Paket 00 ausgeführt).
**Teil A** gehört zu Umsetzungspaket 00 (Baseline `main @ 9c41263`); **Teil B** (Abschnitte B1–B3) ist die unveränderte Liste aus Sprint 2/2b; Teil C gehört zu Paket 01, Teil D zu Paket 02, **Teil E zu Paket 03** (Layout, Safe Areas, Typografie).

# Teil A — Umsetzungspaket 00

## A1. Freigaben

**Freigaben, die dieses Paket gebraucht hätte: keine.** Es wurde nichts an `game.project`, App-Manifesten, Abhängigkeiten, `assets/source`, Spiel-/UI-Code, Daten oder Speicherformat geändert.
`git status` zeigt Dokumentation unter `docs/engineering/ui-ux-sprint-2/` **und, auf ausdrücklichen Zuruf des Benutzers während des Pakets, drei Test-Werkzeuge** (`tools/validation/coop_shots_probe.py`, `show_review.py`, `settings_hud_probe.py`; Gründe in 01 Abschnitt 10.3).
Sie liegen in einem eigenen Commit (Rückbau: `git revert <Commit>`), sind kein Spiel-/UI-Code und ändern kein Spielverhalten. Weil sie unter `tools/` liegen, invalidieren sie den Validierungs-Stempel (siehe A4, hartes Gate).

**Freigabepflichtige Diffs, die aus dem Audit entstehen könnten** (nichts davon wurde vorbereitet oder angewendet):

| Wann | Datei | Warum es freigabepflichtig wäre |
|---|---|---|
| neue GUI-Szene/-Proxy über 12 hinaus | `game.project` `[collection_proxy] max_count = 12` (Zeilen 79–80) | `app.collection` hält 7 von 12 Proxies |
| mehr Präsentations-Modelle/Factories | `game.project` `[model] max_count = 400`, `[factory] max_count = 256` | AGENTS.md: Raise nur mit Freigabe; Werkzeug `riff-capacity apply --approve` |
| Wechsel der Grafikbackends | `game/render/desktop.appmanifest`, `opengl.appmanifest` | App-Manifeste |
| GUI-Grenzen (`gui.max_*`) | `game.project` (kein `[gui]`-Abschnitt vorhanden → Engine-Standard) | `game.project` |

`max_nodes: 1024` in `shell.gui`/`hud.gui` ist **nicht** `game.project`, aber ebenfalls eine feste Grenze; sie anzuheben wäre eine Änderung am GUI-Asset (kein Freigabe-Gate, aber Teil der Prüfung durch `riff-capacity`).

## A2. `game.project`-Baseline (nur gelesen, nicht verändert)

| Eigenschaft | Wert |
|---|---|
| Datei | `game.project`, 80 Zeilen, 2358 Bytes |
| SHA-256 | `ce8129984f02d4da6fa7926b4be492596cfdf477d59c45fa14be8f373bcf56ce` |
| Git-Blob | `bcf44d7c2e7d4027a6e5f0103112eb5c0d5eb195` |
| Letzte Änderungen | `70ed8cf` („Raise collection max_instances to 4096", 2026-11-11); `afc5510` („Raise model, collision object and collection proxy capacity", owner-approved); `5463bba` |
| Diff gegen `406a0d0` (Sprint-2-Start), gegen `7b67993` und gegen `HEAD` | **leer** (`git diff … -- game.project`) |
| Defold-Pin | 1.14.1 (`tools/defold` pin; `bob`-SHA-256 `f47e0d21…`, Engine-SHA1 `ee283d4d…` laut Werkzeugkonfiguration) |

Relevante Werte (Zeilen in `game.project`; Auswirkungen auf UI in [`artifacts/inventory-data-conflicts-9c41263.md`](artifacts/inventory-data-conflicts-9c41263.md) Abschnitt F): Anzeige 1280×720, `fullscreen=1`, `vsync=1`; `[collection] max_instances = 4096`;
`[model] max_count = 400`; `[factory] max_count = 256`; `[collection_proxy] max_count = 12`; `[script] shared_state = 1` (Voraussetzung der UI-Architektur); `[resource] max_resources = 8192`; kein `[gui]`/`[graphics]`.

App-Manifeste (nur gelesen): `game/render/desktop.appmanifest` (SHA-256 `1679d4bc33c4364a…`; in `game.project:6` referenziert; Vulkan + Metal), `game/render/opengl.appmanifest` (`f6656db91729e7cd…`;
nur über `tools/graphics-opengl.settings`), `benchmarks/defold-1.14.1/probes/feature-probe/desktop.appmanifest` (**byte-identische Kopie** von `desktop.appmanifest`, eigenes Projekt).
`native/riff_window/ext.manifest` (`a0f576851aecc8d8…`) wird von Defold automatisch gefunden, `game.project` nennt die Extension nicht; sie ist **seit `406a0d0` neu** (Sprint 2, Paket 3) – die einzige geänderte Datei dieser Art.

Rückbau-/Vergleichsbefehl für spätere Pakete: `git diff 9c41263 -- game.project game/render/ native/riff_window/ext.manifest` muss leer sein, sofern keine Freigabe vorliegt.

## A3. Risikoregister (Fortführung von Abschnitt 11 in [01-ui-audit.md](01-ui-audit.md))

Status-Spalte: `OPEN` = erkannt, nicht behoben. Der **nächste Schritt** ist ein Vorschlag, keine Zusage; kein Paket wurde begonnen.

| ID | P | Kurzbeschreibung | Status | Nächster Schritt (Vorschlag) | Freigabe nötig |
|---|---|---|---|---|---|
| R-01 | **P0** | `RACE_FINISH` + Back → `main_menu` unbewacht; Ergebnis geht verloren (RAN: Gefahrenlauf 0 Fans, Kontrolle 692) | **geändert in Paket 12** (N-12: Code, Unit-Test und Engine-Lauf nach der Änderung `PASS`: acht Esc im Auslaufen, 741 Fans festgeschrieben, n = 1), Befund des Ausgangsstands bestätigt (je n = 1) | Back in `RACE_FINISH` ignorieren oder das Ergebnis vor dem Verlassen festschreiben; Fensterbreite und Controller-B zuerst messen. **Nicht in diesem Paket geändert** | nein (UI/Flow; Spiellogik des Speicherns bleibt) |
| R-02 | P1 | Shot-Probes sind zeitempfindlich: bei ausgeschaltetem/gesperrtem Bildschirm 1 Bild/s, Läufe scheitern oder liefern doppelte Bilder (5 von 11 im ersten Durchgang; unter gültiger Anzeige im zweiten Durchgang 9 von 12 Gruppen PASS, die drei übrigen waren Probe-Defekte) | OPEN (Ursache beobachtet, nicht isoliert bewiesen) | Probe-Start prüft `dpms`/Sperre und bricht mit klarer Meldung ab; Tasten-Quittung statt fester Wartezeit | nein |
| R-03 | P2 | Probe-Defekte: `settings_hud_probe.py:70`, `coop_shots_probe.py`, `show_review.py` (alle drei **behoben**, eigener Commit); `menu_probe.py:138` prüft eine leere Menge (**offen**); `pit-shots` `0/9` war Anzeigeartefakt (unter gültiger Anzeige `9/9`) | teilweise behoben | `menu_probe.py:138` korrigieren (nicht Teil dieses Pakets) | nein |
| R-04 | P1 | HUD ignoriert `reduced_flashing`; Dauerschleifen ignorieren REDUCED MOTION | OPEN | in einem eigenen HUD-Paket beheben; Optionstext oder Verhalten angleichen | nein |
| R-05 | P2 | Titel 16 / „ON THE GRID" 17 Einheiten; Test-Lücke; HUD-Boden nur Konvention | OPEN | Werte auf 18 anheben und `test_ui_type_scale.py` erweitern | nein |
| R-06 | P2 | Maus: kein Hover, Klick wählt nur, Intro nicht per Klick überspringbar, Lobby/Reconnect ohne Maus | OPEN | Entscheidung, welche Maus-Fähigkeiten gewollt sind | nein |
| R-07 | P2 | Tote Hinweise „Y / TAB FULL …" | OPEN | Hinweis entfernen oder Tab/Y verdrahten | nein |
| R-08 | P2 | Renn-Intro 7,8 s Standard ALWAYS SHOW | OPEN | Designentscheidung (Standard FIRST TIME PER TRACK?); Docs angleichen | nein (Einstellungs-Standard ist Daten, kein Speicherformat) |
| R-09 | P2 | QUIT/DELETE ohne Bestätigung | **TEILWEISE** (Paket 14: Rewind-DELETE braucht einen zweiten Tipp, Engine-gemessen; QUIT im Hauptmenü weiter ohne Bestätigung) | Dialog mit NO als Standard (wie bei Pause) | nein |
| R-10 | P2 | Sichere Ränder dreifach definiert | OPEN | ein gemeinsamer Satz in `frame.lua`, Altbau-Screens migrieren | nein |
| R-11 | P2 | Ladefehler ohne UI | OPEN | Fehlerzustand + Probe | nein |
| R-12 | P2 | Co-op-HUD ohne Karte/Callouts/Pit; Solo-Szene doppelt gebaut | OPEN | Funktionsumfang entscheiden; Solo-Szene im Co-op nicht bauen (spart ~534 Knoten) | nein |
| R-13 | P3 | Veraltete Docs | OPEN | `docs/hud.md`, `docs/game-flow.md`, `docs/ui-ux-audit-inventory.md` angleichen | nein |
| R-14 | P2 | Knotenbudget-Beobachtung ohne Wache | OPEN | Probe-Budgets vereinheitlichen | nein |
| R-15 | P3 | `.delta/` mit altem Stand | OPEN | Eintrag in `.gitignore` bzw. Ausschluss in Suchwerkzeugen (Eigentümerentscheidung: Verzeichnis gehört einem externen Werkzeug) | nein |
| R-16 | P2 | Konfliktflächen zur Blender/MCP/Asset-Pipeline | beobachtet | siehe A5; UI-Pakete auf handgeschriebene `game/ui/**`-Dateien beschränken | bei `presentation/*`-Änderungen: Abstimmung mit dem Asset-Strom |
| R-17 | P3 | Intro-Zwischenbilder `intro-4/5/6/7/9` werden auch unter gültiger Anzeige in allen drei Größen als `SKIPPED late frame` übersprungen | OPEN (RAN) | Aufnahme per Zeitraffer oder native Aufnahme statt X-Screenshot | nein |
| R-18 | P2 | DISPLAY MODE nur auf Linux/X11 vollständig; Rest `NOT TESTED` | OPEN | Windows/macOS-Läufe, reines Wayland, andere WM | nein |
| R-19 | P3 | Streckenreihenfolge in `foundation/*.json` vertauscht (3/4) | OPEN | angleichen oder dokumentieren | nein (Daten) |
| R-20 | P2 | REWIND_PLAY nur mit `pad_start` pausierbar | **ERLEDIGT** (Paket 14: Space pausiert, Engine-gemessen; Enter ist jetzt NEXT HIGHLIGHT) | Enter/Space als Pause (Design) | nein |
| R-21 | P3 | Back-Ziele weichen von Alt-Dokumenten ab | in 03 korrigiert | – | nein |
| R-22 | P2 | Harte Zahlen 12/5 in UI und Kern | OPEN | nur relevant, wenn Roster/Strecken wachsen | nein |
| R-23 | P3 | `./tools/defold show-review` schreibt ohne `RIFF_SHOW_EVIDENCE` nach `~/Downloads/Riff Racers/Championship-UI-Review/after/` (außerhalb des Repositorys); in diesem Paket entstanden dort einmal 25 Dateien / 108 MB (1280×800), alle nach `build/evidence/show-review-chain1-throttle-suspect/` verschoben, nichts überschrieben | OPEN (RAN beobachtet) | Standard-Zielordner unter `build/evidence/` oder Hinweis in der Hilfe | nein |
| R-24 | P3 | Probes lassen isolierte Speicherstände (`dev-ui-baseline-*`, `shell-shots-*`, `setup-shots-*.defoldtmp_*` usw.) in `~/.local/share/riff_racers/` zurück | OPEN (RAN beobachtet) | Aufräumen am Probe-Ende (`clean(run)` fehlt in den Messskripten dieses Pakets; bei abgebrochenen Läufen nie) | nein |

## A4. Konflikte mit der parallelen Blender-/MCP-/Asset-Pipeline

Die Pipeline: Blender 5.3.0 nur über MCP (kein Skript-/Headless-Modellieren), Kandidaten in `build/scratch`, Belege in `build/evidence`, Meister `assets/blender`, geliefert `assets/processed`, Herkunft `assets/licenses`;
`assets/source` unveränderlich (genau eine Datei `assets/source/kenney/car-kit.zip`). Quelle: `docs/blender-mcp.md`, `docs/3d-asset-pipeline.md`, `AGENTS.md`.
**Dieses Paket hat keine dieser Flächen berührt** (Diff unter `docs/engineering/ui-ux-sprint-2/` plus drei Test-Werkzeuge in `tools/validation/`, siehe A1; kein Blender-Aufruf, kein MCP-Build, kein `./tools/assets`).

Konfliktflächen, nach Merge-Risiko geordnet (vollständige Tabelle: [`artifacts/inventory-data-conflicts-9c41263.md`](artifacts/inventory-data-conflicts-9c41263.md) Abschnitt E):

1. **`game/ui/presentation/*`** (167 Dateien): 154 sind **generiert** (`show_presentation.py`, geprüft von `validate.py:170-174` Byte für Byte), 13 sind handgeschrieben (`camera`, `catalog`, `concept`, `driver_preview`, `kart_preview`, `palette`, `podium`, `podium_scene`, `select_scene`, `select_view`, `theme`, `scene.script`, `concept.atlas`) – **dieselben Handdateien ändert auch der Fahrerersatz** (`catalog.lua`-Höhen, `palette.lua`, `concept.lua`).
2. **`assets/licenses/registry.json`** und `ASSETS.md`: jedes neue UI-Bild/jede Schrift muss registriert werden, die Pipeline trägt jedes GLB ein → benachbarte JSON-Zeilen, Merge-Konflikte wahrscheinlich.
3. **`assets/processed/ui/**`, `career-art.json`, `game/ui/championship/art.atlas`**: Porträts werden aus den Fahrer-GLBs gerendert; `tests/test_career_art.py` pinnt Hashes.
4. **`game/content/racers.json`**, `driver_bios.lua`, `foundation/personalities.json` und sieben weitere Zwölferlisten.
5. **`tests/*.lua`, `tools/validation/lua_modules.py`, `tests/test_validate_suite.py`** (Zähler 105 = 84 Kern + 21 UI), `CHANGELOG.md`, `docs/`.
6. **`tools/riff_capacity/spawn.py`** (`SPAWN_SITES` zählt `factory.create`-Aufrufe je Datei; Änderung ist ein harter Testfehler).
7. **`game.project`** (freigabepflichtig).

**Hartes Gate:** jede Änderung irgendeiner Datei unter `game/`, `assets/`, `tools/` invalidiert den Validierungs-Stempel (`tools/release/versioning.py`); `./tools/validate` darf **nie parallel zu einem MCP-Build** laufen (AGENTS.md). In diesem Paket lief `./tools/validate` einmal vollständig (342 s Wand, siehe 10); gleichzeitig wurde kein MCP-Build, kein Blender-Aufruf und kein anderer Engine-Lauf gestartet.

Eine reine UI-Änderung, die nur **vorhandene handgeschriebene `game/ui/**`-Lua** ändert (keine neuen Dateien, kein `factory.create`, Text ≥ 18, keine neuen Bilder), löst keines dieser Content-Gates aus (CODE-Aussage der Inventur, nicht ausprobiert).

## A5. Was in diesem Paket nicht geprüft wurde (`NOT TESTED`)

Echte Hardware-Controller (nur virtuelle Pads der Probes), Steam-Deck (keine Voreinstellung, keine Hardware), Windows/macOS-Laufzeit, reines Wayland, andere Fenstermanager als KWin, Audio (alle Läufe mit Null-Gerät), Rewind (alle vier Screens),
Reconnect, Software-GPU-Banner, Speicherfehler-Zustände, Ladefehler, `championship-ui-smoke`, Draw-Calls (kein Werkzeug im Repository, siehe 10), Semgrep (`./tools/validate` startet es nicht), (`RACE_FINISH`+Back ist jetzt gemessen, siehe R-01; offen sind Fensterbreite und Controller-B),
Fahrer-/Co-op-Szenen im Rennen. Alle Angaben zu diesen Punkten in 01/03 sind CODE-Aussagen.

## A6. Nebenwirkungen der Messläufe und Aufräumen

| Beobachtung | Stand |
|---|---|
| `./tools/defold show-review` schrieb ohne `RIFF_SHOW_EVIDENCE` einmal 25 Dateien (108 MB) nach `~/Downloads/Riff Racers/Championship-UI-Review/after/` (R-23) | nichts überschrieben (SHA256SUMS geprüft), alle 25 Dateien nach `build/evidence/show-review-chain1-throttle-suspect/` verschoben; alle späteren Läufe mit `RIFF_SHOW_EVIDENCE` unter `build/evidence/show-review/`; danach keine neuen Dateien in `~/Downloads` |
| Isolierte Speicherstände der Probes in `~/.local/share/riff_racers/` (R-24) | **30 Dateien meiner eigenen Läufe** (`dev-ui-baseline-*`, `dev-drawcalls-*`, `shell-shots-pause-1280x720-4095943*`, `setup-shots-rebuild-*.defoldtmp_*`, jeweils nach Paketstart angelegt) einzeln gelöscht; fremde Dateien (z. B. `scratch_*`, `championship-probe-*`) unberührt |
| Standard-Speicherdatei `~/.local/share/riff_racers/preferences` (+ `.backup`) | wurde am 2026-11-13 **07:18:58** verändert (10521 Byte, enthält echte Fortschrittsdaten). Ursache **nicht ermittelt**: zu dieser Zeit lief die Kette (`show-review`, dessen Fixture einen isolierten Speicherstand erzwingt, `game/app/show_review_probe.lua:8`); alle Messläufe nutzen `racing.preferences=<Name>`. Ob ein Spielstart des Benutzers die Datei schrieb, ist unbekannt. Nicht angefasst, nicht gesichert (kein früherer Stand vorhanden) |
| Fehlgeschlagener Lauf `build/ui-baseline-pkg00/SMOKE/` | bleibt liegen (gitignoriert; das Löschen eines Arbeitsbaum-Ordners wurde von der Sicherheitsprüfung blockiert und nicht erneut versucht); ebenso `build/ui-baseline-pkg00/drawcalls*/` |
| Statusdateien der ersten Messketten (Durchgang 1) | `$(date)` setzte `$?` zurück: die Statusdateien von Kette 2 und 3 zeigten fälschlich Exit 0; Durchgang 1 wird deshalb nicht verwendet (01 Abschnitt 10.1). Die Ketten ab 5 sichern den Exit-Code vorher (`artifacts/measure/logs/status-chain*.txt`) |
| Bildschirmsperre | wurde **nie** unterdrückt; die Kette wartete jeweils auf die Rückkehr der Anzeige |

---

# Teil B — Sprint 2 / 2b (unverändert übernommen)

## B1. Befunde aus dem Sprint-2-Audit (alle behoben, Stand `9c41263`)

| ID | Befund | Status |
|---|---|---|
| A-01 | Weltauswahl: Chip und Caption überlagern sich (Perfect World) | **behoben** (Nachher-Bilder, 3 Größen) |
| A-02 | Weltauswahl: Caption ohne Hintergrund über dem hellen Billboard | **behoben** |
| A-03 | „NEXT UP" und Streckenname ohne Abstand | **behoben** |
| A-04 | Dauerhafte Footer-Warnung „UNMAPPED INPUT DEVICE" | **behoben** in zwei Stufen: Verbinden löst nichts mehr aus; nur ein echter Tastendruck des ungemappten Geräts zeigt sie, und die Warnung verschwindet bei Nutzung eines bekannten Geräts. Hinweis: auf dem Entwicklerrechner meldet die Engine das Tastaturmodul („Framework Laptop 16 Keyboard Module – ISO System Control") als Gamepad 0 mit Rohbelegung; ein Tastendruck dieses Interfaces (z. B. Medientaste) zeigt die Zeile weiterhin kurz. Die Ursache liegt in der Geräteerkennung der Engine/SDL-Datenbank, nicht im UI. |
| A-05 | Continue Championship an Position 2 | **behoben** (Position 1) |
| A-06 | `text.disabled` unter 4,5:1 | **behoben** |
| A-07 | Settings-Status über Equalizer-Balken | **behoben** |
| A-08 | Ergebnis-Seite flach, viel leere Fläche | **behoben in Sprint 2b** (Rangliste füllt die Spalte, Abstands-Spalte, WIN MARGIN / GAP TO 1ST; 1280×800 bebildert, 1280×720/1920×1080 **NOT TESTED**); das 3D-Podium davor ist unverändert |
| A-09 | Fullscreen ist nur Borderless | **behoben für Linux/X11** ([07-menu-improvements.md](07-menu-improvements.md)) |
| A-10 | Beschreibung von DISPLAY MODE (verlängert in Sprint 2, A-09) braucht 8 Zeilen, das Panel hat 7: der Schluss war abgeschnitten; `settings-smoke` schlug seitdem an (`SHELL_SETTINGS_TEXT_LINES 8`) | **behoben in Sprint 2b** (Text gekürzt; `settings-smoke` PASS) |

## B2. Offene Punkte aus Sprint 2/2b (unverändert, in Paket 00 nicht erneut geprüft)

| ID | Punkt | Status | Was fehlt |
|---|---|---|---|
| O-01 | **Steam-Wunschlisten-Hinweis im Demo-Finale** | **BLOCKED** (in Paket 15 erneut geprüft, [Teil Q](#q1-freigaben) Q-01) | verifizierte Steam-Store-Adresse im Projekt (kein Treffer im Repository) |
| O-02 | **Menü-Textgröße einstellbar** (HUD-Größe existiert) | **NOT IMPLEMENTED** (in 2b geprüft, nicht gebaut) | Menülayouts sind feste 1280×720-Raster mit Texten ohne gemeinsame Breitenvorgabe; ein Faktor in `view.text` ließe Texte überlaufen, ein sicherer Reflow bräuchte je Screen neue Layouts und Aufnahmen aller Zustände. Die Untergrenze (18 Einheiten = 13,0 px Versalien bei 1280×800) erfüllt die Valve-Richtwerte. Falls Tests auf echter Handheld-Hardware das Gegenteil zeigen, gehört der Auftrag je Screen geschnitten (Hauptmenü, Settings, Ergebnisse zuerst) |
| O-03 | Zwei Oberflächenstile (flacher Core-Stil gegen geschrägter Setup-Stil bei Driving Assists) | **OPEN** (in 2b geprüft, nicht angefasst) | Reine Optik ohne Bedienfehler; die Zusammenführung berührt Hitboxen und Nodebudgets von sechs Screens und braucht neue Aufnahmen und Probes für jeden. Vorher Designentscheidung, welcher Stil gewinnt |
| O-04 | **Fahrerwahl im Quick Race** | **NOT IMPLEMENTED** | frühere Entscheidung (Garage seit 2026-10-23 entfernt); nur die Meisterschaft hat die 4×3-Wahl |
| O-05 | **Vier vorbestehende Probe-Fehlschläge** (`settings-gamepad-smoke`, `championship-ui-smoke --device gamepad`, `menu-finish-smoke`, `menu-smoke`) | **ERLEDIGT** | Alle vier schlugen auf dem Ausgangsstand identisch fehl; Ursachen gefunden und nur die Probes korrigiert ([04-controller-validation.md](04-controller-validation.md) Abschnitt 2). Restrisiko: die Probes bleiben zeit- und fremdereignisempfindlich im verschachtelten Xwayland (Intro wird durch Fremdtasten übersprungen; die Introprüfung wiederholt deshalb bis zu dreimal) |
| O-06 | **Vorschau auf kommende Musikwelten** im Finale | **BLOCKED** (in Paket 15 erneut geprüft, [Teil Q](#q1-freigaben) Q-02) | freigegebene Inhalte/Weltenliste |
| O-07 | **HUD-Informationsdichte** (D4) | **ERLEDIGT in Sprint 2b** | `HUD DETAIL` FULL/COMPACT, siehe [08-hud-improvements.md](08-hud-improvements.md) 4a. Offen: Co-op-HUD, Aufnahmen bei 1280×720/1920×1080, echter Boxenablauf in COMPACT |
| O-08 | Vector Fonts: Pilot bleibt aus | **ERLEDIGT in Paket 18: nicht empfohlen, Pilot zurückgebaut** (siehe Teil T) | der zweite Pilot mit 18-Einheiten-Labels bleibt ein eigener Auftrag mit den Bedingungen aus [06-vector-fonts.md](06-vector-fonts.md) B5 |
| O-09 | **Fenstermanager-Fullscreen auf anderen Zielen** | **PARTIAL** | Gebaut und geprüft: Linux Release und OpenGL-Rettungsengine, Windows, macOS x86_64/arm64, Web; die Linux-Release-Engine setzt den Fullscreen-Zustand auf dem echten Desktop. **Nicht getestet:** Laufzeit unter Windows/macOS (Stub), Paketierung (`dpkg-deb` fehlt auf dem Rechner), reines Wayland, andere Fenstermanager als KWin, Mehrmonitor, Alt-Tab, Gamescope |
| O-10 | **Steam-Deck-Hardware** | **NOT TESTED** | kein Test auf echter Hardware; **keine** Verified-Freigabe behauptet; Radeon 890M ist Entwicklungs-/Kompatibilitätsprüfung |
| O-11 | Riff Rewind: native Controller-/Tastaturprobe | **NOT TESTED** (Stand Sprint 2b; **in Paket 14 nativ gemessen**: Tastatur, Pad, Zeiger, siehe Teil P) | in diesem Sprint nicht erneut gelaufen; Unit-Test `tests/rewind_input.lua` ist Teil der Validierung |
| O-12 | Performance-Streuung dieser Sitzung (±12 % bei identischem Code) | **OPEN** | Wiederholung auf ruhigem Rechner; Takt/Temperatur mitschreiben. Ohne das ist ein Vector-Font-Kostenvergleich nicht entscheidbar |
| O-13 | Controller-Glyph-Familien (Xbox/PlayStation/Deck) | **NOT IMPLEMENTED** | bewusst nicht vorhanden (positionsgezeichnete Tasten); eigener Auftrag mit Hardware-Tests |
| O-14 | Pixelgleiche HUD-Fixture für A/B-Vergleiche | **OPEN** | `racing.hud_preview` müsste Kamera und Fahrerreihenfolge einfrieren |
| O-15 | Sporadischer Engine-Startabsturz (`profiler_basic.cpp:718`, einmal, Zahl der Probe-Starts nicht gezählt) | **OPEN** | nicht reproduziert, Ursache in Defolds Profiler und abgestürzt noch vor dem ersten Menü; die Extension hat keine Profiler-Scopes und wird beim Start nicht aufgerufen (Probes laufen fensterbasiert, `start_wm` kehrt vor jedem Extension-Aufruf zurück). Ein Zusammenhang ist nicht ausgeschlossen, nur nicht belegt. Beobachten |
| O-16 | Wechsel Controller ↔ Maus ↔ Tastatur im selben Menü nicht erneut nativ getestet | **NOT TESTED** | – |
| O-17 | `settings-smoke` (Tastatur) | **ERLEDIGT in Sprint 2b** | Der Lauf schlug an der zu langen DISPLAY-MODE-Beschreibung an (A-10), nicht an der Probe; nach der Kürzung **PASS** (Kategorien, Presets, Remapping, neue Zeile HUD DETAIL, echter Neustart, Reset) |

## B3. Manuell zu prüfen (subjektiv, aus Sprint 2/2b)

* Wirkt die Weltauswahl mit der neuen Kopfleiste „fertig"? (Vorher/Nachher in [09-visual-comparison.md](09-visual-comparison.md))
* Fühlt sich der Linux-Fullscreen auf deinem Rechner richtig an (Panel weg, Fokus beim Alt-Tab, Wechsel FULLSCREEN ↔ BORDERLESS)? Belegt sind `_NET_WM_STATE` und Geometrie, nicht dein Eindruck.
* Ist „Continue Championship" an erster Stelle gewünscht, auch wenn man eigentlich ein Quick Race starten will? (Ein Schritt mehr für Quick Race, einer weniger fürs Fortsetzen.)
* Reicht die 18-Einheiten-Untergrenze für Handheld-Betrieb bei Tageslicht, oder soll eine Menü-Textgröße (O-02) folgen?

# Teil C — Umsetzungspaket 01 (Tokens und UI-Bausteine)

Stand: 2026-11-13. Nur, was dieses Paket neu gefunden oder bewusst offen gelassen hat; Messwerte und Tests stehen in [02-design-system.md](02-design-system.md) Teil B.

## C1. Freigaben

**Gebraucht: keine.** `game.project` (SHA-256 `ce8129984f02d4da…`), App-Manifeste, Abhängigkeiten, `assets/source`, Spiel-/KI-/Audio-/Speicherlogik sind unverändert. Der Modulzähler in `tests/test_validate_suite.py` (105 → 106) ist die einzige Test-Änderung außerhalb der neuen Dateien.

## C2. Offene Punkte und neue Befunde

| ID | Status | Befund | Warum nicht in diesem Paket |
|---|---|---|---|
| C-01 | `OPEN` | **Nur ein Screen ist migriert** (Controls). Alle anderen Screens bauen weiter mit den bisherigen Bausteinen; die wertgleiche Token-Verschiebung ändert sie nicht. Verbleibendes Literal-Duplikat: `coop/select.lua:55` (`{.07,.09,.15,.92}`). | Auftrag: Pilot, keine Gesamtmigration |
| C-02 | `OPEN` | **Klartext-Statuszeilen auf anderen Screens:** `view.footer` und `widgets.help` (alle Screens außer Controls) zeigen „UNMAPPED INPUT DEVICE …" weiter als Textzeile statt als Banner; Settings zeigt `SAVED` / `NOT SAVED` / `PROFILE PROTECTED` über eigene Zeilen. `banner.kind()` bildet die Wörter aus `status.lua` bereits auf Kit-Arten ab. | andere Screens |
| C-03 | `OPEN` | **Metal bleibt in Inhalten fest verdrahtet** (nicht im Kit): `coop/results.lua:20`, `coop/model.lua:109-110`, `presentation/theme.lua:6`. Sobald eine zweite Welt registriert ist, zeigen diese Stellen weiter Metal. | Inhaltsentscheidung, nicht Designsystem |
| C-04 | `ERLEDIGT` (Paket 17, Folgeauftrag) | **Disabled-Label** war 3,79:1 im Ruhezustand: jetzt `{.46,.5,.6}` = **4,70:1** (fokussiert 4,62:1), weiter dunkler als jeder aktive Knopf; `tests/ui_kit.lua` pinnt den neuen Wert und die Untergrenze 4,5:1, `tests/ui_contrast.lua` prüft beide Zustände. Jeder deaktivierte Knopf (Streckenwahl, Co-op, Einstellungen) ist dadurch minimal heller. |
| C-05 | `ERLEDIGT` (Paket 17, Folgeauftrag) | **Ein** Dialogpfad: `common/dialog.lua` baut Core-Fläche und Core-Knöpfe für jeden Bildschirm, die Einstellungen-Dialoge haben dieselbe Karte (Akzentkante, Kicker). Die Texte der Meisterschafts-Frage bleiben (Mischschreibung, in Proben festgeschrieben). |
| C-06 | `OPEN` | Kein zweiter Verbraucher für Tabs, Fokusrahmen, Fortschritt und Slider im Kit; sie bleiben, wo sie sind (B4). | „nur soweit im Repo benötigt" |
| C-07 | `NOT TESTED` | Banner mit `ttl` (Toast) und REDUCED MOTION **nativ**: nur als reine Funktion (`banner.phase`) geprüft, nicht als laufendes Bild. | kein Screen nutzt `ttl` |
| C-08 | `NOT TESTED` | Pilot mit echtem Controller-Gerät (Banner durch echte Eingabe eines ungemappten HID) und im echten Pausenablauf (Pause → Controls); getestet ist der direkt gestartete Controls-Screen mit Fixture. | Hardware / Ablauf |

---

# Teil D — Umsetzungspaket 02 (Controller-First-Navigation und Fokus)

Stand: 2026-11-13. Nur, was dieses Paket neu gefunden oder bewusst offen gelassen hat; Befund, Regeln und Messwerte stehen in [03-navigation-flow.md](03-navigation-flow.md) Teil B und [04-controller-validation.md](04-controller-validation.md) Teil B.

## D1. Freigaben

**Gebraucht: keine.** `game.project` (SHA-256 `ce8129984f02d4da…`), `game/main/controls.input_binding` (keine Aktion hinzugefügt, geändert oder entfernt), App-Manifeste, Abhängigkeiten, `assets/source`, Spiel-/KI-/Audio-/Speicherlogik sind unverändert
(`git diff main -- game.project game/main/controls.input_binding game/core` ist leer). Die Test-Änderungen außerhalb der neuen Dateien: Modulzähler in `tests/test_validate_suite.py` (106 → 107) und die Probe-Anpassungen (D-08).

## D2. Offene Punkte und neue Befunde

| ID | Status | Befund | Warum nicht in diesem Paket |
|---|---|---|---|
| D-01 | `ERLEDIGT` | **Doppeltipp-Schutz**: erledigt für Hauptmenü, Streckenwahl, Schwierigkeit, Meisterschaft (Hub, Fahrerwahl, Weltauswahl, Tabelle, Zeremonie), Karriere, Co-op (Lobby und Auswahl) und Rennintro; Ergebnisse haben einen eigenen Eintrittsschutz (`results/model.lua` `GUARD=.3`, nativ `NOT TESTED`). Folgeauftrag 3 zusätzlich: Einstellungen (kein Effekt gemessen, Schutz der Einheitlichkeit halber), Credits und Rewind-Bibliothek/-Angebot/-Speichern. **Bewusst ohne Schutz:** der Assists-Bildschirm (C8: kein Effekt gemessen). Kein bekannter ungeschützter Bildschirm, der durch eine Bestätigung betreten wird. | – |
| D-02 | `OPEN` | **Das Fokusmodell ist nur in zwei Piloten voll eingebunden** (Hauptmenü, Pause-Dialog); alle anderen Bildschirme nutzen es nur über `view.move`/`move_row` ohne neue Regeln und behalten eigene Rückkehr-Indizes. Die Fokus-Wiederherstellung nach „Zurück“ fehlt dort, soweit der Bildschirm sie nicht selbst hat. | „Noch kein globales Redesign sämtlicher Screens“ |
| D-03 | `ERLEDIGT` (Beleg im QA-Blatt) | **`skip`/`hidden`**: im Spiel selbst weiterhin **kein** Verbraucher (die sechs „deaktiviert, aber fokussierbar“-Stellen sind Absicht, 03 B3). Der native Beleg („kein Fokus auf unsichtbaren/deaktivierten Elementen“) liegt im Entwickler-QA-Blatt (`ui_kit_page=focus`): `ENGINE` K1–K3. Credits-Pfeile und Co-op-Weiter bleiben Kandidaten für `skip`. | Spielbildschirme wurden nicht verändert |
| D-04 | `OPEN` | **Controller-Buchstaben `A`/`B` ohne Familienerkennung** in allen Hinweisleisten (an einer Stelle: `hints.FACE`). Auf PlayStation-/Nintendo-Pads sind es Positionen, keine Aufschriften. R-07 (tote Hinweise „Y / TAB FULL …“) bleibt ebenfalls offen. | braucht Hardwaretests je Familie; ohne Hardware nicht entscheidbar |
| D-05 | `OPEN` (Gestaltung) | **Hauptmenü: die Hauptaktion (Zeile 1) bleibt cyan, auch wenn der Fokus woanders steht** (`primary=i==1`); die fokussierte Zeile trägt nur Balken und hellere Fläche. Mit der Wiederherstellung ist dieser Zustand häufiger sichtbar (Bild `after-main-menu-after-settings.png`). | Gestaltungsentscheidung, nicht Navigation |
| D-06 | `ERLEDIGT` | **Mausklick/Touch** werden jetzt als Bestätigung aufgezeichnet; der zweite Klick eines Doppelklicks auf JA wählte vorher die Hauptmenü-Zeile unter dem Zeiger (P10: `[main_menu, coop_lobby]`), jetzt nur `[main_menu]`. Die **Leertaste** bleibt unaufgezeichnet (wird einzeln beurteilt). | – |
| D-07 | `ERLEDIGT` | **Sperre nach dem Senden im Pause-Dialog entfernt**: mit und ohne Sperre (`racing.focus_sent_guard=0`, Pad P7 und Maus P10) identische Messwerte; der zweite Tipp landet immer erst nach dem Wechsel. | – |
| D-08 | `INFO` | **Probes mussten wegen der Verhaltensänderungen angepasst werden** (Fokus kehrt zurück; Eintrittsschutz auf Streckenwahl und Schwierigkeit): `menu_probe.py`, `menu_gamepad_probe.py`, `settings_hud_probe.py`, `championship_ui_probe.py`, `pit_shots_probe.py`, `assists_probe.py`, `pre_race_probe.py`, `hud_shots_probe.py`, `intro_lifecycle_probe.py` (alle ausgeführt) und `coop_probe.py`, `coop_shots_probe.py` (beide ausgeführt, PASS) und `intro_lifecycle_probe.py` (jetzt als `intro-lifecycle-smoke` verdrahtet, PASS). Neue Probes, die Bestätigungen schnell aneinanderreihen, brauchen nach einem Bildschirmwechsel 0,6 s Pause. | folgt der gewollten Verhaltensänderung |
| D-09 | `INFO` | **Messfalle:** ein 40-ms-Druck des virtuellen Pads (und ein schneller Mausklick) geht bei langsamen Frames verloren, und eine Freigabe plus der nächste Druck innerhalb eines Frames verschmelzen. Die Probe hält jeden Druck, bis die Engine ihn meldet, und wartet die Freigabe ab (`taps()`, `double_click()`). | Methode, kein Defekt |
| D-10 | `INFO` | **Schnelles Durchdrücken** QUICK RACE → RACE SETUP → START mit < 0,4 s Abstand ist auf Streckenwahl und Schwierigkeit **nicht mehr möglich** (Entscheidung des Projektinhabers); ab 0,4 s Abstand geht es. Rückbau: `CARRY_AGE=0` in `focus.lua`. | gewollt |

## D3. Was in diesem Paket nicht geprüft wurde (`NOT TESTED`)

* **Echte Controller-Hardware** jeder Familie (Xbox, PlayStation, Nintendo, Steam Deck eingebaut): alle Läufe nutzen ein virtuelles uinput-Xbox-Pad; Tastaturtasten kamen über XTest.
* **Zwei gleichzeitige Pads** im Menü und Wechsel zwischen ihnen (Co-op-Lobby hat eigene Tests in `tests/lobby_router.lua`, unverändert grün).
* **Controller trennen und neu verbinden mit anderem Gerät/Index** und **Bluetooth-Standby**: nur ein virtuelles Pad, gleicher Index (M8/M8b).
* **Mausbedienung am echten Desktop** (der Doppelklick P10 lief mit XTest in der privaten Sitzung); Hover existiert nicht.
* **Windows/macOS-Eingabe**, reines Wayland, Touch.
* **Leistung:** Draw Calls, GPU-Zeit, Bildrate (Xvfb ist CPU-Rasterisierung). Gemessen sind nur GUI-Knoten (unverändert).
* **QUIT** im Hauptmenü (beendet den Prozess).
* **Fensterauflösungen:** siehe 04 Teil B Abschnitt B4.


# Teil E — Umsetzungspaket 03 (Responsive Layouts, Safe Areas, Basis-Typografie)

Stand: 2026-11-13, nach dem Folgeauftrag („fix das alles“). Befund, Regeln und Messwerte stehen in [02-design-system.md](02-design-system.md) Teil C (C8 für den Folgeauftrag) und [09-visual-comparison.md](09-visual-comparison.md) Teil C und D. `ERLEDIGT` heißt: geändert **und** nachgemessen.

## E1. Freigaben

**Gebraucht: keine.** `game.project` (SHA-256 `ce8129984f02d4da…`), `game/main/*` (inkl. `controls.input_binding`), App-Manifeste, Basisauflösung, Renderoptionen, Abhängigkeiten, `assets/source`, Spiel-/KI-/Audio-/Speicherlogik sind unverändert (`git diff 3cf4eaa -- game.project game/main game/render` ist leer). Der Folgeauftrag ändert außerhalb von `game/ui` zwei Texte (Anzeigetexte, keine Logik, kein Speicherformat): die Unterzeile von REDUCED MOTION in `game/core/preferences/schema.lua` — **vom Projektinhaber mit „fix das alles“ bestätigt (E-10)** — und die Boxenmeldung „TYRE DAMAGE - PIT ADVISED“ in `game/core/pit/advisor.lua` (kein Test pinnt den alten Wortlaut). Test-Änderungen außerhalb der neuen Dateien: Modulzähler in `tests/test_validate_suite.py` (107 → 109), die gepinnte Backing-Größe in `tests/hud_ui.lua`, die Textprüfungen in `tests/select_model.lua` und `tests/setup_model.lua` (Zeichenzahl → `tests/ui_text_fit.lua`), `tests/test_ui_rendered_size.py` (+2).

## E2. Punkte und Status

| ID | Status | Befund und Ergebnis |
|---|---|---|
| E-01 | `ERLEDIGT` | Zeichenzahl-Umbruch in vier Dateien (`difficulty/detail.lua`, `results/upnext.lua`, `track_select/track.lua`, `track_select/world.lua`): alle auf `layout.paragraph` (gemessener Umbruch, Witwenkontrolle, höchstens N Zeilen) umgestellt, `widgets.wrap` **gelöscht**; `tests/test_ui_layout_rules.py` hält ihn draußen, `tests/ui_text_fit.lua` misst jede echte Beschreibung. |
| E-02 | `ERLEDIGT` | Controls: die Spalte des anderen Geräts steht bei 0,72 statt 0,55; Kontrast min / verfehlt 3,69 / 9 → 5,39 / 0 (`controls/model.lua` `DIM`). |
| E-03 | `INFO` (Ausnahme) | Weltauswahl: die Pfeile `<` `>` messen 2,0:1, weil sie bei nur einer Welt mit Absicht auf 28 % Deckkraft stehen (inaktive Steuerung, `skin.chevrons`). Gestaltungsfrage: bei nur einer Welt ausblenden statt dimmen. Nicht angefasst. |
| E-04 | `ERLEDIGT` | Boxenassistent: erste Zeile in der Wertstufe (22 Einheiten, schrumpft auf `PIT_LINE_W` 266, nie unter 18, nie gekürzt), Band und Cluster 280; die Meldung „TYRE DAMAGE - PIT RECOMMENDED“ war schon bei 18 Einheiten 319 breit (breiter als Band und Cluster), jetzt „TYRE DAMAGE - PIT ADVISED“ (253). `tests/ui_text_fit.lua` prüft jede bekannte Zeile. Callout-Titel und die Gruppe „RIFF / STYLE / GROOVE“ bleiben Beschriftungsstufe (18 Einheiten) — Gestaltung, nicht Breite. |
| E-05 | `ERLEDIGT` | War ein **Messfehler des Audits**, kein Spieldefekt: der 9-s-Notfallzweig zählte `view.time`, das bei behaltener Uhr über Neuaufbauten weiterläuft; ab der dritten Einstellungs-Kategorie wurde 14 ms nach dem Wechsel gemessen, mitten im 12-px-Slide des Panels. Behoben (Alter des Aufbaus); Kontrast aller sechs Kategorien gemessen (kleinster Wert 7,3–7,8:1). |
| E-06 | `ERLEDIGT` (Co-op-HUD `NOT TESTED`) | HUD SCALE 90 / 110 / 120 % nativ gemessen (Entwicklungsschalter `racing.hud_scale`): Rennen, bei 120 % auch Boxenassistent, Zielkarte und drei Callouts, bei drei Größen: 0 abgeschnitten, 0 Randverletzungen, 0 Überlappungen. Das **Co-op-HUD** (`coop/hud.lua`) wurde nicht angefasst und nicht gemessen. |
| E-07 | `NOT TESTED` | Echte Hardware: Steam Deck / Handheld-Display (nur die Fenstergröße 1280 × 800 am Laptop), TV-Anzeige mit Overscan, Ultrawide (21:9 nur als Rechnung in `tests/ui_layout.lua`). Keine Aussage über Valve-Freigabe. |
| E-08 | `ERLEDIGT` (Rest `INFO`) | Messgrenzen: das Audit misst jetzt auch **Flächen** (Karten, Panels, Dialogkarte, Chips), **Buttonrechtecke** (Fokusrahmen) und Text, der über seine Fläche hinausragt; der Kontrast rechnet mit der **exakten** Textfarbe und Deckkraft aus der Engine. Rest: der Hintergrund ist ein **Bild**; über der bewegten 3D-Szene des HUD misst derselbe Text in zwei Läufen verschieden (5,0 → 3,4:1 bei „RIFF 2  RELEASE“), belastbar ist der Median im ruhigen Zustand; es sind die Standardzustände mit den vorhandenen Namen, dazu `tests/ui_text_fit.lua` für jede Katalog-Zeichenkette der behandelten Screens. |
| E-09 | `INFO` | Veraltete Aufnahmen der nested X-Anzeige: die Probe wiederholt die Aufnahme, bis sie sich unterscheidet, und führt sonst keinen Pixelwert (`stale`). In allen Endläufen `stale=0`. |
| E-10 | `ERLEDIGT` | Gekürzte Beschriftungen: `REDUCED BRIGHT EFFEC...` war ein **Fehler in `controls.fit`** (ein auf genau 245 verkleinerter Text misst 245,00000000000003 und verlor Buchstaben; Vergleich mit Toleranz, das Label bleibt unverändert und passt mit 18,9 Einheiten); die zwei Unterzeilen („Calmer menus and race HUD“, „People, tools and licences“) und die Statuszeile der Strecken („Top 3 unlocks Cathedral of Ash.“) sind verkürzt. Texte mit „...“ in den Shell-Zuständen: 4 → 0 (alle Größen). |
| E-11 | `ERLEDIGT` | **Neu gefunden und behoben** (Folgeauftrag): die Tastenkappen der Hilfeleiste begannen 17 Einheiten über dem Fensterrand, unter der harten Grenze von 21,6 — auf jedem Shell-Screen (67 Randverletzungen je Größe → 0). `frame.FOOTER` 30 → 35. |
| E-12 | `ERLEDIGT` | **Neu gefunden und behoben**: mit exakter Textfarbe maßen Rivalenname und `KM/H` bis 4,4:1; neues HUD-Token `soft` (Median im ruhigen Zustand 5,1–6,0:1). |


---

# Teil F — Paket 04: Hauptmenü und Modusauswahl (Stand 2026-11-14)

## F1. Freigaben

**Gebraucht: keine.** `game.project` (SHA-256 `ce8129984f02d4da…`), `game/main` (inkl. `controls.input_binding`), App-Manifeste, `game/core`, `game/render`, `assets/source`, Speicher- und Meisterschaftslogik sind unverändert (`git diff 7070390 --` über diese Pfade ist leer).
Der Modulzähler in `tests/test_validate_suite.py` steht auf 110 (`ui_main_menu`).

## F2. Punkte und Status

Ausführlich mit Messwerten: [07-menu-improvements.md](07-menu-improvements.md) Teil B (B1 Befund, B6 Risiken).

| ID | Status | Befund und Ergebnis |
|---|---|---|
| F-01 | `ERLEDIGT` | CONTINUE CHAMPIONSHIP wurde auch für eine Serie angeboten, die `continue()` ablehnt (Fahrer aus dem Kader, geänderte Streckenliste): jetzt nur noch fortsetzbare Serien, Abgleichtest gegen die echte `continue()`. Der Hub erklärt die Ablehnung weiter. |
| F-02 | `ERLEDIGT` | Nach einem abgelehnten Befehl blieb das Hauptmenü **leer und ohne Eingabe** (Austritt nie zurückgenommen): jetzt Rückkehr nach 0,2 s (mit Meldung) bzw. 1,5 s, Ablehnungston, Meldung des Ablaufs im Warn-Banner. |
| F-03 | `TEILWEISE ERLEDIGT` | Hover-Fokus im Hauptmenü, im Pausenmenü und in Driving Assists; Wählen bleibt der Klick. Die übrigen Screens bewusst nicht (Fokus löst 3D-Wechsel, Stufe, Scrollen oder Kategorie aus; `common/hover.lua`) (R-02). |
| F-04 | `ERLEDIGT` | REDUCED MOTION: Austritt 0,230 → 0,078 s, keine Verschiebungen mehr im Menü. |
| F-05 | `ERLEDIGT` | QUIT fragt jetzt zuerst (Karte des Pausenmenüs, STAY vorfokussiert); ein verirrtes Enter, Hover oder der Umlauf beenden das Spiel nicht mehr (R-01). Der Auftraggeber hat die Rückfrage für diese Stelle ausdrücklich verlangt (Vorgabe war „keine neuen Pflichtdialoge“). |
| F-06 | `INFO` | Hover-Kehrseite (R-03), Wartezeit 1,5 s (R-04), `continue()`-Abgleich (R-05), `championships.recovery` ohne Anzeige (R-06), Name MY RACING CAREER (R-07). |
| F-07 | `NOT TESTED` | echte Gamepads (Familien, zwei Pads), Touch, Steam Deck, Windows/macOS, Sichtprüfung REDUCED MOTION durch den Auftraggeber. |
| F-09 | `ERLEDIGT` (Paket 16, P16-01 / R-01) | `./tools/defold settings-smoke` scheiterte mit `Preference did not apply: Return` (Einstellungen › Steuerung, `settings_probe.py:61`) seit Sprint 2, auch auf `7070390` und `e9e9c43`. **Ursache gefunden und behoben:** die gehaltene Taste, die eine Belegung aufnimmt, wiederholte sich nach dem Ende der Aufnahme als neuer Druck und verschob den Fokus des Tausch-Dialogs von `KEEP BINDINGS` auf `SWAP BINDINGS` (Router, [07](07-menu-improvements.md) Teil L). Danach `settings-smoke` bei 1280×720, 1280×800 und 1920×1080 **PASS**. |
| F-08 | `TEILWEISE ERLEDIGT` | Die nested-X-Probe ist gegen einen echten Zeiger über dem sichtbaren Fenster empfindlich. Behoben: kein Enter auf QUIT beendet die Engine mehr, Probe parkt den Zeiger, prüft den Fokus vor jedem Enter, wiederholt gestörte Fälle (Smoke bis dreimal). Nicht behebbar ohne unsichtbares Display (`Xvfb` nicht installiert, nichts installiert). |

---

# Teil G — Paket 05: Fahrerwahl und Kart-Vorschau (Stand 2026-11-14)

## G1. Freigaben

**Gebraucht: keine.** `game.project` (SHA-256 `ce8129984f02d4da…`), `game/main` (inkl. `controls.input_binding`), App-Manifeste, `game/core`, `game/render`, `game/content`, `assets`, Fahrer-/Kart-Werte, Speicher- und Meisterschaftslogik sind unverändert
(`git diff 7c62d59 --` über diese Pfade ist leer). Der Modulzähler in `tests/test_validate_suite.py` steht auf 111 (`ui_driver_select`). Es wurde kein neues Blender-Asset verwendet und nichts am Blender-/MCP-Pfad geändert.

## G2. Punkte und Status

Ausführlich mit Messwerten: [07-menu-improvements.md](07-menu-improvements.md) Teil C (C1 Befund, C5 Risiken).

| ID | Status | Befund und Ergebnis |
|---|---|---|
| G-01 | `ERLEDIGT` | Alle zwölf Karts wurden am rechten Bildrand abgeschnitten (−16 … −73 px bei 1280×720): jedes Kart wird aus seinen Modellgrenzen in den Rahmen gesetzt (Rand ≥ 24 px, gemessen in drei Größen). |
| G-02 | `ERLEDIGT` | Gehaltene Richtungstaste häufte bis zu zwölf Rigs an (Zeitgeber bei jedem Wechsel zurückgesetzt): höchstens zwei Rigs. |
| G-03 | `ERLEDIGT` | Kamerasprung bei jedem Fahrerwechsel (bis 35,9 px im ersten Frame): weiche Nachführung. |
| G-04 | `ERLEDIGT` | Das Kart des Hubs blieb bei Hub → „WATCH THE FINALE“ in der Szene stehen: die Szene räumt es selbst weg. |
| G-05 | `ERLEDIGT` | Mit der Maus gab es keinen Rückweg: BACK-Schaltfläche (14. Fokusknoten) mit dem behaltenen Fahrer im Text. |
| G-06 | `ERLEDIGT` | Genre-/Kart-/Titel-Zeilen lagen auf dem Heiligenschein (Kontrast 1,74 / 2,51): dunkle Platte dahinter. |
| G-07 | `NOT IMPLEMENTED` | Eigenständige Kartwahl, Kart-Tuning, Fahrerwahl im Quick Race und in Co-op: gibt es nicht und wurde nicht erfunden; die Vorschau zeigt das feste Kart des Fahrers. |
| G-08 | `INFO` | Toter Pfad: `concept.lua` ist leer, die Standee-Knoten und der Text `(placeholder)` in `driver_select.lua`/`hub.lua` erreichen nie etwas. Nicht angefasst (außerhalb des Pakets, kein Verhaltensfehler). |
| G-09 | `INFO` | Jeder Wechsel spielt den Bestätigungston (`driver_selected` → Cue `confirm`, Pegel 0,55), auch beim bloßen Durchschalten; bei gehaltener Taste also bis zu zehnmal je Sekunde. Gehört zur Audio-Zuordnung, nicht zur Optik; **nicht gehört, nicht geändert** (Probe läuft mit `sound.device=null`). |
| G-10 | `INFO` | Der Hub zeigt dasselbe Kart weiterhin an der alten Stelle; die Routenkarten unten rechts überdecken dort einen Teil des Karts (Paket 06, Hub). Hover-Wechsel der Vorschau ist bewusst nicht gebaut (Fokus löst den 3D-Wechsel aus, siehe F-03). |
| G-11 | `NOT TESTED` | Echte Gamepads (Familien, zwei Pads), Touch, Steam Deck/Gamescope (ohne Preset), Windows/macOS, native 2560×1600, GPU-Zeiten der Rigs (nur Skriptzeit gemessen), Sichtprüfung durch den Auftraggeber, Dauerlauf über mehr als vier Öffnen/Abbrechen-Zyklen. |
| G-12 | `ERLEDIGT` (Paket 16) | = F-09: `settings-smoke` ist wieder grün (Ursache und Fix in Teil R, R-01). |

---

# Teil H — Paket 06: Streckenwahl und Schwierigkeit (Stand 2026-11-14)

## H1. Freigaben

**Gebraucht: keine.** `game.project` (SHA-256 `ce8129984f02d4da…`), `game/main` (inkl. `controls.input_binding`), App-Manifeste, `game/core`, `game/render`, `game/content`, `assets`, Fahrphysik, KI, Schwierigkeits- und Rundenwerte, Meisterschaftswertung, Wetter/Reifen/Boxen, Speicherformat, dynamische Musik: unverändert
(`git diff 27ee798 --` über diese Pfade ist leer; die einzige Änderung unter `game/app` ist eine Protokollzeile in `controller.script`, die nur mit `racing.menu_probe=1` druckt). Der Modulzähler in `tests/test_validate_suite.py` bleibt bei 111 (kein neues Lua-Modul). Es wurde kein neues Blender-Asset verwendet; die fünf Vorschaubilder sind die vorhandenen.

## H2. Punkte und Status

Ausführlich mit Messwerten: [07-menu-improvements.md](07-menu-improvements.md) Teil D (D1 Befund, D5 Risiken). Erledigt in diesem Paket (gemessen auf dem unveränderten Stand und behoben): **T-01** fünf Kacheln mit eigenem Bild statt Nummernchips, **T-02** Stufenname in der Rundenzeile, **T-03** Sperrtext nennt den ersten gangbaren Schritt, **D-01** Charakterwort auf jeder Schwierigkeitskarte (RECOMMENDED markiert den Standard).

| ID | Status | Befund und Ergebnis |
|---|---|---|
| H-01 | `OPEN` (Entscheidung) | „Into the Cathedral“ (Name im Auftrag) ist der Musiktitel der dritten Strecke; die Strecke heißt im Spiel **Cathedral Circuit**. Nichts umbenannt, nichts erfunden. |
| H-02 | `ERLEDIGT` (Folgeauftrag, [07](07-menu-improvements.md) D7) | Alle fünf Streckennamen stehen unter ihren Kacheln (vorher 1 von 5 lesbar, nachher 5 von 5 in drei Größen). Preis: die Karte ist von 660 × 371 auf 600 × 337,5 geschrumpft, die Leiste ist 748 breit (Namen brauchen bei 18 Einheiten 117–179, also Kacheln von etwa 143). |
| H-03 | `INFO` / `NOT TESTED` | Die Kachelbilder sind 1280×720-Bilder auf etwa 125 × 70 Einheiten (kein Mip-Mapping); in den Aufnahmen keine auffällige Körnung, Sichtprüfung durch den Auftraggeber steht aus. |
| H-04 | `ERLEDIGT` (Folgeauftrag, D7) | BACK in der Kopfzeile der Streckenstufe (4. Fokusknoten): ein Klick statt zwei (vorher gemessen: CHANGE WORLD, dann BACK), D-Pad ×3 und A erreichen ihn ebenfalls. |
| H-05 | `INFO` | Der Sperrtext nennt den ersten Schritt, nicht die ganze Kette. |
| H-06 | `INFO` | Unverändert: Klick auf eine Stufenkarte wählt nur; kein Hover auf `TRACK_SELECT`/`DIFFICULTY` (`common/hover.lua`). |
| H-07 | `INFO` | Unverändert: jeder Pfeildruck in der Schwierigkeit speichert die Stufe; `docs/difficulty.md` berichtigt. |
| H-08 | `NOT TESTED` | Co-op-Einzelrennen und -Tour auf denselben Seiten, Hub-Zeile Schwierigkeit der Meisterschaft, echte Gamepads, Touch, Steam Deck, 2560×1600, Release-Engine, Draw Calls/GPU-Zeit, Vorher-Stand bei 1280×800/1920×1080, Sichtprüfung. |
| H-09 | `INFO` | Probe im sichtbaren verschachtelten Fenster; zwei Fälle brauchten zwei Anläufe, eine veraltete Vorher-Aufnahme wurde nicht verwendet. |
| H-10 | `INFO` | Die Weltebene hat die Beschriftung „TRACKS IN THIS WORLD“ verloren (zwischen Karte und Kacheln ist kein Platz mehr); `docs/pre-race-ui.md` berichtigt. |
| H-11 | `INFO` / `NOT TESTED` | Sichtprüfung durch den Auftraggeber für die verkleinerte Karte und die breite Leiste steht aus; die zweite Namenszeile von CATHEDRAL / CIRCUIT liegt etwa 4 Einheiten über dem Hilfebalken (Geometrie). |

---

# Teil I — Paket 07: Vorrennansicht, Wetterprognose und Reifenwahl (Stand 2026-11-14)

## I1. Freigaben

**Gebraucht: keine.** `game.project` (SHA-256 `ce8129984f02d4da…`), App-Manifest, `game/main`, `game/render`, `game/content`, `assets`, Prognosemodell, Empfehlung, KI-Wahl, Reifenmodell, Boxenstrategie, Wetter, Fahrphysik, Schwierigkeit, Meisterschaftswertung, Rewind, Speicherformat und Musik sind unverändert. Im `game/core` ändert sich nur `pit/choice.lua` (die Ansicht der Wahl und die Lesrichtung der Lenkung; `init`, `cycle`, `options` und alle Regeln unverändert). Die Eingabe-Anpassung steht in `game/app/input_router.lua` (App-Schicht).
Der Modulzähler in `tests/test_validate_suite.py` steigt von 111 auf 112 (neue Suite `grid_tyre_input`).

## I2. Punkte und Status

Ausführlich mit Messwerten: [07-menu-improvements.md](07-menu-improvements.md) Teil E (E1 Befund, E5 Risiken). Erledigt in diesem Paket (gemessen auf dem unveränderten Stand und behoben): **P-01** die Reifenwahl ließ sich mit keinem Gerät ändern (der Countdown löschte die Lenkung vor dem Lesen), **P-03** das Band verdeckte das eigene Kart (39–60 % der Kart-Zone, nachher 0,1–2,3 %), **P-04** keine Aussage zu Vor-/Nachteilen und kein Fahrer/Kart in der Ansicht, **P-05** seitenverkehrte Lenkrichtung (latent), **P-06** Layout-Audit auf Schnee. Unverändert und als Ist-Zustand belegt: **P-02** das Panel steht nur im Countdown (3,00 s Spielzeit; im Eröffnungsflug ist das HUD verdeckt).

| ID | Status | Befund und Ergebnis |
|---|---|---|
| I-01 | `ERLEDIGT` (Folgeauftrag, [07](07-menu-improvements.md) E7) | Keine eigene Vorrennseite und kein Halten auf dem Grid: ein Pflichtschritt vor jedem Rennen, ein Eingriff in den Rennablauf, vom Auftrag ausgeschlossen. Startaktion unverändert (START RACE, Enter / A im Eröffnungsflug, automatischer Countdown). |
| I-02 | `ERLEDIGT` (Folgeauftrag, E7) | Wiederholen setzt die Auswahl auf die Empfehlung zurück (`retry_keeps_pick=false`); sie zu übernehmen braucht Zustand über `restart` in `game/main`. |
| I-03 | `ERLEDIGT` (Folgeauftrag, E7) | Das Wählfenster war nur der Countdown (3 s Spielzeit); jetzt wartet das Grid bei einer Entscheidung bis zu 10 s (Enter / A / Start / Klick beendet es), danach folgen die 3 s. Der Eröffnungsflug deckt das HUD weiter ab. |
| I-04 | Maus und Co-op `ERLEDIGT` (Folgeauftrag, E7), neue Reifenarten und Wettermodelle `NOT IMPLEMENTED` | Mausauswahl der Mischung und Reifenwahl im Co-op gibt es jetzt; neue Reifenarten und Wettermodelle sind ein Eingriff in Reifenmodell und Balance und brauchen ein eigenes Paket. |
| I-05 | `INFO` | Die Griffzahl ist ein Schätzwert, relativ zur besten angebotenen Mischung; die empfohlene Zeile kann `-1% GRIP` tragen (`recommend_margin` 0,6 Punkte). |
| I-06 | `INFO` | Probe: späte Tasten bei belegter Maschine und ein Zeiger/Taste des Benutzers über dem sichtbaren Fenster stören Läufe; bis zu drei Anläufe je Fall. |
| I-07 | `NOT TESTED` | Echte Gamepads, Co-op-Rennen, Cathedral Circuit und Thunderforge einzeln, `FIRST TIME PER TRACK`, HUD SCALE 90/120 % und HUD DETAIL COMPACT mit dem Panel (nicht aufgenommen), Touch, Steam Deck, Windows/macOS, native 2560×1600, Release-Engine, GPU-Zeit/Draw Calls, Sichtprüfung durch den Auftraggeber. |
| I-08 | `INFO` | Die Kart-Zonen-Messung ist eine Bilddifferenz (x11grab), keine Projektion des Kart-Körpers; die Frames werden auf Veraltung geprüft. Der Restanteil nachher (0,1–2,3 %) stammt aus bewegten Bildteilen. |
| I-09 | `INFO` | Folgeauftrag: bei einer Prognose mit Entscheidung dauert der Start bis zu 10 s länger, wenn niemand Enter drückt (`choice.HOLD`); die übrigen Shell-Proben laufen mit `racing.grid_hold=0` auf dem alten Ablauf. |
| I-10 | `NOT TESTED` | Co-op-Streifen nur bei 1280×720 und nur im Countdown aufgenommen; keine Mausauswahl und kein Warten im Co-op (gewollt). |
| I-11 | `INFO` | Wiederholen behält die Auswahl für dasselbe Rennen; „Race Again“ aus den Ergebnissen beginnt wieder bei der Empfehlung. |
| I-12 | `NOT IMPLEMENTED` | Neue Reifenarten: Eingriff in Reifenmodell, Strategie und Balance, nicht in die Oberfläche. |
| I-13 | `NOT TESTED` | Echte Gamepads, Touch, Steam Deck, Windows/macOS, 2560×1600, HUD SCALE 90/120 % mit dem START-Knopf, Sichtprüfung durch den Auftraggeber. |

**Folgeauftrag (2026-11-14):** I-01 bis I-04 sind behoben, siehe [07-menu-improvements.md](07-menu-improvements.md) E7. `game.project`, App-Manifest, `game/render`, `game/content`, `assets` weiter unverändert; neu angefasst: `game/main/shell.lua` (+11 Zeilen: das Warten setzen, Kommando `release_grid`) und im `game/core` `race/manager.lua` (optionales Warten, ohne `hold` das alte Verhalten) und `pit/choice.lua`. Genehmigungspflichtige Diffs: keine. Modulzähler 113.

---

# Teil J — Paket 08: Meisterschaftsübersicht und Fortsetzen-Flow (Stand 2026-11-14, Nachtrag 2026-11-15)

## J1. Freigaben

**Gebraucht: keine.** `game.project` (SHA-256 `ce8129984f02d4da…`), App-Manifest, `game/main`, `game/render`, `game/content`, `assets` und im `game/core` **nichts**: Punkteberechnung, Rangregel, Freischaltung, Meisterschaftsregeln, Lader/Speicherformat und `app/championship_flow.lua` sind unverändert (`git diff f7c2a7e -- game/core game/app/championship_flow.lua game.project` ist leer). Kein Blender-Asset, keine neue Abhängigkeit. Der Modulzähler bleibt (keine neue Lua-Suite; `championship_hub` und `ui_text_fit` sind erweitert).

## J2. Punkte und Status

Ausführlich mit Messwerten: [07-menu-improvements.md](07-menu-improvements.md) Teil F (F1 Befund, F5 Risiken).

| ID | Status | Befund und Ergebnis |
|---|---|---|
| J-01 | `ERLEDIGT` | Gesamtstand nur als 18-px-Metatext über dem Traversengerüst, bei Serien ohne Rennen als Zufallsrang „SERIES #5 0 PTS“ → Karte oben rechts mit Platz von zwölf, Punkten, Spitzenreiter, Abstand, Kästchen je Rennen; keine Karte vor dem ersten beendeten Rennen. |
| J-02 | `ERLEDIGT` | Eine beendete Serie wurde von **einem** Enter durch eine neue ersetzt, das nie gesehene Finale war verloren → `WATCH THE FINALE` ist die Primäraktion, solange es nicht gesehen wurde; „NEW CHAMPIONSHIP“ ist der zweite Knopf. |
| J-03 | `ERLEDIGT` | Ein unlesbarer Spielstand (`championships.recovery`) war unsichtbar → Hinweiskarte und eigene Frage („Replace damaged progress?“, `Keep It`); der Spielstand wird nicht angefasst. |
| J-04 | `ERLEDIGT` | Eine nicht fortsetzbare Serie (Streckenliste geändert, Fahrer fehlt) wurde als `CONTINUE` angeboten und endete in einer Fehlerzeile → Hinweiskarte mit Grund, die Primäraktion ist die neue Meisterschaft (mit Frage), die Route zeigt die eigenen Strecken der Serie. |
| J-05 | `OPEN` (Entscheidung) | Eine beendete Serie wird von „START / NEW CHAMPIONSHIP“ ohne Frage ersetzt (unverändert); eine Frage wäre ein neuer Dialog. Die Karriere-Werte sind schon beim Abschluss gespeichert. |
| J-06 | `INFO` | Die Hauptmenü-Zeile `CONTINUE CHAMPIONSHIP` trägt keinen Fortschritt (Paket 04, nicht angefasst). |
| J-07 | `INFO` | `ON HOLD` ist ein Zustandswort, kein neues Spielverhalten: die Rennen bleiben im Spielstand, wie sie waren. |
| J-08 | `INFO` | Die Erwartungen der Probe (Platz, Spitzenreiter, Abstand) sind eine unabhängige Neuimplementierung der dokumentierten Rangregel (`oracle()`); sie muss einer Regeländerung folgen. |
| J-09 | `ERLEDIGT` | Nicht fortsetzbare Serie **mit** Ergebnissen: jetzt in der Engine (Fixtures `roster:N` / `tracks:N`, Fälle `hub-roster-partial`, `hub-tracks-partial`, `blocked-table`, `confirm-roster-partial`) und per Lua-Test ohne Attrappe (07 F8.3). |
| J-10 | `NOT TESTED` | Echte Gamepads, 2560×1600 nativ (auch nicht im verschachtelten Fenster versucht), Touch, Steam Deck, Windows/macOS, Release-Engine, GPU-Zeit/Draw Calls der neuen Karte, Co-op-Tour, mehrere Welten (nur Metal ist installiert), Sichtprüfung durch den Auftraggeber. Die fünf echten Rennen (`championship-smoke`) sind nachgeholt (07 F8.5). |
| J-11 | `ERLEDIGT` | Der Befehl `./tools/defold championship-overview-smoke` ist belegt: bei entsperrtem Bildschirm PASS (17 Fälle, 160 Prüfungen auf Stand A; 21 Fälle, 200 Prüfungen auf dem Endstand), keine Wiederholung nötig. Die vier Läufe, die unter Sperre liefen (`smoke`, beide `championship-ui-smoke`, `driver-select-smoke`), sind bei entsperrtem Bildschirm auf Stand A wiederholt und bestehen (07 F8.4). |
| J-12 | `ERLEDIGT` | Standings einer Serie mit einem Fahrer, der nicht mehr im Spiel ist, brachen beim Aufbau ab (`Animation '…_head' invalid`, Zeile 12 Pixelmüll, keine Knöpfe): neutrale Kachel mit Strich in `presentation.art` (07 F8.1/F8.2). **Latent**: ein echter Fall liegt auf dieser Maschine nicht vor (07 F8.7). |
| J-13 | `ERLEDIGT` | Standings einer nicht fortsetzbaren Serie boten ein fokussiertes `NEXT RACE` an, das `continue()` ablehnt (Enter bewirkte nichts): Hauptaktion `CHAMPIONSHIP HUB`, `SERIES ON HOLD`. Vorher-Stand archiviert (Archiv `o07`: `blocked-table` 1 FAIL, `blocked-enter` 1 FAIL), Layout-Audit der Seite und der neuen Hub-Zustände gelaufen und sauber (07 F8.1, F8.4). Nicht geprüft: ob die Seite die Ablehnung als Fehlerzeile zeigt. |
| J-14 | `ERLEDIGT` | `championship-smoke` lief auf `main` nicht mehr durch (der Bot kannte `REWIND_OFFER` seit Riff Rewind 2026-11-09 nicht; **nicht Paket 08**). Der Stillstand ist auf dem unveränderten Stand nachgemessen (Archiv `before-frozen`, ursprünglicher Bot: bleibt bei `REWIND_OFFER` stehen). Der Bot wurde minimal repariert; fünf echte Rennen PASS, Punkte unabhängig nachgerechnet (07 F8.1, F8.5). |
| J-15 | `ERLEDIGT` | `championship-ui-smoke --device gamepad` und `driver-select-smoke` auf dem Endstand nachgeholt: beide PASS (07 F8.4). |
| J-16 | `ERLEDIGT` | Ein Fahrer, den das Spiel nicht kennt, erschien mit der rohen Id: jetzt als Wörter aus der gespeicherten Id (`Ella Rune`); wirkt auch in den Karriere-Seiten (dort nicht in der Engine gesehen), 07 F8.7. |
| J-17 | `INFO` | Drei echte alte Spielstände (4., 5., 8. November, beendete Serien) laden im heutigen Spiel und bleiben byte-identisch; ein echter Alt-Spielstand einer laufenden oder nicht fortsetzbaren Serie liegt nicht vor. O-06 (J-12) ist deshalb ein latenter Fehler: von 310 gespeicherten Kader-Listen enthält keine einen fremden Fahrer außer den Fixtures (07 F8.7). |

**Genehmigungspflichtige Diffs: keine.**

---

# Teil K — Paket 09: Core-HUD (Position, Runde, Zeit, Orientierung) (Stand 2026-11-15, mit Nachtrag)

## K1. Freigaben

**Gebraucht: keine.** `game.project` (SHA-256 `ce8129984f02d4da…`), App-Manifest, `game/core`, `game/main`, `game/render`, `game/content`, `assets` unverändert; keine Änderung an Fahrphysik, KI, Scoring, Boxen-/Wetterlogik, Replay, Speicherformat oder Musik.

## K2. Punkte und Status

Ausführlich mit Messwerten: [08-hud-improvements.md](08-hud-improvements.md) Teil B (B12: die fünf Nachbesserungen).

| ID | Status | Befund und Ergebnis |
|---|---|---|
| K-01 | `ERLEDIGT` | Die Rennzeit überdeckte ab 10:00 ihr Label („TIM“, Engine-Überlappung 206–793 px² in drei Größen; auf den längeren Schwierigkeitsstufen die Regel) → die Label-Spalte weicht aus, die Ziffern bleiben 40 px hoch; 0 Überlappungen. |
| K-02 | `ERLEDIGT` | OFF TRACK stand bei dreistelliger Geschwindigkeit 5,5 Einheiten außerhalb des Clusters → Abstand 18 → 8, Engine 275,5 bei Rahmen 280. |
| K-03 | `ERLEDIGT` | Minimap unter der Mittellinie in 8–10 % der Bilder (Kurven 14–17 %) → rechts, 75 %: 2,0 % / 3,6 % (800p), 1,4 % / 2,4 % (720p), auf derselben Bildmenge gemessen; bei den KI-Stilen `novice` und `expert` 0,7 % und 2,4 %. Position, Runde, Zeit, Geschwindigkeit lagen vorher und nachher bei 0,0–0,3 %. |
| K-04 | `ERLEDIGT` (geprüft, keine Änderung) | Groove-/Riff-Block unten links: mit der tatsächlichen Inhaltsbox 0,9–2,6 % der Bilder auf der Mittellinie (0,3–0,4 % bei `novice`/`expert`); die 1,9–3,9 % der ersten Fassung waren eine Obergrenze durch die feste Box. Kriterium ≤ 3 % erfüllt. Restwert je Strecke bis 6,7 % (Frostfire Run 800p). |
| K-05 | `ERLEDIGT` | Der Größensprung der Hero-Zeit bei 10:00 (40 → 34 px) ist weg: Ziffern bleiben 40 px, die Label-Spalte rückt 29 Einheiten nach links. |
| K-06 | `ERLEDIGT` | Die Karte blieb auf der Startaufstellung unsichtbar → sie steht dort über dem Reifenpanel (bei HUD SCALE 90 und 100 % in jedem Fenster, bis 110 % bei 1280×800, immer bei 4:3) und ist nur verborgen, wo kein Platz ist (110 / 120 % in 16:9, 120 % bei 1280×800). |
| K-07 | `INFO` | Das ganze HUD kostet im Median 2,4 ms pro Bild gegenüber „HUD aus“; davon ≈ 0,4 ms Lua (414 / 410 / 405 µs vorher / erste Korrektur / Nachbesserung), der Rest ≈ 2 ms ist GUI-Zeichnen der 554 Knoten. Ein Hebel wäre die Knotenzahl, das ist ein eigenes Paket. |
| K-08 | `ERLEDIGT` (Ursache wahrscheinlich) | Die Bildzeit-Spitzen (zuerst „89,3 ms, ein Bild“, tatsächlich vier Fenster von 63–89 ms) sind kein HUD-Effekt: in Ruhe nicht reproduzierbar (12 Läufe, größtes Fenstermaximum 38,8 ms), bei allen drei Ständen inklusive „vorher“ in den vier Minuten nach dem Entsperren des Bildschirms. Für den Lauf von 12:19 ist die Ursache nicht protokolliert. |
| K-09 | `INFO` | Die Kontrastschätzung über dem 3D-Bild schwankt je Lauf um mehrere Zehntel (dieselben, unveränderten Texte 5,0 und 3,2:1); sie wird nicht als Beleg benutzt (Befund Paket 03). |
| K-10 | `OPEN` (`NOT TESTED`) | Die Fahrlinienmessung benutzt KI-Linien (Autoplay, `novice`, `expert`) und die 70 m vor dem Spieler; sie ist geometrisch (Kamera + Streckendaten), kein Pixelvergleich. Mit einem menschlichen Fahrer nicht gemessen; Anleitung in [08](08-hud-improvements.md) B6.2. |
| K-11 | `ERLEDIGT` | `docs/hud.md` behauptete „There is no minimap“, obwohl `w_map.lua` sie zeichnet: berichtigt. |
| K-12 | `NOT TESTED` | Co-op-HUD (unverändert), echtes zehnminütiges Rennen (nur das Szenario `core_long`), Gamepad, Steam Deck, TV, 2560×1600, Release-Engine, Wetter-/Boxenrennen mit der neuen Karte, Bildzeiten bei 1280×800 und 1920×1080. |
| K-13 | `INFO` | Messwerkzeug-Fallen gefunden: zwei gleichzeitig gestartete `xvfb-run -a` teilen sich eine Anzeige; gleichzeitige Fahrlinienläufe teilten sich eine Engine-Logdatei (die Probe benennt sie jetzt je Lauf); eine Dateiänderung mitten in einem Lauf brach ihn ab. |

**Genehmigungspflichtige Diffs: keine.**

---

# Teil L — Paket 10: Taktisches HUD (Reifen, Wetter, Boxenstopp, Warnungen) (Stand 2026-11-15)

## L1. Freigaben

**Gebraucht: keine.** `game.project` (SHA-256 `ce8129984f02d4da…`), App-Manifest, `game/core`, `game/main`, `game/render`, `game/content`, `assets` unverändert; keine Änderung an Fahrphysik, KI, Rivalitäten, Schwierigkeit, Runden, Scoring, Wetter-/Reifen-/Boxenregeln, Replay, Speicherformat oder Musik. Neue Wetter-, Reifen-, Pitstop- oder Gegner-KI-Regeln: keine.

## L2. Punkte und Status

Ausführlich mit Messwerten: [08-hud-improvements.md](08-hud-improvements.md) Teil C.

| ID | Status | Befund und Ergebnis |
|---|---|---|
| L-01 | `ERLEDIGT` | `PIT ENTRY APPROACHING`, die Entfernung bis zur Einfahrt und die Rejoin-Schätzung konnten nie erscheinen (der Zustand `PIT_REQUESTED` erreichte den Berater nicht) → die Ecke liest ihn jetzt; Anzeige `PIT ENTRY APPROACHING` / `180 M  -  EST. REJOIN P6-12` und `T: CANCEL`. Lua (Berater, echtes Modell) und Engine-Bild. |
| L-02 | `ERLEDIGT` | Der Reifenverschleiß war während einer Empfehlung unsichtbar und im Ruhezustand nur Text → Sechs-Segment-Anzeige plus Zahl (Engine: 30 Layoutfälle ohne Überlappung). |
| L-03 | `ERLEDIGT` | Empfehlungen nannten die Taste nicht und nirgends stand „freiwillig“; Platzhalter `(PIT KEY)` → Kicker-Zeile `OPTIONAL` / `ADVICE` mit dem Wort der eigenen Taste für das benutzte Gerät. |
| L-04 | `ERLEDIGT` | Der Reifenschaden war als Ereignis unsichtbar → Callout bei Überschreiten von DAMAGED / SERIOUS mit der Ursache, höchstens zwei je Reifensatz. |
| L-05 | `INFO` (kein Befund) | Wetterwechsel: Banner der Info-Spur, Wetterzeile und Puls bestanden bereits; ein Callout wäre ein Duplikat. |
| L-06 | `INFO` | Warm-Up (3 Runden): keine Meldung und keine Kicker-Zeile (Lua, echte Abnutzung auf synthetischen Runden); Encore (9) und Legendary Set (11): `TYRES WORN` ab Runde 4 bis 8, `PIT RECOMMENDED` ab Runde 6 bis 10, je nach Fahrstil, alle `OPTIONAL` mit Taste. |
| L-07 | `NOT IMPLEMENTED` | Stoppfenster und Seitenwarnung: das Spiel berechnet keine; nichts erfunden. |
| L-08 | `OPEN` (Entscheidung) | C9-1: Hinweis auf Gegner in der Boxengasse (`<NAME> PITS`); Daten vorhanden (`pit_stop_done`), ohne Filter eine Flut, nicht gebaut. |
| L-09 | `ERLEDIGT` (Entscheidung vom 2026-11-15) | C9-2: Hinterlegung der Ruhezeile **umgesetzt** (einzeilig, 0 markierte Texte im Audit). C9-4: Boxenecke 20 Einheiten höher **bestätigt**. C9-3 (Schaden unter DAMAGED bleibt still) und L-08 bleiben offen. |
| L-10 | `NOT TESTED` | echtes Rennen mit echtem Boxenstopp (`pit-shots`), echtes Gamepad und Geräteerkennung, Steam Deck, TV, 2560×1600, HUD SCALE 90/110 % in der Engine, Co-op-HUD, Wetterrennen mit der neuen Ecke, Bildzeiten. |
| L-11 | `NOT TESTED` (auf Anweisung) | `./tools/validate`, `smoke`, `input-smoke`, `menu-smoke`, `coop-smoke`: nicht ausgeführt; `tests/hud_tactics.lua` ist in `tools/validation/lua_modules.py` eingetragen und läuft dort mit. |
| L-12 | `INFO` | Messwerkzeug-Fallen: (1) `... &` in einem Hintergrundbefehl der Werkzeug-Umgebung beendet den äußeren Befehl sofort, die Meldung „fertig“ kommt dann zu früh; (2) `tests/font_metrics.lua` und damit `ui_text_fit` brauchen Lua 5.3+ (`//`): unter `luajit` bricht das Laden ab, `tools/validation/lua.py` nimmt die Lua-5.4-Bibliothek; (3) eine Vorschau, die auf einem Zeitgeber neu lädt, spielt den Einblendefade neu: die Aufnahme wartet auf `HUD_CLOCK 1` und nimmt schnell auf; (4) bei gesperrtem Bildschirm drosselt KWin die verschachtelten Fenster (1 Bild/s): zeitabhängige Aufnahmen (hier `damage`) sind dann ungültig; (5) `pgrep -x kscreenlocker_g` meldet die PID des Sperrbildschirms, leer = entsperrt. |

**Genehmigungspflichtige Diffs: keine.**


# Teil M — Paket 11: Rennintro, Start-Countdown und Pausenmenü (Stand 2026-11-15)

## M1. Freigaben

**Gebraucht: keine.** `game.project` (SHA-256 `ce8129984f02d4da…`), App-Manifest, `game/core`, `game/main`, `game/render`, `game/content`, `assets` unverändert (`git diff 57e6eff -- game/core game/main game/render game/content assets game.project` ist leer); keine Änderung an Renn-Timing, Fahrphysik, KI, Rivalitäten, Schwierigkeit, Runden, Scoring, Wetter-/Reifen-/Boxenregeln, Replay-Backend, Speicherformat, dynamischer Musik oder Audio-Überblendung. Geändert sind der Eingabe-Router (Urteil, welche Taste wann pausiert oder überspringt), das Eröffnungs-Overlay und eine Beschriftung des Pausenmenüs.

## M2. Punkte und Status

Ausführlich mit Messwerten: [07-menu-improvements.md](07-menu-improvements.md) Teil G.

| ID | Status | Befund und Ergebnis |
|---|---|---|
| M-01 | `ERLEDIGT` | **S-01** Esc im Takt zum Überspringen öffnete im Countdown das Pausenmenü (Tastatur: acht Tipps → 3 Pausen, kein GO) → Skip wird vermerkt, Esc/B/Start im Doppeltipp-Fenster danach öffnen keine Pause; Engine: 0 Pausen, ein GO, `ui_focus` 169 Prüfungen. |
| M-02 | `ERLEDIGT` | **S-02** der Controller konnte im Countdown nicht pausieren (Start verschluckt; 0 von 6 Tipps) → Start pausiert den Countdown; auf dem wartenden Grid bleibt Start = START RACE. Engine: Pause öffnet, Fortsetzen 0,23 s, aktive Countdown-Zeit 2,93 s. |
| M-03 | `ERLEDIGT` | **S-03** der Skip-Hinweis war ein fester Text `ENTER / A` ohne Hinterlegung (Kontrast unter 4,5 : 1 in 3 von 9 Bildern, bis 1,3 : 1) → Taste und Wort des benutzten Geräts auf dunkler Platte (14 : 1 und besser) mit Fortschrittslinie. |
| M-04 | `ERLEDIGT` | **S-04** (R-06 aus Paket 00) ein Mausklick überspringt das Intro nicht → er überspringt (Doppelklick auf den Startknopf nicht). |
| M-05 | `ERLEDIGT` | Primäraktion der Pause `RESUME` → `RESUME RACE` (Wortlaut des Auftrags). |
| M-06 | `ERLEDIGT` (kein Befund) | Skip an jeder Stelle der Eröffnung, gehaltenes Gas, Fortsetzen mit einer Eingabe, Wechsel, Abbruch von RETRY/Exit, Doppelbestätigung nach YES, Controller gezogen im Countdown, Pause in der letzten Sekunde vor GO: **26 Fälle je Gerät bestanden**, kein Soft-Lock gefunden (Tabelle in 07 G4.1). |
| M-07 | `NOT TESTED` | Co-op (`coop-smoke` nicht ausgeführt; auf Anweisung keine Gesamt-Validierung), echter Controller (nur uinput-Xbox), PlayStation-/Nintendo-Layout, Steam Deck, 2560×1600, Bilder des Controllers nur bei 1280×720, Release-Engine, Bildzeiten außerhalb des verschachtelten Fensters. |
| M-08 | `OPEN` (Entscheidung) | B pausiert im Rennen nicht (nur Start; Tastatur Enter/Esc). Die Reconnect-Seite fragt zweimal. Das Hämmern-Fenster ist 0,4 s. Pausenkarte ohne Rennstand. Siehe 07 G5 (M-03 … M-06 dort). |
| M-09 | `INFO` (vorbestehend, behoben) | `tests/test_validate_suite.py` pinnte seit Paket 10 113 statt 114 Lua-Module (`test_old_coverage_is_kept` schlug auf `main` fehl); Wert korrigiert, Datei besteht. |
| M-10 | `INFO` | Messwerkzeug-Fallen: (1) ein gesperrter oder ausgeschalteter Bildschirm drosselt das verschachtelte Fenster auf etwa 1 fps (`pgrep -x kscreenlocker_g` ≠ leer): der erste Controller-Lauf wurde deshalb abgebrochen und wiederholt, der Probe wartet jetzt selbst (`wait_display`) und wiederholt einen Fall, wenn die Sperre währenddessen kam; (2) ein Controller-Fall muss das **Gerät** kennen: B pausiert nicht, Enter/A gelten als Confirm, ein Zeiger kann eine vom Controller geöffnete Pause nicht bedienen (Fälle sind pro Gerät mit `n/a` ausgewiesen); (3) die Reconnect-Seite braucht zwei Bestätigungen; (4) der Probe-Prozess lädt seinen Quelltext beim Start: eine Änderung während eines Laufs gilt erst für den nächsten. |

**Genehmigungspflichtige Diffs: keine.**

---

# Teil N — Paket 12: Rennergebnisse und Meisterschafts-Zwischenwertung (Stand 2026-11-16; Nachtrag „fix das alles“: N-08, N-10, N-12, N-14 erledigt, Karte mit Platzänderung gesehen)

## N1. Freigaben

**Gebraucht: keine.** `game.project` (SHA-256 `ce8129984f02d4da…`), App-Manifest, `game/core`, `game/main`, `game/render`, `game/content`, `assets` unverändert (`git diff 4298507 -- game/core game/main game/render game/content assets game.project` ist leer); keine Änderung an Ergebnisberechnung, Punktevergabe, Tie-Break, Meisterschaftswertung, Speicherformat, Fahrphysik, KI, Rivalitäten, Schwierigkeit, Runden, Wetter-/Reifen-/Boxenregeln, Replay-Backend oder dynamischer Musik. Geändert sind die Seite des Meisterschafts-/Quick-Race-Finish (Karte, Fußzeile, Knopfreihe, Eingabe-Urteil), der Fokus einer Meisterschaftsseite und Entwicklungs-Fixtures.

## N2. Punkte und Status

Ausführlich mit Messwerten: [07-menu-improvements.md](07-menu-improvements.md) Teil H.

| ID | Status | Befund und Ergebnis |
|---|---|---|
| N-01 | `ERLEDIGT` | **Z-01** ein gehämmertes Enter startete das nächste Rennen, bevor die Ergebniskarte zu sehen war (Meisterschaft und Quick Race: Ladevorgang nach dem **zweiten** Tipp, 0,12 s) → das Mash-Urteil (`focus.mashed`) verschluckt den Rest eines gehämmerten Confirm; Engine: 0 Ladevorgänge, danach genau einer. `ui_focus` 174 Prüfungen. |
| N-02 | `ERLEDIGT` | **Z-02** die PERFORMANCE-Seite öffnete mit dem Fokus auf `MAIN MENU` (der Index des Seitenknopfs wurde mitgenommen) → eine Meisterschaftsseite öffnet auf ihrer ersten Aktion; Engine: Fokus 3 → 1. |
| N-03 | `ERLEDIGT` | **Z-03** die Ergebniszeile des Nicht-Siegers war abgeschnitten („+10.200 BEHI…“) → der Satz „BEHIND THE WINNER“ entfällt, der Abstand bleibt. |
| N-04 | `ERLEDIGT` | **Z-04** die Karte nannte keinen Abstand zur Spitze (das Modell rechnete ihn, zeigte ihn nicht), und die Standing-Zeile mit Platzänderung war 241–262 statt 222 Einheiten breit → drei Zeilen: Punkte des Rennens, Serienplatz mit Punkten, Abstand (`LEADING BY 13 PTS`, `49 PTS BEHIND 1ST`, `TIED …`), die Platzänderung in eigener Zeile (`UP 2 FROM #6`). Die erwarteten Zahlen rechnet die Probe unabhängig aus der Punktetabelle: 5 von 5 Fällen gleich. |
| N-05 | `ERLEDIGT` | **Z-05** die Fußzeile nannte `ESC / B CLOSE TABLES` auch bei geschlossenen Tabellen; **Z-06** der Fokus-Pfeil lag im Quick-Race-Finish auf dem ersten Buchstaben (Innenabstand 16 statt 38) → Fußzeile folgt dem Zustand; Knopfreihe aus `finish_model.exit_row` (Test: alle Beschriftungen passen neben den Pfeil). |
| N-06 | `ERLEDIGT` (kein Befund) | Platz, Punkte, Zeiten und Abstände stimmen mit den Daten überein; Enthüllung überspringbar; Esc/B; Klicks und Tipps nach der Enthüllung laden genau ein Rennen; Controller; DNF/DSQ/fehlende Zeiten ohne erfundene Zahl; 12 Fahrer und alle echten Namen passen (Tabelle in 07 H4.1). |
| N-07 | `NOT TESTED` | **Co-op-Ergebnisse** (eigene Seiten, nicht Teil), echter Controller (nur uinput-Xbox), PlayStation-/Nintendo-Layout, Steam Deck, 2560×1600, Controller-Bilder, Release-Engine, Bildzeiten außerhalb des verschachtelten Fensters. (Die Karte **mit Platzänderung** ist seit dem Nachtrag vom 2026-11-16 in der Engine gesehen: `finish-up` `UP 3 FROM #7`, `finish-down` `DOWN 2 FROM #1`.) |
| N-08 | `ERLEDIGT` (Quick Race) · `NOT IMPLEMENTED` (Meisterschaft, Co-op) | **Riff-Rewind-Zugang** (Nachtrag 2026-11-16): das Quick-Race-Finish hat den Knopf `SAVED HIGHLIGHTS` (Spalte links des zweiten Podiumsplatzes, unter `FULL RESULTS`); er öffnet die vorhandene Bibliothek, `BACK TO RESULTS` kehrt zum selben Finish zurück (`rewind_flow`: `rewind_library` auch aus `RESULTS`, nur für ein Quick-Race-Ergebnis ohne ausstehendes Angebot). Eine Meisterschaft bietet ihn nicht an: ein angesehenes Highlight endet auf `TRACK SELECT`, wo der Meisterschaftsmodus nichts zu suchen hat (ein Rennen von dort liefe mit dem Meisterschaftsmodus an); Co-op hat eigene Seiten. Die ausführliche Rewind-Oberfläche bleibt Paket 14. Das Abspielen eines gespeicherten Highlights wurde in der Engine nicht neu gemessen (die Bibliothek der Messläufe ist leer), der Weg ist unverändert. |
| N-09 | `OPEN` (Entscheidung) | Das Hämmern-Fenster ist das Doppeltipp-Fenster (0,4 s): wer gewollt innerhalb von 0,4 s nach dem Überspringen `NEXT RACE` drückt, muss einmal mehr drücken. Esc auf der Seite „Performance“ führt (wie bisher) zu `CHAMPIONSHIP STANDINGS`, nicht zurück; Esc auf dem Finish tut nichts, auf den Quick-Race-Seiten führt es zu `TRACK SELECT` (unverändert, keine Entscheidung des Pakets). |
| N-10 | `ERLEDIGT` (Anzeige) · `NOT TESTED` (ein echtes Zerwürfnis in der Engine) | **Rivale in der Ergebnisansicht** (Nachtrag 2026-11-16): zwei Zeilen unter der Karte (`RIVAL: JAX MONROE` / `2 PLACES AHEAD`), gelesen aus der **Live-Sitzung** (`session.rivalry.pairs`, das stärkste Zerwürfnis des Spielers ab Niveau „rival“, beide Richtungen; `app/result.lua`). Nur angezeigt: nicht im festgeschriebenen Ergebnis, nicht im Profil, nicht in der Meisterschaftszeile; die KI und ihre Rivalität sind unverändert (nur gelesen). Anzeige in der Engine mit einem **synthetischen** Rivalen gesehen; ein echtes Autoplay-Rennen (WARM UP, zwölf Fahrer, n = 1) lief mit der neuen Anzeige fehlerfrei durch, erzeugte aber **kein** Zerwürfnis auf diesem Niveau (`rival=none`); ein echtes Zerwürfnis in der Engine ist nicht erzwungen worden (`racing.rivalry_preset` setzt nur die lebenden Zeilen, nicht `pairs`). Der Datenweg ist dafür mit der **echten** Rivalitäts-Logik Unit-getestet (`tests/championship_finish.lua`). Keine Wertung, keine Ursache auf der Karte (die Sitzung speichert Spitzenwert und Zahl, nicht die Geschichte). Die Podiums-Reaktionen der Fahrer bleiben unverändert. |
| N-11 | `INFO` | Messwerkzeug-Fallen: (1) die Show-Review-Fixture ist **schreibgeschützt**, `NEXT RACE` speichert aber zuerst: ohne `racing.show_write=1` zeigt es still „Saving unavailable“ und lädt nie (0 Ladevorgänge, kein Fehler, `saved()` in `championship_flow.lua`); (2) ein virtuelles Pad muss **vor** der Engine existieren, sonst ist die Enthüllung (3,4 s) vorbei, bevor es da ist (ein erster Lauf bewertete so „A überspringt nur“ falsch); (3) im Quick-Race-Finish braucht `RACE AGAIN` die geladene 3D-Bühne: Tipps in den allerersten Bildern finden nichts zu verlassen, gemessen wird ab `SHELL_SCENE`; (4) `RACE_LOADING` aus der Fixture endet danach in `TRACK_SELECT` (kein Rennen im Hintergrund), das gilt nur für Probe-Läufe; (5) die Probe-Klicks brauchen die Defold-Koordinate der Knöpfe (y von **unten** gezählt: `NEXT RACE` liegt bei 270/88 im 1280×720-Raster; mit der Bildschirm-Koordinate 615 traf der erste Versuch ins Leere und meldete fälschlich 0 Ladevorgänge). |
| N-12 | `ERLEDIGT` (Code, UNIT, **Engine PASS**) | **Z-07 = R-01 aus Paket 00 (P0)**: Esc im Auslaufen nach dem Ziel (`RACE_FINISH`) verließ ins Hauptmenü, bevor das Ergebnis festgeschrieben war (vorher erneut gemessen: `fans=0`) → Back tut dort nichts (`race/screen.lua`, `back_command`, Unit-getestet). **Engine nach der Änderung (2026-11-16, gültiger Lauf, 0 gesperrte Messpunkte):** acht Esc im Auslaufen, danach `RACE_FINISH → REWIND_OFFER → RESULTS`, 741 Fans festgeschrieben und nach Neustart gespeichert; 07 H4.3. Das Register oben (Zeile R-01) nennt den Stand entsprechend. |
| N-13 | `INFO` | Zwei Mash-Regeln auf der Ergebnisseite: das Finish verschluckt den Rest eines gehämmerten Confirm (`focus.mashed`), die gestuften Seiten haben den festen Eingabeschutz von 0,3 s nach dem Seitenwechsel (`model.GUARD`); nicht vereinheitlicht (die gemessenen Wege der Quick-Race-Seiten blieben unberührt). |

**Genehmigungspflichtige Diffs: keine.**


# Teil O — Paket 13: Foto-Finish und Siegerehrung (Stand 2026-11-16)

## O1. Freigaben

**Gebraucht: keine** (die Umbenennung in `game/content` erfolgte auf ausdrückliche Anweisung des Projektinhabers im Folgeauftrag). `game.project` (SHA-256 `ce8129984f02d4da…`), App-Manifest, `game/main`, `game/render`, `game/content`, `assets` unverändert (`git diff 7ae4741 -- game/main game/render assets game.project` ist leer; `game/content` nur der Schlüssel in `reactions.*`); `game/core` ist nur an `core/reactions/{podium,controller,finish}.lua` berührt (Podiumsplan mit Lesezugriff auf `ai/rivalry.level`; die Umbenennung des Schlüssels `photo_gap` → `close_gap`, Wert unverändert, auf ausdrückliche Anweisung auch in `game/content/foundation/reactions.{json,lua}`); keine Änderung an Zielzeitmessung, Schwellen, Ergebnisberechnung, Punktevergabe, Meisterschaftswertung, Speicherformat, Fahrphysik, KI, Rivalitäten, Schwierigkeit, Runden, Wetter-/Reifen-/Boxenregeln, Replay-Backend, dynamischer Musik, Reaktionsdaten oder Animationsassets. Keine Stimmen, kein Funkspruch.

## O2. Punkte und Status

Ausführlich mit Messwerten: [07-menu-improvements.md](07-menu-improvements.md) Teil I.

| ID | Status | Punkt |
|---|---|---|
| O-01 | `ERLEDIGT` (P13-01) | Foto-Finish und knapper Zieleinlauf sind auf dem Finish benannt, aus den vorhandenen Riff-Rewind-Grenzen und -Beschriftungen; keine neue Schwelle. |
| O-02 | `ERLEDIGT` (P13-02) | Rückkehr von `SAVED HIGHLIGHTS` spielt die Enthüllung nicht mehr neu ab. **Berichtigung zu Paket 12:** dessen Check L-04 war ein Falsch-Positiv (03 Teil F3 ist angepasst). |
| O-03 | `ERLEDIGT` (P13-03) | Gehämmertes Esc/Enter verlässt das Finale nicht mehr vor dem Endzustand (vorher: bis zum Titelbild). |
| O-04 | `ERLEDIGT` (P13-04) | Die Platte des Champions bleibt in der Totalen des Finales lesbar. |
| O-05 | `ERLEDIGT` (P13-05) | Ein übersprungenes oder wiederholtes Podium hält die Endpose sofort. |
| O-06 | `ERLEDIGT` (Plan, UNIT, Engine mit synthetischem Rivalen) · `NOT TESTED` (echtes Zerwürfnis) | P13-06: das echte Zerwürfnis zielt die Podiums-Gesten. Wie in Paket 12 (N-10): ein echtes Zerwürfnis wurde in der Engine nicht erzwungen (`racing.rivalry_preset` setzt nur die lebenden Zeilen, nicht `pairs`); der Datenweg `result.rival` → `stage_data.race` → `podium.plan` ist Unit-getestet, die Engine-Fälle `rival-third` / `rival-winner` nutzen den synthetischen Rivalen der Fixture. |
| O-07 | `ERLEDIGT` (Folgeauftrag) | **Zwei „photo“-Schwellen im Code:** `reactions.json` `limits.photo_gap` = 0,4 s war Rewinds Schwelle für „close“, nicht für „photo“ (0,05 s). Umbenannt in `close_gap` (JSON, erzeugter Lua-Zwilling, `controller.lua`, `finish.lua`, `tests/reactions.lua`, `docs/character-reactions.md`); **Wert und Verhalten unverändert** (der Lua-Zwilling unterscheidet sich in genau vier Zeichen; `tests/reactions.lua` 2437 und `test_reactions.py` 18 grün). |
| O-08 | `INFO` (Geschmack bleibt offen) | **Blitzstärke:** eine Konstante (`podium.FLASH.gain` 2,6; gemessen +7,5 % der Bildhelligkeit, einmalig, etwa 0,4 s), aus mit REDUCED STAGE FLASHES / REDUCED MOTION. **Berichtigung:** die Läufe rendern laut Engine-Log (`Vulkan device selected: AMD Radeon 890M Graphics (RADV STRIX1)`) auf der **echten iGPU** über Vulkan, nicht in Software-GL (der Satz „nur gegen Software-GL gesehen“ im ersten Bericht war falsch); nicht gesehen ist die Darstellung auf einem Steam Deck und auf einem echten Bildschirm mit anderem Gamma. Wie stark der Blitz sein soll, ist die Entscheidung des Projektinhabers: eine Zahl. |
| O-09 | `ERLEDIGT` (Folgeauftrag) | Die Reaktionen der Zweit- und Drittplatzierten beginnen frühestens bei 3,3 s, nach dem überspringbaren Fenster (3,4 s), und waren danach nicht mehr zu beenden. Jetzt beendet **Esc / B auf der ruhigen Seite** die noch ausstehenden Gesten und lässt die laufende in ihre Halteschleife zurückkehren (`state.podium_hush`, `driver_preview.settle`); Enter / A behalten ihre Knopfbedeutung, mit offenen Tabellen schließt Esc nur diese. Engine: Fall `late-esc` (genau ein `SHOW_HUSH`, danach keine Reaktion bis 10 s). |
| O-10 | `INFO` | Das Mash-Fenster im Finale ist das Doppeltipp-Fenster (0,4 s), wie auf der Rennseite (N-09): wer gewollt innerhalb von 0,4 s nach dem Überspringen weiterdrücken will, drückt einmal mehr. `state.finish_seen` und `state.podium_hush` leben nur in der Sitzung (nicht gespeichert). |
| O-11 | `NOT TESTED` | Ein **natürlich entstandenes** Foto-Finish eines echten Rennens (die Fixtures sind synthetisch; der Datenweg `finish_time` → `total_time` → Plakette ist aus dem Code gelesen und Unit-getestet), Co-op-Ergebnisse, Controller-Hardware (nur ein virtuelles Pad, Fall `pad`), das Finale einer bereits gesehenen Zeremonie (nur CODE: sie steht sofort), Steam Deck, 2560×1600, Release-Engine. |
| O-12 | `ERLEDIGT` (Folgeauftrag) | Der gemessene Stand unterschied sich vom Commit in drei Kommentaren: **die Endmatrix läuft jetzt auf einem Archiv, das aus dem committeten Baum gebaut wurde** (`build/finish-pkg13-final2-frozen`, Commit `f23607a`, sauberer Baum für `game/`, `tools/`, `tests/`). |
| O-13 | `ERLEDIGT` (Folgeauftrag; Geschmack wie O-08) | **Trophäenwirkung im Finale:** das goldene Hauptlicht schwillt einmal warm an, wenn der Pokal seine Endpose erreicht (`podium.GLINT`, bei 7,4 s Szenenzeit = 3,0 s nach dem Start des Hebens; die Clip-Daten: Unterarm stoppt bei 3,5 s, Oberarm bei 2,9 s). Kein weiterer Lichtkegel (der Renderer hält sechs), nur einmal, aus mit REDUCED STAGE FLASHES / REDUCED MOTION und nach einem Skip. Gemessen (VIDEO, Ausschnitt 700 × 420 gegen dieselbe Aufnahme ohne Schwenk): Spitze **+9,3 %** bei 7,6 s (Verhältnis der beiden Aufnahmen; das Grundrauschen der zwei Läufe liegt bei etwa +1,3 %), über +4 % von 7,5 s bis 8,5 s; eine erste Fassung (Verstärkung 1,5) maß nur +5 % und war kaum zu sehen. Ein Pokal-Modell oder -Effekt-Asset wurde nicht angefasst. |

**Genehmigungspflichtige Diffs: keine.**

# Teil P — Paket 14: Riff Rewind — Einstieg, Highlight-Auswahl und Playback-Bedienung (Stand 2026-11-16)

## P1. Freigaben

**Gebraucht: keine.** `game.project` (SHA-256 `ce8129984f02d4da…`), App-Manifest, `assets`, `game/content`, `game/worlds` und **jede Datei unter `game/core`** (Rewind-Aufnahme, -Erkennung, -Auswahl, -Wiedergabe, -Speicherformat, Fahrphysik, KI, Wetter, Boxen, Wertung) sind unverändert (`git diff e253d1d -- game.project game/core game/content game/worlds assets` ist leer). In `game/main` ändern sich nur ein Schritt-Adapter (`rewind.lua` `next`, ruft das vorhandene `playback.advance`), sein Befehl (`shell.lua`) und die Entwicklungsteile (`rewind_probe.lua`, zwei Zeilen in `runtime.lua`). Ein neuer Tastenbelag in `controls.input_binding` war nicht nötig (Space ist `drift`, im Router für die Wiedergabe umgewidmet).

## P2. Punkte und Status

Ausführlich mit Messwerten: [07-menu-improvements.md](07-menu-improvements.md) Teil J.

| ID | Status | Punkt |
|---|---|---|
| P-01 | `ERLEDIGT` (P14-01, P14-07) | Das Angebot und die Speicherfrage **listen die Highlights, die der Rekorder behalten hat** (Beschriftung aus `config.lua`, Fahrer, Runde, Sekunden, Schätzung der Dauer), sagen, was SKIP tut und dass nichts ungefragt gespeichert wird, und haben Hilfezeilen je Gerät; die Speicherfrage nennt `SAVED SETS n OF 8`. |
| P-02 | `ERLEDIGT` (P14-02) | In der Wiedergabe beendet Enter / A / Space / ein Klick **nicht mehr den ganzen Zusammenschnitt**: `NEXT HIGHLIGHT` (Enter / A / Klick), `PAUSE`, `END HIGHLIGHTS` als Knöpfe der unteren Leiste, Esc / B beendet; ein Klick neben die Knöpfe tut nichts. |
| P-03 | `ERLEDIGT` (**R-20** aus Paket 00, P14-03) | Die Tastatur kann die Wiedergabe pausieren: Space (die Pause der Wiedergabe mit RESUME / SETTINGS / END HIGHLIGHTS / CONTROLS existierte, nur das Pad kam hinein). |
| P-04 | `ERLEDIGT` (P14-04, P14-05) | Eintrittsschutz für Angebot, Wiedergabe-Bestätigung und Speicherfrage: eine Taste, die noch vom Ziel gehämmert wird, entscheidet nichts (0,5 s und eine Kette von 0,4 s). Gemessen: acht Enter oder Esc ab dem ersten Bild des Angebots lassen es stehen (vorher: Replay gestartet und beendet, Highlights unbesehen verworfen). |
| P-05 | `ERLEDIGT` (**R-09** für die Rewind-Bibliothek, P14-06) | `DELETE` braucht einen zweiten Tipp (`CONFIRM DELETE`, 4 s, Esc / Weiterbewegen entschärfen); die Bibliothek bewegt sich als Gitter; die erste Zeile überdeckt die Unterzeile nicht mehr; die Fehlerzeile steht unter der Liste. **Nicht** erledigt: R-09 für `QUIT` im Hauptmenü (anderes Paket). |
| P-06 | `ERLEDIGT` (Nebenfund) | Die Schnittblenden und die Titelkarte der Wiedergabe folgen `REDUCED MOTION` (harte Schnitte, Karte ohne Überblendung). UNIT-getestet; **Engine `NOT TESTED`** (kein Entwicklungsschalter setzt die Einstellung in einem Rennlauf). Zeitlupe und Kamera sind Backend und unverändert. |
| P-07 | `NOT IMPLEMENTED` (Entscheidung nötig) | **Ein Knopf `WATCH HIGHLIGHTS` auf der Ergebnisseite selbst.** Die Wiedergabe braucht die geladene Rennszene, das 3D-Podium tauscht sie ein (`results_flow.podium`); ein Knopf auf dem Finish hieße, das Podium zu verzögern oder die Wiedergabe auf der Bühne laufen zu lassen. Der freiwillige Zugang ist das Angebot direkt nach dem Ziel (mit Ergebniszeile) und, gespeichert, `SAVED HIGHLIGHTS` auf dem Quick-Race-Finish. |
| P-08 | `NOT IMPLEMENTED` | Meisterschaft und Co-op erreichen die Bibliothek nicht vom Finish (unverändert, Paket 12 N-08). |
| P-09 | `INFO` | **Die Zeitschätzung** ist an einem gemessenen Lauf geeicht (Zeitlupen-Zuschlag 0,75 s je Clip); unabhängig bestätigt nur ohne Zeitlupe. Sie wird als `ABOUT n SECONDS` gezeigt. |
| P-10 | `INFO` | **Esc am Angebot verwirft weiter mit einem Druck** (jetzt mit Hinweis auf der Seite); keine zusätzliche Rückfrage (Speicherprinzip: einmal ansehen, dann verwerfen). Der Eintrittsschutz schluckt einen absichtlich frühen Druck (< 0,5 s nach dem Erscheinen). |
| P-11 | `INFO` | Das Entwicklungs-Fixture `racing.rewind_fixture` (benennt echt aufgezeichnete Momente / `none` schließt den Rekorder) ist ohne `racing.menu_probe=1` ein No-op; die Matrix selbst läuft mit den **vom Rekorder selbst** behaltenen Highlights (deterministisch dieselben fünf). |
| P-12 | `NOT TESTED` | Natürlich entstandene Foto-Finish-/Boxen-/Drift-Highlights in dieser Matrix; Co-op-Angebot (zwei Geräte); echte Controller-Hardware (nur ein virtuelles Pad; PlayStation-/Switch-Layout); Steam Deck; 2560 × 1600; Release-Engine; Touch; Bibliothek mit mehreren Sätzen in der Engine (UNIT); `REDUCED MOTION` in der Wiedergabe (Engine); `./tools/validate`, `smoke`, `input-smoke`, `coop-smoke`, Semgrep (auf Anweisung). |

**Genehmigungspflichtige Diffs: keine.**

# Teil Q — Paket 15: Metal-World-1-Demo-Finale

## Q1. Freigaben

**Gebraucht für das, was gebaut wurde: keine.** `game.project` (SHA-256 `ce8129984f02d4da…`), App-Manifest, `assets`, `game/content`, `game/worlds` und **jede Datei unter `game/core`** (Meisterschaftsregeln, Speicherformat, Karriere, Wertung, KI, Wetter, Boxen, Replay) sind unverändert (`git diff 309d2fe -- game.project game/core game/content game/worlds assets` ist leer). Es wurde kein Blender-Asset und keine neue Abhängigkeit benutzt.

**Zwei Teile des Auftrags sind `BLOCKED` und bewusst nicht gebaut** (keine Attrappe, keine erfundenen Fakten):

| ID | Teil des Auftrags | Was geprüft wurde | Was zur Freigabe fehlt |
|---|---|---|---|
| **Q-01** | Dezenter Steam-Wunschlisten-Hinweis, **nur** mit nachweislich korrekter Store-Adresse | Suche in `game/`, `game.project`, `README.md`, `CHANGELOG.md`, `docs/` (ohne die eigenen Sprint-Dokumente): **kein** Treffer für `store.steampowered.com`, `s.team`, eine App-ID oder „wishlist“. `docs/distribution.md` nennt Steam nur als „future … once an actual app/account exists“. Es gibt im Spiel **keinen einzigen** `sys.open_url`-Aufruf: ein Link wäre die erste Stelle, die einen externen Browser öffnet. | (1) die **vom Auftraggeber bestätigte** Store-Adresse (`https://store.steampowered.com/app/<AppID>/…`, erst wenn die Seite besteht); (2) die Entscheidung, ob das Spiel überhaupt einen externen Browser öffnen darf und auf welchen Plattformen (Linux/Windows/macOS/Web unterscheiden sich); (3) der freigegebene Wortlaut. Der Diff ist klein und **nicht vorbereitet**: eine Zeile in `ceremony_model` (aus einer Inhaltsdatei gelesen, nicht im Code fest) und ein nicht fokussierbarer Hinweis unter der Trophäenzeile des Rückblicks; kein Pflichtklick. |
| **Q-02** | Kurze, freigegebene Vorschau auf **kommende Musikwelten** | Im Projekt ist genau **eine** Welt installiert (`game/content/worlds.json`: `metal`); `docs/art-style.md` nennt Genres nur als Richtung („Rock, Punk, Country, Pop, Electronic, Hip-Hop, Funk, Soul and future genres **can** have their own worlds“), `docs/live-update.md` spricht von „later optional Punk/Synthwave worlds“ als Architekturbeispiel. Beides sind interne Entwurfsnotizen, **keine freigegebenen Spieler-Texte oder Bilder**; es gibt keine Weltenliste, keine Vorschaubilder, keine Reihenfolge, kein Datum. | eine freigegebene **Liste** (Name, Genre, Bild, Text je Welt) mit Quelle und Lizenz, die als Inhaltsdatei unter `game/content/` liegt und in die Asset-Registrierung aufgenommen ist; die Aussage, ob „coming soon“ überhaupt gesagt werden darf. |

Als „kurze, freigegebene Vorschau“ erscheint im Rückblick stattdessen **nur, was real vorhanden und im Spiel schon freigegeben ist**: die fünf echten Streckenbilder der Welt (`tracks.json: preview`, dieselben Bilder wie die Streckenwahl).

## Q2. Punkte und Status

Ausführlich mit Messwerten: [07-menu-improvements.md](07-menu-improvements.md) Teil K.

| ID | Status | Punkt |
|---|---|---|
| Q-01 | `BLOCKED` | Wunschlisten-Hinweis (siehe Q1). |
| Q-02 | `BLOCKED` | Vorschau auf kommende Musikwelten (siehe Q1). |
| Q-03 | `ERLEDIGT` (P15-01) | Der **Rückblick** im Finale: die fünf Strecken in Reihenfolge mit echtem Streckenbild, **Gewinner** jedes Rennens, eigene Platzierung und Punkte, die Saison des Spielers (Etappensiege, Podien, Punkte) und der **Trophäenstatus** (`EARNED` / `ALREADY IN YOUR TROPHY ROOM` / was sie verdient). Alles aus dem gespeicherten Lauf und dem Karriere-Eintrag; in der Engine gegen ein unabhängig geschriebenes Orakel geprüft. |
| Q-04 | `ERLEDIGT` (P15-02, **R-07** aus Teil A) | Die Fußzeilen des Finales **und des Rennziels** nannten `Y / TAB`, beide Tasten taten dort nichts. Jetzt öffnen Tab und Y (Controller: oberer Knopf) die Ebene (`nav.tabs`); im Finale zusätzlich RB / LB / Bild-Tasten. |
| Q-05 | `ERLEDIGT` (P15-03) | Die Fußzeile des Finales sagte in jedem Zustand `ESC / B  SKIP SHOW`; nach der Show verlässt Esc das Finale. Sie nennt jetzt je Zustand, was Esc tut (`SKIP SHOW` / `CLOSE RECAP` / `CONTINUE`). |
| Q-05b | `ERLEDIGT` (P15-04) | Plakette, Urteilskarte und Überschrift des Finales schrieben `1 WINS`; `ceremony_model.wins` sagt `1 WIN`. |
| Q-06 | `NOT IMPLEMENTED` | **Rundenzeiten und Bestzeiten über die fünf Strecken.** `run.results[i].rows` hält je Fahrer nur `driver_id`, `position`, `status`, `points`; Zeiten und schnellste Runden werden nicht in der Serie gespeichert. Sie im Rückblick zu zeigen hieße, das Speicherformat der Meisterschaft zu erweitern (`game/core/championship`, ausdrücklich außerhalb dieses Pakets). Der Rückblick zeigt deshalb Plätze, Punkte, Gewinner, Siege und Podien. |
| Q-07 | `INFO` | GUI-Knoten der Zeremonie: **429 → 485** bei 1280×800 (+56, Richtwert für Stage-Screens < 500, Grenze von `shell.gui` 1024); mit REDUCED MOTION 323 (keine Konfetti, keine Feuerwerke). Der Rückblick liegt in einer abgeschalteten Gruppe, die erst mit Tab / Klick sichtbar wird. |
| Q-08 | `INFO` | Der Zustand `held` der Trophäe (ein zweiter Titel auf derselben Stufe) ist **UNIT**-getestet, in der Engine wurde er nicht erzwungen (`EARNED` und die Zeile „was sie verdient“ sind in der Engine gesehen: Fälle `recap` und `recap-lost`). |
| Q-09 | `NOT TESTED` | Co-op-Tour (eigene Ergebnis- und Abschlussseiten, nicht Teil dieses Pakets); echte Controller-Hardware (nur ein virtuelles uinput-Pad); Steam Deck; 2560 × 1600; Release-Engine; Windows/macOS; Sichtprüfung durch den Auftraggeber; `REDUCED MOTION` im Finale nur als Fall `recap-calm` (Bild und Marker), nicht über die Einstellungsseite. |
| Q-10 | `INFO` | `./tools/validate`, `smoke`, `input-smoke`, `coop-smoke` und Semgrep wurden **nicht** ausgeführt (Anweisung des Auftraggebers: keine vollständige Validierung); gefundene Mängel wurden im Paket behoben. |

**Genehmigungspflichtige Diffs: keine** (Q-01 / Q-02 brauchen vor einem Diff Inhalt und Adresse vom Auftraggeber, nicht einen Freigabeentscheid für einen fertigen Diff).

# Teil R — Paket 16: Einstellungen, Bedienungsoptionen und sichere Persistenz

## R1. Freigaben

**Gebraucht für das, was gebaut wurde: keine.** `game.project` (SHA-256 `ce8129984f02d4da…`), App-Manifest, `assets`, `game/content`, `game/worlds` und **jede Datei unter `game/core`** (Speicherformat, Schema der Einstellungen, Migrationen, Fahrphysik, KI, Wetter, Boxen, Replay, Musik) sind unverändert (`git diff e9e9c43 -- game.project game/core game/content game/worlds assets` ist leer). Keine Migration, kein neuer Schlüssel, keine neue Option, kein Blender-Asset, keine neue Abhängigkeit. Geändert: `game/app/input_router.lua` (drei Zeilen), `game/ui/settings/*` (Text, Bewegung), Entwicklungs-Fixture in `game/app/settings_probe.lua` und `controller.script`.

## R2. Punkte und Status

Ausführlich mit Messwerten: [07-menu-improvements.md](07-menu-improvements.md) Teil L; Stand der Einstellungen: [05-accessibility.md](05-accessibility.md) Abschnitt 6.

| ID | Status | Punkt |
|---|---|---|
| R-01 | `ERLEDIGT` (P16-01 = F-09 = G-12) | Der Tausch-Dialog für Belegungen öffnete nach W / A / S / D und Pfeilen mit dem Fokus auf `SWAP BINDINGS` statt `KEEP BINDINGS` (die gehaltene Taste wiederholte sich als neuer Druck); `settings-smoke` war deshalb seit Sprint 2 rot. Router-Fix, UNIT (`ui_focus` 9: ohne Fix rot) und Engine bei drei Größen **PASS**. |
| R-02 | `ERLEDIGT` (P16-02) | REDUCED MOTION galt in den Einstellungen selbst nicht (12-Einheiten-Gleiten beim Kategoriewechsel, Schalterknopf und Lautstärkebalken). Jetzt über `motion.travel` / Sprung. **CODE**; Engine `NOT TESTED`. |
| R-03 | `ERLEDIGT` (P16-03) | Kamera und HUD waren nicht auffindbar: GAMEPLAY „Race, camera and drivers“, ACCESSIBILITY „HUD, motion and clarity“. |
| R-04 | `ERLEDIGT` (P16-04) | RACE INTRO sagte `APPLIES NOW`, gilt aber ab dem nächsten Rennstart: `APPLIES FROM YOUR NEXT RACE`. |
| R-05 | `NOT IMPLEMENTED` | **Kamerawackeln:** die Verfolgerkamera hat keins; es gibt keinen Regler und keine Attrappe. SPEED CAMERA steuert die Sichtfeldweitung. |
| R-06 | `NOT IMPLEMENTED` (= O-02) | Einstellbare **Menü-Textgröße**: weiter nicht gebaut; die 18-Einheiten-Untergrenze ist die Garantie, HUD SCALE deckt das Rennen ab. |
| R-07 | `OPEN` (Entscheidung) | Eigene Kategorien KAMERA und HUD statt der Zeilen unter GAMEPLAY / ACCESSIBILITY: braucht ein neues Schienenlayout (sechs feste Plätze) und die Anpassung der positionsbasierten Probes; nicht gebaut (L5.1). |
| R-08 | `OPEN` (Entscheidung) | Der Controller-Test zeigt ein nicht gemapptes HID (hier das Laptop-Tastaturmodul) als „Controller“ mit `NO CONTROLLER MAPPING`; wahr, aber missverständlich. Vorschlag: „NO CONTROLLER“ plus „1 UNMAPPED INPUT DEVICE“. Berührt die Gerätelogik von A-04 (L5.4). |
| R-09 | `ERLEDIGT` (Probe) | `settings_probe.shot()` gab oft das **vorherige** Bild zurück (Doppelgänger); sie nimmt jetzt neu auf, bis sich das Bild unterscheidet. |
| R-10 | `INFO` | Neu: `./tools/defold settings-save-smoke` und `tests/settings_persistence.lua` (115. Lua-Modul der Suite; der Zählstand in `tests/test_validate_suite.py` steht auf 115). |
| R-11 | `NOT TESTED` | Siehe L4.3: REDUCED MOTION auf dem Einstellungsbildschirm in der Engine, echte Controller-Hardware, Steam Deck, 2560×1600, Windows / macOS, Hörprobe, Release-Engine, Sichtprüfung durch den Auftraggeber. |
| R-12 | `INFO` | `./tools/validate`, `smoke`, `input-smoke`, `coop-smoke` und Semgrep wurden **nicht** ausgeführt (Anweisung des Auftraggebers: keine vollständige Validierung); gefundene Mängel wurden im Paket behoben. |

**Genehmigungspflichtige Diffs: keine** (R-07 / R-08 brauchen eine Entscheidung vor einem Diff, nicht eine Freigabe für einen fertigen).


# Teil S — Paket 17: Accessibility, Controller-Feinschliff, Credits und Nebendialoge (Stand 2026-11-16)

## S1. Freigaben

**Gebraucht für das, was gebaut wurde: keine.** `game.project` (SHA-256 `ce8129984f02d4da…`), App-Manifest, `assets`, `game/content`, `game/worlds` und **jede Datei unter `game/core`** (Speicherformat, Schema der Einstellungen, Migrationen, Fahrphysik, KI, Wetter, Boxen, Replay, Musik) sind unverändert (`git diff d2478fe -- game.project game/core game/content game/worlds assets` ist leer). Keine Migration, kein neuer Schlüssel, keine neue Option, kein Blender-Asset, keine neue Abhängigkeit. Geändert: UI-Module unter `game/ui/*` (Bewegung, Puls, Robustheit), vier Entwicklungs-Ausgaben, `tools/` (Probe, Aufruf), Tests, Dokumentation.

## S2. Punkte und Status

Ausführlich mit Messwerten: [07-menu-improvements.md](07-menu-improvements.md) Teil M; Matrix und Reduktionsvertrag: [05-accessibility.md](05-accessibility.md) Abschnitt 7.

| ID | Status | Punkt |
|---|---|---|
| S-01 | `ERLEDIGT` (P17-01) | Pflichtblitz und Lichtbalken des Intros, Logo-Schlag und Genre-Gleiten ignorierten REDUCED STAGE FLASHES / REDUCED MOTION. Ruhiger Pfad; **Engine** (`calm-smoke`): Blitz 0,631 → 0,000, 17 Sweep-Bilder → 0, Logo 1,39 → 1,00. |
| S-02 | `ERLEDIGT` (P17-02) | Credits glitten beim Abschnittswechsel unabhängig von REDUCED MOTION. **Engine:** 11,80 → 0,00 Einheiten. |
| S-03 | `ERLEDIGT` (P17-03) | 16 Gleitwege an `motion.travel` vorbei. UNIT + Quelltext-Wächter (`tests/test_ui_reduced_motion.py`). |
| S-04 | `ERLEDIGT` (Folgeauftrag) | Die Beschreibungen von REDUCED STAGE FLASHES und REDUCED BRIGHT EFFECTS nennen jetzt Intro, Menüs, Ergebnisse, Renn-HUD und das Menülicht (REDUCED MOTION blieb unverändert) (`game/core/preferences/schema.lua`, **nur Text**; kein Schlüssel, kein Wertebereich, kein Format, keine Migration). |
| S-05 | `ERLEDIGT` (P17-04, P17-05) | Beat-Pulse, Atmen, Wackeln und 14-Hz-Zittern ohne `calm()` (Ergebnis-Hero, Banner, Fokus-Halo, Equalizer, Regler, Logoglühen, Minimap-Halo, Groove-Meter, Warn-Callout, Co-op-Lobby, Lade-Punkte, Streckenwahl-Wackeln). UNIT (`tests/ui_calm.lua`, 2870 Prüfungen) und Engine (HUD-Läufe ohne Fehler). |
| S-06 | `ERLEDIGT` (P17-07, P17-08) | Credits: nicht ladbare Lizenzdatei löste einen Lua-Fehler aus; fehlende Felder; Pad-Hinweis `ENTER`; **die Fußnote stand auf der Rahmenlinie** (Bild vorher / nachher; UNIT, 6 Prüfungen). Engine mit absichtlich fehlender Datei: `NOT TESTED`. |
| S-07 | `ERLEDIGT` (= C-04) | Disabled-Label 4,70:1 ruhig / 4,62:1 fokussiert. |
| S-08 | `ERLEDIGT` (= C-05) | Ein Dialoglook (siehe C-05). |
| S-09 | `NOT IMPLEMENTED` (= O-02, R-06) | Einstellbare Menü-Textgröße: im Folgeauftrag geprüft und **nicht** gebaut, weil es ein Feature mit Gestaltungsarbeit an allen 17 Oberflächen ist, kein begrenzter Fehler (feste Layouts in Koordinaten; neuer Einstellungsschlüssel; danach 51 Layoutläufe). Untergrenze 18 Einheiten bleibt die Garantie. Ein Vorschlag steht in 05 Abschnitt 7.4. |
| S-10 | `NOT IMPLEMENTED` | Farbenblind-Modus, Bildschirmleser, Untertitel (es gibt keine Sprachausgabe): nichts als Attrappe angelegt ([05-accessibility.md](05-accessibility.md) 7.4). |
| S-11 | `INFO` (Gegenprobe) | Verdacht „Platzwechsel nur über Farbe" **nicht bestätigt:** `hud/triggers.lua` zeigt `POSITION GAINED` / `POSITION LOST` mit der neuen Platzzahl als Callout (Wort + Zahl + Farbe). Nichts zu ändern. |
| S-12 | `ERLEDIGT` (Folgeauftrag) | Die Optionen wirken getrennt: `calm.flashes()` nur Helligkeit, `calm.motion()` nur Bewegung, `calm()` eine von beiden für Mischfälle ([05](05-accessibility.md) 7.1). **Kein Eingriff ins Schema:** es kannte beide Optionen schon. Engine (`calm-smoke`, vier Modi) belegt die Trennung. |
| S-13 | `OPEN` | `contrast_min` des Layoutaudits über dem 3D-Bild (HUD-Fälle) liegt bei 3,06–5,94:1; der Wert ist dort **nicht belastbar** (dieselben Texte messen von Lauf zu Lauf verschieden, siehe 02 Teil C und 08), die HUD-Farben selbst sind pro Token ≥ 4,5:1 (UNIT). Eine belastbare Messung über wechselndem 3D-Hintergrund bräuchte ein Messverfahren mit Hintergrundmaske. |
| S-14 | `NOT TESTED` | Siehe 05 Abschnitt 7.7: echte Hardware, PlayStation-/Nintendo-Familien, Steam Deck, 2560×1600, Windows / macOS, Sichtprüfung der ruhigen Zustände durch den Auftraggeber, REDUCED MOTION in der Engine an den übrigen Bildschirmen. |
| S-15 | `INFO` | `./tools/validate`, `smoke`, `input-smoke`, `coop-smoke` und Semgrep wurden **nicht** ausgeführt (Anweisung des Auftraggebers: keine vollständige Validierung); gefundene Mängel wurden im Paket behoben. Gelaufen: die UI-Lua-Module einzeln (auf beiden Läufern: LuaJIT und dem Lua-Runner des Projekts), 34 Python-Tests, `calm-smoke`, `layout-shots` (51 + 15 Läufe), die drei Controller-Proben der Kette (Abschnitt M5); im Folgeauftrag zusätzlich `calm-smoke` in vier Modi, die Meisterschafts-Frage (16 Prüfungen), `settings-smoke`, `focus-gamepad-smoke`, die Pause-Rückfragen und `layout-shots --strict` (51 Läufe), alle PASS (07 M7). |

**Genehmigungspflichtige Diffs: keine.** Offen sind nur noch S-09 (Menü-Textgröße: Feature) und die in S-14 genannten `NOT TESTED`-Punkte.


# Teil T — Paket 18: Vector Fonts, isolierter Qualitäts- und Performance-Pilot (Stand 2026-11-16)

## T1. Freigaben

**Gebraucht für das, was gebaut wurde: keine.** `game.project` (SHA-256 `ce8129984f02d4da…`, unverändert), App-Manifest, `assets`, `game/content`, `game/worlds` und `game/core` sind unverändert. Static Vector braucht weder `game.project` noch Manifest (`exclude_gles_sm100` hat in Bob 1.14.1 den Default 1). Dynamic Glyph Generation und Full Text Layout bräuchten eine Manifest-Änderung; es wurde **kein Diff angefragt** (der YAML-Schlüssel ist nicht dokumentiert, siehe 06-vector-fonts.md B6) und nichts davon gebaut.

## T2. Punkte und Status

Ausführlich mit allen Messwerten: [06-vector-fonts.md](06-vector-fonts.md) Teil B.

| ID | Status | Punkt |
|---|---|---|
| T-01 | `ERLEDIGT` | Entscheidung **nicht empfohlen**, Pilot (Platzziffer/Ordinal, Entwicklerschalter `racing.hud_vector_font`, Perf-Gruppe `AV`) zurückgebaut. Gründe: kein sichtbarer Vorteil bei 112 Einheiten (SDF-Fehler ≤ 2,0 %), neue Streupixel, kein Fallback, kein Lua-Setter für die Größe. |
| T-02 | `ERLEDIGT` (Fund) | Die Glyph-Bank-Größen der Defold-Review (D4) waren **vertauscht**: SDF 114 KB, Vector mit Outline 447 KB, ohne 198 KB. In sechs Dokumenten korrigiert. |
| T-03 | `OPEN` (Fund) | `resource.get_text_metrics` folgt bei Vector-Fonts dem `size`-Feld der `.font` (ohne Outline/Schatten: 16), nicht der Knoten-*Font Size*: Breiten 0,727× (Label) bzw. 0,286× (Display). Betrifft `view.text_width`, `ui.width`, Namens-Fitting. Nur relevant, falls Vector je eingeführt wird. |
| T-04 | `OPEN` (Fund) | Vector + Outline erzeugt schwache Streupixel (165–612 px, bis 19,4/255, auf Vulkan, OpenGL und Software-GL). Ursache **nicht untersucht**, kein Defold-Bericht. |
| T-05 | `OPEN` (eigener Auftrag) | Vector für **kleine Labels** (messbar −51 % Abweichung): braucht Fallback/Mindest-Hardware, Klärung von T-03/T-04, Umbau der Textknoten-Erzeugung (Template-Knoten je Schrift und Szene; `gui.set_font_size` existiert nicht). |
| T-06 | `NOT TESTED` | Dynamic Glyph Generation, Full Text Layout, RTL, Emoji-Fallback (Manifest-Änderung nötig). |
| T-07 | `NOT TESTED` | Hardware ohne `RGBA16F`/`R32UI`, Windows, macOS/Metal, Steam Deck, echte Controller. Nur Vulkan, OpenGL (radeonsi) und llvmpipe gelaufen. |
| T-08 | `INFO` | Messgrenzen: Draw Calls von Hand aus dem Engine-Overlay abgelesen (nur 1280×800); Frametime nur in einer CPU-gebundenen Szene, Streuung 0,3–0,6 ms zwischen Läufen (alle 95 %-Intervalle der gepaarten Differenz enthalten 0); Speicher je 3 Läufe; ein Auswertungsskript lief kurz während eines Kosten-Laufs. |
| T-09 | `INFO` | `./tools/validate`, `smoke`, `input-smoke`, `coop-smoke` und Semgrep wurden **nicht** ausgeführt (Anweisung des Auftraggebers: keine vollständige Validierung); gefundene Mängel wurden im Paket behoben. Gelaufen: `./tools/defold build` (Exit 0, keine Fehlerzeile), die Lua-Module `hud_ui` (1579), `hud_model` (192), `hud_detail` (23), `hud_tactics` (162), `hud_map` (129), `hud_shapes` (53), `ui_text_fit` (21 061), `ui_calm` (544), `ui_kit` (185) einzeln. `hud-shots`/ein Renn-HUD in der Engine nach dem Rückbau: `NOT TESTED` (der Pilot war aus; das Bild ändert sich nicht). |

**Genehmigungspflichtige Diffs: keine.**


# Teil U — Paket 19: Abschließender UI-QA-Pass, konsolidiertes Register (Stand 2026-11-16)

Die Teile A–T oben bleiben als Verlauf stehen (ihre Statuswörter gelten für den Zeitpunkt ihres Pakets). **Dieser Teil ist die eine Stelle, an der der Endstand zu lesen ist:** zuerst die Schutzregeln, dann alle P0/P1, dann jeder noch nicht erledigte Punkt mit Herkunft, dann `NOT TESTED` und die Entscheidungen, die beim Projektinhaber liegen. Was in diesem Pass in der Engine neu gemessen wurde, steht in U4 (mit Verweis auf die Testmatrix in [04](04-controller-validation.md) Teil C, [09](09-visual-comparison.md) Teil F, [10](10-performance.md) Teil F).

## U1. Freigaben und Schutzregeln (in diesem Pass geprüft, nicht aus früheren Berichten übernommen)

| Prüfung | Befehl | Ergebnis |
|---|---|---|
| `game.project` unverändert | `sha256sum game.project`, `git diff 406a0d0 -- game.project` | SHA-256 beginnt mit `ce8129984f02d4da` (wie in der Baseline); der Diff gegen den Sprintbeginn `406a0d0` und gegen die Baseline `9c41263` ist **leer** |
| App-Manifeste | `git diff 9c41263 HEAD -- game/render` | **0 Zeilen** (`game/render/desktop.appmanifest`, `opengl.appmanifest` unverändert) |
| Native Erweiterung | `git diff 9c41263 HEAD -- native/riff_window` | leer |
| Daten, Welten, Assets | `git diff --numstat 9c41263 HEAD -- game/worlds assets game/render` | je 0 / 0 (`assets/source` unverändert) |
| Blender / MCP / Asset-Pipeline | – | in diesem Pass **nicht berührt** (kein Blender-Aufruf, kein `./tools/assets`, kein MCP-Build) |
| Freigabepflichtige Diffs | – | **keine offen**. Die Diffs, die später freigabepflichtig wären, stehen unverändert in A1 (nichts vorbereitet) |

**`game/core` und `game/content` seit der Baseline (`git diff 9c41263 HEAD`): sieben Dateien in `game/core` (+104 / −20 Zeilen) und zwei in `game/content` (+2 / −2).** Die Aussage „Gameplay unverändert“ gilt deshalb **nicht wörtlich**, sondern so: keine Änderung an Fahrphysik, KI, Rivalitäten, Schwierigkeit, Rundenzahl, Wertung, Reifenmodell, Boxenlogik, Wetter, Rewind-Aufnahme, Speicherformat oder Musik. Die Dateien (jede von einem benannten Paket, mit Begründung und Rückbau in [12](12-rollback.md)):

| Datei | Änderung | Paket |
|---|---|---|
| `game/core/pit/choice.lua` (+59 / −7) | **Vor-Rennen-Reifenwahl** (nur die Auswahl auf dem Grid, nicht das Reifenmodell): `select`, `needs_call`, `hold_seconds` (das Warten auf dem Grid), übernommene Wahl beim Wiederholen, Grip-Anzeigewerte aus den vorhandenen Scores, und die **Lenkrichtung der Wahl** (links / rechts waren vertauscht) | 07 und Folgeauftrag |
| `game/core/race/manager.lua` (+17 / −2) | optionales `race.hold` / `release`; **ohne `hold` läuft der alte Pfad** (Unit-Test `grid_hold`, 74 Prüfungen) | 07 Folgeauftrag |
| `game/core/pit/advisor.lua` (1 Zeile) | Meldungstext `PIT RECOMMENDED` → `PIT ADVISED` (passt in das Band; keine Schwelle verändert) | 03 Folgeauftrag |
| `game/core/preferences/schema.lua` (3 Zeilen) | **nur Beschreibungstexte** von drei Optionen; kein Schlüssel, Wert oder Standard | 17 |
| `game/core/reactions/{controller,finish,podium}.lua`, `game/content/foundation/reactions.{json,lua}` | Umbenennung `photo_gap` → `close_gap` (gleicher Wert 0,4, auf Anweisung des Projektinhabers); Podiums-Gesten lesen die vorhandene Rivalitätsaufzeichnung (nur Darstellung, nichts wird zurückgeschrieben) | 13 |

**Beleg gegen Regression in diesem Pass:** `./tools/validate` (Abschnitt U4) mit `TYRE CHOICE PASS: 2836`, `GRID HOLD PASS: 74`, `GRID TYRE INPUT PASS: 15`, `PITSTOP PASS: 170`, `REACTIONS PASS: 2437` und `REACTIONS ISOLATION PASS` (fünf Strecken, zwölf Fahrer, Kart-, Rennen-, Wertungs-, KI- und Grudge-Zustand **bit-identisch** mit angeschlossenem Controller), `TRACKS PASS` (fünf Strecken mit KI-Feld), `CHAMPIONSHIP PASS: 159`; dazu die Engine-Läufe aus U4.

## U2. P0 und P1 (alle, Stand Endstand)

| ID | P | Befund | Endstand | Beleg |
|---|---|---|---|---|
| R-01 | **P0** | Esc im Auslaufen nach dem Ziel (`RACE_FINISH`) verlor das Rennergebnis | **ERLEDIGT** (Paket 12, N-12) | Engine in Paket 12 (acht Esc, 741 Fans festgeschrieben); **in diesem Pass erneut:** siehe U4 (`results-standings-smoke`) |
| R-04 | P1 | das HUD las `reduced_flashing` nie, Dauerschleifen ignorierten REDUCED MOTION | **ERLEDIGT** (Paket 17, S-05) | `tests/ui_calm.lua` (`UI CALM PASS: 544 reduction assertions` im Voll-Lauf dieses Passes) und `calm-smoke` (U4) |
| R-02 | P1 | Shot- und Timing-Probes sind bei gesperrtem Bildschirm ungültig (1 Bild/s im verschachtelten Fenster) | **TEILWEISE**: einzelne Probes warten auf eine entsperrte Anzeige (Paket 11), die Messkette dieses Passes (`artifacts/final-qa/chain.py`) hat die Wache für **jeden** Schritt; die übrigen Probes prüfen den Anzeigezustand weiter nicht selbst | in diesem Pass beobachtet und bewältigt, Zahlen in U4 |
| – | P0 / P1 | **neu in diesem Pass gefunden** | siehe U4 | – |

## U3. Alle noch nicht erledigten Punkte (nach Priorität; Herkunft in der ersten Spalte)

`Freigabe`: ob vor einer Änderung eine Freigabe nötig wäre (keine der Zeilen braucht eine Änderung an `game.project`). `Entscheidung` = der Projektinhaber muss sagen, was gewollt ist; ohne die Entscheidung wäre jede Änderung geraten.

### P2 — für Spieler sichtbar oder die Qualitätssicherung betreffend

| Herkunft | Stand | Was fehlt | Nächster Schritt | Freigabe |
|---|---|---|---|---|
| R-05 (Teil A) | `OPEN` | Titelwortmarke (`title/hud.lua:19`, 16 Einheiten) und `ON THE GRID` (`main_menu/hud.lua:15`, 17 Einheiten) unter der 18-Einheiten-Untergrenze; es sind **dekorative** Wortmarken, das Layoutaudit fand in keiner Größe einen Befund | Entscheidung, ob die Wortmarke dem Boden unterliegt; sonst 18 setzen und `test_ui_type_scale.py` erweitern | Entscheidung |
| R-08 (Teil A) | `OPEN` | Renn-Intro 7,8 s, Standard ALWAYS SHOW | Entscheidung (Standard FIRST TIME PER TRACK?) | Entscheidung |
| I-09 / `choice.HOLD` | `INFO`, **Entscheidung** | Das Warten auf dem Grid (bis 10 s bei einer Wetterentscheidung) verlängert die Zeit bis zum Fahren von ≈ 6,5 s auf ≈ 16,5 s, wenn niemand Enter / A / Klick gibt; in diesem Pass gemessen ([10](10-performance.md) F3) | Entscheidung über die Dauer (eine Zeile `M.HOLD`) oder über Standard „aus“ | Entscheidung |
| R-06 (Teil A) / F-03 | `TEILWEISE` | Hover nur im Hauptmenü, in der Pause und in Driving Assists; die übrigen Bildschirme bewusst ohne (Fokus löst 3D-Wechsel / Scrollen aus). Intro per Klick überspringen: erledigt (Paket 11). Co-op-Lobby und Reconnect ohne Maus | Entscheidung, welche Mausfähigkeiten gewollt sind | nein |
| R-12 (Teil A) | `OPEN` | Co-op-HUD ohne Karte, Callouts, Boxen-/Reifenpanel und HUD DETAIL; Solo-HUD wird im Co-op mitgebaut | Funktionsumfang entscheiden | Entscheidung |
| R-11 (Teil A) | `OPEN` | Ladefehler ohne eigene Oberfläche (nur die weiche 20-Sekunden-Zeile) | Fehlerzustand und Probe | nein |
| R-14 (Teil A) | `OPEN` | Knotenbudget ohne Wache; Solo-HUD jetzt 564 von 1024 (55 %), Zeremonie 485 (Richtwert < 500) | Budgetprüfung in der Probe-Suite | nein |
| R-22 (Teil A) | `OPEN` | harte Zahlen 12 / 5 in UI-Texten und Kernprüfungen | nur relevant, wenn Roster oder Strecken wachsen | nein |
| C-01…C-03, C-06 | `OPEN` | Design-System: nur Controls ist migriert, Klartext-Statuszeilen auf anderen Screens, Metal fest in Inhalten, kein zweiter Verbraucher für Tabs / Fokusrahmen / Slider | je Screen beim nächsten Anfassen | nein |
| D-02, D-04, D-05 | `OPEN` | Fokusmodell nur in zwei Piloten voll eingebunden; Controller-Beschriftung `A` / `B` ohne Familienerkennung; Hauptaktion des Hauptmenüs bleibt cyan auch ohne Fokus | Gestaltung / Entscheidung | Entscheidung |
| S-13 | `OPEN` | Kontrast über dem bewegten 3D-Bild (HUD-Fälle) misst von Lauf zu Lauf 3,06–5,94:1 und ist dort **nicht belastbar**; die HUD-Token selbst sind einzeln geprüft | Messung gegen ein ruhiges Bild | nein |
| T-03…T-05 | `OPEN` (Fund) | Vector Fonts: Metrik-API folgt dem `size`-Feld, Streupixel bei Outline, kleine Labels | eigener Auftrag (nicht empfohlen, [06](06-vector-fonts.md) Teil B) | nein (Manifest nur bei Dynamic) |

### P3

| Herkunft | Stand | Was fehlt |
|---|---|---|
| R-17 | `OPEN` | Intro-Zwischenbilder `intro-4/5/6/7/9` werden vom X-Screenshot als `SKIPPED late frame` übersprungen (Aufnahme per Zeitraffer wäre nötig) |
| R-23 | `OPEN` | `show-review` schreibt ohne `RIFF_SHOW_EVIDENCE` nach `~/Downloads/…` (diese Kette setzt die Variable) |
| R-24 | `TEILWEISE` | Probes lassen isolierte Spielstände in `~/.local/share/riff_racers/` zurück: die 251 Dateien dieses Passes sind gelöscht, die Altlast (1343 Dateien) liegt unverändert (U4.4) |
| R-13, R-15, R-16, R-19 | `OPEN` (nicht erneut geprüft) | veraltete Alt-Dokumente, `.delta/`, Konfliktflächen zur Asset-Pipeline, Streckenreihenfolge in `foundation/*.json` |

### Entscheidungen, die beim Projektinhaber liegen (kein Code ohne sie)

H-01 („Into the Cathedral“ ist nur der Musiktitel, die Strecke heißt Cathedral Circuit) · J-05 (eine beendete Serie wird ohne Frage ersetzt) · L-08 (Hinweis auf Gegner in der Boxengasse) · M-08 (B pausiert im Rennen nicht; Reconnect fragt zweimal; Pausenkarte ohne Rennstand) · N-09 (Hämmern-Fenster 0,4 s) · R-07 und R-08 **aus Teil R** (eigene Kategorien KAMERA / HUD; nicht gemapptes HID als „Controller“ angezeigt) · P-07 (Knopf `WATCH HIGHLIGHTS` auf der Ergebnisseite selbst) · I-09 (Grid-Wartezeit, oben).

### `NOT IMPLEMENTED` und `BLOCKED` (nichts als Attrappe gebaut)

`NOT IMPLEMENTED`: Kart-Wahl, Kart-Tuning, Fahrerwahl im Quick Race und im Co-op (G-07) · neue Reifenarten (I-12) · Stoppfenster und Seitenwarnung (L-07) · Rewind-Zugang vom Finish in Meisterschaft und Co-op (N-08, P-08) · Rundenzeiten über die fünf Strecken im Finale (Q-06) · Kamerawackeln (R-05) · einstellbare Menü-Textgröße (R-06 = O-02 = S-09) · Farbenblind-Modus, Bildschirmleser, Untertitel (S-10). `BLOCKED`: Steam-Wunschlistenhinweis und Vorschau auf kommende Musikwelten im Demo-Finale (Q-01, Q-02: keine verifizierte Adresse, kein freigegebener Inhalt).

## U4. In diesem Pass gemessen (Quelle `artifacts/final-qa/data/status.jsonl`; erzeugt, nicht von Hand)

**Was „gültig“ heißt:** ein Lauf zählt nur, wenn der Bildschirm 10 s vorher und während des ganzen Laufs an und entsperrt war ([10](10-performance.md) A2, `artifacts/final-qa/chain.py`). Ein Schritt, der erst im zweiten oder dritten Versuch gültig war, steht als „Versuch n“.

### U4.1 Voll-Validierung des Endstands

`./tools/validate` auf dem Endstand (Spielcode `edb189d`): **Exit 0**, `LUA SUITE PASS: 124 modules in 324 s wall`, `VALIDATION PASS: track, licenses, source hashes, 480 Lua files, world config and gameplay`, `Ran 409 tests … OK` (Python), gesamt 344 s. Auszug der Suiten: `TYRE CHOICE` 2836, `GRID HOLD` 74, `GRID TYRE INPUT` 15, `PITSTOP` 170, `REACTIONS` 2437 und `REACTIONS ISOLATION PASS` (fünf Strecken, zwölf Fahrer, bit-identisch), `TRACKS PASS` (fünf Strecken, KI-Feld über eine Runde je Strecke), `CHAMPIONSHIP` 159, `UI CONTRAST` 60, `UI ACCESSIBILITY` 22, `UI CALM` 544, `UI TEXT FIT` 21061, `UI LAYOUT` 159, `HUD UI` 1579, `HUD MODEL` 192, `SETTINGS PERSISTENCE` 1930, `RESULTS MODEL` 382, `CHAMPIONSHIP FINISH` 1634 (Zeilen in `artifacts/final-qa/data/validate-full-summary.txt`). **Nicht** ausgeführt: Semgrep (kein Regelwerk für Lua; `NOT RUN`), `./tools/validate --deep` (Produktionslänge des KI-Feldrennens).

### U4.2 Engine-Matrix (Funktion, Regression, Controller)

Zeilen werden aus den Rohdaten erzeugt (`final_matrix.py`); `NOT RUN` bedeutet: die Kette hat den Schritt in diesem Pass nicht erreicht.

<!-- MATRIX:regression:BEGIN -->

| Matrix | Nachweis | Ergebnis |
|---|---|---|
| 12 Fahrer: Fakten, eigenes Rig, Kart im Bild (alle 12 Karten) | `driver-select-smoke browse` | **PASS** |
| Fahrer `mika_blaze`: Karte → Serie starten → Rennen trägt genau diesen Fahrer | `driver-select-smoke commit-mika_blaze` | **PASS** |
| Fahrer `kira_pulse`: Karte → Serie starten → Rennen trägt genau diesen Fahrer | `driver-select-smoke commit-kira_pulse` | **PASS** |
| Fahrer `tex_rivers`: Karte → Serie starten → Rennen trägt genau diesen Fahrer | `driver-select-smoke commit-tex_rivers` | **PASS** |
| Fahrer `nia_solara`: Karte → Serie starten → Rennen trägt genau diesen Fahrer | `driver-select-smoke commit-nia_solara` | **PASS** |
| Fahrer `rhythm_kaur`: Karte → Serie starten → Rennen trägt genau diesen Fahrer | `driver-select-smoke commit-rhythm_kaur` | **PASS** |
| Fahrer `zoe_volt`: Karte → Serie starten → Rennen trägt genau diesen Fahrer | `driver-select-smoke commit-zoe_volt` | **PASS** |
| Fahrer `jax_monroe`: Karte → Serie starten → Rennen trägt genau diesen Fahrer | `driver-select-smoke commit-jax_monroe` | **PASS** |
| Fahrer `luca_moretti`: Karte → Serie starten → Rennen trägt genau diesen Fahrer | `driver-select-smoke commit-luca_moretti` | **PASS (Versuch 2)** |
| Fahrer `leo_cruz`: Karte → Serie starten → Rennen trägt genau diesen Fahrer | `driver-select-smoke commit-leo_cruz` | **PASS (Versuch 2)** |
| Fahrer `sage_chen`: Karte → Serie starten → Rennen trägt genau diesen Fahrer | `driver-select-smoke commit-sage_chen` | **PASS** |
| Fahrer `valen_koa`: Karte → Serie starten → Rennen trägt genau diesen Fahrer | `driver-select-smoke commit-valen_koa` | **PASS** |
| Fahrer `imani_reed`: Karte → Serie starten → Rennen trägt genau diesen Fahrer | `driver-select-smoke commit-imani_reed` | **PASS** |
| 5 Strecken: Name, Zustand, Vorschau, Sperrhinweis (neu / gemischt / perfekt) | `track-select-smoke walk-*` | **PASS** |
| Schwierigkeit `warm_up` (3 Runden): Auswahl → echtes Rennen läuft 3 Runden | `track-select-smoke commit-warm_up` | **PASS** |
| Schwierigkeit `warm_up`: echtes 12-Fahrer-Rennen der KI, volle Runden | `foundation-smoke --difficulties warm_up` | **PASS** |
| Schwierigkeit `opening_act` (5 Runden): Auswahl → echtes Rennen läuft 5 Runden | `track-select-smoke commit-opening_act` | **PASS** |
| Schwierigkeit `opening_act`: echtes 12-Fahrer-Rennen der KI, volle Runden | `foundation-smoke --difficulties opening_act` | **PASS** |
| Schwierigkeit `headliner` (7 Runden): Auswahl → echtes Rennen läuft 7 Runden | `track-select-smoke commit-headliner` | **PASS** |
| Schwierigkeit `headliner`: echtes 12-Fahrer-Rennen der KI, volle Runden | `foundation-smoke --difficulties headliner` | **PASS** |
| Schwierigkeit `encore` (9 Runden): Auswahl → echtes Rennen läuft 9 Runden | `track-select-smoke commit-encore` | **PASS** |
| Schwierigkeit `encore`: echtes 12-Fahrer-Rennen der KI, volle Runden | `foundation-smoke --difficulties encore` | **PASS (Versuch 2)** |
| Schwierigkeit `legendary_set` (11 Runden): Auswahl → echtes Rennen läuft 11 Runden | `track-select-smoke commit-legendary_set` | **PASS** |
| Schwierigkeit `legendary_set`: echtes 12-Fahrer-Rennen der KI, volle Runden | `foundation-smoke --difficulties legendary_set` | **PASS (Versuch 2)** |
| Gameplay-Rauchlauf (fünf Fahrer, Bullet, drei Runden) | `smoke` | **PASS** |
| Tastatur: Start, Beschleunigung, Drift, Pause, Recovery, Restart | `input-smoke` | **PASS** |
| Boxen-UI (Pad) | `pit-gamepad-probe` | **PASS** |
| Rivalen / Ergebnisse / Zwischenwertung | `results-standings-smoke` (7 Gruppen) | **PASS** |
| Speichern: beschädigter / alter / teilweiser Stand, Neustart | `settings-save-smoke` | **PASS** |
| Replay (Riff Rewind): Angebot, Schutz, Wiedergabe, Bibliothek, Folgerennen | `rewind-access-smoke` (9 Fälle) | **PASS (Versuch 2)** |
| Meisterschaft: Hub-Zustände, Fortsetzen, verweigerte Serien, Finale | `championship-overview-smoke` (7 Gruppen) | **PASS (Versuch 2)** |
| Demo-Abschluss (Rückblick, Titel verloren, echte gespeicherte Serie) | `demo-finale-smoke` (7 Fälle) | **PASS (Versuch 2)** |
| Vorrennansicht, Wetterprognose, Reifenwahl | `pre-race-view-smoke` (4 Gruppen) | **PASS** |
| Rennintro, Countdown, Pause | `intro-pause-smoke --devices pad` | **PASS (Versuch 2)** |
| Reduktionsoptionen (Intro-Blitz, Credits-Gleiten, Logo) | `calm-smoke` | **PASS** |
| Einstellungen (Tastatur, Persistenz nach Neustart, Reset) | `settings-smoke` | **PASS** |
| Echter Zieleinlauf eines Zwölferfeldes bis zu den Ergebnissen | `menu-finish-smoke` | **PASS (Versuch 3)** |

<!-- MATRIX:regression:END -->

### U4.3 Was sich in diesem Pass als Befund erwiesen hat

| ID | P | Befund | Endstand | Beleg |
|---|---|---|---|---|
| U-01 | P3 (Werkzeug) | **Die Standard-Debug-Engine enthielt im Lauf des 17.11. zusätzlich die Erweiterungen Automation Bridge und ImGui** (in den Logs ab ca. 10:10 sichtbar, 9,0 statt 7,5 MB; die Rennmessung vom 16.11. lief auf der sauberen Engine; `./tools/defold build` erzeugte sie ohne `--bridge`, Ursache **nicht gefunden**: der Bob-Aufruf ist unverändert, `game.project` und die Einstellungen enthalten keine Abhängigkeit). Ihre Fehlerausgabe (`DEFOLDIMGUI: Failed to load ImGui shader resource …`, tausende Zeilen) **verstümmelt Logzeilen** (`…veERROR:DEFOLDIMDEBUG:SCRIPT: SHELL_INPUT INTRO [back]`) und ließ `demo-finale-smoke series` zweimal mit „no engine acknowledgement of Return“ scheitern | **Umgangen, nicht behoben**: die Kette lief danach mit der sauberen Engine (`build/pkg19-clean-engine/dmengine`, 7,5 MB, aus dem Baseline-Build; `./tools/defold … --engine <Pfad>`); `series` besteht dort mit **22 von 22** Prüfungen. Kein Spielfehler; Läufe, deren Logs die Fehlerzeilen enthalten, haben bestanden und bleiben gültig (ein Marker-Verlust erzeugt nur Fehlalarme, nie ein falsches PASS); welcher Schritt vor 12:30 auf welcher Engine lief, ist nicht je Schritt festgehalten (`status.jsonl` führt das Feld `engine` erst ab dem Wechsel) | `build/evidence/pkg19/series-debug/` (Log mit verstümmelter Zeile), Größenvergleich der Engine-Dateien |
| U-02 | P3 (Werkzeug) | `ui_baseline.py menu` (Paket 00) scheiterte einmal bei gültiger Anzeige im ersten Schritt: der Esc zum Überspringen des Intros kam nach dem Marker `SHELL_STATE TITLE` an | wiederholt (gültig) | `status.jsonl`, `menu-B-1280x720-r1#2` |
| U-03 | INFO | **Die Zeit bis zum Fahren hat sich um ca. 10 s verlängert** (Grid-Wartezeit aus Paket 07, I-09), gemessen und als Entscheidung geführt | offen (Entscheidung) | [10](10-performance.md) F3 |
| U-04 | INFO | Die Bildschirmsperre hat diesen Pass um Stunden verlängert (siehe U4.5); die Messkette hielt jeden Schritt kurz und wiederholte ungültige | – | U4.5 |
| U-05 | P3 (Probe) | **`pit-shots` mit der Zufallsziehung endete mit Exit 0, meldete aber `states=0/9 … lanes driven=0`**, zweimal hintereinander bei gültiger Anzeige (Lauf aus Paket 00: `9/9`, `lanes driven=2`). **Nachgeprüft am 2026-11-18 mit derselben Ziehung gegen die Baseline `9c41263` und den Endstand** (gleiche saubere Engine, nur `game.projectc` verschieden, gestaffelte Paare in getrennten Bildschirmen, Zählung per `grep` über die Engine-Logs, Rohzeilen in `artifacts/final-qa/data/pit-same-draw.txt`): trocken Seed 4711: 0 Anfragen in beiden Builds, Seed 2029: 0 und 0, Seed 31: **2 Anfragen und 1 Boxeneinfahrt in beiden Builds**; die Rennzeit ist je Paar gleich (519 s, 535 s, 532 s) und der Reifenverschleiß des Spielers bei Seed 4711 Schritt für Schritt gleich (71 Anzeigewerte, 100 % bis 30 %). Regen, Seed 731 (vier Läufe): der **erste Stopp ist in allen vier Läufen identisch** (Fahrer 11, Anfrage 78,0 s nach dem grünen Licht, gleiche Gassenzeiten bis `PIT_MERGE`), danach streuen die Rennen: Baseline 18 Anfragen / 8 Einfahrten (unter zusätzlicher Last, ein Build lief mit) und 9 / 5 (ohne Last), Endstand 12 / 6 und 12 / 6. Die Baseline streut also selbst stärker als sie vom Endstand abweicht. Ein trockenes Rennen hat demnach manchmal einen Stopp (Seed 31) und meist keinen; der Lauf aus Paket 00 ist damit vereinbar. **Drei Fehler der Probe**, alle behoben (`tools/validation/pit_shots_probe.py`): (1) Exit 0 und „ok“ ohne Stopp (jetzt `AssertionError`, Exit 1), (2) die zweite Bestätigung kam ohne 0,6 s Pause nach dem Bildwechsel und wurde als Doppeltipp verworfen (`SHELL_CONFIRM_GAP 0.235 true`; einer meiner Messläufe scheiterte daran, die Probe hatte bisher Glück mit dem Timing), (3) jedes Warten lief bis zu seinem Zeitlimit (21 Minuten ohne Stopp), jetzt endet es mit `SHELL_STATE RACE_FINISH`. Außerdem fährt die Probe jetzt standardmäßig die festgelegte Ziehung Regen, Seed 731 (`RIFF_PIT_SHOTS_CONFIG` überschreibt sie, leer = die alte Zufallsziehung). Messmittel: der Zähler meines ersten Messskripts suchte Zeilen, die mit `RIFF_PIT` *beginnen* (im Log steht `DEBUG:SCRIPT: ` davor), alle seine `requests=0` waren wertlos und sind durch die `grep`-Zählung ersetzt; die korrigierte Fassung `artifacts/final-qa/pit_same_draw.py` zählte im letzten Paar dasselbe wie `grep` (9 / 5 und 12 / 6) | **Probe behoben, Spiel kein Befund.** Bestätigt: Messkette `pit-shots-1280x800` mit der korrigierten Probe, PASS im ersten Versuch, 363 s, `states=9/9`, Anzeige durchgehend gültig; Fehlerfall (Seed 4711, kein Stopp): Exit 1 mit Meldung. `NOT TESTED`: die Dauer des Fehlerfalls (der Lauf fiel in eine Bildschirmsperre, 948 s sind ungültig) und welche Ziehung den Lauf aus Paket 00 ergab | `artifacts/final-qa/data/pit-same-draw.txt`, `artifacts/final-qa/pit_same_draw.py`, `build/evidence/pkg19/logs/pit-shots-1280x800.log`, `screenshots/package-19/pit-shots-rain-1280x800.jpg` |
| U-06 | P3 (Werkzeug) | `championship_probe.py` verlangte genau den Standardpfad der Debug-Engine und ließ sich deshalb nicht mit der sauberen Engine fahren (`AssertionError: Use the project debug engine`) | behoben im Probe-Werkzeug: jede `dmengine` unter `build/` wird angenommen (wie bei den anderen Probes); Lauf danach `PASS` | `status.jsonl` (`championship-smoke` Versuch 1 und 2) |
| – | P0 / P1 | **Kein neuer P0 oder P1 gefunden.** Kein Schritt scheiterte bei gültiger Anzeige an einem Spiel- oder UI-Defekt (die drei Fehlversuche stehen in U4.5) | – | `status.jsonl` |

### U4.4 Aufräumen (R-24)

Die Probes dieses Passes haben isolierte Spielstände in `~/.local/share/riff_racers/` hinterlassen. **Aufgeräumt auf Wunsch des Projektinhabers (2026-11-18):** nach dem letzten Engine-Lauf wurden **251 Dateien** entfernt, nämlich genau die, die seit Beginn dieses Passes (2026-11-16 20:00) im Ordner erzeugt worden waren; vorher gelistet, **alle** mit Probe-Namen (`demo-finale-series-…`, `rewind-access-…`, `dev-ui-baseline-menu-…`, `driver-select-smoke-…`, `champ-overview-smoke-…`, `track-select-smoke-…`, `focus-probe-…` und ähnlich), **keine** mit einem anderen Namen; die Liste steht in `artifacts/final-qa/data/probe-profiles-deleted.txt`. Vorher 1594, nachher 1343 Dateien (11 MB). **Nicht angefasst:** die 1343 älteren Dateien (Probe-Reste früherer Pakete und die echten Spielstände des Projektinhabers). R-24 bleibt deshalb `OPEN` für diese Altlast (mehrere Probes räumen weiter nicht selbst auf, z. B. `demo-finale-smoke`, `rewind-access-smoke`, `championship-overview-smoke`).

### U4.5 Wie viel die Sperre gekostet hat

<!-- LOCK:BEGIN -->

```
status rows: 211, steps touched: 168, steps with a clean last row: 166
attempts discarded because the display was off or locked: 40 (6.5 h of engine time)
attempts that failed on a good display: 4 -> menu-B-1280x720-r1#2, demo-finale-series#1, demo-finale-series#2, championship-smoke#1
lock events: 41, locked time between the first and the last logged transition: 20.3 h
```
<!-- LOCK:END -->

Der Bildschirm sperrte sich in der Regel 5–30 Minuten nach der letzten Eingabe; ein Lauf, der in diese Zeit fiel, war ungültig. Die Sperre wurde **nie** unterdrückt. Lehre und Maßnahmen für künftige Pässe: kurze Schritte von Anfang an, Abnahmekern zuerst, vorab klären, ob die Sperrzeit für die Dauer verlängert werden darf.

### U4.6 Nicht ausgeführt in diesem Pass (`NOT RUN` / `NOT TESTED`)

* **Stufe 2 der Kette lief vollständig** (Nachlauf am 2026-11-18, Zeilen der Matrix U4.2 und des README): `menu-smoke`, `menu-entry-smoke`, `championship-ui-smoke` mit Tastatur, `settings-hud-smoke`, `finish-call-smoke`, `intro-lifecycle-smoke`, `assists-smoke`, `pit-probe`, `coop-smoke`, `championship-smoke` (fünf echte Rennen, zwölf echte Ergebnisse je Rennen, Neustart nach Rennen 2), `intro-pause-smoke` mit Tastatur, `coop-shots`, `ui-kit-shots`, `show-review` (nur der Fall `missing-ceremony`), `intro-pause-shots` und `pit-shots` (siehe U-05). **Einschränkungen:** `show-review` lief nur mit einem Fall; das Pad-Gegenstück zu `championship-smoke` und `coop-smoke` besteht nicht als eigene Probe.
* **Echte Spielzeit der Fahrer-/Strecken-Matrix:** `foundation-smoke` lief mit **einer Runde je Stufe** (ein volles Dreirunden-Rennen dauert 876 s, 11 Runden über 45 Minuten, länger als jedes Zeitfenster); die Rundenzahlen 3 / 5 / 7 / 9 / 11 sind über `track-select-smoke commit-<Stufe>` belegt. Eine Produktionslänge **aller** fünf Strecken in der Engine (nicht nur im Lua-Suite-Rennen über eine Runde) lief nicht.
* **Plattform und Hardware:** echte Controller-Hardware, PlayStation- / Nintendo-Belegung, Steam Deck (kein Preset, keine Aussage zu „Verified“), 2560 × 1600 nativ, Windows, macOS, Release-Engine, echtes Rennen mit Boxenstopp und Regen, ein echtes zehnminütiges Rennen, Co-op-HUD und Co-op-Ergebnisse, Hörprobe.
* **Beurteilung durch Menschen:** die Bilder in [09](09-visual-comparison.md) Teil F sind **nicht** vom Projektinhaber gesichtet worden; Gestaltungsentscheidungen stehen in U3.
