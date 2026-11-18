# 07 — Menü-Verbesserungen (Phasen C, G1, J)

Stand: 2026-11-12. Umfang: Das Menü-Design war nach den früheren fünf UI-Iterationen, dem Rework 2.0 und dem 3D-Podium bereits weit; die Bilder zeigen ein geschlossenes, hochwertiges Erscheinungsbild
(Hauptmenü, Titel, Strecken-, Schwierigkeits-, Ergebnis- und Pausen-Screens). Dieser Sprint hat deshalb **gezielt reale Defekte** behoben und **ein vom Spieler gewünschtes Fullscreen-Verhalten** ergänzt,
statt Screens neu zu zeichnen. Jede Zeile nennt Datei, Änderung und Beleg.

## 1. Behobene Defekte

| ID | Screen | Änderung | Datei | Beleg (Vorher → Nachher) |
|---|---|---|---|---|
| A-01 | Weltauswahl, „Perfect World" | Marker-Chip rechtsbündig in der Kopfleiste der Vorschau; Caption links, gekürzt auf „WORLD CHAMPIONSHIP", wenn der Chip steht | `ui/track_select/world.lua` `build_card` | `select/*/perfect-world-all-gold.png`: überlagerter, unlesbarer Text → zwei getrennte Beschriftungen auf dunklem Streifen (alle drei Größen) |
| A-02 | Weltauswahl | dunkler Streifen (Alpha 0,88, wie die Fußleiste der Karte) hinter der Kopfzeile der Vorschau | gleiche Stelle | `mixed-world.png`: Gold auf dem hellen Billboard unleserlich → lesbar |
| A-03 | Weltauswahl, Panel | „NEXT UP" und Streckenname mit gemessenem Abstand (`view.text_width` + 14) statt festem `x+74`; Breitenlimit entsprechend | gleiche Datei | „NEXT UPCATHEDRAL CIRCUIT" → „NEXT UP  CATHEDRAL CIRCUIT" |
| A-04 | Footer aller Screens | `state.controller_error` wird beim bloßen Verbinden eines ungemappten Geräts nicht mehr gesetzt; die Warnung erscheint nur bei echter Eingabe dieses Geräts | `app/input_router.lua` | Footer ohne die dauerhafte Warnzeile (alle Nachher-Bilder); Settings > Controls listet ungemappte Geräte weiter |
| A-05 | Hauptmenü, laufende Serie | „Continue Championship" an Position 1, damit vorfokussiert und primär gestaltet | `ui/main_menu/panels.lua` | Fortsetzen = 1 Bestätigung statt 2; Probes folgen dem Befehlsnamen und bleiben gültig |
| A-06 | gesperrte Strecke u. a. | `text.disabled` auf (146,158,184) | `ui/common/tokens.lua` | 3,61:1 → 4,66:1 auf `raised`; `tests/ui_contrast.lua` |
| A-07 | Settings-Kopfzeile | dekorative Equalizer-Balken im Settings-Screen ausgeblendet, damit der Speicherstatus nicht über bewegten Balken liegt | `ui/settings/screen.lua` | siehe Vergleich in [09-visual-comparison.md](09-visual-comparison.md) |

Die Änderungen sind klein, voneinander unabhängig und einzeln zurücknehmbar ([12-rollback.md](12-rollback.md)).

## 2. Echter Fullscreen unter Linux (Wunsch des Auftraggebers)

### Problem
Seit Defold 1.13.1 erzeugt `display.fullscreen=1` ein **rahmenloses Fenster in Monitorgröße** und setzt den Fullscreen-Zustand des Fenstermanagers **nie**
([Release-Notes 1.13.1](https://defold.com/2026/08/17/Defold-1-13-1/), PR #12551 „borderless windowed fullscreen by default"). Es gibt weder einen Schalter für den alten exklusiven Modus noch
eine Lua-API (`window.*` kennt nur `get/set_size`, `set_position`, …). Folgen auf dem Zielrechner (KDE Plasma/Wayland mit Xwayland, 1,5-fache Skalierung): Panel und Taskleiste bleiben aktiv, und bei skalierten
Desktops (auch RandR-Skalierung unter Cinnamon) kann die Fenstergröße vom Bildschirm abweichen; das Projekt behalf sich bisher mit `xrandr`-Parsing (`display.fit_fullscreen`).

### Lösung
Eine kleine native Extension **`riff_window`** (`native/riff_window/`, C++ gegen Xlib, vom Defold-Extender kompiliert) sendet die standardisierte EWMH-Nachricht `_NET_WM_STATE` (`ADD`/`REMOVE`,
`_NET_WM_STATE_FULLSCREEN`) an das Root-Fenster. Das eigene Fenster wird über `_NET_WM_PID` (Rückfall: Fenstertitel) in `_NET_CLIENT_LIST` gefunden. Andere Plattformen kompilieren einen Stub („unsupported platform").
Keine Engine-Änderung, **keine `game.project`-Änderung** (Extensions werden über `ext.manifest` im Projektordner gefunden; `tests/test_riff_window.py` stellt sicher, dass `game.project` sie nicht nennt).

| Einstellung | Verhalten |
|---|---|
| **FULLSCREEN** (Standard) | Linux/X11 mit EWMH-Fenstermanager: echter Fullscreen-Zustand; alle anderen Plattformen und Umgebungen: wie bisher (rahmenloses Fenster) |
| **BORDERLESS** | das bisherige rahmenlose Fenster ohne Fenstermanager-Zustand; wird nur angeboten, wenn ein EWMH-Fenstermanager mit Fullscreen-Unterstützung läuft |
| **WINDOWED** | unverändert (einmaliger Neustart beim Wechsel) |

Wechsel FULLSCREEN ↔ BORDERLESS wirkt **sofort ohne Neustart**. Beim Start wird die Anforderung bis zu 20-mal im Abstand von 0,3 s wiederholt (das Fenster ist anfangs eventuell noch nicht gelistet) und über `_NET_WM_STATE`
verifiziert; gelingt sie nie, greift die bisherige `fit_fullscreen`-Logik. Jeder Fehlerfall (keine Extension, kein X-Server, kein EWMH-Fenstermanager, Fenster nicht gefunden) ist folgenlos.

### Belege

* **Echtes Verhalten auf dem Entwicklerrechner (KDE Plasma/Wayland, Xwayland, Skalierung 1,5, 2560×1600):** Engine auf dem echten Display gestartet (Test-Profil, ohne Ton). Das Spielfenster hatte danach
  `_NET_WM_STATE = _NET_WM_STATE_MAXIMIZED_VERT, _NET_WM_STATE_MAXIMIZED_HORZ, _NET_WM_STATE_FULLSCREEN, _NET_WM_STATE_FOCUSED`, Geometrie **2560×1600 bei 0,0** (= Bildschirm).
* **Hin und zurück:** Entwicklerprobe `racing.wm_probe=1` schaltet an → aus → an und liest nach jedem Schritt den vom Fenstermanager gemeldeten Zustand:
  `step=1 want=true sent=true via=pid reported=true`, `step=2 want=false … reported=false`, `step=3 want=true … reported=true`.
* **Logik:** `tests/display_mode.lua` (35 Prüfungen) deckt FULLSCREEN fordert an, BORDERLESS/WINDOWED nie, spätes Erscheinen des Fensters (3 Versuche), Abbruch nach 20 Versuchen, kein Eingriff bei bereits aktivem Zustand, Entfernen beim Wechsel zu BORDERLESS, kein Aufruf bei fensterbasiertem Engine-Start;
  `tests/settings_model.lua` die Werteliste je nach Verfügbarkeit; `tests/test_riff_window.py` den Vertrag der Extension.
* **Build:** Der Extender baut die Extension in die Debug-Engine (Symbole `_NET_WM_STATE_FULLSCREEN` im Binary). Ein erster Versuch mit `libs: ["X11"]` scheiterte beim Linken (statische `libX11.a` verlangt `xcb`); die Engine linkt `libX11`
  ohnehin dynamisch, die Angabe wurde entfernt (Regressionstest in `tests/test_riff_window.py`).

### Plattform- und Release-Prüfung der Extension

Jedes konfigurierte Ziel wurde mit dem Projekt-Build-Wrapper (`tools/defold_build.py`, Defold-Extender) gebaut und das Ergebnis am Binärstand geprüft (`strings`, `file`):

| Ziel | Ergebnis | Befund am Binärstand |
|---|---|---|
| Linux `x86_64-linux`, **Release** | **Build OK** (58 s) | Extension mit Xlib/EWMH-Code (`XOpenDisplay`, `_NET_WM_STATE_FULLSCREEN`), kein Stub-Text |
| Linux, **OpenGL-Rettungsengine** (Release) | **Build OK** (54 s) | wie oben |
| Windows `x86_64-win32`, Release | **Build OK** (52 s) | nur Stub (`unsupported platform`), kein X11-Symbol |
| macOS `x86_64-macos`, Debug | **Build OK** (59 s) | nur Stub |
| macOS `arm64-macos`, Debug (`--architectures arm64-macos`) | **Build OK**, echter arm64-Mach-O | nur Stub. Ein erster Lauf ohne die Architektur-Angabe lieferte versehentlich einen x86_64-Mach-O und wurde verworfen |
| Web `wasm-web`, Release | **Build OK** | Stub |

* **Echte Release-Engine auf dem Desktop:** Die Linux-Release-Engine (ohne Entwicklerschalter, mit Release-Daten, Test-Profil `ui-sprint-release-test`, ohne Ton) wurde auf dem echten KDE-Desktop gestartet: Fenster **2560×1600 bei 0,0** mit
  `_NET_WM_STATE_FULLSCREEN` (+ `MAXIMIZED_*`, `FOCUSED`). Der Pfad ist also nicht an Debug-Prints oder `racing.*`-Schalter gebunden.
* **Verpacken:** `./scripts/build-release.sh 0.1.0 beta linux|windows` bricht auf diesem Fedora-Rechner sofort ab (`Missing build dependency: dpkg-deb`, nötig für die gepinnten Ubuntu-Runtime-Pakete). Es wurde **nichts installiert** und
  keine Paketierung (Bundle, ZIP, Prüfsummen) ausgeführt; die Extension ändert nur die Engine-Binaries, nicht den Bundle-Inhalt.

### Weiterhin nicht geprüft
* **Laufzeit unter Windows und macOS:** dort läuft der Stub; gebaut, aber nicht gestartet (kein Windows-/macOS-Gerät).
* **Reines Wayland ohne Xwayland, andere Fenstermanager als KWin, Mehrmonitorbetrieb, Fokusverlust/Alt-Tab im Fullscreen, Gamescope (Steam-Deck-Spielmodus):** nicht getestet. Unter Gamescope verwaltet der Compositor das Vollbild selbst.
* **Sichtprüfung durch den Auftraggeber:** ob das Panel tatsächlich verschwindet, wurde mit `_NET_WM_STATE` und Geometrie belegt, nicht per Bildschirmfoto des Desktops (aus Datenschutzgründen kein Desktop-Screenshot).

## 3. Bestandsprüfung der übrigen Menüs (Phase C)

| Bereich | Befund | Maßnahme |
|---|---|---|
| Hauptmenü (C1) | Einheitlicher Fokus, 18-Einheiten-Text, Hilfeleiste, kein Pflichtdialog; Continue Championship nur bei laufender Serie | A-05 |
| Modusauswahl (C2) | keine eigene Seite, die Hauptmenüpunkte sind die Modi; keine funktionslosen Optionen | keine |
| Fahrerwahl (C3) | nur in der Meisterschaft (4×3, alle zwölf, sofortiger 3D-Wechsel, A = wählen, B = abbrechen) | keine; **Quick Race hat keine Fahrerwahl** (`NOT IMPLEMENTED`, frühere Entscheidung) |
| Kart-/Vorrennansicht (C4) | Kart neben dem Fahrer; Reifenwahl und Wetterprognose als HUD-Gruppe `GP` auf der Startaufstellung | keine |
| Streckenwahl (C5) | fünf Strecken mit Bild, Status (Schloss/Trophäe/Bestplatz), keine erfundenen Statistiken | A-01…A-03, A-06 |
| Schwierigkeit (C6) | fünf Stufen mit Rundenzahl (3/5/7/9/11), Enter/A startet | keine |
| Meisterschaftsübersicht (C7) | Hub mit Fortschritt, nächstem Rennen, Fortsetzen, Tabelle | keine |
| Einstellungen (G1) | sechs Kategorien, sprechende Bezeichnungen („REDUCED MOTION", „HUD SCALE", „STRONG UI FOCUS", „SPEED CAMERA"); „Kamerawackeln" entfällt, weil es kein Wackeln gibt | A-07; DISPLAY MODE erweitert |
| Demo-Abschluss (F2) | Champion, Punkte, Siege, Tabelle; keine Weltvorschau, kein Wunschlisten-Hinweis | `BLOCKED`: keine verifizierte Steam-Adresse, keine freigegebene Weltenliste im Projekt |

## 4. Steam-Deck-Tauglichkeit (Phase J)

| Kriterium | Stand | Status |
|---|---|---|
| 1280×800 (16:10) und 1280×720 (16:9) | alle Probes laufen in beiden Größen, Canvas-Skala 1,0 | **direkt getestet** (Aufnahmen) |
| Textlesbarkeit | 18 Einheiten = 13,0 px Versalien / 9,2 px x-Höhe bei 1280×800 | **gemessen** (`tests/test_ui_rendered_size.py`) |
| Fokus, große Auswahlflächen, keine Mauspflicht, keine Hover-only-Funktionen | Buttons 48–56 Einheiten hoch, Fokus mit Marker/Balken, vollständige Controller-Navigation | **direkt getestet** (Pad-Probes, [04-controller-validation.md](04-controller-validation.md)) |
| Wichtiges nicht am Displayrand | Sicherheitsrand 52 Einheiten (Menü), 52 × 38 (HUD) | konzeptionell + Layouttests |
| Texteingabe | keine im Spiel | – |
| Steam-Deck-Hardware, Deck-Gamescope, Verified-Freigabe | **nicht getestet, keine Freigabe behauptet** | **NOT TESTED** |


---

# Teil B — Paket 04: Hauptmenü und vorhandene Spielmodus-Auswahl

Stand: 2026-11-14, Branch `ui-ux-sprint-2-package-04-main-menu` (Ausgangspunkt `main @ 7070390`). Auftrag: den Einstieg schnell, vollständig mit Controller, Tastatur und Maus bedienbar und ohne
Attrappen machen; nur dieses Paket. Beleg­klassen: **RAN** = in der laufenden Engine gemessen (`tools/validation/menu_entry_probe.py`, Rohdaten in `artifacts/menu-entry/`), **UNIT** = reiner Lua-Test, **CODE** = aus dem Quelltext gelesen.
Messaufbau: je Fall ein eigener Engine-Lauf mit eigenem Wegwerf-Profil in einem verschachtelten X-Display; Eingaben über XTest in diesem Display (nie auf dem Desktop); Vorher = `build/menu-pkg04-before-frozen`
(UI von `7070390` plus die reinen Probe-Fixtures), Nachher = `build/menu-pkg04-after5-frozen` (Endstand des Codes, nach dem Folgeauftrag). Die Fenstergröße setzt `racing.menu_window`.

## B1. Befund vor der Änderung

### B1.1 Welche Modi das Menü wirklich hat (CODE, UNIT)

| Zeile | Befehl | Handler | Ziel | Befund |
|---|---|---|---|---|
| QUICK RACE | `play` | `app/flow.lua` | `TRACK_SELECT` | funktioniert (3 Bestätigungen bis zum Rennen, gemessen) |
| WORLD CHAMPIONSHIP | `championship` | `app/championship_flow.lua` | Hub (`CHAMPIONSHIP_SETUP`) | funktioniert (Runter + 2 Bestätigungen bis zum Rennen, gemessen) |
| MY RACING CAREER | `career` | `app/championship_flow.lua` | `CAREER` | Rekorde, Trophäen, Einstieg in die Meisterschaft; **kein eigener Spielmodus**, funktioniert |
| CO-OP | `coop_lobby` | `app/coop_flow.lua` | `COOP_LOBBY` | funktioniert; das Band startet erst mit zwei Eingabegeräten (`tests/lobby_router.lua`) |
| SETTINGS / CREDITS | `settings` / `credits` | `app/flow.lua` | `SETTINGS` / `CREDITS` | funktionieren |
| QUIT | `quit` | `app/flow.lua` | `sys.exit(0)` | funktionierte **ohne Rückfrage** (Enter beendete die Engine nach 0,35 s, gemessen); jetzt mit Rückfrage (M-05) |
| CONTINUE CHAMPIONSHIP | `champ_resume:<welt>` | `app/championship_flow.lua` | `RACE_LOADING` | nur bei laufender Serie; **Fehler, siehe B1.2** |

**Keine tote Option, keine Attrappe:** jeder Befehl hat einen Handler (`tests/ui_main_menu.lua` prüft das im Quelltext). Es gibt **keine eigene Modusauswahl-Seite**; die Menüzeilen sind die Modi. Die drei reservierten Zustände
`DRIVER_SELECT`, `KART_SELECT`, `TIME_TRIAL` (`flow.lua`) werden nie betreten: **`NOT IMPLEMENTED`**, sie stehen nicht im Menü (der Test hält sie draußen). Eine Fahrerwahl gibt es nur in der Meisterschaft.

### B1.2 Gemessene Fehler auf dem unveränderten Stand (RAN)

| ID | Befund | Messung vorher |
|---|---|---|
| M-01 | **CONTINUE CHAMPIONSHIP wird auch für eine Serie angeboten, die der Ablauf ablehnt** (ein Fahrer ist nicht mehr im Kader, die Streckenliste hat sich geändert). Es ist die erste, vorfokussierte Hauptaktion. Bestätigen ändert **nichts** | Fall `roster` und `tracks`: Liste beginnt mit `champ_resume:metal`, Fokus 1; Enter: in 2,4 s kein Zustandswechsel |
| M-02 | **Das Menü bleibt danach tot**: der Austritt (`leave_at`) wird nie zurückgenommen, die Zeilen bleiben ausgeblendet, jede weitere Eingabe wird ignoriert; kein Hinweis, warum | Fall `roster`/`tracks` bei 1280×800 und 1920×1080: nach der Ablehnung bewegt Runter den Fokus **nicht** (`moved: false`) |
| M-03 | **Die Maus fokussiert nichts**: kein Hover, nur der Klick wählt | Fall `fresh`: Zeiger über Zeile 4, Fokus bleibt 1 (`moved: false`) |
| M-04 | **REDUCED MOTION verkürzt den Austritt nicht**: das Menü wartet auch dann 230 ms, obwohl nichts mehr gleitet (die Zeilen, Logo, Tagline und Panel verschieben sich weiter um 6–18 Einheiten) | je 5 Messungen Enter → `SETTINGS` (Median, drei Größen): normal 0,224 s, REDUCED MOTION **0,230 / 0,229 / 0,229 s** (ein erster Lauf bei 1280×800 gab 0,226 s) |

Ohne Befund und deshalb nicht angefasst: die Zeilenreihenfolge, die Optik, der Fokus nach Rückkehr (`menu_return`), der Doppeltipp-Schutz, die Eingabezahlen der Startpfade (B3). Zehn Öffnen/Schließen-Zyklen (CREDITS):
Fokus kehrt jedes Mal auf CREDITS zurück, **95** GUI-Knoten in jedem Aufbau, kein Engine-Fehler; sechs Bestätigungen innerhalb des Austritts (25 ms Abstand) lösen **genau einen** Bildschirmwechsel aus.

## B2. Änderungen

| ID | Änderung | Dateien |
|---|---|---|
| M-01 | **Nur fortsetzbare Serien werden angeboten.** Neues reines Modell `main_menu/model.lua`: die sieben Kernzeilen, `resumable(run, world, driver_available)` mit denselben Prüfungen wie `championship_flow.continue()` (Welt installiert, Streckenliste unverändert, jeder Fahrer noch im Kader) und `resume_world`. Eine Serie, die der Ablauf ablehnen würde, erscheint nicht; der Meisterschafts-Hub zeigt sie weiter und erklärt die Ablehnung mit der Meldung des Ablaufs. `continue()` bleibt unverändert die Autorität: `tests/ui_main_menu.lua` führt **beide gegen dieselben Serien** aus | `ui/main_menu/model.lua` (neu), `ui/main_menu/panels.lua` |
| M-02 | **Das Menü kommt nach einer abgelehnten Eingabe zurück**: wurde ein Befehl gesendet und der Bildschirm bleibt, nimmt das Menü den Austritt zurück (0,2 s nach einer Meldung, 1,5 s ohne), spielt den vorhandenen Ablehnungston (`disabled`) und zeigt die **Meldung des Ablaufs** im gemeinsamen Warn-Banner (`CANNOT CONTINUE`, Kicker `WARNING`, 6 s). `state.error` wird vor dem Senden geleert, damit eine Meldung eindeutig von diesem Befehl stammt | `ui/main_menu/screen.lua`, `ui/main_menu/layout.lua` (`notice_y`) |
| M-03 | **Hover-Fokus** (zuerst nur im Hauptmenü, dann M-06): der Router sendet bei Zeigerbewegung (`dx`/`dy` ≠ 0) `hover`, die Zeile unter dem Zeiger bekommt den Fokus (`view.hover`, reine Regel `focus.hover`: nur fokussierbare, nur bei Wechsel). **Wählen bleibt der Klick.** Tasten und Pad lassen den Fokus, wo sie ihn hingesetzt haben, solange der Zeiger ruht. Screens, die nicht in der Liste stehen (M-06), ignorieren Zeigerbewegung wie bisher | `app/input_router.lua`, `ui/common/view.lua`, `ui/common/focus.lua` |
| M-04 | **REDUCED MOTION im Menü**: Zeilen, Logo, Tagline und Themenpanel gleiten nicht mehr (`motion.travel`), und der Befehl wird nach dem kurzen Fade statt nach 230 ms gesendet | `ui/main_menu/panels.lua`, `hud.lua`, `screen.lua` |
| M-05 | **QUIT fragt zuerst** (Folgeauftrag „fix das“, hebt die Vorgabe „keine neuen Pflichtdialoge“ für diese eine Stelle auf): Enter auf QUIT, ein verirrtes Enter, ein per Hover oder Umlauf (Hoch von der ersten Zeile) fokussiertes QUIT beenden das Spiel nicht mehr, sondern öffnen **dieselbe Karte wie das Pausenmenü** (`common/dialog.lua`): Kicker `QUIT`, Titel `QUIT RIFF RACERS?`, Zeile „The game closes and you return to the desktop.“, Tasten `STAY` (zuerst, Standardfokus) und `YES, QUIT`. Zurück und `STAY` schließen die Frage und setzen den Fokus auf QUIT zurück (Öffner auf dem Modal-Stapel, `focus.lua`); nur `YES, QUIT` beendet, nach dem 230-ms-Austritt. Die Frage ersetzt die Liste im selben Screen (Neuaufbau über `carry.confirm`, wie die Pause), keine Animation. Reiner Reduzierer `model.act` (getestet) | `ui/main_menu/{model,panels,screen,layout}.lua`, `tests/ui_main_menu.lua` |
| M-06 | **Hover auch in Pause und Driving Assists** (Folgeauftrag): die Liste der Screens mit Zeigerfokus steht als Daten in `common/hover.lua` (`MAIN_MENU`, `PAUSE`, `ASSISTS`); der Router sendet `hover` nur dort und erst **hinter** der Prüfung des Pausen-Besitzers (ein Zeiger wirkt in einer von einem Controller geöffneten Pause so wenig wie ein Klick). Bewusst **nicht** aufgenommen, weil ihr Fokus etwas auslöst, das ein streichender Zeiger dauernd auslösen würde: `TRACK_SELECT` und `CHAMPIONSHIP_SETUP` (3D-Bühne und Fahrer folgen dem Fokus), `DIFFICULTY` (die gezeigte Stufe), `SETTINGS` und `CREDITS` (das Panel scrollt zum Fokus, die Kategorie folgt ihm), `HELP` (nur ein Knopf, es gibt nichts anzufokussieren), `RESULTS`, Rewind, `CAREER`, Co-op. Das Messwerkzeug belegt beides: `hover-pause`/`hover-assists` bewegen den Fokus, `hover-track_select`/`hover-settings` nicht | `ui/common/hover.lua` (neu), `app/input_router.lua`, `ui/pause/screen.lua`, `ui/assists/screen.lua` |
| M-07 | Dokumentation: Paket 03 steht in `README.md` und `12-rollback.md` jetzt als in `main` gemergt und gepusht (`main` = `origin/main` @ `7070390`, geprüft), der Rückbau-Absatz als `git revert` in `main` | `README.md`, `12-rollback.md` |
| – | Messwerkzeug: Probe, Auswertung, Smoke-Befehl, drei Probe-Fixtures (`racing.menu_series`, `racing.menu_savefail`, `racing.menu_reduced`; nur Entwicklungsbuilds mit `racing.menu_probe=1`) | `tools/validation/menu_entry_probe.py`, `menu_entry_check.py`, `tools/defold` (`menu-entry-smoke`), `game/app/campaign_probe.lua`, `game/app/controller.script` |

Nicht geändert: `game.project`, `game/main/controls.input_binding`, Fahrphysik, KI, Meisterschaftsregeln und -speicherung, Spielstandformat, Boxenstopps, Replay, dynamische Musik, alle anderen Screens. Die Optik der Menüliste
(Zeilen, Logo, Tagline, Bühne, Fans) ist **unverändert**; neu ist nur die Rückfrage-Karte bei QUIT: der Befund war kein Gestaltungsmangel, sondern vier Verhaltensfehler. Ein Neuentwurf ohne Befund hätte nur Risiko bedeutet.

## B3. Eingaben für typische Start- und Fortsetzen-Pfade (vorher / nachher)

Gezählt sind die Tasten, die ein Spieler vom frisch geöffneten Hauptmenü drückt (Bestätigen und Richtung; Animationen, Wiederholung und das Überspringen des 7,8 s langen Rennintros zählen nicht). **RAN**, wenn die Probe
den Pfad durchgespielt hat (`path-quick`, `path-champ`, `series`), sonst **CODE**.

| Pfad | vorher | nachher | Beleg |
|---|---:|---:|---|
| Serie fortsetzen (fortsetzbare Serie, vorfokussiert) bis `RACE_LOADING` | **1** (0,224 s) | **1** (0,224 s) | RAN, 3 Größen |
| Quick Race bis `RACE_LOADING` (ohne Serie) | **3** | **3** | RAN |
| Quick Race mit fortsetzbarer Serie (CONTINUE steht davor) | 4 (Runter + 3) | 4 | CODE, unverändert |
| World Championship neu (ohne Serie) bis `RACE_LOADING` | **3** (Runter, Enter, Enter) | **3** | RAN |
| **Quick Race mit einer Serie, die der Ablauf ablehnt** | 4 (Runter + 3); CONTINUE steht davor und führt ins tote Menü | **3** | CODE und RAN (`actions` ohne CONTINUE, Zeile 1 = QUICK RACE) |
| Einstellungen (Hoch über den Umlauf) / Credits | 4 / 3 | 4 / 3 | CODE, unverändert |
| Spiel beenden (Hoch über den Umlauf, Enter; mit Frage: Rechts, Enter) | 2 (Enter beendete sofort) | **4** (die Frage ist gewollt) | RAN (`quit-old` / `quit`) |
| Maus: eine Zeile wählen | 1 Klick | 1 Klick; vorher bewegt der Zeiger den Fokus (Hover) | RAN |
| Controller: Hauptmenü → Rennen | wie Tastatur | wie Tastatur | `menu-gamepad-smoke`, `focus-gamepad-smoke` (B4) |

Die Pfade nach dem Hauptmenü (Streckenwahl, Rennstart, Schwierigkeit) sind **nicht Teil dieses Pakets** und wurden nicht verändert; die Zahlen 3 + 3 bleiben deshalb gleich. Eine Verkürzung dort wäre eine Entscheidung für die Streckenwahl-
und Schwierigkeitsseite (Doppeltipp-Schutz aus Paket 02 hängt daran, siehe [03](03-navigation-flow.md) Teil B) und wurde nicht vorgenommen.

## B4. Testergebnisse

Statuswörter: `PASS`, `FAIL`, `PARTIAL`, `BLOCKED`, `NOT TESTED`. Messbasis: Fall-für-Fall-Dateien in `artifacts/menu-entry/{before,after}/`, Vorher/Nachher-Tabelle in `artifacts/menu-entry/before-after-facts.md`, Urteile in `artifacts/menu-entry/after-expectations.txt`.

| Prüfung | Ergebnis |
|---|---|
| `tests/ui_main_menu.lua` (Modell, Handler-Quelltext, Abgleich mit `continue()` an vier Serien, Zeigerregel, Router für MAIN_MENU/PAUSE/ASSISTS und die ausgeschlossenen Screens, Pause eines Controllers, Rückkehr nach Ablehnung, QUIT-Reduzierer, Passen der Karte, REDUCED-MOTION-Quelltext) | **PASS**, 113 Prüfungen (110. Lua-Modul); eine Mutation (Kader-Prüfung entfernt) macht den Test rot |
| Native Probe `menu_entry_probe.py` / `menu_entry_check.py`: 33 Erwartungen × 3 Größen (1280×800, 1280×720, 1920×1080) | **PASS** (99/99, 0 FAIL, 0 NOT RUN; im vollständigen Lauf kein Wiederholungsversuch und keine Störung durch einen fremden Zeiger) |
| – Hover: Zeiger über Zeile 4 → Fokus 4, kein Zustandswechsel, kein Klickereignis; Tasten bewegen genau eine Zeile; ruhender Zeiger lässt den Fokus; Klick öffnet weiter SETTINGS | **PASS** (vorher: Fokus blieb 1) |
| – Serie, die der Ablauf ablehnt (`roster`, `tracks`): CONTINUE nicht angeboten, QUICK RACE öffnet die Streckenwahl, der Hub bleibt stehen und zeigt die Meldung | **PASS** (vorher: Menü tot) |
| – **QUIT-Frage** (`quit`): Enter auf QUIT öffnet die Frage (Engine lebt, STAY fokussiert), ein zweites Enter schließt sie (Fokus wieder auf QUIT), Zurück schließt sie, der Zeiger über YES/STAY fokussiert YES/STAY ohne zu wählen, **nur YES beendet die Engine** (0,39 s) | **PASS** (vorher: Enter auf QUIT beendete die Engine nach 0,35 s) |
| – **Hover in Pause und Driving Assists** (`hover-pause`, `hover-assists`): Zeiger über TRACK SELECT bzw. TRACK GUIDANCE → Fokus dort, Hover-Ereignisse ≥ 1, kein Zustandswechsel; **Gegenprobe** `hover-track_select`, `hover-settings` (nicht in der Liste): Fokus unverändert, 0 Hover-Ereignisse | **PASS** (vorher: Fokus blieb in allen vier) |
| – Speicherfehler (`savefail`): CONTINUE abgelehnt, Menü nimmt wieder Eingaben an (Runter bewegt den Fokus), Meldung „Saving unavailable. Retry before continuing.“ im Banner | **PASS** (vorher nicht herstellbar: kein Fixture; derselbe Mechanismus wie `roster`, dort tot) |
| – Austritt normal: 0,225 / 0,223 / 0,224 s (Median 5 Messungen, 3 Größen); REDUCED MOTION: **0,077 / 0,078 / 0,078 s** | **PASS** (vorher REDUCED MOTION 0,230 / 0,229 / 0,229 s) |
| – zehn Öffnen/Schließen-Zyklen (CREDITS), sechs Bestätigungen im Austritt | **PASS**: Fokus kehrt zurück, 95 GUI-Knoten konstant, genau ein Bildschirmwechsel, kein Engine-Fehler |
| Layout-Audit Hauptmenü (`layout_probe.py`, vorher/nachher, 3 Größen) | **PASS**: 18 Elemente, 0 abgeschnitten, 0 Randverletzungen, 0 Überlappungen, 0 Glyphen < 9 px, kleinste Versalhöhe 12,38 px (1280) / 18,58 px (1920), identische Rechtecke vorher/nachher; Kontrast min 8,99 (7,27 bei 1920 nachher, Hintergrund ist die Live-Bühne, `low=0`) |
| `./tools/validate`, `./tools/defold build`, `smoke`, `input-smoke`, `menu-smoke`, `menu-gamepad-smoke`, `focus-gamepad-smoke`, `championship-ui-smoke`, `intro-lifecycle-smoke`, Semgrep | siehe B4a |
| Physisches Gamepad, zweites Pad, Touch, Steam Deck, Windows/macOS | **NOT TESTED** (virtuelle Pads in den vorhandenen Probes; Maus nur als XTest-Zeiger im verschachtelten Display) |

**Störungen der Messung, ehrlich:** In **sechs** Läufen bewegte ein **echter Zeiger über dem sichtbaren, verschachtelten Fenster** den Fokus per Hover (Protokollzeilen `SHELL_HOVER … -> n` ohne Eingabe der Probe; in einem Lauf eine lange Folge
aufeinanderfolgender Koordinaten wie bei einer Handbewegung). **Dreimal** traf danach ein blind gesendetes Enter die Zeile QUIT und beendete die Engine (Fälle `roster` 1920×1080, `fresh` 1280×720, `timing-reduced` 1920×1080), einmal verfehlte ein Klick
(`click_settings: opened false`), einmal landete ein Hover-Fokus auf QUIT in einem Zyklus (1920×1080), einmal in der Hover-Aufnahme (1280×800). Das ist kein Fehler des Menüs; es zeigt die Kehrseite eines Hover-Fokus (B6, R-04). Folgen für die Probe:
sie parkt den Zeiger in der Ecke, setzt den Fokus vor **jedem** Enter wieder auf die erwartete Zeile (`confirm_on`), wiederholt einen gescheiterten Fall bis zu dreimal und benennt Zyklen, die ein fremder Zeiger gestört hat
(`disturbed_by_pointer`). Der erste Lauf bei 1920×1080 mit einem gestörten Zyklus liegt als `after__1920x1080__fresh.run1-disturbed.json` im Stand von Commit `2a77e45` (`artifacts/menu-entry/after/`); die Dateien des Ordners stammen seit dem Folgeauftrag aus dem vollständigen Neulauf (B8), in dem **keine** Störung auftrat. Außerdem waren die **drei Hover-Bilder der Nachher-Reihe veraltete Bilder**
des verschachtelten Displays (byteweise gleich dem Menübild, der Fokus zeigte Zeile 1, obwohl das Protokoll 4 meldete); sie wurden verworfen, `shot_fresh` nimmt jetzt neu auf, bis das Bild abweicht, und die Bilder unten sind die neuen.

## B4a. Regression am Endstand (2026-11-14, nach dem Folgeauftrag „fix das“)

| Lauf | Ergebnis |
|---|---|
| `./tools/validate` | **PASS**, Exit 0, 347 s: 118 Lua-Jobs (alle 110 Module, darunter `UI MAIN MENU 113`, `UI FOCUS 139`, `UI LAYOUT 159`, `UI TEXT FIT 307`), `VALIDATION PASS: track, licenses, source hashes, 472 Lua files, world config and gameplay`, 404 Python-Tests `OK` |
| `./tools/defold build` | **PASS** (Exit 0; `game.project` unverändert) |
| `./tools/defold input-smoke` | **PASS** (`INPUT PASS: actual keyboard start, acceleration, charged drift/release boost, pause/resume with frozen native scenery, recovery, restart`) |
| `./tools/defold menu-smoke` | **PASS** — erst nach einer Anpassung der Probe: ihr letzter Schritt drückte Enter auf QUIT und wartete auf das Prozessende; der erste Lauf scheiterte deshalb wie erwartet (`TimeoutExpired`). Die Probe wartet jetzt auf die Frage, prüft, dass der Prozess weiterläuft, und bestätigt mit Rechts, Enter |
| `./tools/defold menu-gamepad-smoke` | **PASS** (virtuelles Pad am echten Linux-Treiber) |
| `./tools/defold focus-gamepad-smoke` | **PASS** (Hauptmenü-Fokusrückkehr, Pause-Dialog, Doppeltipp) |
| `./tools/defold championship-ui-smoke` (Tastatur, 1280×720) | **PASS** (darunter Fortsetzen über das Hauptmenü) |
| `./tools/defold intro-lifecycle-smoke` | **PASS** |
| `./tools/defold coop-smoke` | **PASS** (CO-OP wird im Hauptmenü gewählt) |
| `./tools/defold assists-smoke` | **PASS** (der Assists-Screen hat einen Hover-Zweig bekommen) |
| `./tools/defold menu-entry-smoke --sizes 1280x800` | **PASS**, 33 Erwartungen, 0 FAIL, 0 NOT RUN (der Fall `series` brauchte einen zweiten Versuch). Alle drei Größen: Lauf der Fälle von Hand, 99/99 (B4) |
| Semgrep (`tools/validation/security.yml`) | **PASS**: 3 Regeln, 20 Dateien (alle geänderten Lua-, Script-, Python-Dateien des Pakets), 0 Funde |
| `./tools/defold smoke` | **PASS** vor dem Folgeauftrag (`RUNTIME PASS: five drivers, Bullet ground/ramp queries, three valid laps`); der Folgeauftrag berührt Rennen, Physik und Rendering nicht, der Lauf wurde nicht wiederholt |
| `./tools/defold settings-smoke` | **FAIL, vorbestehend und nicht von diesem Paket**: `RuntimeError: Preference did not apply: Return` in `settings_probe.py` Zeile 61 (Einstellungen › Steuerung, Umbelegen der Gas-Taste). Dieselbe Probe scheitert **identisch auf dem unveränderten Stand** (`build/menu-pkg04-before-frozen`, UI von `7070390`); Ursache nicht untersucht (Hauptmenü, Hover und QUIT-Frage sind in Einstellungen nicht beteiligt) |
| Nicht ausgeführt (nicht berührt): `settings-gamepad-smoke`, `menu-finish-smoke`, `hud-shots`, `pit-shots`, `layout-shots` über alle Fälle | `NOT RUN` |

## B5. Bilder (`screenshots/package-04/`, links vorher, rechts nachher)

Je Fall drei Größen (außer `pause-hover` und `assists-hover`, die nur bei 1280 × 800 vorher und nachher gemessen wurden, und `menu-quit-question`, die es nur nachher gibt): 1280 × 800, 1280 × 720, 1920 × 1080 (die Größe, die auf dem Entwicklerrechner als Desktop-Fenster vorkommt; der Bildschirm selbst ist 2560 × 1600). Aufnahmen aus dem verschachtelten Display, Zeiger unsichtbar (Xvfb/Xwayland zeichnet ihn nicht ins Bild).

| Datei (`<Fall>__<Größe>__compare.jpg`) | zeigt | Erwartung |
|---|---|---|
| `menu-fresh` | Hauptmenü ohne Spielstand | **unverändert** (Optik gleich, Pixel für Pixel vergleichbar) |
| `menu-hover` | Zeiger über CO-OP (Zeile 4) | vorher Fokus bleibt auf QUICK RACE; nachher hat CO-OP den Fokus (Balken, hellere Fläche) |
| `menu-series` | fortsetzbare laufende Serie | **unverändert**: CONTINUE CHAMPIONSHIP zuerst, vorfokussiert, primär |
| `pause-hover` | Zeiger über TRACK SELECT im Pausenmenü | vorher Fokus bleibt auf RESUME; nachher hat TRACK SELECT den Fokus |
| `assists-hover` | Zeiger über TRACK GUIDANCE in Driving Assists | vorher Fokus bleibt auf der ersten Zeile; nachher auf TRACK GUIDANCE |
| `menu-quit-question` | Enter auf QUIT (nur nachher) | die Karte `QUIT RIFF RACERS?` mit STAY (fokussiert) und YES, QUIT; vorher beendete dieses Enter das Spiel |
| `menu-series-unresumable` | Serie, deren Fahrer nicht mehr im Kader ist | vorher CONTINUE zuerst (führt ins tote Menü); nachher beginnt die Liste mit QUICK RACE |
| `menu-after-refused-continue` | Enter auf ein abgelehntes CONTINUE | vorher **leerer Bildschirm** (Menü ausgeblendet, keine Eingabe mehr); nachher Menü zurück mit Banner „WARNING / CANNOT CONTINUE / Saving unavailable. Retry before continuing.“ (die Ursachen unterscheiden sich, das Ereignis ist dasselbe: Enter auf eine abgelehnte Fortsetzung) |

Weitere Einzelbilder, nicht in den Blättern: `build/evidence/menu-entry-after/after__1280x800__roster__hub-after-confirm.png` (der Hub erklärt die Ablehnung: „This series requires its original driver roster. Start a new championship.“, NEW CHAMPIONSHIP ist erreichbar).
Die Roh-Aufnahmen liegen unter `build/evidence/menu-entry-{before,after}/` (gitignoriert, 88 MB; die ausgewählten stehen als Blätter im Repository). Die eingefrorenen Archive samt Engine (je 181 MB) liegen unter `build/menu-pkg04-before-frozen/` und `build/menu-pkg04-after5-frozen/`.

## B6. Offene Risiken und Entscheidungen

Genehmigungspflichtige Diffs: **keine.** `game.project` (SHA-256 `ce8129984f02d4da…`), `game/main` (inkl. `controls.input_binding`), App-Manifest, `game/core`, `game/render`, `game/worlds`, `game/content`, `assets`,
`game/app/championship_flow.lua`, `preferences.lua`, `flow.lua`, `state.lua`: unverändert (`git diff 7070390 --` über diese Pfade ist leer).

| ID | Status | Risiko / Entscheidung |
|---|---|---|
| R-01 | `ERLEDIGT` (Folgeauftrag „fix das“) | **QUIT beendete das Spiel ohne Rückfrage**, mit einmal Hoch (Umlauf) und Enter, per Hover und Enter. Jetzt fragt QUIT zuerst (M-05), STAY ist vorfokussiert; ein verirrtes Enter, ein driftender Zeiger oder der Umlauf beenden das Spiel nicht mehr. Die Vorgabe „keine neuen Pflichtdialoge“ galt für das Paket; der Auftraggeber hat die Rückfrage für diese eine Stelle ausdrücklich verlangt. Kehrseite, gewollt: ein absichtliches Beenden kostet vier statt zwei Eingaben |
| R-02 | `TEILWEISE ERLEDIGT` | Hover-Fokus gibt es jetzt im **Hauptmenü, im Pausenmenü (mit Dialog) und in Driving Assists** (M-06). Bewusst ohne Hover bleiben die Screens, deren Fokus etwas auslöst (3D-Bühne, Fahrerwechsel, Stufe, Scrollen, Kategorie) oder nichts anzufokussieren hat; die Gründe stehen in `common/hover.lua`. Wer sie will, nimmt sie über einen Eintrag in `hover.SCREENS` plus `name=="hover"` im Screen auf und misst mit einem Fall wie `hover-pause` |
| R-03 | `INFO` | Hover-Fokus hat die bekannte Kehrseite: eine Hand, die die Maus streift, verschiebt den Fokus; ein danach gedrücktes Enter wählt die neue Zeile. Der Fokus ist sichtbar (Balken, Fläche). Keine Bewegungsschwelle eingebaut (jede Bewegung zählt); gemessen: sechs gestörte Probenläufe (B4). Der schlimmste Fall (Enter auf das fokussierte QUIT) ist mit R-01 entschärft: er öffnet nur noch die Frage |
| R-04 | `INFO` | Die Rückkehr nach einem abgelehnten Befehl wartet **1,5 s**, wenn der Ablauf keine Meldung hinterlässt. Jeder heutige Menübefehl wechselt den Zustand im selben Frame (gemessen 0,224 s einschließlich 230 ms Austritt); sollte ein künftiger Befehl länger brauchen, erschiene das Menü kurz wieder, bevor er greift |
| R-05 | `INFO` | `model.resumable` spiegelt die drei vorhersagbaren Ablehnungen von `continue()`; ein **fehlschlagendes Speichern** lässt sich nicht vorhersagen und wird durch die Rückkehr mit Banner behandelt. Kommt in `continue()` eine neue Ablehnung hinzu, deckt der Abgleichtest sie erst ab, wenn ein Fall dafür ergänzt ist |
| R-06 | `INFO` | Beschädigte Seriendaten (`championships.recovery`) zeigt das Hauptmenü weiterhin nicht an (unverändert, Speicherlogik tabu) |
| R-07 | `INFO` | MY RACING CAREER ist eine Rekord- und Trophäenübersicht mit Einstieg in die Meisterschaft, kein eigener Modus; der Name könnte einen Modus versprechen. Benennung ist eine Inhaltsentscheidung, **nicht geändert** |
| R-08 | `NOT TESTED` | echtes Gamepad (Familien, zwei Pads), Touch, Steam Deck/Gamescope, Windows/macOS, reines Wayland ohne Xwayland; REDUCED MOTION nur als Zeitmessung und Bildfolge, nicht als Sichtprüfung durch den Auftraggeber |
| R-09 | `ERLEDIGT` (Folgeauftrag) | `README.md` und `12-rollback.md` nannten Paket 03 „lokal, nicht gemergt“; `main` enthält die Commits (`main` = `origin/main` @ `7070390`, mit `git rev-parse` geprüft). Beide Stellen sind berichtigt (M-07) |

## B7. Reproduzieren

```sh
python3 tools/validation/run_lua.py tests/ui_main_menu.lua          # reine Regeln, ohne Engine (UI MAIN MENU 79)
./tools/defold menu-entry-smoke --sizes 1280x800,1280x720,1920x1080  # native Probe + Urteil (33 Erwartungen je Größe)
# Vorher/Nachher von Hand, eingefrorene Archive: RIFF_PROJECT_FILE=<archiv>/game.projectc, dann
python3 tools/validation/menu_entry_probe.py <dmengine> 1280x800 <fall> <tag>     # Fälle: fresh series roster tracks savefail timing path-quick path-champ shots shots-series
python3 tools/validation/menu_entry_check.py --compare <dir vorher> <dir nachher> 1280x800
```

Die Probe läuft in einem verschachtelten X-Display (`xvfb-run` oder die Ersatzkopie `build/scratch/bin/xvfb-run`); das Fenster ist auf dem Desktop **sichtbar** und ein Zeiger darüber stört die Messung (B4). Fälle `series`, `roster`, `tracks`, `savefail` und `timing-reduced` nutzen die
Probe-Schalter `racing.menu_series=valid|roster|tracks`, `racing.menu_savefail=1`, `racing.menu_reduced=1` (nur Entwicklungsbuilds mit `racing.menu_probe=1`).

## B8. Folgeauftrag „fix das“ (2026-11-14): was an den offenen Punkten des Abschlussberichts geändert wurde

| Punkt des Berichts | Maßnahme | Ergebnis |
|---|---|---|
| QUIT ohne Rückfrage | Rückfrage mit der Karte des Pausenmenüs, STAY vorfokussiert (M-05) | **ERLEDIGT**, `quit`-Fall: Enter öffnet nur die Frage, nur YES beendet |
| Hover nur im Hauptmenü | Pause und Driving Assists aufgenommen, die übrigen Screens mit Begründung ausgeschlossen (M-06, `common/hover.lua`) | **TEILWEISE ERLEDIGT**, `hover-*`-Fälle vorher/nachher |
| Störung der Probe durch einen echten Zeiger | **nicht vollständig behebbar**: Die Probe läuft in einem verschachtelten X-Display, das auf dem Desktop sichtbar ist; ein echter Zeiger darüber lässt sich nur mit einem unsichtbaren Display ausschließen (`Xvfb`/`Xephyr` sind auf dieser Maschine nicht installiert, und es wurde nichts installiert). Behoben ist, was **in der Hand der Probe und des Spiels** liegt: (1) ein verirrtes Enter kann die Engine nicht mehr über QUIT beenden (die häufigste Folge, M-05); (2) die Probe parkt den Zeiger, setzt den Fokus vor jedem Enter zurück, benennt gestörte Zyklen und der Smoke-Befehl wiederholt einen Fall bis zu dreimal | **TEILWEISE ERLEDIGT**; der vollständige Lauf danach (99 Erwartungen, drei Größen) blieb ungestört |
| veraltete Frames | jeder Screenshot der Probe wird jetzt wiederholt, solange er byteweise gleich dem vorigen der Läufe ist (`shot`, Tatsache `stale_<name>`); Prüfung der Bildsätze: **0** doppelte Bilder unter 42 Nachher-Aufnahmen, Vorher-Bilder: drei Paare Hover = Menü, **gewollt** (ohne Hover-Fokus ändert sich nichts) | **ERLEDIGT** |
| README Paket 03 | berichtigt (M-07) | **ERLEDIGT** |


---

# Teil C — Paket 05: Fahrerwahl und vorhandene Kart-Vorschau

Stand: 2026-11-14, Branch `ui-ux-sprint-2-package-05-driver-select` (Ausgangspunkt `main @ 7c62d59`). Auftrag: alle zwölf Fahrer schnell, charakterstark und korrekt mit ihren vorhandenen Karts zeigen; nur dieses Paket.
Belegklassen: **RAN** = in der laufenden Engine gemessen (`tools/validation/driver_select_probe.py`, Rohdaten in `artifacts/driver-select/`), **UNIT** = reiner Lua-Test, **CODE** = aus dem Quelltext gelesen.
Messaufbau: je Fall ein eigener Engine-Lauf mit Wegwerf-Profil im verschachtelten X-Display (Tastatur und Zeiger über XTest, Pad über uinput, nie auf dem Desktop). Vorher = `build/driver-pkg05-before-frozen`
(UI von `7c62d59` plus **nur** Protokollzeilen, kein anderes Verhalten), Nachher = `build/driver-pkg05-after-frozen` (Endstand des Codes). Die Fenstergröße setzt `racing.menu_window`.

## C1. Befund vor der Änderung

### C1.1 Was die Fahrerwahl wirklich ist (CODE, UNIT)

| Punkt | Befund |
|---|---|
| Datenquelle | `game/content/racers.json` → `core/racers/definitions` → `championship/rules.grid()` → `championship/hub_model.drivers` → `championship/driver_info.info(id)` (Name, Nummer, Titel, Genre, Kart, Stil, Farbe) |
| Reihenfolge | die Rosternummer 1–12 (`roster_index`), im 4×3-Raster; der Test `tests/ui_driver_select.lua` prüft Karte = Rosternummer |
| Wo | **nur in der Meisterschaft** (Hub → Fahrerkarte → `CHAMPIONSHIP_SETUP`, Schritt `driver`). Quick Race und Co-op haben keine Fahrerwahl (Entscheidung aus `docs/ui-rework-2-0.md`, unverändert) |
| Kart | **jeder Fahrer hat genau sein festes Kart** (`fixed_kart`, 12 verschiedene). Eine eigenständige Kartwahl, Tuning oder Kart-Menü gibt es nicht: **`NOT IMPLEMENTED`**, es wurde nichts erfunden und die Vorschau blieb, wie sie ist. Der reservierte Zustand `KART_SELECT` wird nie betreten |
| Vorschau | `presentation/show.collection` (ein Proxy für Hub, Fahrerwahl, Podium, Finale) mit `select_scene.lua`: das gewählte Rig (`driver_preview.lua`, eigener Idle-Clip), das feste Kart (`kart_preview.lua`, aus `kart_catalog.lua`), Lichter in der Fahrerfarbe. Der Fokus **wählt sofort** (`champ_driver:<id>`), A bestätigt (`champ_driver_pick`), B bricht ab (`champ_driver_cancel`, der vorherige Fahrer kommt zurück) |
| Lebenszyklus | Rig: `factory.create` beim Wechsel, das alte Rig schrumpft in 0,16 s und wird gelöscht; Kart: sofort gelöscht, neues wächst in 0,35 s; `scene.script` baut die Szene bei jedem Bildschirmwechsel neu auf (`reset`/`clear`) |
| Platzhalter | keiner erreichbar: alle zwölf haben Rig und Kart (`concept.lua` ist leer; die Standee-Knoten und der Text `(placeholder)` sind toter Pfad, `INFO`) |

### C1.2 Gemessene Fehler auf dem unveränderten Stand (RAN)

| ID | Befund | Messung vorher (1280×720, Quelle `before/`) |
|---|---|---|
| D-01 | **Alle zwölf Karts werden vom rechten Bildrand abgeschnitten** (die Rechtfertigung in `docs/ui-rework-2-0.md` „the kart is no longer cut by the frame edge“ gilt für den heutigen Kartsatz nicht mehr) | Rand rechts −16 … −73 px (Mika −42, Leo −73, Zoe −59); Bild bestätigt (`all-12-drivers`, Vorher/Nachher-Blätter) |
| D-02 | **Bei gehaltener Richtungstaste häufen sich die Rigs**: `set_driver` setzte den Austritts-Zeitgeber **aller** vorhandenen Rigs bei jedem Wechsel (alle 0,1 s) auf 0,16 s zurück; keines wurde je gelöscht, alle bekamen wieder fast volle Größe und standen übereinander | Rigs gleichzeitig: 2, 2, 3, 4 … **12** (Tastatur und D-Pad) |
| D-03 | **Die Kamera springt bei jedem Fahrerwechsel**, weil Abstand und Zielhöhe an der Fahrerhöhe hängen (1,68 … 2,26 m) | erster Frame: 33,5 / 7,5 / 35,9 / 9,3 px auf der 720er-Fläche, ganzer Weg im ersten Frame |
| D-04 | **Ein Kart bleibt in der Szene zurück**: `clear()` löscht Rigs und Bühne, aber nie das Kart des Hubs/der Fahrerwahl. Beim Wechsel Hub → „WATCH THE FINALE“ (derselbe 3D-Proxy) steht es vor dem Podium | `SHOW_RESET … karts_live=1` im Finale; Bild `finale-from-hub__…__compare.jpg`. Der Weg Hub → Tabelle → Hub ist **kein** Leck (die Tabelle lädt den Proxy neu; `karts_live=0`, Kontrollfall `leak`) |
| D-05 | **Mit der Maus gibt es keinen Weg zurück**: B/Esc bricht ab, aber es gibt keine Schaltfläche; wer nur die Maus nutzt, kann nur einen Fahrer wählen | Fall `mouse` M04: kein BACK-Knoten (`SHELL_CHAMP_ACTIONS` endet mit `champ_driver_pick`) |
| D-06 | **Titel, Genre, Kart und Stil liegen auf der Bühne**; der goldene Heiligenschein und die Spots laufen hinter dem Text | schlechtestes lokales Kontrastverhältnis über die zwölf Bilder: Genre **1,74**, Kart **2,51**, Stil 7,64 |

Ohne Befund und deshalb nicht angefasst (PASS vorher): Name, Rosternummer, Titel, Genre, Stil und Kart aller zwölf Fahrer stimmen mit `racers.json` überein (B01–B12), jeder hat sein eigenes Rig **und** sein eigenes Kart auf der Bühne (B13),
kein Dialog und kein Bildschirmwechsel beim Durchschalten (B15), halten schaltet mehrfach (F01), Bildschirm und Bühne bleiben beim schnellen Wechsel einig (F02), höchstens ein Kart (F03), **Skriptzeit je Wechsel unter 1 ms** (F05: keine Ladepause im Skript),
Zurück stellt den vorherigen Fahrer wieder her (R01), der Wiedereintritt fokussiert dessen Karte (R02), vier Öffnen/Abbrechen-Zyklen ohne Engine-Fehler (R03), Wählen und Rennstart mit dem gewählten Fahrer (P01/P02), Maus: erster Klick zeigt, zweiter wählt (M01–M03), Pad: Wechsel, Halten, B, Wiedereintritt, A (D01, D03–D05).

## C2. Änderungen

| ID | Änderung | Dateien |
|---|---|---|
| D-01 | **Das Kart wird je Kart in den Rahmen gesetzt.** `kart_preview.bounds` liest die Modellgrenzen des Karts von der Engine (`model.get_aabb` des Karosseriemodells) plus Radstände; die reine Funktion `select_view.fit` berechnet aus Kamera, Drehung und Position, wie weit das Kart nach links muss, damit seine rechte Kante auf `KART_LIMIT = 1280 − 56` px liegt (24 px Rand plus Platz für das langsame Kamera- und Kartschwanken). Die Verschiebung gilt nur in der Fahrerwahl (`× (1 − blend)`); der Hub behält die Position. Kann die Engine die Grenzen nicht nennen (`pcall`), bleibt es bei der alten Position | `presentation/{kart_preview,select_view,select_scene}.lua` |
| D-02 | **Höchstens zwei Rigs**: `select_view.retire` löscht ein Rig, das schon austritt, sofort und lässt nur das Rig auf der Bühne austreten; der Zeitgeber wird nie zurückgesetzt | `presentation/{select_view,select_scene}.lua` |
| D-03 | **Die Kamera folgt der Fahrerhöhe weich** (`select_view.ease`, Zeitkonstante 0,12 s) statt zu springen; das Kart wächst in 0,22 s statt 0,35 s (kürzer sichtbar leer beim schnellen Durchschalten) | `presentation/{select_view,select_scene}.lua` |
| D-04 | **`clear()` löscht auch das Kart der Szene**; Bühne und Finale teilen sich den Proxy, also muss die Szene ihr Kart selbst wegräumen | `presentation/scene.script` |
| D-05 | **BACK-Schaltfläche** unter dem Raster (14. Fokusknoten, Befehl `champ_driver_cancel`, derselbe Weg wie B/Esc). Ihr Text nennt den Fahrer, der behalten wird, solange ein anderer auf der Bühne steht (`BACK  /  KEEP MIKA BLAZE`), sonst `BACK`: das macht den Auswahlzustand eindeutig. Fokusgraph: letzte Rasterzeile ↓ / erste ↑ → BACK (linke Hälfte) oder SELECT (rechte Hälfte), SELECT ← BACK, BACK → SELECT, ↑ von beiden zurück zur Karte des Fahrers auf der Bühne. Die Hilfeleiste sagt `ESC / B  BACK` (wie im Hub) statt `CANCEL` | `championship/{driver_select,hub_model}.lua` |
| D-06 | **Dunkle Platte hinter Titel, Genre, Kart und Stil** (80 % Deckung, Streifen in der Fahrerfarbe), im Stil der Hub-Karte; die Bühne dahinter bleibt sichtbar. Platz: oberhalb des Kopfs der Figur, keine Überdeckung des Rigs | `championship/driver_select.lua` |
| – | Messwerkzeug: Probe, Pixelauswertung, Smoke-Befehl `driver-select-smoke`, Protokollzeilen (`SHOW_KART`, `SHOW_SWITCH`, `SHOW_CAM_JUMP`, `SHOW_KART_FRAME`, `SHOW_RESET`, `SHELL_DRIVER_SELECT`; nur mit `racing.menu_probe=1`) | `tools/validation/driver_select_{probe,check}.py`, `tools/defold`, `presentation/*`, `championship/driver_select.lua` |
| – | Tests: `tests/ui_driver_select.lua` (111. Lua-Modul), `tests/championship_setup.lua` für den 14-Knoten-Graphen angepasst, Modulzähler in `tests/test_validate_suite.py` 110 → 111 | `tests/`, `tools/validation/lua_modules.py` |

Nicht geändert: `game.project`, `game/main` (Eingabebelegung), `game/core` (Fahrphysik, KI, Meisterschaft, Speicher), App-Manifeste, Assets (`git diff 7c62d59 --` über `game.project game/main game/core game/render game/content assets` ist leer), die Werte der Fahrer und Karts,
die Rigs, Karts und Bühnenmodelle. Kein neues Blender-Asset, keine neue Funktion (keine Kartwahl, kein Tuning, kein Hover-Wechsel der Vorschau).

## C3. Bilder (`screenshots/package-05/`, links vorher, rechts nachher)

| Bild | zeigt |
|---|---|
| `driver-09-leo_cruz__1280x720__compare.jpg`, `driver-06-zoe_volt__…`, `driver-02-kira_pulse__…`, `driver-11-valen_koa__…` | 1280×720: das breiteste Kart (Leo, −73 px), Zoe (−59), die größte Figur (Kira, 2,26 m) und das längste Kart (Valen, 3,48 m): vorher am rechten Rand abgeschnitten, nachher ganz im Bild; BACK-Schaltfläche, Platte hinter dem Text |
| `driver-01-mika_blaze__1280x800__compare.jpg`, `driver-08-luca_moretti__…`, `driver-05-rhythm_kaur__…` | 1280×800 (Letterbox über und unter der 16:9-Fläche) |
| `driver-06-zoe_volt__1920x1080__compare.jpg`, `driver-09-leo_cruz__…`, `driver-12-imani_reed__…` | 1920×1080 (auf 66 % verkleinert) |
| `all-12-drivers__1280x720__after.jpg` | alle zwölf Fahrer nach der Änderung, 4 × 3 |
| `finale-from-hub__1280x720__compare.jpg` | D-04: Hub → WATCH THE FINALE; vorher steht das grüne Neo-Soul-Kart vor dem dritten Podiumsplatz, nachher nicht |
| `hub-after-pick__1280x720__compare.jpg` | der Hub nach dem Wählen ist **unverändert** (das Kart steht dort an der alten Stelle) |

Alle Bilder sind echte Aufnahmen des verschachtelten Fensters (jede Aufnahme wird wiederholt, bis sie nicht byteweise der vorigen gleicht). Die Rohbilder liegen unter `build/evidence/driver-select/` (gitignoriert).

## C4. Testergebnisse

Statuswörter: `PASS`, `FAIL`, `PARTIAL`, `BLOCKED`, `NOT TESTED`. Messbasis: `artifacts/driver-select/*.json` (je Fall: alle Prüfungen mit den beobachteten Werten, die Rohmesswerte je Fahrer), Auswertung `tools/validation/driver_select_check.py compare`.

### C4.1 Prüfungen je Lauf (vorher → nachher)

| Größe | Fall | Stand | PASS | FAIL | N/A |
|---|---|---|---:|---:|---:|
| 1280x720 | browse | before | 24 | 3 | 0 |
| 1280x720 | browse | after | 29 | 0 | 0 |
| 1280x720 | mouse | before | 4 | 1 | 0 |
| 1280x720 | mouse | after | 5 | 0 | 0 |
| 1280x720 | pad | before | 5 | 1 | 0 |
| 1280x720 | pad | after | 6 | 0 | 0 |
| 1280x720 | leak | before | 2 | 0 | 0 |
| 1280x720 | leak | after | 2 | 0 | 0 |
| 1280x720 | finale | before | 1 | 1 | 0 |
| 1280x720 | finale | after | 2 | 0 | 0 |
| 1280x800 | browse | before | 24 | 4 | 1 |
| 1280x800 | browse | after | 29 | 0 | 0 |
| 1280x800 | mouse | after | 5 | 0 | 0 |
| 1920x1080 | browse | before | 24 | 4 | 1 |
| 1920x1080 | browse | after | 29 | 0 | 0 |
| 1920x1080 | mouse | after | 5 | 0 | 0 |
| 1280x720 | browse (REDUCED MOTION) | after | 29 | 0 | 0 |

Vorher fehlt je Lauf nur, was der Befund beschreibt: `browse` B14 (Kart im Rahmen), F04 (Rigs), F06 (Kamera) und ab den größeren Läufen B16 (BACK vorhanden; B17 `N/A`, weil es noch keine Schaltfläche gab); `mouse` M04 (BACK); `pad` D02 (Rigs); `finale` L02 (Kart im Finale).
Der Kontrollfall `leak` (Hub → Tabelle → Hub) war vorher und nachher grün: dieser Weg lädt den Proxy neu und kann nichts zurücklassen.
Im ersten Lauf der Maus-Probe auf dem neuen Stand ging ein zweiter Klick ohne Treffer verloren (ein Lauf von drei, auf dem verschachtelten Display; zwei Wiederholungen und der gesamte spätere Sweep ohne Auffälligkeit). Die Probe wiederholt seither einen Klick ohne Fokusfolge einmal und schreibt `click_retries`; im ausgewerteten Sweep: **0 Wiederholungen**. Ursache nicht geklärt.

### C4.2 Kart im Rahmen: Rand rechts in Canvas-Pixeln (1280×720-Fläche; negativ = abgeschnitten)

Gemessen auf der Fläche, nachdem das Kart seine Größe erreicht hat. Der Rand enthält das langsame Kamera-Schwanken (±0,15 m, ±0,08 rad Kart); die Streuung zwischen Größen ist dieses Schwanken, nicht die Größe. Vorgabe der Probe: Rand ≥ 24 px (B14).

| Fahrer | 1280x720 vorher | 1280x720 nachher | 1280x800 vorher | 1280x800 nachher | 1920x1080 vorher | 1920x1080 nachher |
|---|---:|---:|---:|---:|---:|---:|
| mika_blaze | -42 | 63 | -42 | 63 | -42 | 63 |
| kira_pulse | -51 | 42 | -50 | 42 | -50 | 42 |
| tex_rivers | -18 | 73 | -18 | 73 | -18 | 73 |
| nia_solara | -25 | 38 | -61 | 60 | -19 | 57 |
| rhythm_kaur | -36 | 71 | -26 | 47 | -59 | 51 |
| zoe_volt | -59 | 66 | -63 | 66 | -54 | 60 |
| jax_monroe | -46 | 51 | -49 | 51 | -52 | 50 |
| luca_moretti | -16 | 75 | -32 | 60 | -33 | 34 |
| leo_cruz | -73 | 33 | -43 | 48 | -41 | 42 |
| sage_chen | -34 | 53 | -64 | 72 | -72 | 61 |
| valen_koa | -51 | 50 | -31 | 78 | -12 | 54 |
| imani_reed | -35 | 61 | -12 | 46 | -58 | 60 |

### C4.3 Gehaltene Richtungstaste (1,4 s, 12 Fahrerwechsel)

Skriptzeit je Wechsel ist die CPU-Zeit von `set_driver` (`os.clock`); sie sagt **nichts** über GPU- oder Ladezeiten der Engine (nicht gemessen, `NOT TESTED`).

| Größe | Stand | Fahrerwechsel | Rigs gleichzeitig (max) | Karts (max) | Skript-ms je Wechsel (max) | Kamera: 1. Frame in px (max) | Anteil des Weges im 1. Frame (max) |
|---|---|---:|---:|---:|---:|---:|---:|
| 1280x720 | before | 12 | 12 | 1 | 0.61 | 35.9 | 1.00 (Schnitt) |
| 1280x720 | after | 12 | 2 | 1 | 0.77 | 2.1 | 0.06 |
| 1280x800 | before | 12 | 12 | 1 | 0.47 | 35.9 | 1.00 |
| 1280x800 | after | 12 | 2 | 1 | 0.95 | 1.9 | 0.06 |
| 1920x1080 | before | 12 | 12 | 1 | 0.5 | 35.9 | 1.00 |
| 1920x1080 | after | 12 | 2 | 1 | 0.59 | 1.9 | 0.05 |

REDUCED MOTION (1280×720, nachher): 29 PASS, Rigs max 2, Karts max 1, Kamera 2,0 px im ersten Frame (Anteil 0,06). Die weiche Kamera bleibt auch dort (eine kurze Kamerafahrt von höchstens 36 px über 0,12 s; sie ersetzt einen Schnitt).

### C4.4 Lesbarkeit der Detailzeilen (schlechtestes WCAG-Verhältnis über die zwölf Bilder je Größe)

Maßstab: Textfarbe gegen die 98. Perzentile der Leuchtdichte der Pixel hinter dem Text (zwei Pixel um jeden Textpixel ausgenommen, damit die Kantenglättung nichts vortäuscht). Das ist die ungünstigste Stelle hinter dem Text, nicht der Mittelwert. AA-Schwelle für normalen Text: 4,5.
Der Titel (Gold) ist nicht in der Tabelle, weil Gold auf dem goldenen Ring pixelgleich ist; er hat dieselbe Platte.

| Größe | Stand | Genre | Kart | Stil |
|---|---|---:|---:|---:|
| 1280x720 | before | 1.74 | 2.51 | 7.64 |
| 1280x720 | after | 7.5 | 13.82 | 11.56 |
| 1280x800 | before | 1.12 | 1.76 | 6.38 |
| 1280x800 | after | 6.84 | 12.72 | 11.4 |
| 1920x1080 | before | 1.77 | 2.51 | 7.08 |
| 1920x1080 | after | 7.42 | 13.81 | 11.56 |

### C4.5 Weitere Prüfungen

| Prüfung | Ergebnis |
|---|---|
| `tests/ui_driver_select.lua` (zwölf Fahrer aus je einer Quelle: Name/Nummer/Kart/Titel/Genre/Stil/Rig/Portrait/Farbe; Fokusgraph mit 14 Knoten, alle erreichbar; `fit`, `ease`, `retire`; Quelltext von `clear()` und BACK) | **PASS**, 327 Prüfungen (111. Lua-Modul) |
| `tests/championship_setup.lua` (Raster, 14 Knoten) | **PASS**, 79 |
| Wahl und Start für **jeden** der zwölf Fahrer (`commit-<id>`: Karte → Enter → Serie starten; `SHELL_RACE_CONTEXT` nennt genau diesen Fahrer, `championship=true`) | siehe C4.6 |
| Pad: D-Pad, gehaltenes D-Pad, B, Wiedereintritt, A (virtuelles Linux-Pad, echter Joystick-Treiber) | **PASS** 6/6 |
| Maus: erster Klick zeigt, zweiter wählt, SELECT, **BACK** (drei Größen) | **PASS** 5/5 je Größe |
| Physisches Gamepad, zweites Pad, Touch, Steam Deck/Gamescope (ohne Preset), Windows/macOS, native 2560×1600 | **NOT TESTED** |
| Regression (`validate`, `build`, `smoke`, `input-smoke`, `championship-ui-smoke`, `focus-gamepad-smoke`, Semgrep) | siehe C4.7 |

### C4.6 Wahl und Start für jeden der zwölf Fahrer (1280×720, nachher, `commit-<id>`)

Je Fahrer ein eigener Engine-Lauf: Hauptmenü → World Championship → Fahrerkarte → Karte des Fahrers fokussieren → Enter (wählt) → Hub → START CHAMPIONSHIP → das Rennen trägt genau diesen Fahrer. Vorher wurde derselbe Weg nur für Kira Pulse gemessen (P02 PASS); die übrigen elf sind **neu** und nur auf dem Endstand gemessen
(ein Vergleichslauf auf dem Vorher-Stand für alle zwölf wurde nicht gemacht).

| # | gewählt (Karte → Enter) | `SHELL_RACE_CONTEXT` beim Serienstart | Prüfungen |
|---:|---|---|---|
| 1 | `mika_blaze` | `mode=solo championship=true driver=mika_blaze difficulty=headliner` | PASS, PASS |
| 2 | `kira_pulse` | `mode=solo championship=true driver=kira_pulse difficulty=headliner` | PASS, PASS |
| 3 | `tex_rivers` | `mode=solo championship=true driver=tex_rivers difficulty=headliner` | PASS, PASS |
| 4 | `nia_solara` | `mode=solo championship=true driver=nia_solara difficulty=headliner` | PASS, PASS |
| 5 | `rhythm_kaur` | `mode=solo championship=true driver=rhythm_kaur difficulty=headliner` | PASS, PASS |
| 6 | `zoe_volt` | `mode=solo championship=true driver=zoe_volt difficulty=headliner` | PASS, PASS |
| 7 | `jax_monroe` | `mode=solo championship=true driver=jax_monroe difficulty=headliner` | PASS, PASS |
| 8 | `luca_moretti` | `mode=solo championship=true driver=luca_moretti difficulty=headliner` | PASS, PASS |
| 9 | `leo_cruz` | `mode=solo championship=true driver=leo_cruz difficulty=headliner` | PASS, PASS |
| 10 | `sage_chen` | `mode=solo championship=true driver=sage_chen difficulty=headliner` | PASS, PASS |
| 11 | `valen_koa` | `mode=solo championship=true driver=valen_koa difficulty=headliner` | PASS, PASS |
| 12 | `imani_reed` | `mode=solo championship=true driver=imani_reed difficulty=headliner` | PASS, PASS |

### C4.7 Regression am Endstand (Code unverändert seit den Messläufen oben)

| Prüfung | Ergebnis |
|---|---|
| `./tools/validate` (voll, `nice -n 10`) | **PASS**, Exit 0, 364 s: `LUA SUITE PASS: 119 modules in 344 s`, darunter `UI DRIVER SELECT 327`; `VALIDATION PASS: track, licenses, source hashes, 472 Lua files, world config and gameplay`; `Ran 404 tests … OK` (Modulzähler 111) |
| `./tools/validate --quick` vor den Messläufen | **PASS**, 39 s |
| `./tools/defold build` | **PASS** |
| `./tools/defold smoke` | **PASS** (`RUNTIME PASS: five drivers, Bullet ground/ramp queries, three valid laps`) |
| `./tools/defold input-smoke` | **PASS** (Tastatur, Drift, Pause/Fortsetzen, Neustart) |
| `./tools/defold focus-gamepad-smoke` | **PASS**, 39 Fälle, 0 gescheitert |
| `./tools/defold championship-ui-smoke` Tastatur 1280×720 und virtuelles Pad 1280×800 (Hub → Fahrerwahl → Kira → Hub → fünf Stufen → Start → Quick Race → Fortsetzen → Tabelle → Karriere → Neustart-Abbruch) | **PASS** beide, im **zweiten** Anlauf: die ersten beiden Läufe der Kette (13:44 und 13:47) scheiterten **beide im Hauptmenü** vor der Fahrerwahl (ein Tastendruck bewegte den Fokus von Zeile 1 auf 3). Das Journal zeigt `kscreenlocker_greet` ab **13:43:22**: bei gesperrtem Bildschirm laufen die verschachtelten Fenster mit 1 Bild/s und eine Taste wiederholt (Messfalle, siehe Paket 02/03). Dieselbe Probe auf dem Vorher-Stand und auf dem eingefrorenen Nachher-Archiv bestand bei eingeschaltetem Display; die Wiederholung über den Befehl ebenfalls. Kein Fehler des Codes, aber auch **kein** belegter Beweis der Ursache (nur Zeitgleichheit) |
| `./tools/defold driver-select-smoke --sizes 1280x800,1280x720` | **PASS** (browse und mouse je Größe, pad, leak, finale bei 1280×800; im vollständigen Lauf kein Wiederholungsversuch ausgewiesen) |
| `./tools/defold show-input --device keyboard` (Finale, Karriere, Ergebnis-Fortsetzung) | **PASS** |
| Semgrep (`tools/validation/security.yml`) auf den 13 geänderten Dateien | **PASS**: 0 Funde, 0 Fehler |
| `git diff 7c62d59 -- game.project game/main game/core game/render game/content assets` | leer; `game.project` SHA-256 weiter `ce8129984f02d4da…` |
| Nicht ausgeführt (nicht berührt oder vorbestehend): `settings-smoke` (scheitert auch auf dem Vorher-Stand, F-09), `menu-smoke`, `menu-gamepad-smoke`, `coop-smoke`, `menu-entry-smoke`, `intro-lifecycle-smoke`, `show-input --device gamepad`, `show-review` | **NOT RUN** |

## C5. Offene Risiken und Entscheidungen

| ID | Status | Punkt |
|---|---|---|
| R-01 | `INFO` | **Das Einpassen hängt an `model.get_aabb`.** Liefert die Engine die Modellgrenzen nicht (ein Kart ohne lesbares Modell, eine künftige API-Änderung), fällt `fit_kart` auf Verschiebung 0 zurück, das Kart steht dann wie vorher (und kann angeschnitten sein). Das Debug-Build liefert sie für alle zwölf Karts; das Release-Build wurde in diesem Paket nicht gestartet (`NOT TESTED`) |
| R-02 | `INFO` | `KART_LIMIT` (1224 px) enthält einen festen Spielraum von etwa 30 px für das Schwanken. Wird das Schwanken stärker (`view.camera` `sway`, Kart `.08` rad), muss der Spielraum mitwachsen; der Test `ui_driver_select` hält nur fest, dass der Rand ≥ 24 px bleibt, die native Probe (B14) misst ihn |
| R-03 | `INFO` | Die langen Karts (Leo, Zoe, Valen: 3,2–3,5 m) stehen nach dem Einpassen näher an der Figur und überlappen deren Arm um bis zu etwa 25 px; die Figur steht vor dem Kart. Es wurde nichts verkleinert (die Vorgabe lautet „große Darstellung“). Alternative, falls es stört: Kartdrehung `KART.yaw` von −0,62 auf etwa −0,45 (weniger Breite, mehr Frontansicht): Gestaltungsentscheidung des Auftraggebers |
| R-04 | `INFO` | Die Platte hinter dem Text deckt einen Teil des Bühnendachs (Traversen, Heiligenschein oben) ab (80 %, 542 × 94 Einheiten). Der Kontrast ist damit 6,8 … 13,8 statt 1,1 … 2,5; wer die Bühne dort lieber offen sieht, kann die Deckung in `driver_select.lua` (`{.03,.04,.09,.8}`) senken und verliert Kontrast |
| R-05 | `INFO` | Das BACK-Etikett nennt den behaltenen Fahrer in Großbuchstaben: gemessen 240 px (Mika Blaze) bis **267 px** (Rhythm Kaur, der breiteste vorherige Fahrer aller Läufe) bei einer nutzbaren Breite von 346 (Schaltfläche 390 minus 2 × 22 Rand); Luca Moretti wurde in keinem Lauf als vorheriger Fahrer gemessen (zwölf Buchstaben statt elf, etwa 275 px zu erwarten) |
| R-06 | `INFO` | Dauer der Messung: nur Skriptzeit je Wechsel (< 1 ms). Wie viel Zeit die Engine für ein neues Rig braucht, wurde **nicht** gemessen; es gibt auch keine sichtbare Ladepause in den Bildfolgen (der Wechsel erscheint im nächsten Frame, `entry_seconds`), aber das ist kein Messwert |
| R-07 | `INFO` | Der Bestätigungston bei jedem Durchschalten (G-09) ist unverändert: ob er bei gehaltener Taste stört, wurde nicht gehört |
| R-08 | `NOT TESTED` | Physisches Gamepad (Familien, zwei Pads), Touch, Steam Deck/Gamescope, Windows/macOS, native 2560×1600, Sichtprüfung durch den Auftraggeber, Dauerlauf (mehr als vier Öffnen/Abbrechen-Zyklen und ein Rennstart je Fahrer in einer Sitzung) |
| R-09 | `INFO` | Die Probe läuft in einem sichtbaren, verschachtelten Fenster; ein echter Zeiger darüber kann Klicks stören (siehe C4.1 und Paket 04, B4). Es gab im ausgewerteten Sweep keine Störung, kein Wiederholungsversuch war nötig |

**Genehmigungspflichtige Diffs: keine** (`game.project`, App-Manifest und `game/main` unverändert).

## C6. Reproduzieren

```sh
python3 tools/validation/run_lua.py tests/ui_driver_select.lua          # reine Regeln, ohne Engine (UI DRIVER SELECT 327)
./tools/defold driver-select-smoke --sizes 1280x800,1280x720,1920x1080  # alle Fälle; browse und mouse je Größe, pad/leak/finale einmal
# Vorher/Nachher von Hand, eingefrorene Archive: RIFF_PROJECT_FILE=<archiv>/default/game.projectc, dann
python3 tools/validation/driver_select_probe.py <dmengine> 1280x720 <fall> <tag>     # Fälle: browse mouse pad leak finale commit-<id>
python3 tools/validation/driver_select_check.py compare <dir vorher> <tag vorher> <dir nachher> <tag nachher> 1280x720
python3 tools/validation/driver_select_check.py legibility <dir> <tag> 1280x720
```

Die Probe läuft in einem verschachtelten X-Display (`xvfb-run` oder die Ersatzkopie `build/scratch/bin/xvfb-run` mit dem `import`-Shim zuerst auf dem PATH); das Fenster ist auf dem Desktop **sichtbar**. `RIFF_DRIVER_STRICT=0` zeichnet jeden Fall auf, ohne zu scheitern (für Messungen auf dem Vorher-Stand),
`RIFF_MENU_REDUCED=1` schaltet REDUCED MOTION im Wegwerf-Profil an. Der Vorher-Stand ist `build/driver-pkg05-before-frozen` (UI von `7c62d59` plus nur Protokollzeilen).

---

# Teil D — Paket 06: Streckenwahl und Schwierigkeitsauswahl

Stand: 2026-11-14, Branch `ui-ux-sprint-2-package-06-track-difficulty` (Ausgangspunkt `main @ 27ee798`). Auftrag: die fünf Metal-World-Strecken und die fünf Schwierigkeitsstufen verständlich und ohne Reibung auswählbar machen; nur dieses Paket.
Belegklassen: **RAN** = in der laufenden Engine gemessen (`tools/validation/track_select_probe.py` und `layout_probe.py`, Rohdaten in `artifacts/track-select/`), **UNIT** = reiner Lua-Test, **CODE** = aus dem Quelltext gelesen.
Messaufbau wie in Paket 05: je Fall ein eigener Engine-Lauf mit Wegwerf-Profil im verschachtelten X-Display (Tastatur und Zeiger über XTest, Pad über uinput, nie auf dem Desktop), Kampagnenstände über das vorhandene Probe-Fixture `racing.menu_campaign`.
Vorher = `build/track-pkg06-before-frozen` (UI von `27ee798` plus **nur** Protokollzeilen: `SHELL_TRACK`, `SHELL_DIFFICULTY_SCREEN`, `SHELL_RACE_FORMAT`), Nachher = `build/track-pkg06-after-frozen`. Die Fenstergröße setzt `racing.menu_window`.

## D1. Befund vor der Änderung

### D1.1 Was Streckenwahl und Schwierigkeit wirklich sind (CODE, UNIT)

| Punkt | Befund |
|---|---|
| Strecken | `game/content/tracks.json` → `registry.lua` → `content/catalog`: **fünf** Metal-Strecken, Reihenfolge und Namen: 1 `iron_chorus` „Iron Chorus“, 2 `razorline_riot` „Razorline Riot“, 3 `cathedral_of_ash` **„Cathedral Circuit“**, 4 `machine_reign` „Thunderforge“, 5 `frostfire_run` „Frostfire Run“. Eine Strecke „Into the Cathedral“ gibt es **nicht**: so heißt nur der Musiktitel des Rennthemas von Strecke 3 (`w01_03_into_the_cathedral`, `docs/AUDIO_SOUNDTRACK_INTEGRATION.md`: „The requested Into the Cathedral maps to existing `cathedral_of_ash`“). Es wurde nichts umbenannt und nichts erfunden (siehe H-01) |
| Freischaltung | `core/progression/campaign.lua`: Strecke 1 ist offen, Strecke *n* öffnet, wenn *n−1* in den **Top 3** (`unlock_position`) beendet wurde; `completed` heißt Bestplatz ≤ 3 (Platz 4 und schlechter bleibt „unlocked“). Entwickler-Schalter `racing.unlock_all=1` |
| Vorschaubilder | fünf 1280×720-Bilder `assets/processed/ui/<textur>.png` im Atlas `game/ui/previews.atlas`, eines je Strecke (`iron-chorus`, `razorline-riot`, `cathedral-of-ash`, `machine-reign`, `frostfire-run`); dieselben Bilder zeigt die große Karte und die Schwierigkeitsseite |
| Schwierigkeit | `foundation/difficulties.json` → `core/race/difficulty`: Warm-Up **3**, Opening Act **5**, Headliner **7** (Standard), Encore **9**, Legendary Set **11** Runden, immer 12 Fahrer, Fans ×0,75 / 1,00 / 1,25 / 1,50 / 2,00; je Stufe ein Charakterwort `character` (FORGIVING, CASUAL, RECOMMENDED, SHARP, RELENTLESS). Deckt sich mit der verbindlichen Zuordnung des Auftrags (die Probe prüft die Daten gegen eine fest eingetragene Kopie der Zuordnung) |
| Wege | QUICK RACE → Streckenstufe (Fokus auf der vorgeschlagenen Strecke, RACE SETUP vorfokussiert) → `DIFFICULTY` (Fokus auf der gespeicherten Stufe) → START: **3 Bestätigungen** (+1 zum Überspringen des Rennintros). Links/Rechts wählt Strecke bzw. Stufe sofort (die Stufe wird dabei gespeichert), Esc/B führt je eine Seite zurück (Schwierigkeit → Streckenwahl, Streckenwahl → Hauptmenü bzw. Co-op-Auswahl). Eine Weltebene (SELECT WORLD) liegt davor, ist über CHANGE WORLD erreichbar |
| Übergabe | `launch_race` liest `state.settings.difficulty`; das Rennen bekommt die Rundenzahl des Eintrags (`difficulty.lua:28`). **Nicht angefasst** |

### D1.2 Gemessene Befunde auf dem unveränderten Stand (RAN, 1280×720, Quelle `before/`)

Kein funktionaler Fehler: Daten, Namen, Reihenfolge, Freischaltzustand, Vorschaubild, Rundenzuordnung und Rennstart sind auf dem unveränderten Stand richtig (siehe unten). Gemessen wurden **vier Darstellungsmängel**, die der Auftrag („verständlich“, „klar präsentieren“, „Zustände korrekt kennzeichnen“) trifft:

| ID | Befund | Messung vorher |
|---|---|---|
| T-01 | **Von fünf Strecken sind gleichzeitig ein Name und ein Bild zu sehen.** Die Schiene unter der Karte zeigt nur Nummer und Zustandssymbol (Rhombus, Pokal, Schloss); wie die anderen vier Strecken aussehen, sieht ein neuer Spieler erst, wenn er sie anwählt, und auf der Weltebene gar nicht | Layout-Audit `tracks-1…5`: je Bildschirm genau **1** der 5 Streckennamen als Text; Bilder: 1 (die große Karte); Protokollzeile für die Schiene: nicht vorhanden |
| T-02 | **Die Rundenzeile der Streckenwahl nennt die Stufe nicht.** „7 LAPS“ steht unter dem Genre, ohne dass erkennbar ist, zu welcher der fünf Stufen die Zahl gehört; nach dem Zurück aus der Schwierigkeitsseite steht dort z. B. „9 LAPS“, ohne dass die Wahl benannt wird | `T01…T05-laps` FAIL in allen drei Kampagnenständen (15 von 15 Strecken-Prüfungen), `P06`, `M07`, `D07` FAIL: Text `7 LAPS` / `9 LAPS` / `3 LAPS` / `11 LAPS` statt `<STUFE>  /  <n> LAPS` |
| T-03 | **Sperrtexte verlangen eine Strecke, die selbst gesperrt ist.** Bei frischem Profil ist nur Strecke 1 offen; Strecke 3 sagt „Finish Razorline Riot in the top 3 to unlock“, Strecke 4 „Finish Cathedral Circuit …“, Strecke 5 „Finish Thunderforge …“, obwohl Razorline Riot, Cathedral Circuit und Thunderforge selbst gesperrt sind: **3 von 4** gesperrten Strecken nennen kein erreichbares Ziel | Layout-Audit `tracks-2…5` (Texte im Anhang `artifacts/track-select/layout-before-texts.txt`) |
| D-01 | **Die Schwierigkeitskarten tragen kein Charakterwort, und die empfohlene Stufe ist nirgends markiert.** `difficulties.json` führt je Stufe `character` (FORGIVING, CASUAL, RECOMMENDED, SHARP, RELENTLESS), das Modell liest es als `row.feel`, aber kein Bildschirm zeigt es; der Standard Headliner erscheint nur durch den Beschreibungssatz „The intended Riff Racers experience.“ | `D1…D5-feel` FAIL: **0 von 5** Karten tragen das Wort; Layout-Audit `difficulty`: 29 Textelemente, keines davon ein Charakterwort |

Ohne Befund und deshalb nicht angefasst (PASS vorher, 1280×720): fünf Strecken in der Katalogreihenfolge mit Namen, Zustand (offen, abgeschlossen mit Bestplatz und Pokal, gesperrt) und eigenem Vorschaubild in allen drei Kampagnenständen (`T…-id`, `-state`, `-img`, `-btn`, 60 Prüfungen); Schloss: Enter auf einer gesperrten Strecke bleibt auf `TRACK_SELECT` und zeigt den Grund (`L02`, `L04`), auf einer offenen öffnet es die Schwierigkeitsseite (`L01`, `L03`); Esc führt zur selben Strecke zurück (`B01`, `B03`); Wrap in beide Richtungen mit je einem Druck (`W04`, `W05`);
alle fünf Karten, die Detailzeile und die Kopfzeile nennen **3 / 5 / 7 / 9 / 11 LAPS** (`D1…D5-laps`), genau eine Karte ist SELECTED (`D1…D5-sel`), die Stufenzeile stoppt an den Enden (`D06`); **das Rennen läuft tatsächlich 3 / 5 / 7 / 9 / 11 Runden mit 12 Fahrern** (`SHELL_RACE_FORMAT`, `C01`/`C02` für alle fünf Stufen); Pad (Hin und Zurück, `P00…P05`, `P07`, `P08`) und Maus (`M01…M06`); Layout-Audit sauber (0 abgeschnitten, 0 am Rand, 0 Überlappungen, kleinste Schrift 13,0 px Versalhöhe bei 1280×720, Kontrast ≥ 4,68).

## D2. Änderungen

| ID | Änderung | Dateien |
|---|---|---|
| T-01 | **Die Schiene zeigt für jede der fünf Strecken eine Kachel mit ihrem eigenen Vorschaubild** (die fünf vorhandenen, validierten Bilder, kein neues Asset): 124,8 × 70 Einheiten (16:9) mit 3-Einheiten-Rahmen, Nummer links oben auf dunkler Platte, Zustandssymbol rechts unten (Pokal, offener Rhombus), gesperrte Kacheln gedämpft **und** mit Schloss in der Mitte. Auswahl = goldener Rahmen **und** Markierungsbalken (nie nur Farbe). Der Zeigerklick trifft den Rahmen wie vorher den Chip. Die Streckenstufe liegt bei `y = 110`, die Weltebene bei `y = 105` (ihre Beschriftung „TRACKS IN THIS WORLD“ steht dort in der Mitte der Lücke zwischen Karte und Kacheln); die Leiste bleibt über der Hilfeleiste (Test `setup_motion`: Sicherheitsrand in allen sieben Fenstergrößen). Namen bleiben bei der Auswahl im Titel und in der Kartenunterzeile: bei der 18-Einheiten-Untergrenze passt kein Name in eine Kachel (gemessen mit den ausgelieferten Lato-Dateien: 117–179 px, die Kachel hat 125 px, siehe D5) | `ui/track_select/{rail,layout,world}.lua`, `tests/setup_motion.lua` |
| T-02 | **Die Rundenzeile nennt die gespeicherte Stufe**: `HEADLINER  /  7 LAPS` statt `7 LAPS` (Name und Rundenzahl aus `difficulty.get`, Breite begrenzt auf die 445 Einheiten der Spalte; längste Zeile `LEGENDARY SET  /  11 LAPS` ≈ 259 Einheiten). Das macht auch die Wahl aus der Schwierigkeitsseite nach dem Zurück sichtbar | `ui/track_select/track.lua` |
| T-03 | **Ein Sperrtext hinter einer gesperrten Strecke nennt den ersten Schritt, den der Spieler jetzt gehen kann**: `Unlock Razorline Riot first: finish Iron Chorus in the top 3.` Die erste gesperrte Strecke behält ihren Text (`Finish <Vorgänger> in the top 3 to unlock`); das Modell leitet beides aus den vorhandenen Daten ab (erste gesperrte Strecke, Strecke davor), nichts erfunden. Gilt auch, wenn die erste Strecke nur als 4. oder schlechter beendet wurde (dann bleibt Strecke 2 gesperrt und der Text nennt die Wiederholung von Strecke 1) | `ui/track_select/model.lua`, `tests/select_model.lua` |
| D-01 | **Jede Schwierigkeitskarte hat drei Zeilen**: Stufenname, Runden (mit `/ SELECTED`), Charakterwort der Stufe aus `difficulties.json` (FORGIVING, CASUAL, RECOMMENDED, SHARP, RELENTLESS; RECOMMENDED in der Akzentfarbe). Damit ist die Zuordnung Stufe → Charakter → Runden auf einen Blick lesbar und die empfohlene Stufe markiert. Die Detailansicht, die Kopfzeile und der Startweg sind unverändert | `ui/difficulty/cards.lua` |
| – | Messwerkzeug: Probe `tools/validation/track_select_probe.py` (Fälle `walk-fresh|mixed|perfect`, `levels`, `commit-<Stufe>`, `pad`, `mouse`), Befehl `./tools/defold track-select-smoke`, Protokollzeilen `SHELL_TRACK`, `SHELL_TRACK_RAIL`, `SHELL_DIFFICULTY_SCREEN` (nur mit `racing.menu_probe=1`) und `SHELL_RACE_FORMAT` im Controller-Skript (ebenfalls nur mit `racing.menu_probe=1`, liest nur) | `tools/validation/track_select_probe.py`, `tools/defold`, `ui/track_select/screen.lua`, `ui/difficulty/screen.lua`, `app/controller.script` |
| – | Tests: `tests/select_model.lua` (neue Sperrtext-Fälle in drei Fortschrittsständen), `tests/ui_text_fit.lua` (307 → **343** Prüfungen: Rundenzeile, Charakterwörter, jeder vom Modell erzeugbare Sperrtext in jedem Fortschrittsstand in zwei Zeilen der Statusfläche und einer Zeile der Karte), Mutationsprobe: ein künstlich verlängerter Sperrtext lässt `ui_text_fit` und `select_model` scheitern | `tests/` |
| – | Doku-Berichtigung: `docs/difficulty.md` behauptete „Focus previews a difficulty; Enter commits it“; tatsächlich wählen die Pfeile eine Stufe sofort und speichern sie, Enter / A startet das Rennen, ein Klick wählt nur | `docs/difficulty.md` |

Nicht geändert: `game.project`, App-Manifest, `game/main` (Eingabebelegung), `game/core` (Fahrphysik, KI, Schwierigkeit, Runden, Meisterschaft, Wetter, Boxen, Speicher), `game/content` (Strecken, Stufen, Daten), Assets, Blender-/MCP-Pipeline (`git diff 27ee798 -- game.project game/main game/core game/render game/content assets` ist leer), die Übergabe `launch_race`, die Eingabewege (Fokusgraph, `model.move`, Zurück-Ziele). Keine neue Funktion, keine sechste Strecke, kein Umbau der Schwierigkeit, kein neues Asset.

## D3. Bilder (`screenshots/package-06/`, links vorher, rechts nachher)

| Bild | zeigt |
|---|---|
| `track-1-open-fresh__1280x720__compare.jpg` | Streckenwahl bei frischem Profil, Strecke 1: die Kachelleiste zeigt alle fünf Strecken (Strecke 1 mit Rhombus, 2–5 gedämpft mit Schloss), die Zeile darunter heißt `HEADLINER  /  7 LAPS` statt `7 LAPS` |
| `track-3-locked-deep-hint__1280x720__compare.jpg` | Strecke 3 gesperrt: vorher „Finish Razorline Riot in the top 3 to unlock“ (Razorline Riot ist selbst gesperrt), nachher `Unlock Razorline Riot first: finish Iron Chorus in the top 3.` in der Statusfläche **und** auf der Karte |
| `track-4-locked-mixed__1280x720__compare.jpg` | Kampagnenstand „gemischt“ (Platz 1, 3, 5): Pokale in Gold und Bronze, offener Rhombus bei Platz 5, gesperrte Strecke 4 mit unverändertem Text („Finish Cathedral Circuit …“: sie ist offen) |
| `track-5-all-gold__1280x720__compare.jpg` | alle fünf Strecken Gold: fünf Pokalkacheln, Strecke 5 gewählt |
| `track-after-back-legendary__1280x720__compare.jpg` | nach „Legendary Set“ und Esc: die Streckenwahl nennt die Wahl (`LEGENDARY SET  /  11 LAPS`) |
| `difficulty-headliner__1280x720__compare.jpg`, `difficulty-warm-up__1280x720__compare.jpg` | Schwierigkeitsseite: dritte Kartenzeile mit dem Charakterwort, RECOMMENDED bei Headliner |
| `world-stage__1280x720__compare.jpg` | Weltebene (SELECT WORLD): die fünf Strecken der Welt als Kacheln statt Nummernchips |
| `track-3-locked__1280x800__compare.jpg`, `difficulty__1280x800__compare.jpg` | 1280×800 (Letterbox) |
| `track-2-locked__1920x1080__compare.jpg`, `difficulty__1920x1080__compare.jpg` | 1920×1080 (auf 50 % verkleinert) |

Eine Vorher-Aufnahme (`levels`, Stufe 5) ist vom Messlauf selbst als veraltet markiert (`stale_tier5-legendary_set`, zeigte noch die Stufe davor) und wurde **nicht** für einen Vergleich verwendet. Alle übrigen Bilder sind echte Aufnahmen des verschachtelten Fensters (die Probe wiederholt eine Aufnahme, bis sie nicht byteweise der vorigen gleicht; `stale_*` wird als Fakt geschrieben). Die Weltebene und die Größen 1280×800 / 1920×1080 stammen aus dem Layout-Audit (`layout_probe.py`), die übrigen aus `track_select_probe.py`. Rohbilder: `build/evidence/track-select/{before,after}/` und `build/evidence/layout/pkg06-{before,after}/` (gitignoriert).

## D4. Testergebnisse

Statuswörter: `PASS`, `FAIL`, `PARTIAL`, `BLOCKED`, `NOT TESTED`. Messbasis: `artifacts/track-select/*.json` (je Fall alle Prüfungen mit den beobachteten Werten), Protokolle in `build/evidence/track-select/`. `N/A` = der Vorher-Stand druckt die Diagnosezeile nicht, die die Prüfung braucht (Schiene, Sperrtext).

### D4.1 Prüfungen je Lauf (vorher → nachher)

| Größe | Fall | Stand | PASS | FAIL | N/A |
|---|---|---|---:|---:|---:|
| 1280x720 | walk-fresh (frisches Profil) | vorher | 30 | 5 | 9 |
| 1280x720 | walk-fresh | nachher | 44 | 0 | 0 |
| 1280x720 | walk-mixed (Platz 1, 3, 5) | vorher | 30 | 5 | 7 |
| 1280x720 | walk-mixed | nachher | 42 | 0 | 0 |
| 1280x720 | walk-perfect (alle Gold) | vorher | 29 | 5 | 5 |
| 1280x720 | walk-perfect | nachher | 39 | 0 | 0 |
| 1280x720 | levels | vorher | 19 | 6 | 0 |
| 1280x720 | levels | nachher | 25 | 0 | 0 |
| 1280x720 | pad | vorher | 9 | 1 | 0 |
| 1280x720 | pad | nachher | 10 | 0 | 0 |
| 1280x720 | mouse | vorher | 7 | 1 | 0 |
| 1280x720 | mouse | nachher | 8 | 0 | 0 |
| 1280x720 | commit-warm_up / opening_act / headliner / encore / legendary_set | vorher | 3 je Fall | 0 | 0 |
| 1280x720 | commit-… (alle fünf) | nachher | 3 je Fall | 0 | 0 |
| 1280x800 | walk-mixed / levels / mouse | nachher | 42 / 25 / 8 | 0 | 0 |
| 1920x1080 | walk-mixed / levels / mouse | nachher | 42 / 25 / 8 | 0 | 0 |
| 1280x720 (REDUCED MOTION) | walk-mixed / levels | nachher | 42 / 25 | 0 | 0 |

Vorher fehlt je Lauf nur, was der Befund beschreibt: `walk-*` T…-laps (T-02, je 5), `levels` D1…D5-feel (D-01) und D07 (T-02), `pad` P06 (T-02), `mouse` M07 (T-02); die `N/A` sind die Schiene (T-01, 5 je Lauf) und der Sperrtext (T-03). Die Größen 1280×800 und 1920×1080 wurden **nur nachher** gemessen (der Vorher-Stand wurde dort nicht erneut gelaufen: `NOT TESTED`; vorher/nachher-Aufnahmen und Layout-Audit gibt es für alle drei Größen).
Wiederholungen: `mouse` vorher brauchte zwei Anläufe und `levels` nachher bei 1280×800 ebenfalls zwei (der jeweils erste Anlauf schrieb kein Ergebnis; Ursache nicht untersucht, die Messkette wiederholt einen Fall bis zu dreimal); sonst alle Fälle im ersten Anlauf, `click_retries` leer. Zwei Fehler der **Probe** selbst wurden beim Messen gefunden und behoben (der erwartete Bestplatz des Fixtures „gemischt“, Platz 5 ist `unlocked`, nicht `completed`; `D07` verglich noch mit dem alten Text): sie betrafen nur die Erwartung, nie den Spielcode.
Die Läufe dieser Tabelle liefen auf dem Build **vor** den letzten beiden Änderungen an der **Weltebene** (Kachelleiste 5 Einheiten tiefer, Beschriftung auf `y = 156`); diese Fälle betreten die Weltebene nicht, `walk-fresh` wurde nach der ersten dieser Änderungen wiederholt (44/44 PASS), die Weltebene selbst wurde nach der letzten mit dem Layout-Audit in allen drei Größen gemessen (D4.3).

### D4.2 Die vier Befunde, vorher → nachher (RAN, 1280×720)

| Befund | Vorher | Nachher |
|---|---|---|
| T-01 Namen und Bilder gleichzeitig sichtbar | Namen **1** von 5 (Layout-Audit), Bilder 1 | **5** Kacheln mit je eigenem Bild: `SHELL_TRACK_RAIL` meldet fünf Kacheln mit dem eigenen Atlasbild (`iron-chorus` … `frostfire-run`), gesperrt/offen und Auswahl stimmen in allen drei Kampagnenständen (`T…-rail`, 15 von 15 PASS). Namen weiter nur beim fokussierten (siehe D5) |
| T-02 Stufe in der Rundenzeile | `7 LAPS` (kein Stufenname), 15 von 15 FAIL | `HEADLINER  /  7 LAPS`, 15 von 15 PASS; nach Esc `ENCORE  /  9 LAPS` (Pad), `WARM-UP  /  3 LAPS` (Maus), `LEGENDARY SET  /  11 LAPS` (Tastatur) |
| T-03 Sperrtext | 3 von 4 nennen eine gesperrte Strecke | 0 von 4: `T…-hint` PASS für alle gesperrten Strecken in `fresh` (4) und `mixed` (2); `select_model` und `ui_text_fit` prüfen es in drei Fortschrittsständen |
| D-01 Charakterwort | 0 von 5 Karten | 5 von 5 (`D1…D5-feel` PASS), RECOMMENDED auf Headliner |

### D4.3 Layout-Audit (`layout_probe.py`: Textrechtecke, Versalhöhe, Kontrast, drei Größen)

| Seite | Stand | Textelemente | abgeschnitten / Rand / zu klein / Überlappung / Spill | kleinste Versalhöhe | kleinster Kontrast (Schätzung aus dem Bild) |
|---|---|---:|---|---:|---:|
| Weltebene (`track_select`) | vorher | 34 | 0 / 0 / 0 / 0 / 0 (alle drei Größen) | 13,0 px (1280) / 19,5 px (1920) | 5,77 |
| | nachher | 34 | 0 / 0 / 0 / 0 / 0 (alle drei Größen) | 13,0 / 19,5 px | 8,74 |
| Streckenstufe (`tracks-1…5`) | vorher | 32–34 | 0 / 0 / 0 / 0 / 0 | 13,0 / 19,5 px | 4,68 (4,77 bei Strecke 1) |
| | nachher | 32–34 | 0 / 0 / 0 / 0 / 0 | 13,0 / 19,5 px | 4,68 (4,77) |
| Schwierigkeit (`difficulty`) | vorher | 29 | 0 / 0 / 0 / 0 / 0 | 13,0 / 19,5 px | 8,70 (1280), 8,85 (1920) |
| | nachher | 34 | 0 / 0 / 0 / 0 / 0 | 13,0 / 19,5 px | **8,37** (1280), 8,75 (1920) |

Der Kontrast auf Bildern ist eine Schätzung (Paket 03: 3–13 % zu niedrig, über der 3D-Szene unruhig); alle Werte liegen über 4,5. Der kleinste Kontrast der Schwierigkeitsseite sinkt um 0,33 (die neuen Charakterwörter in der Sekundärfarbe auf der Kartenfläche, dieselbe Farbe wie die Rundenzeile), bleibt aber weit über 4,5. Die Streckenstufe misst 4,68 vorher wie nachher (Zeile der Karte mit dem Sperrtext auf dem gedämpften Bild: bewusst unverändert).

### D4.4 GUI-Knoten und Eingabewege (RAN)

| Größe | vorher | nachher |
|---|---|---|
| GUI-Knoten Streckenstufe (`SHELL_NODES TRACK_SELECT`, über alle Läufe, 1280×720) | 143 … 166 | 158 … 181 (**+15**: fünf Bilder, Rahmen, Namensplatten, Symbolplatten) |
| GUI-Knoten Schwierigkeitsseite (`SHELL_NODES DIFFICULTY`) | 109 | 114 (**+5**: die Charakterwörter) |
| Eingaben der Pad-Probe (Hin und Zurück, `INPUTS`) | 15 Eingaben | **15 Eingaben, dieselbe Folge** |

Draw Calls, GPU-Zeit und Bildrate wurden **nicht** gemessen (`NOT MEASURED`): die Kacheln nutzen denselben Atlas wie die große Karte, die Knotenzahl liegt weit unter dem Budget der Probe (1000).

**Navigationspfade (Eingaben, vorher = nachher, nur die Darstellung der Zustände änderte sich):**

| Pfad | Tastatur / Pad | Maus | Beleg |
|---|---|---|---|
| Quick Race mit Standardstufe | QUICK RACE ⏎, RACE SETUP ⏎, START ⏎ = **3** Bestätigungen (+1 Rennintro überspringen) | 3 Klicks (+1) | `commit-headliner` RAN; CODE |
| andere Strecke | je Schritt **1** Pfeil / D-Pad, rund herum (Strecke 1 → 5 mit einem Druck) | Chevron oder Kachel: 1 Klick | `walk-*` W03–W05, `mouse` M01–M03 RAN |
| andere Stufe | je Schritt **1** Pfeil / D-Pad, die Zeile stoppt an den Enden; die Wahl wird sofort gespeichert | Karte: 1 Klick (wählt nur), START RACE: 1 Klick | `levels` D1…D06, `mouse` M05–M06 RAN |
| zurück | Esc / B in der Schwierigkeit → Streckenwahl (**1**), Esc / B in der Streckenwahl → Hauptmenü (**1**), keine Bestätigungsfrage | BACK-Klick in der Schwierigkeit (1); die Streckenstufe hat **keinen** BACK-Knopf: per Maus CHANGE WORLD, dann BACK = 2 Klicks (CODE, nicht gemessen; siehe H-04) | `pad` P06–P08, `mouse` M07 RAN |
| Pad ohne Tastatur, Hin und Zurück | QUICK RACE **A**, D-Pad ×4 rechts, ×1 links, **A** (RACE SETUP), ×2 rechts, ×1 links (Stufe Encore), unten, oben, **B**, **A**, **B**, **B** (Hauptmenü) | – | `pad` P00–P08 RAN (die Probe zählt ab der Streckenstufe: 15 Eingaben, die erste **A** auf QUICK RACE zählt sie nicht mit) |
| gesperrte Strecke | RACE SETUP trägt `LOCKED`, Enter schüttelt, bleibt auf der Seite | – | `walk-fresh` L02, `walk-mixed` L04 RAN |

### D4.5 Regression am Endstand

Die Läufe der Regression liefen auf dem Spielcode des Commits (1/3); danach änderten sich nur Probe, Werkzeug und Dokumentation.

| Prüfung | Ergebnis |
|---|---|
| `./tools/validate` (voll, `nice -n 10`) | **PASS**, Exit 0, 349 s: `LUA SUITE PASS: 119 modules in 330 s`, darunter `UI TEXT FIT 343 checks`, `SELECT MODEL PASS: 55`, `SETUP MOTION PASS`; `VALIDATION PASS: track, licenses, source hashes, 472 Lua files, world config and gameplay`; `Ran 404 tests … OK` (Modulzähler 111, unverändert) |
| `./tools/defold build` | **PASS** (40 s) |
| `./tools/defold smoke` | **PASS** (297 s; `RUNTIME PASS: five drivers, Bullet ground/ramp queries, three valid laps`) |
| `./tools/defold input-smoke` | **PASS** (59 s) |
| `./tools/defold focus-gamepad-smoke` | **PASS** (247 s; 39 Fälle, 0 gescheitert) |
| `./tools/defold menu-smoke` | **PASS** (235 s; Titel, Welt-/Streckenwahl, automatisches Rennen, Pause, Settings, Credits) |
| `./tools/defold menu-gamepad-smoke` | **PASS** (103 s; echter Linux-Treiber, A/B/Start, D-Pad, Welt/Strecke) |
| `./tools/defold select-shots --sizes 1280x720` | **PASS** (132 s; drei Kampagnenstände, größte Knotenzahl 167 / 173 / 183 von 1000) |
| `./tools/defold setup-shots --sizes 1280x720` | **PASS** (177 s; Knoten Schwierigkeit/Assists/Einstellungen ≤ 129) |
| `./tools/defold assists-smoke` | **PASS** (71 s; beide Assists unabhängig gespeichert, gewählte Stufe startet zwölf Fahrer) |
| `./tools/defold track-select-smoke --sizes 1280x720 --cases walk-fresh,levels,pad,mouse,commit-encore` (der neue Befehl) | **PASS** (294 s, alle Fälle im ersten Anlauf) |
| Semgrep (`tools/validation/security.yml`) auf den 14 geänderten Dateien unter `game`, `tests`, `tools` | **PASS**: 0 Funde, 0 Fehler |
| `git diff 27ee798 -- game.project game/main game/core game/render game/content assets` | leer; `game.project` SHA-256 weiter `ce8129984f02d4da…` |
| Nicht ausgeführt (nicht berührt oder vorbestehend): `settings-smoke` (scheitert auch auf dem Vorher-Stand, F-09), `championship-ui-smoke`, `coop-smoke`, `menu-entry-smoke`, `driver-select-smoke`, `intro-lifecycle-smoke`, `show-input`, `show-review`, `results-shots`, `hud-shots` | **NOT RUN** |

## D5. Offene Risiken und Entscheidungen

| ID | Status | Punkt |
|---|---|---|
| H-01 | `OPEN` (Entscheidung des Auftraggebers) | **„Into the Cathedral“ ist kein Streckenname.** Der Auftrag nennt die dritte Strecke so; im Spiel heißt sie **Cathedral Circuit** (`tracks.json`, Katalog, Titel, Karte, Ergebnisse, Meisterschaft, Doku), „Into the Cathedral“ ist der Titel ihres Musikstücks (`w01_03_into_the_cathedral`). Ich habe nichts umbenannt (ein Name ist Spieldaten und steht in Katalog, Tests und Dokumenten) und keinen zweiten Namen eingeführt. Falls die Strecke so heißen soll: Änderung in `game/content/tracks.json` (`name`) plus Neubau der daraus generierten `registry.lua` mit dem Generator des Projekts, danach Tests und Doku; das ist Datenarbeit außerhalb dieses Pakets |
| H-02 | `ERLEDIGT` (D7) | *[Stand des Abschlussberichts, behoben im Folgeauftrag D7:]* **Die Namen der anderen vier Strecken sind weiter nur beim fokussierten zu lesen.** Mit der 18-Einheiten-Untergrenze passt kein Name in eine Kachel (Breite mit den ausgelieferten Lato-Dateien bei 18: Iron Chorus 117–125, Razorline Riot 138–146, Cathedral Circuit 169–179, Thunderforge 138–147, Frostfire Run 129–137; eine Kachel hat 125). Die Kacheln zeigen deshalb Bild und Nummer; ein senkrechtes Namensverzeichnis hätte die linke Spalte neu aufteilen müssen (Gestaltungsentscheidung, nicht gebaut) |
| H-03 | `INFO` | Die Kacheln zeigen die 1280×720-Vorschaubilder auf etwa 125 × 70 Einheiten (rund 10-fach verkleinert, kein Mip-Mapping im Atlas). Die Bilder der drei Fenstergrößen zeigen keine auffällige Körnung, aber die Sichtprüfung durch den Auftraggeber (auch auf einem echten Bildschirm) steht aus (`NOT TESTED`) |
| H-04 | `ERLEDIGT` (D7) | *[Stand des Abschlussberichts, behoben im Folgeauftrag D7:]* **Die Streckenstufe hat keinen BACK-Knopf.** Mit der Maus führt der Weg ins Hauptmenü über CHANGE WORLD und dann BACK (2 Klicks, keine Bestätigungsfrage); Tastatur und Pad: Esc / B (1 Eingabe). Ein dritter Knopf bräuchte die linke Spalte neu (RACE SETUP und CHANGE WORLD füllen sie bis zur Hilfeleiste); nicht gebaut, weil es Layout und Fokusgraph ändert (`NOT MEASURED` per Maus) |
| H-05 | `INFO` | Der neue Sperrtext nennt **den ersten** gangbaren Schritt (erste gesperrte Strecke, Strecke davor), nicht die ganze Kette. Er ist in drei Fortschrittsständen getestet (frisch; erste Strecke Platz 1; erste Strecke nur Platz 5). Wer lieber die ganze Kette lesen will („… then …“), müsste die Texte verlängern; gemessen ist nur, dass der längste heute mögliche Text in zwei Zeilen der Statusfläche und in eine Zeile der Karte passt (`ui_text_fit`) |
| H-06 | `INFO` | Unverändert und bewusst: ein Klick auf eine Stufenkarte **wählt nur** (START RACE muss geklickt werden, R-06 des Audits), `TRACK_SELECT` und `DIFFICULTY` haben keinen Zeiger-Hover (`common/hover.lua`: dort löst der Fokus etwas aus) |
| H-07 | `INFO` | Unverändert: Links/Rechts in der Schwierigkeit **speichert die Stufe bei jedem Druck** (eine Speicherung je Schritt). `docs/difficulty.md` sagte das Gegenteil und wurde berichtigt |
| H-08 | `NOT TESTED` | Co-op (Einzelrennen, Tour: Karte mit `LEG 1`, Schwierigkeit und Assists sperren) auf denselben Seiten, Hub-Zeile Schwierigkeit der Meisterschaft, echte Gamepads (Familien, zwei Pads), Touch, Steam Deck/Gamescope (ohne Preset), Windows/macOS, native 2560×1600, Release-Engine, Draw Calls und GPU-Zeit, Vorher-Stand bei 1280×800 und 1920×1080, Sichtprüfung durch den Auftraggeber |
| H-09 | `INFO` | Die Probe läuft in einem sichtbaren, verschachtelten Fenster; ein echter Zeiger darüber kann stören. Zwei Fälle brauchten zwei Anläufe (siehe D4.1), eine Vorher-Aufnahme war veraltet und wurde nicht verwendet |

**Genehmigungspflichtige Diffs: keine** (`game.project`, App-Manifest und `game/main` unverändert).

## D6. Reproduzieren

```sh
python3 tools/validation/run_lua.py tests/select_model.lua     # reine Regeln der Streckenwahl (SELECT MODEL PASS)
python3 tools/validation/run_lua.py tests/ui_text_fit.lua      # Textbreiten inkl. Rundenzeile, Charakterwörter, Sperrtexte (UI TEXT FIT 343)
./tools/defold track-select-smoke --sizes 1280x720,1280x800,1920x1080   # alle Fälle; walk-*, levels, mouse je Größe; pad und die fünf commit-* einmal
./tools/defold layout-shots --sizes 1280x800,1280x720,1920x1080 --cases track_select,tracks,difficulty
# Vorher/Nachher von Hand, eingefrorene Archive: RIFF_PROJECT_FILE=<archiv>/default/game.projectc, dann
python3 tools/validation/track_select_probe.py <dmengine> 1280x720 <fall> <tag>      # Fälle: walk-fresh walk-mixed walk-perfect levels pad mouse commit-<stufe>
```

Die Probe läuft in einem verschachtelten X-Display (`xvfb-run` oder die Ersatzkopie `build/scratch/bin/xvfb-run` mit dem `import`-Shim zuerst auf dem PATH); das Fenster ist auf dem Desktop **sichtbar**, der Bildschirm darf nicht gesperrt sein (Läufe bei gesperrtem Bildschirm sind ungültig). `RIFF_TRACK_STRICT=0` zeichnet jeden Fall auf, ohne zu scheitern (für Messungen auf dem Vorher-Stand), `RIFF_MENU_REDUCED=1` schaltet REDUCED MOTION im Wegwerf-Profil an, `RIFF_TRACK_EVIDENCE` setzt den Ausgabeordner.
Vorher-Stand: `build/track-pkg06-before-frozen` (UI von `27ee798` plus nur Protokollzeilen), Nachher-Stand: `build/track-pkg06-after-frozen` (je ≈ 174 MB, löschbar mit `rm -rf`, nicht in Git).

## D7. Folgeauftrag „fix das“ (2026-11-14): H-02 und H-04

Auftrag des Projektinhabers nach dem Abschlussbericht: die zwei offenen Punkte beheben, die als Einschränkung genannt waren. Ausgangspunkt für „vorher“ ist der Stand von D1–D6 (`build/track-pkg06-followup-before-frozen`), der Messaufbau ist derselbe.

### D7.1 Befund (RAN, 1280×720, Stand von D6)

| ID | Befund | Messung vorher |
|---|---|---|
| H-02 | **Von fünf Streckennamen ist je Bildschirm nur der des fokussierten lesbar** (Titel und Kartenunterzeile zeigen denselben Namen); die Kacheln tragen Bild und Nummer | Layout-Audit `tracks-1…5` (vorher-Archiv): je Bildschirm genau **1** der 5 Namen |
| H-04 | **Von der Streckenstufe führt mit der Maus nur ein Umweg ins Hauptmenü**: CHANGE WORLD, dann BACK der Weltebene (die Streckenstufe hat keinen BACK-Knopf; Esc / B waren nie betroffen) | Fall `mouse-back`: **2 Klicks** (`clicks_to_main_menu=2`), Knopfliste der Streckenstufe `start_race`, `change_world`, `rewind_library`; `K01` und `K02` FAIL |

### D7.2 Änderungen

| ID | Änderung | Dateien |
|---|---|---|
| H-02 | **Jede Kachel trägt ihren Namen darunter, bei der 18-Einheiten-Untergrenze.** Dafür musste die Leiste breiter werden: bei 18 Einheiten ist ein Name 117–179 Einheiten breit (Lato), also braucht eine Kachel etwa 143. Die Leiste füllt jetzt die freie Breite rechts der linken Spalte (x 480 … 1228, 748 Einheiten, Kacheln 143,2 × 81, Abstand 8) und die **Karte wurde dafür von 660 × 371 auf 600 × 337,5 verkleinert** (16:9, Oberkante unverändert bei y 544), damit unter den Kacheln zwei Namenszeilen Platz haben. Ein Name steht einmal einzeilig, wenn er in Kachelbreite plus Abstand passt, sonst in zwei Zeilen an der Stelle, die beide Zeilen am besten ausgleicht, nie mitten im Wort (heute nur CATHEDRAL / CIRCUIT; THUNDERFORGE ist ein Wort von etwa 147 Einheiten und steht einzeilig); gewählt = goldener Rahmen, Markierungsbalken **und** goldener Name, gesperrt = Schloss, Dämpfung **und** blasserer Name. Das NEW-Etikett einer frisch freigeschalteten Strecke sitzt jetzt oben rechts auf der Kachel (es stand unter der Karte, dort ist kein Platz mehr). Die Weltebene zeigt dieselbe Leiste; ihre Beschriftung „TRACKS IN THIS WORLD“ entfällt (die benannten Kacheln sagen es, sie hatte unter der Karte keinen Platz mehr) | `ui/track_select/{layout,rail,track,world}.lua`, `tests/{setup_motion,ui_text_fit}.lua`, `docs/pre-race-ui.md` |
| H-04 | **BACK in der Kopfzeile der Streckenstufe**, links von SAVED HIGHLIGHTS (x 730 … 880, y 620, 150 × 40): derselbe Befehl wie Esc / B (`model.back_command`: Hauptmenü, im Co-op Einzelrennen die Co-op-Auswahl). Die linke Spalte hat für einen dritten Knopf keinen Platz (RACE SETUP und CHANGE WORLD füllen sie bis zur Hilfeleiste). Der Knopf ist der **4. Fokusknoten** (RACE SETUP, CHANGE WORLD, SAVED HIGHLIGHTS, BACK), also mit Tastatur und D-Pad erreichbar | `ui/track_select/screen.lua` |
| – | Messwerkzeug: Probe-Fall `mouse-back`, Prüfungen `T…-names` (alle fünf Namen in der Reihenfolge des Katalogs auf dem Bildschirm) und `P09` (BACK per D-Pad), Geometrieschalter `RIFF_TRACK_GEOMETRY=v1` für den Stand von D6; Protokollzeile `SHELL_TRACK_RAIL … names=` | `tools/validation/track_select_probe.py`, `ui/track_select/screen.lua` |
| – | Tests: `tests/ui_text_fit.lua` 343 → **364** Prüfungen (jede Namenszeile in Kachelbreite plus Abstand in der Anzeigeschrift, zwei Nachbarnamen mit mindestens 6 Einheiten Abstand, ein langes Einzelwort bleibt einzeilig, die Zwei-Zeilen-Fälle kommen vor, Leiste über dem Hilfebalken, Karte 16:9 und über der Leiste), `tests/setup_motion.lua` (Leiste mit Namen und BACK-Knopf innerhalb der Sicherheitsränder in allen sieben Fenstergrößen) | `tests/` |

Nicht geändert (wie in D2): `game.project`, App-Manifest, `game/main`, `game/core`, `game/content`, Assets; Daten, Regeln, Eingabebelegung, Fokusgraph der Schwierigkeitsseite, Zurück-Ziele.

### D7.3 Bilder (`screenshots/package-06/`, links vorher = Stand von D6, rechts nachher)

| Bild | zeigt |
|---|---|
| `followup-track-3-names-back__1280x720__compare.jpg` | Streckenstufe, Strecke 3 gesperrt: fünf Namen unter den Kacheln (CATHEDRAL / CIRCUIT in zwei Zeilen, gold gewählt), BACK links von SAVED HIGHLIGHTS, kleinere Karte |
| `followup-track-4-mixed__1280x720__compare.jpg`, `followup-track-5-all-gold__1280x720__compare.jpg` | Kampagnenstand „gemischt“ und „alle Gold“ mit den benannten Kacheln |
| `followup-world-stage__1280x720__compare.jpg` | Weltebene: benannte Kacheln statt Nummernchips, ohne die Beschriftung „TRACKS IN THIS WORLD“ |
| `followup-new-chip__1280x720.jpg` | das NEW-Etikett oben rechts auf der Kachel (Aufnahme eines **einmaligen Test-Builds**, der NEW für Razorline Riot erzwang; der Hack steht nicht im Repository). Nur nachher, ein Vorher-Bild gibt es nicht |
| `followup-track-3__1280x800__compare.jpg`, `followup-track-5__1920x1080__compare.jpg` | 1280×800 (Letterbox) und 1920×1080 (auf 50 %) |

Eine Aufnahme der Messkette (`walk-mixed`, Strecke 3, nachher) ist vom Lauf selbst als veraltet markiert (`stale_track3`) und nicht verwendet; die Bilder oben stammen aus nicht markierten Läufen. Rohbilder: `build/evidence/track-select/followup-{before,after}/`, `build/evidence/layout/pkg06-followup-{before,after}/` (gitignoriert).

### D7.4 Testergebnisse

Messbasis: `artifacts/track-select/followup-*.json`, `SUMMARY.txt`.

| Größe | Fall | Stand | PASS | FAIL | N/A |
|---|---|---|---:|---:|---:|
| 1280x720 | mouse-back | vorher (Stand D6) | 1 | 2 | 0 |
| 1280x720 | mouse-back | nachher | 3 | 0 | 0 |
| 1280x720 | walk-fresh / walk-mixed / walk-perfect | nachher | 49 / 47 / 44 | 0 | 0 |
| 1280x720 | pad (jetzt mit `P09`: D-Pad ×3 zu BACK, A) | nachher | 11 | 0 | 0 |
| 1280x720 | mouse / levels | nachher | 8 / 25 | 0 | 0 |
| 1280x800 | walk-mixed / mouse / mouse-back | nachher | 47 / 8 / 3 | 0 | 0 |
| 1920x1080 | walk-mixed / mouse / mouse-back | nachher | 47 / 8 / 3 | 0 | 0 |
| 1280x720 (REDUCED MOTION) | walk-mixed | nachher | 47 | 0 | 0 |

Die Fälle `walk-*` des Vorher-Stands (D6) wurden für die neuen Prüfungen `T…-names` nicht wiederholt; für „vorher“ gilt die Messung des Layout-Audits (1 von 5 Namen) und `mouse-back` (2 Klicks). Alle Fälle liefen im ersten Anlauf, `click_retries` leer; die Prüfung `T…-names` war für den Stand von D6 nicht vorhanden. Die Aufnahme `walk-mixed` Strecke 3 ist als veraltet markiert (nicht verwendet).

| Befund | Vorher | Nachher |
|---|---|---|
| H-02 Namen gleichzeitig lesbar | **1 von 5** je Bildschirm | **5 von 5** je Bildschirm in allen drei Größen (Layout-Audit `tracks-1…5`, 15 Bildschirme) und im Probe-Fall (`T…-names`, 15 von 15 PASS in den drei Kampagnenständen) |
| H-04 Klicks von der Streckenstufe ins Hauptmenü | **2** (CHANGE WORLD, BACK) | **1** (BACK), 1280×720, 1280×800 und 1920×1080; per D-Pad: BACK ist der 4. Fokusknoten (`P09` PASS) |

Layout-Audit nach der Änderung (`layout_probe.py`, drei Größen): Textelemente 39–41 je Streckenbildschirm (vorher 32–34), **0 abgeschnitten, 0 am Rand, 0 zu klein, 0 Überlappungen, 0 Spill** (die Namen überlappen weder einander noch die Hilfeleiste), kleinste Versalhöhe 13,0 px (1280) / 19,5 px (1920), kleinster Kontrast 4,68 (Strecke 1: 4,73; Weltebene 8,74; Schwierigkeit 8,37, unverändert). GUI-Knoten der Streckenstufe (`SHELL_NODES`, 1280×720): ursprünglich 143–166, nach D6 158–181, jetzt **167–190** (+9: Namen und der BACK-Knopf); Schwierigkeit unverändert 114. Draw Calls und GPU-Zeit: `NOT MEASURED`.

### D7.5 Regression am Endstand

| Prüfung | Ergebnis |
|---|---|
| `./tools/validate` (voll, `nice -n 10`) | **PASS**, Exit 0, 346 s: `LUA SUITE PASS: 119 modules in 327 s`, darunter `UI TEXT FIT 364 checks`, `SELECT MODEL PASS: 55`, `SETUP MOTION PASS`; `Ran 404 tests … OK` (Modulzähler 111, unverändert) |
| `./tools/defold build` | **PASS** (44 s) |
| `./tools/defold smoke` | **PASS** (300 s) |
| `./tools/defold input-smoke` | **PASS** (53 s) |
| `./tools/defold focus-gamepad-smoke` | **PASS** (248 s; 39 Fälle, 0 gescheitert; BACK ist jetzt ein vierter Fokusknoten der Streckenstufe) |
| `./tools/defold menu-smoke` | **PASS** (238 s) |
| `./tools/defold menu-gamepad-smoke` | **PASS** (106 s; echter Linux-Treiber, Welt/Strecke) |
| `./tools/defold select-shots --sizes 1280x720` | **PASS** (134 s; die drei Kampagnenstände auf der Weltebene und der Streckenstufe) |
| `./tools/defold setup-shots --sizes 1280x720` | **PASS** (179 s) |
| `./tools/defold assists-smoke` | **PASS** (74 s) |
| `./tools/defold track-select-smoke --sizes 1280x720 --cases walk-fresh,levels,pad,mouse,mouse-back,commit-encore` | **PASS** (298 s, alle Fälle im ersten Anlauf) |
| Semgrep (`tools/validation/security.yml`) auf den 8 geänderten Dateien unter `game`, `tests`, `tools` | **PASS**: 0 Funde, 0 Fehler |
| `git diff 27ee798 -- game.project game/main game/core game/render game/content assets` | leer; `game.project` SHA-256 weiter `ce8129984f02d4da…` |
| Nicht ausgeführt (nicht berührt oder vorbestehend): `settings-smoke` (F-09), `championship-ui-smoke`, `coop-smoke`, `menu-entry-smoke`, `driver-select-smoke`, `intro-lifecycle-smoke`, `show-input`, `results-shots`, `hud-shots` | **NOT RUN** |

### D7.6 Offene Risiken nach dem Folgeauftrag

| ID | Status | Punkt |
|---|---|---|
| H-02 | `ERLEDIGT` | Siehe oben. **Preis:** die Karte ist 60 Einheiten schmaler und 34 Einheiten niedriger als vorher (660 × 371 → 600 × 337,5), die Leiste ist breiter als die Karte (748 gegen 600) und reicht links bis auf 14 Einheiten an die linke Spalte (x 466 → 480) und rechts bis an den Rand (x 1228). Das ist die kleinste Lösung, die ich gefunden habe: bei 18 Einheiten ist ein Name 117–179 Einheiten breit, eine Kachel brauchte also etwa 143, und die Namenszeilen brauchten die senkrechte Höhe. Wer die größere Karte lieber behält, müsste Namen auf die Kacheln selbst legen (halbe Kachelhöhe verdeckt) oder die Schrift unter 18 Einheiten senken (Typenuntergrenze des Projekts, `core.type.min`); beides wurde nicht gebaut |
| H-04 | `ERLEDIGT` | Siehe oben. BACK steht in der Kopfzeile, nicht in der linken Spalte (kein Platz); die Weltebene behält ihr BACK in der linken Spalte |
| H-10 | `INFO` | Die Weltebene hat die Beschriftung „TRACKS IN THIS WORLD“ verloren (kein Platz zwischen Karte und Kacheln); `docs/pre-race-ui.md` beschreibt es jetzt so |
| H-11 | `INFO` | Die Sichtprüfung durch den Auftraggeber fehlt weiterhin (auch für die verkleinerte Karte und die breite Leiste); bei **1280×720 und 1280×800** sitzt die zweite Namenszeile von CATHEDRAL / CIRCUIT etwa 4 Einheiten über dem Hilfebalken (aus der Geometrie, `rail_bottom = 64`; im Bild sichtbar knapp, aber nicht überdeckt) |


---

# Teil E — Paket 07: Vorrennansicht, Wetterprognose und Reifenwahl

Stand: 2026-11-14, Branch `ui-ux-sprint-2-package-07-pre-race` (Ausgangspunkt `main @ 87e485a`). Auftrag: die bereits vorhandenen strategischen Vorrennentscheidungen klar vermitteln, ohne Taktikregeln zu verändern; nur dieses Paket.
Belegklassen: **RAN** = in der laufenden Engine gemessen (`tools/validation/pre_race_view_probe.py`, Rohdaten in `artifacts/pre-race/`), **UNIT** = reiner Lua-Test, **CODE** = aus dem Quelltext gelesen.
Messaufbau: je Fall ein eigener Engine-Lauf mit Wegwerf-Profil im verschachtelten X-Display (Tastatur über XTest, Pad über uinput, nie auf dem Desktop), der **echte Spielerweg** Titel → Hauptmenü → QUICK RACE → Strecke → Rennstart → Countdown, Wetter über die vorhandenen Entwicklerschalter `racing.weather_state` / `racing.weather_seed` festgelegt.
Vorher = `build/prerace-pkg07-before-frozen` (Stand von `87e485a` plus **nur** Protokollzeilen `HUD_TYRES` / `HUD_TYRES_GO` im HUD, die nur mit `racing.menu_probe=1` drucken), Nachher = `build/prerace-pkg07-after-frozen`.

## E1. Befund vor der Änderung

### E1.1 Was die Vorrennansicht wirklich ist (CODE, UNIT)

* **Es gibt keine eigene Vorrennseite.** Streckenwahl, Schwierigkeit und Assists (Pakete 05/06) enden mit START RACE; danach folgen Ladebild, der Eröffnungsflug (nur wenn RACE INTRO ihn zeigt; das HUD ist dabei verdeckt, `session.shell_reveal`) und der Countdown von 3 s, der **automatisch** läuft. Die Vorrennansicht ist das **Grid-Panel des Renn-HUD** (`core/pit/choice.lua` liefert die Ansicht, `ui/hud/w_tyres.lua` zeichnet sie), das in den Rennphasen `ready` und `countdown` steht. Eine zusätzliche Seite oder ein Halten auf dem Grid wurde **nicht** gebaut (Begründung in E5, I-01).
* **Vorhandene Daten:** je Rennen eine gesäte Wetter-Timeline; für den Menschen berechnet `forecast.panel` Himmel und Straße jetzt, drei Abschnitte EARLY / MID / LATE mit geglaubter Chance und Unsicherheit, die Empfehlung und die Güte jeder Reifenmischung (`scores`, das Griffmaß `tyres.fit`, gemittelt über den geglaubten Stint). Angeboten werden **zwei** Mischungen: SPEED und RAIN auf Regenstrecken, SPEED und FROST auf Frostfire Run; vorgewählt ist die Empfehlung, Nichtstun ist gültig. Alle fünf Metal-Strecken haben eine Boxengasse und Wetter, also immer ein Panel; ohne Wetter oder ohne Gasse gibt es keines (nichts wird erfunden).
* **Startaktion** (unverändert): START RACE im Setup, im Eröffnungsflug überspringt Enter / A, der Countdown startet von selbst, **Confirm im Countdown wird verschluckt**, Esc öffnet die Pause. Der Mensch ändert die Mischung durch Lenken links/rechts; sie sperrt bei GO (`docs/pit-strategy.md`).
* Nicht beteiligt und unverändert: Prognosemodell, Empfehlung, KI-Wahl, Reifenmodell, Boxenstrategie, Wetter, Physik, Speicherformat.

### E1.2 Gemessene Befunde auf dem unveränderten Stand (RAN, 1280×720, Quelle `before/`)

| ID | Befund | Messung |
|---|---|---|
| P-01 | **Die Reifenwahl ließ sich mit keinem Gerät ändern**, obwohl das Panel „STEER < >“ verspricht. Ursache: `app/input_router.lua` ruft im Countdown bei **jedem** Eingabeereignis `devices.clear()` auf (damit nichts, was der Spieler hält, bis GO aufläuft); das nullt auch die Lenkung, bevor `tyre_choice.input` sie liest. | `steer-rain`: Auswahl `wet, wet, wet, wet` nach Rechts, Rechts, Links; `hold-rain`: 0 Schritte; `pad-rain`: D-Pad und Stick ändern nichts; `pause-rain`: Auswahl vor und nach Pause gleich (A02); `commit-snow`: „einmal geändert“ nicht möglich (C01). Der Zwischenstand: ein temporärer Debug-Build druckte im Countdown nie einen Lenkwert ≠ 0. |
| P-02 | Das Panel steht **nur im Countdown: 3,00 s Spielzeit** (erstes Bild HUD-Uhr 0,01, weg bei 2,98–3,01), in beiden Eröffnungsmodi. Mit gezeigtem Eröffnungsflug (7,78 s) gibt es **0** Panel-Bilder davor. | `grid-*-skip` / `grid-rain-show`, `panel_frames_before_countdown`, `countdown_left_at_first_panel_s` |
| P-03 | **Das Panel verdeckt das eigene Kart.** Ein 700 breites Band hängt in der Mitte unter dem Countdown. Anteil der Kart-Zone (200 × 140 Einheiten unter der Mitte), der sich ändert, wenn das Panel verschwindet: 47,2 % (Regen), 57,9 % (klar), 60,3 % (Schnee), 49,3 % (Auto-Wetter), 49,5 % (1280×800), 40,1 % (1920×1080), 39,0 % (Regen mit Eröffnungsflug). | `grid-*`, `kart_zone_changed_percent`, Bilder in E3 |
| P-04 | Keine Angabe zu Vor- und Nachteilen der Mischungen (nur Name und RECOMMENDED), und weder Fahrer noch Kart stehen in der Ansicht (nur Strecke, Platz, Runden). | `grid-*`, G09 / G11 `N/A` (das Protokoll des Vorher-Standes druckt nur die Auswahl) |
| P-05 | Latent: `choice.input` las die Lenkrichtung seitenverkehrt (das Spiel zählt links positiv, `core/kart/input.lua`). Bei **zwei** Karten nicht zu sehen, weil jede Richtung umschaltet. | CODE, UNIT |
| P-06 | Layout-Audit (HUD-Uhr 2): auf Schnee eine enge Stelle (`tight=1`), kleinste Versalhöhe 11,70 px statt der 13,0 px der 18-Einheiten-Untergrenze (die Titelzeile schrumpfte). | `grid-snow-skip`, `layout_audit_clock2` |
| – | **Richtig war schon:** der Start nimmt genau die angezeigte Auswahl (Vorwahl = Empfehlung = Rennreifen, `HUD_TYRES_GO`), je ein Countdown und ein GO in allen Läufen, die Empfehlung passt zum Himmel (Regen → RAIN, klar → SPEED, Schnee → FROST). | G10, G12, G13 vorher PASS |

## E2. Änderungen

| Datei | Änderung |
|---|---|
| `game/app/input_router.lua` | `grid_choice`: im Countdown wird die Lenkung **des einen Ereignisses** (nach der Geräteaufnahme, vor dem `devices.clear()`) an die Wahl des Menschen auf diesem Gerät übergeben. Nur Solo (Co-op zeichnet kein Panel und liest nichts). Das Löschen, die gesperrten gehaltenen Eingaben und alles, was das Kart bei GO liest, bleiben wie sie waren. |
| `game/core/pit/choice.lua` | `view` trägt je Mischung `score` und `loss` (Punkte unter der besten angebotenen Mischung; die Zahlen der Empfehlung selbst, `forecast.recommend`; `nil` ohne `scores`). `input` liest die Lenkrichtung des Spiels (links = positiv). Regeln, `init`, `cycle`, `options`, Prognose, KI und Strategie **unverändert**. |
| `game/ui/hud/w_tyres.lua` (neu geschrieben), `layout.lua`, `hud.lua`, `present.lua` | Statt **einem** Band `GP` in der Mitte zwei Ecken-Cluster in den ohnehin freien unteren Ecken (Groove und Tacho schweigen auf dem Grid): **GL** links (jetzt: Himmel, Straße, die drei Abschnitte, „~ ESTIMATE / ~ UNSURE“), **GR** rechts (je Mischung zwei Zeilen: Name und Zustand RECOMMENDED / SELECTED; wofür sie ist — DRY / WET / SNOW ROAD — und der Griff: `BEST GRIP` oder `-N% GRIP`; Kopf „TYRES / LOCKS AT GO“, Fuß „STEER < > TO CHANGE“). Die Panels sind an die echten Fensterränder gebunden wie die übrigen Ecken. |
| `game/ui/hud/w_start.lua`, `present.lua` | Die Startkarte nennt Fahrer und Kart des Spielers (`MIKA BLAZE  /  HARD ROCK KART`, die Anzeigenamen des Rosters). |
| `game/ui/hud/preview.lua` | Die drei eingefrorenen Grid-Szenarien tragen Beispiel-`scores` und Namen. |
| `tests/grid_tyre_input.lua` (neu, 14 Prüfungen), `tests/tyre_choice.lua` (+615), `tests/ui_text_fit.lua` (+52), `tests/test_validate_suite.py`, `tools/validation/lua_modules.py` | siehe E4.4. Modulzähler 111 → **112**. |
| `tools/validation/pre_race_view_probe.py`, `tools/defold` (`pre-race-view-smoke`), `hud.lua` (Protokollzeilen, nur mit `racing.menu_probe=1`) | Messwerkzeug (E4). |

**Nicht geändert:** `game.project`, App-Manifest, `game/main`, `game/render`, `game/content`, `assets`; im `game/core` nur `pit/choice.lua` (Ansicht und Lenkrichtung); Prognose, Empfehlung, KI-Wahl, Reifenmodell, Boxen, Wetter, Physik, Schwierigkeit, Meisterschaft, Rewind, Speicherformat und Musik.

**Gestaltungsentscheidungen:**
* Die Karten-Texte tragen **keine** dunkle Kontur: die Standardkontur ist so dunkel wie die Tinte der gewählten Karte, dunkle Schrift auf dem hellen Feld verschmierte (Rückmeldung des Auftraggebers zum ersten Bild; Vorher/Nachher in E3).
* „Griff“ ist **relativ zur besten angebotenen Mischung** (`BEST GRIP` / `-N% GRIP`), nicht absolut, und stammt aus derselben Zahl, mit der die Empfehlung gebildet wird; die Unsicherheit steht links („~ ESTIMATE“ / „~ UNSURE“). Es wurden keine Texte über Verschleiß oder Rundenzeit erfunden.
* Zwei Zeilen Himmel/Straße statt einer: „CLOUDY / ROAD PACKED SNOW“ wäre 291 Einheiten breit gewesen (Test `ui_text_fit`).

## E3. Bilder (`screenshots/package-07/`, links vorher, rechts nachher; echter Spielerweg, Countdown „2“)

| Bild | Inhalt |
|---|---|
| `grid-rain__1280x720__compare.jpg`, `grid-snow__1280x720__compare.jpg`, `grid-clear__1280x720__compare.jpg` | Regen (RAIN empfohlen), Schnee (FROST empfohlen), klar (SPEED empfohlen) |
| `grid-rain__1280x800__compare.jpg`, `grid-rain__1920x1080__compare.jpg` | dieselbe Szene in den beiden anderen Fenstergrößen |
| `after-changed-selection__1280x720.jpg` | nach einer Lenkbewegung: SPEED gewählt (SELECTED), RAIN bleibt RECOMMENDED |
| `after-panel-fixtures__rain-dry-snow.jpg` | die rechte Tafel in den drei eingefrorenen Szenarien, 2× vergrößert |

## E4. Testergebnisse

### E4.1 Prüfungen je Lauf (vorher → nachher; `artifacts/pre-race/`)

| Fall | vorher | nachher |
|---|---|---|
| `grid-rain-skip` 1280×720 | 7 PASS, 1 FAIL (G14), 3 N/A | **14 PASS** |
| `grid-rain-show` 1280×720 (Eröffnungsflug gezeigt) | 8 PASS, 1 FAIL (G14), 3 N/A | **15 PASS** |
| `grid-clear-skip` | 7 PASS, 1 FAIL (G14), 3 N/A | **14 PASS** |
| `grid-snow-skip` | 7 PASS, 1 FAIL (G14), 3 N/A | **14 PASS** |
| `grid-auto-skip` (Wetter aus dem Rennseed) | 6 PASS, 1 FAIL (G14), 3 N/A | **13 PASS** |
| `grid-rain-skip` 1280×800 / 1920×1080 | je 7 PASS, 1 FAIL (G14), 3 N/A | je **14 PASS** |
| `steer-rain` (Tastatur) | 3 PASS, **2 FAIL (S01, S03)** | **6 PASS** |
| `hold-rain` (Taste gehalten) | 3 PASS, **1 FAIL (H01)** | **4 PASS** |
| `pad-rain` (D-Pad und linker Stick) | 4 PASS, **2 FAIL (P01, P03)** | **6 PASS** |
| `pause-rain` (Esc im Countdown, Fortsetzen) | 3 PASS, **1 FAIL (A02)** | **4 PASS** |
| `commit-snow` (einmal ändern, GO, danach lenken) | 5 PASS, **1 FAIL (C01)** | **6 PASS** |
| `retry-rain` (Wiederholen im Rennen) | 2 PASS (R01) | 2 PASS (R01) |

`N/A` im Vorher-Stand heißt: dieser Stand druckt die geprüfte Größe (Karten-Texte, Chips, Fahrerzeile) nicht; es ist kein Bestehen. Die Prüfungen: G01 Panel vor GO · G02 bei gezeigtem Eröffnungsflug **kein** Panel-Bild davor (Ist-Zustand, E1.2 P-02) · G03 Himmel/Straße stimmen mit dem eingestellten Wetter · G04 Hinweis nennt STEER · G05 drei Abschnitte · G06 genau die echten Mischungen (SPEED + RAIN bzw. FROST) · G07 Griffzeile `BEST GRIP` / `-N% GRIP` mit N von 1 bis 22 (der Deckel des Reifenmodells) · G08 genau eine RECOMMENDED und sie ist gewählt · G09 „wofür“ je Mischung · G10 Vorwahl = Empfehlung des Himmels · G11 Fahrer und Kart wie im Roster · G12 Rennreifen = Auswahl (`HUD_TYRES_GO`) · G13 **je ein** Countdown, GO und Reifenprotokoll (kein doppelter Start) · G14 Kart-Zone frei · S/H/P/A/C wie in der Kopfzeile des Probe-Skripts.

### E4.2 Kart-Zone: Anteil, der sich ändert, wenn das Panel verschwindet (RAN)

| Fall | vorher | nachher |
|---|---|---|
| Regen 1280×720 | 47,2 % | **0,4 %** |
| klar 1280×720 | 57,9 % | **1,8 %** |
| Schnee 1280×720 | 60,3 % | **2,3 %** |
| Auto-Wetter 1280×720 | 49,3 % | **0,3 %** |
| Regen mit Eröffnungsflug 1280×720 | 39,0 % | **1,1 %** |
| Regen 1280×800 | 49,5 % | **0,8 %** |
| Regen 1920×1080 | 40,1 % | **1,7 %** |

Im Endlauf (`pre-race-view-smoke`, Regen mit Eröffnungsflug, klar, Schnee und Regen ohne Flug in je drei Größen, 12 Bilder) liegt der Anteil bei **0,1–2,3 %**.

Grenze der Messung: Differenz zweier x11grab-Bilder (Helligkeit > 12 %), also nur eine Näherung; die Zone ist die Mitte unter dem Countdown (Kart-Breite ± 100 Einheiten, 120 bis 260 Einheiten unter der Mitte). Der Rest nachher stammt aus bewegten Bildteilen (Regen, Partikel; nicht einzeln untersucht). Ein Bild ist nur gültig, wenn sich das Gesamtbild seit dem Countdown-Bild um > 5 % geändert hat (die Anzeige gibt oft das alte Bild zurück; ein Lauf wurde so verworfen und wiederholt).

### E4.3 Layout-Audit (HUD-Uhr 2, Countdown) und GUI-Knoten

| | vorher | nachher |
|---|---|---|
| Befunde (`clipped`, `edge`, `margin`, `small`, `overlaps`, `spill`) | 0 | 0 |
| `tight` | 0; **1 auf Schnee** | 0 |
| kleinste Versalhöhe 1280×720 / 1920×1080 | 11,70 (Schnee) bis 13,01 (klar) / 19,15 px | **13,01 in allen vier 1280×720-Fällen / 19,52 px** |
| Einträge des Audits (Textknoten, die der Spieler sieht) | 28–29 | 37–38 |
| GUI-Knoten des Renn-HUD (`HUD_NODES`, Grenze 1000) | 535 | 550 |

### E4.4 Reine Lua-Tests (UNIT)

| Suite | Ergebnis |
|---|---|
| `tests/grid_tyre_input.lua` (neu) | `GRID TYRE INPUT PASS: 14` mit dem **echten** Router und den echten Geräten: ein Druck = ein Schritt (Pfeile, A/D), gehaltene Taste = ein Schritt, D-Pad, Stick (kleiner Ausschlag nichts), Gas/Drift/Confirm ändern nichts, nach dem Start gesperrt, Co-op liest nichts, nach dem Ereignis sind die Geräte **geleert** (das Kart sieht bei GO nichts davon). **Mutationsprobe:** ohne die Router-Änderung scheitert die erste Prüfung. |
| `tests/tyre_choice.lua` | 2221 → **2836** Prüfungen: die beiden Seiten des Rades sind zwei Kanten, jede Mischung trägt `score` und `loss` (60 Seeds, zwei Strecken), die beste steht bei 0, der `score` **ist** der der Prognose, ohne `scores` kein `loss`, `grid_tyres` folgt der Auswahl immer |
| `tests/ui_text_fit.lua` | 364 → **416**: jede mögliche Himmels- und Straßenzeile, Chips, Mischungsnamen, „wofür“, Griffzeilen (bis -99 %), Tags, Kopf und Hinweis passen in ihre Spalte bei 18 Einheiten; Zeile eins (Name + Tag) und Zeile zwei (wofür + Griff) berühren sich nicht; die längste Fahrer-und-Kart-Zeile passt in 420 |
| `tests/hud_ui.lua`, `hud_model`, `hud_detail`, `hud_shapes` | PASS (1518 Prüfungen für `hud_ui`: die neuen Cluster liegen in allen sieben Fenstergrößen und drei HUD-Skalierungen im Fenster und überlappen nichts außer den erklärten Paaren) |
| `tests/test_validate_suite.py` | Modulzähler 112 |

### E4.5 Regression am Endstand

Die Läufe liefen auf dem Spielcode des Commits (1/3); danach änderten sich nur Probe, Werkzeug und Dokumentation.

| Prüfung | Ergebnis |
|---|---|
| `./tools/validate` (voll, `nice -n 10`) | **PASS**, Exit 0, 344 s: `LUA SUITE PASS: 120 modules in 324 s` (darunter `GRID TYRE INPUT PASS: 14`, `TYRE CHOICE PASS: 2836`, `HUD UI PASS: 1518`, `UI TEXT FIT 416 checks`); `VALIDATION PASS: track, licenses, source hashes, 472 Lua files, world config and gameplay`; `Ran 404 tests … OK` |
| `./tools/defold build` | **PASS** (44 s) |
| `./tools/defold smoke` | **PASS** (306 s; `RUNTIME PASS: five drivers, Bullet ground/ramp queries, three valid laps`) |
| `./tools/defold input-smoke` | **PASS** (58 s) |
| `./tools/defold menu-gamepad-smoke` | **PASS beim zweiten Lauf** (109 s). Der erste Lauf **scheiterte** im Hauptmenü (ein D-Pad-Druck bewegte den Fokus um zwei Zeilen, `SHELL_FOCUS MAIN_MENU 2` dann `3`), also bevor ein Rennen oder ein Countdown beteiligt war; dieselbe Probe ist schon in Paket 01 einmal im ersten Lauf gescheitert und beim Wiederholen grün gewesen ([02-design-system.md](02-design-system.md), Teil B); die Ursache habe ich nicht untersucht. Die Wiederholung war grün. |
| `./tools/defold intro-lifecycle-smoke` | **PASS** (55 s; Fokusverlust, pausierter Countdown, Fortsetzen, Wiederholen, ein GO je Sitzung) |
| `./tools/defold focus-gamepad-smoke` | **PASS** (250 s) |
| `./tools/defold hud-shots --sizes 1280x800 --cases live,tactics` | **PASS** (388 s; echter Rennweg mit Retry, HUD-Knoten 550 von 1000, die drei eingefrorenen Grid-Szenarien) |
| `./tools/defold pre-race-view-smoke --sizes 1280x720,1280x800,1920x1080` (der neue Befehl) | **PASS** (416 s; 18 Läufe, alle im ersten Anlauf: die vier `grid-*` in drei Größen, `steer`, `hold`, `pad`, `pause`, `retry`, `commit` bei 1280×720) |
| Semgrep (`tools/validation/security.yml`) auf den 15 geänderten Dateien unter `game`, `tests`, `tools` | **PASS**: 0 Funde, 0 Fehler |
| `git diff 87e485a -- game.project game/main game/render game/content assets` | leer; `game.project` SHA-256 weiter `ce8129984f02d4da…`; im `game/core` unterscheidet sich nur `pit/choice.lua` |
| Nicht ausgeführt (nicht berührt oder vorbestehend): `settings-smoke` (scheitert auf dem Vorher-Stand, F-09), `championship-ui-smoke`, `coop-smoke`, `menu-entry-smoke`, `driver-select-smoke`, `track-select-smoke`, `show-input`, `results-shots`, `layout-shots`, `pit-shots`, Co-op-Rennen | **NOT RUN** |

## E5. Offene Risiken und Entscheidungen

| ID | Status | Punkt |
|---|---|---|
| I-01 | `ERLEDIGT` im Folgeauftrag ([E7](#e7-folgeauftrag-fix-das-2026-11-14)); der Befund des Abschlussberichts steht unverändert dabei: | **Keine eigene Vorrennseite und kein Halten auf dem Grid.** Eine Seite, die auf „Start“ wartet, wäre ein Pflichtschritt vor **jedem** Rennen (Einzelrennen, Meisterschaft, Co-op, Wiederholen) und ein Eingriff in den Rennablauf; der Auftrag verbietet zusätzliche Pflichtdialoge, und `docs/pit-strategy.md` legt fest, dass nichts auf jemanden wartet. Die Startaktion bleibt: START RACE im Setup, Enter / A im Eröffnungsflug, danach der automatische Countdown. Das Panel sagt jetzt, dass die Wahl **bei GO sperrt**. |
| I-02 | `ERLEDIGT` im Folgeauftrag (E7); Befund des Abschlussberichts: | **Wiederholen** (Pause → RETRY) baut eine neue Sitzung: die Auswahl springt auf die Empfehlung zurück, auch wenn der Spieler vorher bewusst eine andere gewählt hatte (`retry-rain`: `retry_keeps_pick=false`, die neue Auswahl wird auch tatsächlich gefahren, R01). Sie zu übernehmen braucht Zustand über `restart` in `game/main/bootstrap.script`/`shell.lua` und die Annahme, dass dasselbe Wetter wiederkehrt; nicht gebaut (außerhalb des Pakets). |
| I-03 | `ERLEDIGT` im Folgeauftrag (E7: Wartezeit 10 s plus Countdown 3 s, wenn eine Entscheidung ansteht); Befund des Abschlussberichts: | Das Fenster zum Wählen ist **3 s Spielzeit** (der Countdown). Während des Eröffnungsflugs ist das HUD verdeckt; das Panel dort zu zeigen hieße, das HUD in den Flug zu holen. Eine gehaltene Taste wiederholt nicht (eine Bewegung = ein Schritt, Taste oder Stick müssen zurück); bei zwei Mischungen reicht ein Schritt. |
| I-04 | Maus und Co-op `ERLEDIGT` im Folgeauftrag (E7), neue Reifenarten und Wettermodelle bleiben `NOT IMPLEMENTED` (Auftrag); Befund des Abschlussberichts: | Mausauswahl der Mischung (das Rennen wird per Tastatur oder Pad gefahren; das HUD hat keine Treffer), Reifenwahl im Co-op (zeichnet kein Panel; die Wahl der beiden Menschen bleibt die Empfehlung, und der Router liest dort bewusst nichts), dritte Mischung / neue Reifenarten und Wettermodelle (ausdrücklich nicht Teil des Pakets). |
| I-05 | `INFO` | Die Griffzahl ist relativ zur besten **angebotenen** Mischung und ein Schätzwert (die Prognose ist unsicher); sie ist keine Rundenzeit. Bei zwei fast gleichen Mischungen kann die empfohlene Zeile `-1% GRIP` tragen, weil SPEED gewinnt, solange keine andere um mehr als 0,6 Punkte besser ist (`recommend_margin`). |
| I-06 | `INFO` | Probe: ein Lauf mit zu spät eingetroffenen Tasten (die Maschine war belegt) ließ den 3-s-Countdown vorbeiziehen; der Fall wird bis zu dreimal wiederholt (`pre-race-view-smoke`). Ein Zeiger oder eine Taste des Benutzers über dem sichtbaren verschachtelten Fenster stört einen Lauf (drei Läufe der Messreihe, wiederholt). |
| I-07 | `NOT TESTED` | Echte Gamepads (Familien, zwei Pads), Co-op-Rennen, die Strecken Cathedral Circuit und Thunderforge (dasselbe Panel, nicht einzeln aufgenommen), `FIRST TIME PER TRACK` mit gemerktem Flug, HUD SCALE 90 / 120 % mit Panel (die Cluster-Rechtecke sind getestet, das Panel selbst nicht aufgenommen), HUD DETAIL COMPACT mit dem neuen Panel (die Ansicht wird von `detail.apply` nicht berührt, nicht aufgenommen), Touch, Steam Deck/Gamescope (ohne Preset), Windows/macOS, native 2560×1600, Release-Engine, GPU-Zeit und Draw Calls des Panels, Sichtprüfung durch den Auftraggeber auf einem echten Bildschirm. |

**Genehmigungspflichtige Diffs: keine** (`game.project`, App-Manifest, `game/main` unverändert; Stand des Abschlussberichts, im Folgeauftrag kommen `game/main/shell.lua` +11 Zeilen und das optionale Warten in `game/core/race/manager.lua` dazu, E7.3).

## E6. Reproduzieren

```sh
python3 tools/validation/run_lua.py tests/grid_tyre_input.lua    # Router + Geräte + Wahl (GRID TYRE INPUT PASS: 14)
python3 tools/validation/run_lua.py tests/tyre_choice.lua        # Regeln, Griffzahlen, Auswahl = Rennreifen (TYRE CHOICE PASS: 2836)
python3 tools/validation/run_lua.py tests/ui_text_fit.lua        # Textbreiten aller Panel-Texte (UI TEXT FIT 416)
./tools/defold pre-race-view-smoke --sizes 1280x720,1280x800,1920x1080      # alle Fälle; grid-* je Größe, die übrigen einmal
./tools/defold hud-shots --sizes 1280x720 --cases tactics                  # die drei eingefrorenen Szenarien (build/evidence/hud/1280x720/tyres-*.png)
# Vorher/Nachher von Hand, eingefrorene Archive: RIFF_PROJECT_FILE=<archiv>/game.projectc, dann
python3 tools/validation/pre_race_view_probe.py <archiv>/engine/x86_64-linux/dmengine 1280x720 <fall> <tag>      # Fälle: grid-<rain|clear|snow|auto>-<show|skip> steer-<s> hold-<s> pad-<s> pause-<s> retry-<s> commit-<s>
```

`RIFF_PRERACE_STRICT=0` zeichnet jeden Fall auf, ohne zu scheitern (für Messungen auf dem Vorher-Stand), `RIFF_PRERACE_AUDIT=1` schaltet das HUD-Layout-Audit zu, `RIFF_PRERACE_EVIDENCE` setzt den Ausgabeordner. Die Probe läuft in einem verschachtelten X-Display (`xvfb-run` oder die Ersatzkopie `build/scratch/bin/xvfb-run`); das Fenster ist auf dem Desktop **sichtbar**, der Bildschirm darf nicht gesperrt sein und kein Zeiger darüber stehen.
Vorher-Stand: `build/prerace-pkg07-before-frozen` (`87e485a` plus nur Protokollzeilen), Nachher-Stand: `build/prerace-pkg07-after-frozen` (je ≈ 175 MB, löschbar mit `rm -rf`, nicht in Git).

## E7. Folgeauftrag „fix das“ (2026-11-14)

Auftrag des Projektinhabers nach dem Abschlussbericht: die dort genannten offenen Punkte beheben (keine eigene Vorrennseite / kein Halten auf dem Grid, Wiederholen vergisst die Wahl, das Wählfenster ist nur der 3-s-Countdown, keine Mausauswahl, keine Reifenwahl im Co-op, keine neuen Reifenarten).
Ausgangspunkt für „vorher“ ist der Stand des ersten Pakets (`build/prerace-pkg07-after-frozen`, Commit `552322e`), „nachher“ ist `build/prerace-pkg07-followup-after-frozen`. Messaufbau wie oben.

### E7.1 Entscheidungen

| Punkt | Entscheidung und Begründung |
|---|---|
| Halten auf dem Grid (I-01, I-03) | **Gebaut, aber ohne Pflichtschritt.** Das Grid wartet **höchstens 10 s** (Spielzeit) und startet den Countdown dann **von selbst**; **Enter, A, Start oder ein Klick auf START RACE** beenden das Warten sofort. Es wartet **nur, wenn die Prognose eine Entscheidung verlangt** (die Empfehlung ist nicht SPEED oder ein Abschnitt des Rennens ist nicht DRY, `choice.needs_call`); bei einer trockenen Prognose startet der Countdown wie immer. Nur Solo mit genau einem Menschen (Co-op hat seinen eigenen Ablauf). Eine Pause zählt nicht mit, der Eröffnungsflug auch nicht. Schalter für Entwicklung: `racing.grid_hold=0` (alter automatischer Start). Das Panel gewinnt damit **10 s + 3 s Wahlzeit** statt 3 s. |
| Wiederholen (I-02) | Die Wahl wird für **dasselbe Rennen** (gleicher Seed, also gleiche Prognose) behalten; ein neues Rennen (anderer Seed) ignoriert sie. Die Empfehlung bleibt die der Prognose, nur die Auswahl wird übernommen. |
| Maus | Ein Klick auf eine Mischungskarte wählt sie, ein Klick auf START RACE startet (nur solange das Grid wartet). Die Zeigerposition kommt von der Engine im **Projekt-Koordinatenraum** (1280 × 720, über das Fenster gestreckt) und wird vor der FIT-Skalierung in Fensterpixel zurückgerechnet. |
| Co-op | Ein schlanker Streifen je Bildschirmhälfte („P1 TYRES / LOCKS AT GO“, zwei Karten mit Name, Griff und Zustand, „STEER < > TO CHANGE“). Jedes Gerät lenkt die Wahl **seines eigenen** Platzes (Tastatur = P1, Pad = P2). Im Co-op gibt es **kein Warten** und keine Mausauswahl. |
| Neue Reifenarten | **Nicht gebaut**, bewusst: eine dritte Mischung ändert Reifenmodell, Boxenstrategie, KI-Wahl und Balance (Tuning), nicht die Oberfläche; der Auftrag des Pakets schließt es aus. Es braucht ein eigenes Paket mit Entwurf und Freigabe. |

### E7.2 Befund vor dem Folgeauftrag (RAN, Stand `552322e`, 1280×720)

| Fall | Ergebnis |
|---|---|
| `auto-rain` | T00 / T01 / T02 **FAIL**: das Grid wartet nicht, der Countdown beginnt sofort (`game_seconds_waited` 0,0) |
| `enter-rain` | N00 **FAIL** (nichts zum Beenden) |
| `click-rain` | K00 / K01 **FAIL**: ein Klick auf die Karte ändert nichts (kein Klick-Pfad) |
| `retry-rain` | R02 **FAIL**: nach Wiederholen steht wieder die Empfehlung |
| `grid-rain-skip` | W01 **FAIL** (die Regel „wartet genau bei einer Entscheidung“ ist dort nicht erfüllt) |

### E7.3 Änderungen

| Datei | Änderung |
|---|---|
| `game/core/race/manager.lua` | optionales `race.hold` / `hold_total`; `M.start(race,force)`, `M.release`; `M.step` zählt das Warten nur im Zustand `ready`, nicht bei Pause und nicht während der Eröffnung. **Ohne `hold` ist das Verhalten das alte.** Countdown, GO, Rennuhr, Wetter und Physik unberührt. |
| `game/core/pit/choice.lua` | `needs_call`, `hold_seconds` (10 s), `select(session,id,name)`, übernommene Wahl in `init` (`options.tyre_picks`), `hold` in der Ansicht |
| `game/main/shell.lua` | setzt das Warten vor Eröffnung bzw. Countdown (`present`, `retry`), Kommando `release_grid`; `racing.grid_hold=0` schaltet es ab |
| `game/app/flow.lua`, `race_options.lua` | Kommando `grid_start` (Enter / A / Klick); die Wahl wird bei Wiederholen mit dem Seed gemerkt (`remember_tyres`) |
| `game/app/input_router.lua` | Enter / A / Start beendet das Warten **einmal** (Doppeltipp-Schutz), Lenken und Zeiger gelten auch auf dem wartenden Grid, `grid_click`; die Lenkung jedes Geräts geht an die Wahl seines Platzes (auch Co-op) |
| `game/ui/hud/tyre_layout.lua` (neu), `w_tyres.lua`, `present.lua`, `layout.lua`, `hud.lua` | Geometrie für Widget und Klicktest; START-RACE-Reihe (gold, mit ENTER / A) und ein cyanfarbener Balken für die verbleibenden Sekunden, „AUTO START n S“ im Titel; das große „PRESS ENTER / START TO RACE“ der Direktstart-Ansicht entfällt, solange das Grid wartet |
| `game/ui/coop/tyres.lua` (neu), `hud.lua`, `hud_layout.lua` | Co-op-Streifen je Bildschirmhälfte |
| `tests/grid_hold.lua` (neu, 74 Prüfungen), `grid_tyre_input` (+1), `ui_text_fit` (+24), `test_validate_suite.py` | siehe E7.5; Modulzähler 112 → **113** |
| `tools/validation/pre_race_view_probe.py`, `coop_tyres_probe.py` (neu), `tools/defold`, `menu_probe.py` | Probe: Wartende Grids, Fälle `auto`, `enter`, `click`, `held`, `retry`; `menu_probe.Run` hält den automatischen Start, solange eine Probe `racing.grid_hold` nicht selbst setzt (die übrigen Shell-Proben prüfen das Grid nicht) |

**Nicht geändert:** `game.project`, App-Manifest, `game/render`, `game/content`, `assets`; Prognose, Empfehlung, KI-Wahl, Reifenmodell, Boxen, Wetter, Physik, Schwierigkeit, Meisterschaft, Speicherformat (`state.launch.tyre_picks` lebt nur im Speicher), Musik. **Neu angefasst:** `game/main/shell.lua` (+11 Zeilen) und im `game/core` `race/manager.lua` (das optionale Warten) und `pit/choice.lua`.

### E7.4 Was die Messung unterwegs gefunden hat (und behoben wurde)

* Das Kommando hieß zuerst `start_race`; **diesen Namen hat schon der RACE-SETUP-Knopf der Streckenwahl**, Enter auf dem wartenden Grid öffnete deshalb die Schwierigkeitsseite (Lauf `enter-rain`: `SHELL_STATE DIFFICULTY` mitten im Rennen). Umbenannt in `grid_start`; `tests/grid_hold.lua` prüft, dass `flow.lua` das Kommando genau einmal behandelt.
* **Klicks trafen bei 1920×1080 die Karte nicht**: die Engine meldet den Zeiger im Projektraum (ein Klick auf Fensterpixel 1634,772 kommt als 1090,205 an). Bei 1280×800 hatte die falsche Annahme nur zufällig getroffen. Behoben (`tyre_layout.canvas`) und mit fünf Fensterformen getestet (1920×1080, 1280×800, 2560×1440, 1024×768, 2560×1080); `click-rain` läuft in drei Größen.
* Der Co-op-Streifen verschwand zuerst unter seinem eigenen Band (Zeichenreihenfolge); im Bild gefunden, behoben.

### E7.5 Testergebnisse

| Fall (RAN) | vorher (`552322e`) | nachher |
|---|---|---|
| `auto-rain` / `auto-snow`: von selbst nach 10 s | FAIL (T00–T02) | **PASS**, 9,98 s Spielzeit, Zähler `AUTO START 10 S` → `1 S` |
| `enter-rain` / `enter-snow`: Enter beendet das Warten, ein zweites Enter startet nichts | FAIL (N00) | **PASS**, 1,59 s / 1,58 s, ein Countdown, ein GO |
| `click-rain` bei 1280×720 / 1280×800 / 1920×1080: Klick auf die Karte, Klick auf START RACE | FAIL (K00, K01) | **PASS** (je 6 Prüfungen), Rennreifen = angeklickte Mischung |
| `retry-rain`: Auswahl nach Wiederholen | FAIL (R02, die Empfehlung kam zurück) | **PASS**: dieselbe Auswahl, dieselbe RECOMMENDED-Karte |
| `grid-*` (Regel „wartet genau bei einer Entscheidung“, W01) | W01 FAIL | **PASS** (klar: kein Warten, Regen / Schnee / Auto-Wetter: Warten) |
| `steer`, `held`, `pad`, `pause`, `commit` mit dem Warten | – | **PASS** (Pause friert die Zahl ein, A auf dem Pad startet) |
| Co-op (`coop_tyres_probe`, Tastatur P1 + virtuelles Pad P2) | – | **PASS** (Streifen in beiden Hälften gebaut, kein Skriptfehler, Wahl beider Spieler per Lenken geändert, siehe Bild) |

Reine Tests: `tests/grid_hold.lua` **74** Prüfungen (Manager: kein Warten = alt, Ablauf, Freigabe, Pause, Eröffnung; Regeln: wer wartet; `select`; übernommene Wahl und `remember_tyres`; Geometrie in fünf Fensterformen; Router: Enter, A, Start, Doppeltipp, Esc, Lenken, Klick auf Karte und START, Klick im Countdown und im Rennen), `tests/grid_tyre_input.lua` **15**, `tests/ui_text_fit.lua` **440** (Zählerwort, START-RACE-Reihe, Co-op-Streifen).

### E7.6 Bilder (`screenshots/package-07/`)

| Bild | Inhalt |
|---|---|
| `followup-wait__1280x720__compare.jpg` | links der Stand vorher (Countdown, kein START), rechts das wartende Grid mit START RACE ENTER / A und „AUTO START 10 S“ |
| `followup-wait-after__1280x800.jpg`, `followup-wait-after__1920x1080.jpg` | das wartende Grid in den beiden anderen Größen |
| `followup-coop__1280x720__default-vs-pushed.jpg` | Co-op: links die Vorwahl (RAIN) in beiden Hälften, rechts nach P1 Rechts (Tastatur) und P2 Stick rechts (Pad): SPEED gewählt |

### E7.7 Regression am Endstand

Die Läufe liefen auf dem Spielcode des Commits (1/3) `61c8372`; danach änderten sich nur Probe, Werkzeug und Dokumentation.

| Prüfung | Ergebnis |
|---|---|
| `./tools/validate` (voll, `nice -n 10`) | **PASS**, Exit 0, 345 s: `LUA SUITE PASS: 121 modules in 325 s` (darunter `GRID HOLD PASS: 74`, `GRID TYRE INPUT PASS: 15`, `TYRE CHOICE PASS: 2836`, `UI TEXT FIT 440 checks`); `VALIDATION PASS: track, licenses, source hashes, 474 Lua files, world config and gameplay`; `Ran 404 tests … OK` |
| `./tools/defold build` | **PASS** (50 s) |
| `./tools/defold smoke` | **PASS** (305 s; `RUNTIME PASS: five drivers, Bullet ground/ramp queries, three valid laps`) |
| `./tools/defold input-smoke` | **PASS** (57 s) |
| `./tools/defold menu-smoke` | **PASS** (241 s; Titel, Welt-/Streckenwahl, automatisches Rennen, Pause, Settings, Credits) |
| `./tools/defold coop-smoke` | **PASS** (366 s; echter Co-op-Weg mit Tastatur und Pad durch Lobby, Tour, Rennen, Pause, Neustart, Ergebnisse; die neuen Streifen sind dabei gebaut und gezeichnet) |
| `./tools/defold hud-shots --sizes 1280x800 --cases live,tactics` | **PASS** (169 s; echter Rennweg mit Retry, HUD-Knoten unter 1000, die drei eingefrorenen Grid-Szenarien) |
| `./tools/defold pre-race-view-smoke --sizes 1280x720,1280x800,1920x1080` | **PASS** (498 s; 23 Läufe, **alle im ersten Anlauf**: 13 Fälle bei 1280×720, dazu die vier `grid-*` und `click-rain` bei den beiden anderen Größen) |
| `./tools/defold menu-gamepad-smoke` | **erster Lauf FAIL** (Hauptmenü: ein D-Pad-Druck bewegte den Fokus um zwei Zeilen), **Wiederholung PASS** (120 s) |
| `./tools/defold intro-lifecycle-smoke` | **erster Lauf FAIL** (194 s; im Pausenmenü sprang der Fokus je Tastendruck um zwei Zeilen, „Pause action was not reached: main_menu“), **Wiederholung PASS** (57 s) |
| `./tools/defold focus-gamepad-smoke` | **erster Lauf FAIL** (4 von 39: M6, M7, M8b, M9, die Wiederhol- und Mehrfachschritt-Fälle; 431 s), **zweite Wiederholung PASS** (39 von 39, 255 s); die erste Wiederholung brach nach 44 s im Hauptmenü ab („Row not reached: settings“) |
| A/B zu den drei Proben | **dieselbe Probe auf der Engine des Standes vor dem Folgeauftrag (`552322e`)** lief im selben Zeitfenster ebenfalls rot (1 von 39: M2 „a fresh visit focuses the first row“ stand auf 7 statt 1), und dieser Stand war um 19:32 noch grün. Die Fehler betreffen den Fokus in Hauptmenü und Pausenmenü, also Bildschirme, die der Folgeauftrag nicht berührt (im Router ist nur der RACE-Zweig geändert). Wahrscheinlichste Ursache ist der **echte Mauszeiger des Rechners über dem sichtbaren verschachtelten Fenster** (Hover-Fokus, in Paket 04 so notiert); **bewiesen ist das nicht**, ich habe nur die Gegenprobe und die grünen Wiederholungen. |
| Semgrep (`tools/validation/security.yml`) auf den 23 geänderten Dateien unter `game`, `tests`, `tools` | **PASS**: 0 Funde, 0 Fehler |
| `git diff 87e485a -- game.project game/render game/content assets` | leer; `game.project` SHA-256 weiter `ce8129984f02d4da…`; neu angefasst: `game/main/shell.lua` (+11 Zeilen) und im `game/core` `race/manager.lua` und `pit/choice.lua` |
| Nicht ausgeführt: `settings-smoke` (scheitert auf dem Vorher-Stand, F-09), `championship-ui-smoke`, `driver-select-smoke`, `track-select-smoke`, `show-input`, `results-shots`, `layout-shots`, `pit-shots`, Co-op-Rennen mit dem Warten (gibt es nicht) | **NOT RUN** |

### E7.8 Offene Risiken nach dem Folgeauftrag

| ID | Status | Punkt |
|---|---|---|
| I-01…I-04 | `ERLEDIGT` | siehe E7.1; die Wartezeit von 10 s ist eine Gestaltungszahl (`choice.HOLD`), kein Spieldatum: wer sie kürzen will, ändert eine Zeile; wer sie abschaltet, setzt `hold_seconds` auf `nil` |
| I-09 | `INFO` | **Neuer Ablauf für Spieler:** bei einer Prognose mit Entscheidung dauert der Start bis zu 10 s länger, wenn niemand Enter drückt. `validate` kennt das Warten nur über Unit-Tests und die Probe; die übrigen Shell-Proben laufen mit `racing.grid_hold=0` auf dem alten Ablauf (sie prüfen das Grid nicht). |
| I-10 | `NOT TESTED` | Co-op: der Streifen ist in einem echten Lauf zu sehen und die Lenkung beider Geräte geprüft, aber nur bei 1280×720 und nur im Countdown (3 s); keine Mausauswahl und kein Warten im Co-op (gewollt); `coop-smoke` siehe E7.7 |
| I-11 | `INFO` | Die Auswahl über Wiederholen gilt für dasselbe Rennen; „Race Again“ aus den Ergebnissen startet ein neues Rennen und beginnt wieder bei der Empfehlung. |
| I-12 | `NOT IMPLEMENTED` | Neue Reifenarten (eigenes Paket, siehe E7.1). |
| I-13 | `NOT TESTED` | Echte Gamepads (Familien), Touch, Steam Deck, Windows/macOS, 2560×1600, Sichtprüfung durch den Auftraggeber; HUD SCALE 90 / 120 % mit dem START-Knopf (die Klickrechtecke skalieren, im Test, nicht aufgenommen). |

---

# Teil F — Paket 08: Meisterschaftsübersicht und Fortsetzen-Flow

Stand: 2026-11-14, Branch `ui-ux-sprint-2-package-08-championship-overview` (Ausgangspunkt `main @ f7c2a7e`). Auftrag: Metal World 1 als kohärente fünfteilige Meisterschaft mit eindeutigem nächsten Schritt zeigen, ohne Regeln, Punkte oder Freischaltung zu ändern; nur dieses Paket.
Belegklassen: **RAN** = in der laufenden Engine gemessen (`tools/validation/championship_overview_probe.py`, Rohdaten in `artifacts/championship-overview/`), **UNIT** = reiner Lua-Test, **CODE** = aus dem Quelltext gelesen.
Messaufbau: je Fall ein eigener Engine-Lauf mit Wegwerf-Profil im verschachtelten X-Display (Tastatur über XTest, Pad über uinput, nie auf dem Desktop), der **echte Spielerweg** Titel → Hauptmenü → WORLD CHAMPIONSHIP bzw. CONTINUE CHAMPIONSHIP. Die gespeicherte Meisterschaft kommt aus den Probe-Fixtures `racing.menu_series=…` (`game/app/campaign_probe.lua`, nur mit `racing.menu_probe=1`): sie beenden die Rennen über die **echte** `manager.accept`, sodass Punkte, Tabelle und Route die Produktionsregeln sind. Die Spielerin fährt die fünf Rennen als 2., 4., 1., 6., 3. (20, 13, 25, 9, 16 Punkte der Meisterschaftspunkte-Tabelle). Erwartungswerte (Platz, Punkte, Spitzenreiter, Abstand) rechnet die Probe **unabhängig** aus Punktetabelle und dokumentiertem Gleichstandsrang (`oracle()`), nie aus dem Bildschirm.
Vorher = `build/champ-pkg08-before-frozen` (Stand von `f7c2a7e` plus **nur** Fixtures und Protokollzeilen), Nachher = `build/champ-pkg08-after-frozen`.

Wie die Vorher-Spalte der Tabelle F4.1 zu lesen ist: die Probe prüft den **Auftrag** (Karte, Zustandswörter, Finale zuerst, Hinweise), nicht den alten Stand; ein `FAIL` des Vorher-Standes ist deshalb nur dann ein Defekt, wenn er in F1.2 unter O-01…O-05 steht. Die Wörter der Route (R03, R04) und die fehlende Karte (S0x) sind Gestaltungsänderungen, keine Fehler des alten Stands.

## F1. Befund vor der Änderung

### F1.1 Was die Meisterschaft im Spiel ist (CODE, UNIT)

* **Gespeicherter Zustand** (`core/championship/{manager,save}.lua`, `profile.championships`): `active[world_id]` = die Serie mit `results[i] = {race_id, track_id, rows[12]}` (Platz, Status `finished` / `dnf` / `dsq`, Punkte je Fahrer), `current_race_index`, `completed`, `champion_id`, **`ceremony_seen`** (Fortschrittsflag des Finales), `driver_id`, `difficulty`, `track_ids[5]`, `driver_ids[12]`; `recovery[world_id]` = Daten einer Serie, die beim Laden die Prüfung nicht bestand (der Lader behält sie, **spielt nie still ein ungewisses Rennen nach**). Summen, Tabelle und Bewegung werden bei jedem Lesen neu berechnet (`rules.table`, `rules.movements`; Rang: Punkte, dann mehr Siege/zweite Plätze …, dann der Platz im letzten Rennen, dann die Fahrer-Id); das nächste Rennen ist `manager.next(run) = track_ids[#results+1]`.
* **Fortsetzen** (`app/championship_flow.lua continue`) verweigert: Welt nicht installiert, geänderte Streckenliste, ein Fahrer nicht mehr im Roster, Speichern schlägt fehl. Das Hauptmenü bietet `CONTINUE CHAMPIONSHIP` (erste Zeile, Fokus) nur an, wenn Fortsetzen wirklich gelingt (Paket 04, `main_menu/model.lua resumable`, per Test an `continue()` gebunden). `start()` fragt vor dem Ersetzen einer laufenden, unlesbaren (`recovery`) Serie; eine beendete wird ohne Frage ersetzt.
* **Die Übersicht ist der Hub** (`CHAMPIONSHIP_SETUP`, Schritt `setup`; `ui/championship/hub*.lua`, UI-Rework 2.0): Welt, gewählter Fahrer, Schwierigkeit, die fünf Rennen mit Strecken-Bild und dem echten Ergebnis des Spielers, das nächste hervorgehoben, **eine** große Primäraktion. Auf Wunsch STANDINGS (`CHAMPIONSHIP_STANDINGS`, zwölf Zeilen mit Bewegung), Zurück ins Hauptmenü.

### F1.2 Gemessene Befunde auf dem unveränderten Stand (RAN, 1280×720, Quelle `before/`)

| ID | Befund | Messung |
|---|---|---|
| O-01 | **Der Gesamtstand steht nur als 18-px-Text am Ende der Metazeile** („… / SERIES #3  33 PTS“), über dem Traversengerüst der 3D-Bühne; kein Spitzenreiter, kein Abstand, kein Fortschritt. Bei einer Serie ohne beendetes Rennen steht dort „SERIES #5  0 PTS“ (ein Platz unter zwölf Fahrern mit 0 Punkten, entschieden allein von der Fahrer-Id). | `hub-partial` meta `5 RACES / 12 DRIVERS / 125 POINTS / SERIES #3 33 PTS`; `hub-roster` / `hub-tracks` `SERIES #5 0 PTS` / `SERIES #6 0 PTS` (die Zahl ist die Reihenfolge der Serien im Profil, hier die Fixture-Folge) |
| O-02 | **Eine beendete Meisterschaft sieht aus wie eine neue Startseite**: fokussierte Primäraktion `START NEW CHAMPIONSHIP` (Unterzeile `5 RACES / HEADLINER / 7 LAPS`), Fahrer „A CHANGE“, Schwierigkeit „< >“; das nie gesehene Finale liegt im kleinen Zweitknopf, nichts sagt, dass die Serie zu Ende ist oder wie. | `hub-done`: `primary=START NEW CHAMPIONSHIP`, Fokus `champ_start`, Zweitknöpfe `WATCH THE FINALE / FINAL STANDINGS / BACK`; **`finale` (Enter auf dem fokussierten Knopf): Zustände `RACE_LOADING, RACE_INTRO, RACE`** – ein Enter ersetzt die beendete Serie samt ungesehenem Finale durch Rennen 1 einer neuen |
| O-03 | **Ein unlesbarer Spielstand ist unsichtbar**: der Hub zeigt eine frische Meisterschaft; `START CHAMPIONSHIP` öffnet die allgemeine Frage „Replace active progress?“, die den Schaden nicht nennt. | `hub-damaged`: Meta ohne Serienbezug, `primary=START CHAMPIONSHIP`, Route „UP NEXT / IN SEQUENCE“ |
| O-04 | **Eine nicht fortsetzbare Serie wird als fortsetzbar angeboten**: fokussiertes `CONTINUE CHAMPIONSHIP`, ein Druck endet in einer Fehlerzeile (Einzeiler oben links, 18 px), keine andere Aktion ist fokussiert; die Route zeigt die Strecken der Welt statt der der Serie. | `hub-roster` / `hub-tracks`: `primary=CONTINUE CHAMPIONSHIP`, Fokus `champ_resume`, Route in der Weltreihenfolge (bei `tracks` stand die Serie vertauscht); `confirm-roster`: Enter → Fehlerzeile „This series requires its original driver roster. Start a new championship.“, `confirm-tracks`: „The saved series requires its original track configuration.“ |
| O-05 | Die Route sagt „UP NEXT“ und „IN SEQUENCE“ (der zweite Satz bedeutet nichts) und ein abgeschlossenes Rennen trägt kein Zustandswort; **„RACE 01“ in Cyan auf dem hellen Foto hat im Layout-Audit ein Kontrastverhältnis von 2,61–2,67** (ein Text unter der Untergrenze des Audits, in allen vier Zuständen). | `route`; `before-audit`: `min_contrast` 2,61 / 2,61 / 2,67 / 2,67, `low_contrast_items` 1 |
| – | **Richtig war schon (zu den Prüfungen unten):** fünf Karten in der konfigurierten Reihenfolge, Zustand erledigt / nächstes / später stimmt, jede erledigte Karte nennt den **echten** Platz und die Punkte des Spielers (Orakel), der Gesamtstand stimmt mit der Rechnung der Regeln, ein Enter auf dem Hub (oder auf der ersten Zeile des Hauptmenüs) lädt das richtige nächste Rennen, STANDINGS → Esc → Hub → Esc → Hauptmenü. | siehe F4 |

## F2. Änderungen

| Datei | Änderung |
|---|---|
| `game/ui/championship/hub_model.lua` | `M.standing(m)` (Karten-Texte: Platz, Punkte, Spitzenreiter und Abstand / „YOU LEAD“ / Champion, Fortschrittszeile), `m.series` um `count`, `ordinal`, `gap`, `leader_name`, `second_name`, `ahead` erweitert (alles aus `rules.table`, nichts neu gerechnet; ein Fahrer, der das Roster verlassen hat, wird mit seiner Id benannt statt `nil`), `m.blocked` (dieselbe Prüfung wie `continue()`: `main_menu/model.lua resumable`), `m.recovery` (Daten unter `championships.recovery`), `m.notice`, Routen-Karten mit `label` und `chip` (`NEXT RACE` / `LATER` / `ON HOLD`, `DONE`), die Route einer gespeicherten Serie nutzt **deren** Streckenliste, **`WATCH THE FINALE` ist die Primäraktion einer beendeten Serie, deren Finale nie gesehen wurde**, `secondary_layout` (Breite und Abstand der Zweitknöpfe). Punkte, Rang, Freischaltung, `manager`, `rules`, Speicherformat **unverändert**. |
| `game/ui/championship/hub_card.lua` (neu) | Karte oben rechts (560 × 92 Einheiten, frei von Traversengerüst und Fehlerzeile): Serienstand (Kopfzeile, Platz in Gold, Punkte, Spitzenreiter-Zeile, ein Kästchen je gefahrenes Rennen) oder – an derselben Stelle – die Warnung (Titel in Warnfarbe, Grund, gerettete Standzeile). Reine Zeichnung; jeder Text kommt aus dem Modell. |
| `game/ui/championship/hub_route.lua` | Zustandswort in der Kartenecke (`DONE`), Zeile unter dem Namen aus dem Modell (`2ND / +20 PTS`, `DNF / +0 PTS`, `NEXT RACE`, `LATER`, `ON HOLD`), eine dunkle Platte hinter Rennnummer und Zustandswort (lesbar auch auf hellem Foto). |
| `game/ui/championship/hub.lua` | Metazeile ohne Serienzahl (die trägt jetzt die Karte), Karte eingebaut, Zweitknöpfe über `secondary_layout`, Protokollzeile `SHELL_HUB_FACTS` (nur `racing.menu_probe=1`). |
| `game/ui/championship/setup.lua` | Die Ersetzen-Frage nennt, was ersetzt wird: `Replace damaged progress?` / `Replace saved progress?` mit eigenem Text und `Keep It` statt `Keep Progress`; die allgemeine Frage bleibt für eine laufende, lesbare Serie. Protokollzeile `SHELL_CHAMP_CONFIRM`. |
| `game/app/campaign_probe.lua`, `game/app/controller.script` | Fixtures `racing.menu_series=partial:N[:dnf]`, `done`, `damaged` (über die echte `manager.accept`; nur `racing.menu_probe=1`), `SHELL_RACE_CONTEXT` trägt `track` und `race_index`. |
| `tests/championship_hub.lua` (70 → **256** Prüfungen), `tests/ui_text_fit.lua` (440 → **790**) | siehe F4.5 |
| `tools/validation/championship_overview_probe.py`, `tools/defold` (`championship-overview-smoke`) | Messwerkzeug (F4). |
| `docs/ui-rework-2-0.md` (2.3), `docs/game-flow.md` | der Vertrag des Hubs (Zustände, Karte, Hinweise). |

**Nicht geändert:** `game.project`, App-Manifest, `game/main`, `game/render`, `game/content`, `assets`; im `game/core` **nichts** (Punkteberechnung, Rang, Freischaltung, Speicherformat, Lader, `championship_flow.lua` sind unverändert; `git diff f7c2a7e -- game/core game/app/championship_flow.lua game.project` ist leer).

**Gestaltungsentscheidungen:**
* Der Gesamtstand steht **als Karte oben rechts**, nicht als größere Metazeile: dort war am Bildschirm Platz (über der Bühne, unter der Titelzeile), ohne die linke Spalte (Fahrer, Schwierigkeit, Primäraktion, Route) zu verschieben. Vor dem ersten beendeten Rennen gibt es **keine** Karte (es gibt noch keinen Platz zu melden; ein Rang unter zwölf Fahrern mit 0 Punkten wäre eine Zufallszahl).
* „Aktuell“ und „nächstes Rennen“ sind in dieser Meisterschaft **dasselbe**: ein Rennen wird entweder ganz gefahren und gewertet oder gar nicht (es gibt kein halbes Rennen im Spielstand), das Spiel steht also immer vor dem nächsten. Die Karte heißt deshalb `NEXT RACE` (vorher `UP NEXT`); `IN SEQUENCE` hieß nichts und wurde `LATER`.
* Eine beendete Serie, deren Finale nie gesehen wurde, bietet **zuerst das Finale** an; „neue Meisterschaft“ ist der zweite Knopf. Eine versehentliche Eingabe überspringt es nicht mehr. Das Finale-gesehen-Flag (`ceremony_seen`) wird weiter nur vom Finale selbst gesetzt (`champ_done`).
* Eine Serie, die das Spiel nicht fortsetzen kann (Streckenliste geändert, Fahrer fehlt), bietet **kein Continue** an; das Hauptmenü hatte sie schon ausgeblendet (Paket 04). Die Primäraktion ist die neue Meisterschaft, **die vorher fragt** (`champ_start` → Ersetzen-Frage, unverändert), Fahrer und Schwierigkeit sind wieder frei; Rangliste (STANDINGS) bleibt offen. Der Spielstand wird **nicht angefasst**.
* Ein unlesbarer Spielstand (der Lader hat ihn unter `championships.recovery` behalten) wird benannt; nichts wird migriert, nichts gelöscht, solange die Spielerin nicht ausdrücklich `Start New` wählt.

## F3. Bilder (`screenshots/package-08/`, links vorher, rechts nachher; echter Spielerweg, 1280×720)

| Bild | Inhalt |
|---|---|
| `hub-new__1280x720__compare.jpg` | keine Meisterschaft: dieselbe Seite, Route mit `NEXT RACE` / `LATER`, keine Karte |
| `hub-partial__1280x720__compare.jpg`, `hub-late__…`, `hub-dnf__…` | zwei, vier, drei beendete Rennen (das zweite ein DNF): Karte oben rechts, DONE-Wort, Platz und Punkte je Karte |
| `hub-done__1280x720__compare.jpg` | beendete Serie, Finale nie gesehen: Karte `FINAL STANDING`, `WATCH THE FINALE` zuerst |
| `hub-damaged__1280x720__compare.jpg`, `confirm-damaged__1280x720__compare.jpg` | unlesbarer Spielstand: Hinweiskarte; die Frage nennt den Schaden |
| `hub-tracks__1280x720__compare.jpg`, `confirm-roster__1280x720__compare.jpg` | nicht fortsetzbare Serie: Hinweis statt `CONTINUE`; vorher endete Enter in der Fehlerzeile (links oben), nachher öffnet es die Frage |
| `finale-enter__1280x720__compare.jpg` | derselbe Enter auf dem fokussierten Knopf einer beendeten Serie: vorher beginnt Rennen 1 einer neuen Serie (Ladebild nicht aufgenommen; die Zustände stehen in F1.2), nachher die Finale-Bühne |
| `after-finale-seen__1280x720.jpg` | zurück vom Finale: die Serie bleibt sichtbar, `START NEW CHAMPIONSHIP` kommt jetzt zuerst |
| `after-hub-{partial,done,damaged}__{1280x800,1920x1080}.jpg` | dieselben Zustände in den beiden anderen Fenstergrößen |

## F4. Testergebnisse

### F4.1 Prüfungen je Lauf (vorher → nachher; `artifacts/championship-overview/`)

| Fall | Größe | vorher | nachher |
|---|---|---|---|
| `hub-new` | 1280x720 | 9 PASS, **1 FAIL (R03)** | 10 PASS |
| `hub-partial` | 1280x720 | 9 PASS, **8 FAIL (R03, R04, S01, S02, S03, S04, S05, S06)** | 17 PASS |
| `hub-dnf` | 1280x720 | 9 PASS, **8 FAIL (R03, R04, S01, S02, S03, S04, S05, S06)** | 17 PASS |
| `hub-late` | 1280x720 | 9 PASS, **8 FAIL (R03, R04, S01, S02, S03, S04, S05, S06)** | 17 PASS |
| `hub-done` | 1280x720 | 7 PASS, **9 FAIL (R04, S01, S02, S03, S04, S05, S06, A01, A02)** | 16 PASS |
| `hub-damaged` | 1280x720 | 7 PASS, **4 FAIL (R03, N01, N02, N03)** | 11 PASS |
| `hub-roster` | 1280x720 | 6 PASS, **5 FAIL (R02, R03, N01, N02, N03)** | 11 PASS |
| `hub-tracks` | 1280x720 | 5 PASS, **6 FAIL (R01, R02, R03, N01, N02, N03)** | 11 PASS |
| `resume` | 1280x720 | 3 PASS, 1 N/A | 4 PASS |
| `menu` | 1280x720 | 4 PASS, 1 N/A | 5 PASS |
| `back` | 1280x720 | 7 PASS | 7 PASS |
| `finale` | 1280x720 | 1 PASS, **4 FAIL (F00, F01, F02, F03)** | 5 PASS |
| `confirm-damaged` | 1280x720 | 4 PASS, 1 N/A | 5 PASS |
| `confirm-roster` | 1280x720 | 1 PASS, **1 FAIL (C01)** | 5 PASS |
| `confirm-tracks` | 1280x720 | 1 PASS, **1 FAIL (C01)** | 5 PASS |
| `pad` | 1280x720 | 7 PASS, 1 N/A | 8 PASS |
| `mouse` | 1280x720 | 5 PASS, 1 N/A | 6 PASS |
| `pad-done` | 1280x720 | – | 6 PASS |
| `pad-damaged` | 1280x720 | – | 6 PASS |
| `pad-roster` | 1280x720 | – | 6 PASS |
| `hub-new` | 1280x800 | – | 10 PASS |
| `hub-partial` | 1280x800 | 9 PASS, **8 FAIL (R03, R04, S01, S02, S03, S04, S05, S06)** | 17 PASS |
| `hub-done` | 1280x800 | 7 PASS, **9 FAIL (R04, S01, S02, S03, S04, S05, S06, A01, A02)** | 16 PASS |
| `hub-damaged` | 1280x800 | 7 PASS, **4 FAIL (R03, N01, N02, N03)** | 11 PASS |
| `hub-tracks` | 1280x800 | – | 11 PASS |
| `back` | 1280x800 | – | 7 PASS |
| `hub-new` | 1920x1080 | – | 10 PASS |
| `hub-partial` | 1920x1080 | 9 PASS, **8 FAIL (R03, R04, S01, S02, S03, S04, S05, S06)** | 17 PASS |
| `hub-done` | 1920x1080 | 7 PASS, **9 FAIL (R04, S01, S02, S03, S04, S05, S06, A01, A02)** | 16 PASS |
| `hub-damaged` | 1920x1080 | 7 PASS, **4 FAIL (R03, N01, N02, N03)** | 11 PASS |
| `hub-tracks` | 1920x1080 | – | 11 PASS |
| `back` | 1920x1080 | – | 7 PASS |

`N/A` heißt: der Vorher-Stand druckt die geprüfte Größe nicht (Rennindex, Titel der Frage); kein Bestehen. Die Prüfungen: H00/H01 Fakten und keine Fehlerzeile · R01 fünf Karten in der Reihenfolge **der Serie** · R02 Zustände erledigt / nächstes / später (`ON HOLD` bei nicht fortsetzbarer Serie) · R03 die Zeile unter dem Namen (der **echte** Platz und die Punkte des Spielers, DNF mit `+0 PTS`, `NEXT RACE`, `LATER`) · R04 `DONE` in der Ecke · S01…S06 die Karte (Platz, Punkte, Fortschrittszeile, Spitzenreiter und Abstand, keine zweite Serienzahl in der Metazeile) · A01…A03 die fokussierte Primäraktion und der nächste Schritt · N01…N03 Hinweiskarte und Aktion bei unlesbarem / nicht fortsetzbarem Stand · U/M das richtige nächste Rennen (Rennen 3, Cathedral Circuit) mit einem Enter · K Standings und Zurück ohne Änderung (Hub-Fakten **und** Profildatei bleiben gleich) · F Finale und Rückkehr · C Frage vor dem Ersetzen: Titel, Speicherstand unberührt, Esc behält alles, `Start New` startet Rennen 1 · D/P/Q dieselben Wege nur mit dem virtuellen Pad (keine Tastatur) · X Zeiger · E01 keine Skript- oder Ressourcenfehler.

Die Erwartungen für Platz, Punkte, Spitzenreiter und Abstand rechnet die Probe unabhängig (`oracle()`); sie stimmten in allen vier Teilzuständen mit den Zahlen des Spiels überein (3. mit 33 / 2. mit 45 / 2. mit 67 / 1. mit 83 Punkten; Spitzenreiter Tex Rivers 41, Nia Solara 53, Rhythm Kaur 68). `pad-done` lief erst nach einer Probenkorrektur grün: das erste B in der Finale-Zeremonie überspringt deren Enthüllung (vorhandenes Verhalten, `skip()` in `ceremony.lua`), erst das zweite verlässt sie; die Probe drückt jetzt, bis die Zeremonie verlassen ist, und protokolliert die Zahl der Drücke (Tastatur 1).

### F4.2 Die Befunde, vorher → nachher (RAN, 1280×720)

| ID | vorher | nachher |
|---|---|---|
| O-01 | Metazeile `… / SERIES #3  33 PTS` (18 px); `SERIES #5  0 PTS` ohne Rennen | Karte: `SERIES STANDING / 2 OF 5 RACES DONE`, `3RD`, `33 PTS`, `LEADER TEX RIVERS / 41 PTS / 8 BEHIND` (S01–S06 PASS in `partial`, `dnf`, `late`, `done`); ohne beendetes Rennen keine Karte (`S00`) |
| O-02 | fokussiert `START NEW CHAMPIONSHIP`; ein Enter → `RACE_LOADING, RACE_INTRO, RACE` | fokussiert `WATCH THE FINALE`; Enter → `CHAMPIONSHIP_CEREMONY`; zurück: der Hub zeigt `START NEW CHAMPIONSHIP` zuerst, die Serie bleibt sichtbar (F00–F03 PASS, Tastatur und Pad) |
| O-03 | wie eine frische Meisterschaft; die Frage „Replace active progress?“ nennt keinen Schaden | Karte `THE SAVED SERIES CAN'T BE READ / YOUR CAREER AND TROPHIES ARE SAFE. / A NEW CHAMPIONSHIP REPLACES THE DAMAGED SERIES.`; Frage „Replace damaged progress?“; Esc ändert die Profildatei nicht (N01–N03, C01–C03 PASS) |
| O-04 | fokussiert `CONTINUE CHAMPIONSHIP`; Enter → Fehlerzeile; Route in Weltreihenfolge | Karte `THIS SERIES CAN'T BE CONTINUED` + Grund + gerettete Standzeile; fokussiert `START NEW CHAMPIONSHIP`; Enter → Frage „Replace saved progress?“; Route in der Reihenfolge der Serie, `ON HOLD` (N01–N03, R01–R03, C01–C04 PASS) |
| O-05 | Kontrast min. 2,61–2,67, 1 Text unter der Untergrenze | min. **5,18**, 0 Texte darunter (`after-audit`, drei Größen) |

### F4.3 Layout-Audit der Shell und GUI-Kosten (RAN; `racing.layout_audit=1`, Probe mit `RIFF_CHAMP_OVERVIEW_AUDIT=1`)

| Größe | Zustand | Befunde `clipped / edge / small / overlaps / spill` | `margin` (Hinweis) | kleinste Versalhöhe | min. Kontrast | Texte unter der Untergrenze |
|---|---|---|---|---|---|---|
| 1280×720 vorher | teilweise / beendet / unlesbar / nicht fortsetzbar | 0 / 0 / 0 / 0 / 0 | 12 | 13,01 px | 2,61 / 2,61 / 2,67 / 2,67 | **1** je Zustand |
| 1280×720 nachher | dieselben vier | 0 / 0 / 0 / 0 / 0 | 16–17 | 13,01 px | 5,18 | 0 |
| 1280×800 nachher | teilweise / beendet / unlesbar | 0 / 0 / 0 / 0 / 0 | 13 | 13,01 px | 5,18 | 0 |
| 1920×1080 nachher | teilweise / beendet / unlesbar | 0 / 0 / 0 / 0 / 0 | 16 | 19,52 px | 5,18 | 0 |

`margin` ist ein Hinweis (Text näher am Rand als das Menü-Band), kein Befund der Prüfliste: die linke Spalte des Hubs lag schon vorher darin; die Karte oben rechts und ihre zwei Flächen fügen vier hinzu. Die Texte stehen alle bei oder über der 18-Einheiten-Untergrenze (13,01 px bei 1280×720).

| Zustand | GUI-Knoten vorher | nachher |
|---|---|---|
| neu | 94 | 99 |
| teilweise (2 / 3 / 4 Rennen) | 94–96 | 114 |
| beendet | 102 | 123 |
| unlesbar | 94 | 104 |
| nicht fortsetzbar (`roster` / `tracks`) | 98 | 111 |

(`SHELL_NODES CHAMPIONSHIP_SETUP`, Maximum je Lauf; Shell-Grenze 1024.) GPU-Zeit und Draw Calls der neuen Flächen: **NOT MEASURED**.

### F4.4 Eingaben (RAN, `INPUTS` der Probe)

| Weg | Eingaben | Fall |
|---|---|---|
| Hauptmenü → Rennen 3 über die erste Zeile `CONTINUE CHAMPIONSHIP` | **1** (Enter) | `menu` |
| Hub → Rennen 3 über die fokussierte Primäraktion | **1** (Enter, kein Dialog dazwischen) | `resume` |
| Pad: Hub öffnen, STANDINGS (Runter, A), B, B, im Hauptmenü auf die erste Zeile (die Probe bewegt den Fokus nur nach unten: 6 × Runter statt 2 × Hoch), A → Rennen 3 | nur A / B / D-Pad, **keine Tastatur** | `pad` (P01–P07) |
| Hub → Zeiger: STANDINGS, CHAMPIONSHIP HUB, BACK, CONTINUE | je **1 Klick** | `mouse` (X01–X03, Rennen 3) |
| unlesbare / nicht fortsetzbare Serie → neues Rennen 1 über die Primäraktion | Enter (öffnet die Frage), Rechts, Enter = **3** | `confirm-*`, `pad-*` (Pad: A, Rechts, A) |
| …vorher bei nicht fortsetzbarer Serie | Enter (Fehlerzeile, Sackgasse), dann Runter, Rechts, Enter (NEW CHAMPIONSHIP), Rechts, Enter = **6** (aus dem Quelltext gezählt; die Probe stoppt vorher bei der Fehlerzeile) | `confirm-roster` (CODE) |

Neue Pflichtschritte: **keine.** Die Ersetzen-Frage (Standard: behalten) gab es schon und bleibt für laufende, unlesbare und nicht fortsetzbare Serien erhalten.

### F4.5 Reine Lua-Tests (UNIT)

| Suite | Ergebnis |
|---|---|
| `tests/championship_hub.lua` | 70 → **256** Prüfungen: fünf Karten in Reihenfolge für 0…5 beendete Rennen, Zustand und Zeile je Karte aus **Punktetabelle und Platzfolge** (nicht aus dem Modell), DNF / DSQ, Karte nach der Rangtabelle (Platz, Punkte, Spitzenreiter, Abstand), die Texte (führt, gleichauf, hinten, Champion), Primär- und Zweitaktionen je Zustand, Finale zuerst bis es gesehen ist, Hinweise (`roster`, `tracks`, beschädigt) mit unveränderter Profildatei, **das Modell verändert das Profil in keinem Zustand** (Abbild vorher = nachher), Zweitknöpfe mit Abstand ≥ 8 |
| `tests/ui_text_fit.lua` | 440 → **790**: jeder mögliche Text der Karte (alle Fahrernamen, größte Punktzahl, Plätze 1/2/12, Abstände bis 125), der Hinweise, der Routenkarten (Platz und Punkte für alle zwölf Plätze), der Frage und der Knöpfe (mit den Messwerten der Schrift) passt in seine Spalte bei 18 Einheiten |
| **Mutationsproben** | (A) Finale nie zuerst, (B) Prüfung auf Fortsetzbarkeit entfernt, (C) Karte nimmt die Punkte des Spitzenreiters: je ein Test scheitert (`a finished series whose finale was never watched offers the finale first`, `roster: the hub says why the series cannot be continued`, `the card shows 20 PTS`); danach wiederhergestellt |
| `championship`, `championship_setup`, `championship_navigation`, `championship_finish`, `championship_commit`, `ui_driver_select`, `ui_main_menu` | PASS (unverändert) |

### F4.6 Regression am Endstand

Die Läufe der Tabelle F4.1 liefen auf dem Stand vor der letzten Quelländerung (`m.recovery` nur ohne Serie, keine sichtbare Änderung bei den Fixtures); danach wurde `build/champ-pkg08-final-frozen` aus dem Endstand gebaut und `hub-new`, `hub-partial`, `hub-done`, `hub-damaged`, `hub-tracks`, `confirm-damaged`, `finale`, `pad`, `resume` bei 1280×720 wiederholt (**alle PASS**).

| Prüfung | Ergebnis |
|---|---|
| `./tools/validate` (voll, `nice -n 10`) | **PASS**, Exit 0, 343 s: `LUA SUITE PASS: 121 modules in 324 s` (darunter `CHAMPIONSHIP HUB PASS: 256`, `UI TEXT FIT 790 checks`); `VALIDATION PASS: track, licenses, source hashes, 475 Lua files, world config and gameplay`; `Ran 404 tests … OK` |
| `./tools/defold build` | **PASS** (52 s) |
| `./tools/defold smoke` | **PASS** (312 s; `RUNTIME PASS: five drivers, Bullet ground/ramp queries, three valid laps`); gleicher **Vorbehalt** (Lauf 22:55–23:00 unter Sperre; Laufzeit wie auf dem Stand davor, 306 s in Paket 07) |
| `./tools/defold championship-ui-smoke --device keyboard` / `--device gamepad` (1280×720) | **PASS** beide (je ≈ 2 min): Hub, Fahrerwahl, fünf Schwierigkeiten, Start, Fortsetzen, Standings, Karriere, Abbruch des Neustarts. **Vorbehalt:** sie liefen **nach** dem Start der Bildschirmsperre (`kscreenlocker_greet` seit 22:44:30, Läufe 22:48–22:53), die verschachtelte Fenster auf 1 fps drosselt (Memory „screen lock throttles nested Xwayland“); ein Durchlauf trotz Drosselung ist ein Bestehen, aber als Zeitnachweis nicht belastbar |
| `./tools/defold driver-select-smoke --cases browse,leak` (1280×800) | **PASS** (der Hub-Modell-Nutzer: laufende Serie, Hub ↔ STANDINGS); gleicher **Vorbehalt** (Lauf 22:53–22:55 unter Sperre) |
| `championship-overview-smoke` (der neue Befehl; Fälle einzeln mit `championship_overview_probe.py`) | alle Fälle der Tabelle F4.1 **PASS** auf dem Nachher-Stand: 1280×720 alle, 1280×800 und 1920×1080 `hub-*` und `back` |
| Semgrep (`tools/validation/security.yml`) auf den 11 geänderten Dateien | **PASS**: 0 Funde, 0 Fehler |
| `git diff f7c2a7e -- game.project game/main game/render game/content game/core game/app/championship_flow.lua assets` | leer; `game.project` SHA-256 weiter `ce8129984f02d4da…` |
| Nicht ausgeführt: `input-smoke`, `menu-gamepad-smoke`, `focus-gamepad-smoke`, `intro-lifecycle-smoke`, `settings-smoke`, `coop-smoke`, `menu-entry-smoke`, `track-select-smoke`, `pre-race-view-smoke`, `championship-smoke` (fünf echte Rennen), `show-input`, `results-shots`, `layout-shots`, `hud-shots`, `pit-shots` | **NOT RUN** (Eingabe, Regeln und Wertung nicht berührt) |

Für den Befehl `championship-overview-smoke` selbst: die Fälle der Tabelle F4.1 wurden einzeln über ein Wrapper-Skript gestartet, das vor jedem Fall prüft, dass der Bildschirm an und nicht gesperrt ist (alle Läufe der Tabelle fallen **vor** den Sperrbeginn um 22:44:30; ein Lauf scheiterte an der Infrastruktur, `nested Xwayland did not start`, Exit 99, und wurde wiederholt). Der Befehl in `tools/defold` wurde danach **einmal** mit `--cases hub-new,hub-damaged` gestartet und **scheiterte** (`championship-overview-smoke FAILED: hub-new@1280x720, hub-damaged@1280x720`, alle drei Anläufe): im Motorlog sprang der Fokus des Hauptmenüs bei **einem** Druck um zwei Zeilen (`SHELL_FOCUS MAIN_MENU 2`, `3`), und Enter öffnete `CAREER` statt des Hubs; die Bildschirmsperre lief zu der Zeit (`kscreenlocker_greet` seit 22:44:30). Das ist der in Paket 00 und 07 beschriebene Fehler einer gedrosselten Anzeige, **kein Nachweis eines Fehlers im Spiel**, aber auch **kein Beleg, dass der Befehl läuft**: `championship-overview-smoke` ist **`BLOCKED`/`NOT RUN`** bis ein Lauf bei entsperrtem Bildschirm vorliegt (er ruft dieselbe Probe mit denselben Argumenten auf).

**Stand 2026-11-15:** die Vorbehalte dieser Tabelle (Läufe unter Sperre, der gescheiterte Lauf des Befehls) sind durch die Wiederholung bei entsperrtem Bildschirm aufgehoben (F8.4), und `championship-smoke` aus der Zeile „Nicht ausgeführt“ ist inzwischen gelaufen (F8.5).

## F5. Offene Risiken und Entscheidungen

| ID | Status | Punkt |
|---|---|---|
| J-01 | `ERLEDIGT` | Der Gesamtstand stand nur als 18-px-Metatext über dem Traversengerüst (O-01): jetzt eine Karte mit Platz von zwölf, Punkten, Spitzenreiter, Abstand und einem Kästchen je gefahrenes Rennen; vor dem ersten beendeten Rennen keine Zufallszahl mehr. |
| J-02 | `ERLEDIGT` | Eine beendete Serie wurde von **einem** Enter durch eine neue ersetzt, das nie gesehene Finale verloren (O-02, gemessen: `finale`/F01 vorher RACE_LOADING). Jetzt ist das Finale die Primäraktion, solange es nicht gesehen wurde. |
| J-03 | `ERLEDIGT` | Ein unlesbarer Spielstand ist benannt, auch in der Frage; nichts wird migriert (O-03). |
| J-04 | `ERLEDIGT` | Eine nicht fortsetzbare Serie bietet kein Continue mehr an (O-04); die Route zeigt ihre eigenen Strecken. |
| J-05 | `OPEN` (Entscheidung) | `START NEW CHAMPIONSHIP` einer beendeten Serie ersetzt diese **ohne Frage** (unverändert, der Zweitknopf `NEW CHAMPIONSHIP` bei ungesehenem Finale ebenso). Die Karriere-Werte sind schon beim Abschluss gespeichert; verloren geht nur die Anzeige der Serie und ihr Finale. Eine Frage dort wäre ein neuer Dialog (Auftrag: Dialoge nicht vermehren). |
| J-06 | `INFO` | Das Hauptmenü zeigt in `CONTINUE CHAMPIONSHIP` keinen Fortschritt („RACE 3 OF 5“): die Zeile ist ein Ein-Zeilen-Knopf aus Paket 04, nicht Teil dieses Pakets. Der Stand steht auf dem Hub, ein Enter weiter. |
| J-07 | `INFO` | `ON HOLD` auf den Karten einer nicht fortsetzbaren Serie ist ein Zustandswort, kein neues Spielverhalten: die Rennen bleiben im Spielstand, wie sie waren. |
| J-08 | `INFO` | Die „Orakel“-Erwartungen der Probe (Platz, Spitzenreiter, Abstand) sind eine **unabhängige Neuimplementierung** der dokumentierten Rangregel; ändert sich die Regel, muss `oracle()` angepasst werden (der Lua-Test `championship` prüft die Regel selbst). |
| J-09 | `ERLEDIGT` (F8) | Eine nicht fortsetzbare Serie *mit* Ergebnissen ist jetzt in der Engine aufgenommen (Fixtures `roster:N` / `tracks:N`, Lader lässt sie aktiv) und per Lua-Test ohne Attrappe abgedeckt. |
| J-10 | `NOT TESTED` | Echte Gamepads (Familien, zwei Pads), HUD/Fenster 2560×1600 nativ (auch nicht im verschachtelten Fenster versucht), Touch, Steam Deck/Gamescope (ohne Preset), Windows/macOS, Release-Engine, GPU-Zeit und Draw Calls der neuen Karte, Co-op-Tour, mehrere Welten (es ist nur Metal installiert; die Weltwahl-Seite wurde nicht angefasst), Sichtprüfung durch den Auftraggeber auf einem echten Bildschirm. Die fünf echten Rennen: nachgeholt, F8.5. |
| J-11 | `ERLEDIGT` (F8.4) | Der Befehl `championship-overview-smoke` ist bei entsperrtem Bildschirm belegt (17 Fälle Stand A, 21 Fälle Stand E); die vier Läufe unter Sperre wurden bei entsperrtem Bildschirm wiederholt (Stand A). |
| J-12 | `ERLEDIGT` (F8) | Standings einer Serie mit entferntem Fahrer brachen beim Aufbau ab (O-06): neutrale Kachel mit Strich. |
| J-13 | `ERLEDIGT` (F8) | Standings einer nicht fortsetzbaren Serie boten `NEXT RACE` an (O-07): Hauptaktion `CHAMPIONSHIP HUB`, `SERIES ON HOLD`; Vorher-Stand archiviert, Layout-Audit der Seite und der neuen Hub-Zustände gelaufen (F8.1, F8.4). |
| J-14 | `ERLEDIGT` (F8) | Der Bot von `championship-smoke` kannte `REWIND_OFFER` nicht (P-01, nicht Paket 08): repariert, fünf echte Rennen PASS; der Stillstand ist auf dem unveränderten Stand nachgemessen (F8.1). |
| J-15 | `ERLEDIGT` (F8.4) | `championship-ui-smoke --device gamepad` und `driver-select-smoke` auf dem Endstand nachgeholt (beide PASS). |

**Genehmigungspflichtige Diffs: keine.**

## F6. Reproduzieren

```sh
python3 tools/validation/run_lua.py tests/championship_hub.lua   # Route, Karte, Hinweise, Primäraktion je Zustand (CHAMPIONSHIP HUB PASS: 265)
python3 tools/validation/run_lua.py tests/ui_text_fit.lua        # alle Texte der Karte, der Routenkarten, der Knöpfe und der Frage passen (UI TEXT FIT 790)
./tools/defold championship-overview-smoke --sizes 1280x720,1280x800,1920x1080    # alle 22 Fälle; hub-* und back in jeder Größe, die übrigen bei der ersten
./tools/defold championship-smoke                                                # fünf echte Rennen, Neustart nach Rennen 2 (F8.5)
# Vorher/Nachher von Hand, eingefrorene Archive: RIFF_PROJECT_FILE=<archiv>/game.projectc, dann
python3 tools/validation/championship_overview_probe.py <archiv>/engine/x86_64-linux/dmengine 1280x720 <fall> <tag>
#   Fälle: hub-<new|partial|dnf|late|done|damaged|roster|tracks|roster-partial|tracks-partial> resume menu back finale blocked-table blocked-enter confirm-<damaged|roster|tracks|roster-partial> legacy pad pad-done pad-<damaged|roster> mouse
```

`RIFF_CHAMP_OVERVIEW_STRICT=0` zeichnet jeden Fall auf, ohne zu scheitern (für Messungen auf dem Vorher-Stand), `RIFF_CHAMP_OVERVIEW_AUDIT=1` schaltet das Layout-Audit der Shell und die Kontrastmessung zu, `RIFF_CHAMP_OVERVIEW_EVIDENCE` setzt den Ausgabeordner. Die Probe läuft in einem verschachtelten X-Display (`xvfb-run` oder die Ersatzkopie `build/scratch/bin/xvfb-run`); das Fenster ist auf dem Desktop **sichtbar**, der Bildschirm darf nicht gesperrt sein und kein Zeiger darüber stehen. Die gespeicherte Meisterschaft kommt aus `--config=racing.menu_series=valid|partial:N[:dnf]|done|damaged|roster[:N]|tracks[:N]` (nur mit `racing.menu_probe=1`).
Vorher-Stand: `build/champ-pkg08-before-frozen` (`f7c2a7e` plus nur Fixtures und Protokollzeilen), Nachher-Stand: `build/champ-pkg08-after-frozen` (je ≈ 180 MB, löschbar mit `rm -rf`, nicht in Git).

## F7. Screen-Flow (Metal World 1)

```
MAIN MENU ── CONTINUE CHAMPIONSHIP (erste Zeile, nur wenn fortsetzbar) ───────────────────────────► RACE LOADING (Rennen N der Serie)
    │
    └── WORLD CHAMPIONSHIP ──► HUB (Fokus auf der Primäraktion)
                                 ├─ neu            START CHAMPIONSHIP ──────────────────────────► Rennen 1
                                 ├─ läuft          CONTINUE CHAMPIONSHIP ───────────────────────► Rennen N
                                 │                 STANDINGS ─► Rangliste ─ NEXT RACE ─► Rennen N / Esc ─► HUB
                                 │                 NEW CHAMPIONSHIP ─► Frage (Keep Progress | Start New) ─► Rennen 1
                                 ├─ beendet        WATCH THE FINALE ─► Finale ─ Esc / Continue ─► HUB (jetzt: START NEW zuerst)
                                 │  (Finale neu)   FINAL STANDINGS · NEW CHAMPIONSHIP
                                 ├─ nicht fortsetzbar  START NEW CHAMPIONSHIP ─► Frage (Keep It | Start New) ─► Rennen 1;  STANDINGS ─► Rangliste (SERIES ON HOLD, Fokus CHAMPIONSHIP HUB) ─ Esc ─► HUB
                                 ├─ unlesbar       START CHAMPIONSHIP ─► Frage (Keep It | Start New) ─► Rennen 1
                                 └─ BACK / Esc / B ─────────────────────────────────────────────► MAIN MENU
```

Pflichtschritte vom Hauptmenü bis zum Rennen (gemessen, `INPUTS` der Probe): fortsetzen über die erste Zeile des Hauptmenüs **1** Eingabe; über den Hub **2** (WORLD CHAMPIONSHIP, dann die fokussierte Primäraktion); neu starten **2**; ersetzen einer unlesbaren oder nicht fortsetzbaren Serie über die Primäraktion **4** (Hub öffnen, Enter öffnet die Frage, Rechts, Enter) – davor, bei einer nicht fortsetzbaren Serie, endete der erste Enter in einer Fehlerzeile. Es gibt **keinen** neuen Pflichtdialog; die Ersetzen-Frage war vorher schon da und ist für laufende, unlesbare und nicht fortsetzbare Serien erhalten.


## F8. Nachtrag 2026-11-15: die offenen Punkte aus F5 nachgeholt

Auftrag: J-09 (nicht fortsetzbare Serie *mit* Ergebnissen in der Engine), J-11 (Läufe bei entsperrtem Bildschirm) und die fünf echten Rennen aus J-10 nachholen. Das brachte zwei weitere Defekte der Standings-Seite und einen veralteten Testbot zutage. Drei Commits auf demselben Branch: (1/3) `1e680e0` UI-Korrektur, (2/3) `8d88331` Fixtures, Probe-Fälle, Lua-Test und Bot-Reparatur, (3/3) diese Dokumentation und Belege (`git log --grep "package 08 follow-up"`). Quellstände in den Tabellen: **A** = Spielcode von `e4a061a` (F4), **E** = Endstand der Quellen nach diesem Nachtrag.

### F8.1 Befunde (RAN, 1280×720)

| ID | Befund | Messung |
|---|---|---|
| O-06 | **STANDINGS einer Serie mit einem Fahrer, der nicht mehr im Spiel ist, bricht beim Aufbau ab**: Zeile 12 zeigt Pixelmüll ohne Namen, rechts fehlen Routenfeld und alle Knöpfe, nur Esc führt weg. Der Weg dorthin ist der Hub (`STANDINGS` bleibt bei einer nicht fortsetzbaren Serie, vorher wie nachher); betroffen wäre jede Serie mit einem Fahrer, den das Spiel nicht mehr kennt; das Fixture `roster:2` bildet das nach. **Einen echten Fall gibt es auf dieser Maschine nicht** (F8.7: von 310 gespeicherten Kader-Listen enthält keine einen fremden Fahrer außer den Fixtures; die am 2026-11-10 entfernten „Platzhalter“ waren 3D-Asset-Einträge, keine Kader-Fahrer): ein **latenter** Fehler, kein bisher aufgetretener. | Engine-Log: `ERROR:SCRIPT: game/ui/championship/presentation.lua:24: Animation 'probe_removed_driver_head' invalid for node '' (no animation set)` (aufgerufen aus `row.lua:14`, `standings.lua:20`); `SHELL_CHAMP_ACTIONS` der Seite wird nie geloggt (`standings_actions=[]`), kein `SHELL_NODES CHAMPIONSHIP_STANDINGS`; `blocked-table` auf `held-before`: **6 PASS, 2 FAIL (T07, E01)**. Bild: `held-standings__1280x720__compare.jpg` (links). |
| O-07 | Mit O-06 allein behoben bot dieselbe Seite einer nicht fortsetzbaren Serie **`NEXT RACE` fokussiert** an (rechts „YOUR NEXT STAGE / UP NEXT“). Der Knopf sendet `champ_continue`, `continue()` lehnt ihn ab: O-04 eine Seite weiter, und nur wegen des offenen `STANDINGS`-Wegs des Hubs erreichbar. | Archiv `champ-pkg08-o07-frozen` (O-06 behoben, `standings.lua`/`track_card.lua` auf `0170e72`): `standings_actions=["champ_continue","career","championship"]`, `blocked-table` **7 PASS, 1 FAIL (T07)**; Fall `blocked-enter` (Enter auf dem fokussierten Knopf): **kein Zustandswechsel, kein Rennen** (`after_enter_states=[]`; T08 PASS, **T09 FAIL**). Auf `held-before` (ohne beide Korrekturen) gibt es gar keinen Knopf (`standings_actions=[]`), Enter bewirkt nichts (T09 FAIL, E01 FAIL). Nachher: Enter öffnet den Hub (`after_enter_states=["CHAMPIONSHIP_SETUP"]`, 3 PASS). Bild `o07-next-race-refused__1280x720.jpg`: die Seite zeigt die Ablehnung als **orange Einzeile oben links**, 18 px: „This series requires its original driver roster. Start a new championship.“; der Knopf bleibt fokussiert (F8.7). |
| P-01 | **`./tools/defold championship-smoke` (fünf echte Rennen, Neustart nach Rennen 2) lief auf `main` nicht mehr durch.** Sein Bot (`game/app/championship_probe.lua`, Stand 2026-11-08) kennt `REWIND_OFFER` nicht, den Riff Rewind (2026-11-09, `02b3531`) nach jedem Rennen mit Highlights zwischen Ziel und RESULTS einschiebt; danach scheiterte sein `assert(session)` im ersten RESULTS-Frame, weil die Rennsitzung dort nicht mehr lebt. | 1. Lauf: nach Rennen 1 Zustand `REWIND_OFFER`, die Engine lief weiter (≈ 100 % CPU im Grafiktreiber), schrieb aber 8 Minuten nichts mehr; nach 10 min von Hand beendet. 2. Lauf (nach dem Überspringen): `ERROR:SCRIPT: game/app/championship_probe.lua:39: the race session must still exist on the first finish-screen frame`. **Auf dem unveränderten Stand nachgemessen** (Archiv `champ-pkg08-before-frozen` = `f7c2a7e` plus nur Probe-Fixtures und Protokollzeilen, ursprünglicher Bot; Log vor dem Start gelöscht): `REWIND_OFFER` um 09:15:54 erreicht, 100 s später weiter `RACE RACE_FINISH REWIND_OFFER` als letzte Zustände, das Log seit 09:15:52 nicht mehr beschrieben, 0 Fehler; von Hand beendet (`artifacts/championship-overview/p01-baseline.txt`, `p01-baseline__first-two-tail.txt`). Paket 08 hat daran keinen Anteil. |

### F8.2 Änderungen

* `ui/championship/presentation.lua` `art`: eine Kopf-Id (`<fahrer>_head`) eines Fahrers, der nicht mehr in `game.content.racers` steht, spielt keinen Flipbook mehr ab (der ihn nicht gibt), sondern zeichnet die neutrale Kachel mit einem Strich (18 px, bei großen Porträts 24 px). Sie behauptet nichts über den Fahrer (anders als „3D PENDING“). Trophäen und Weltbilder (Ids ohne `_head`) und alle vorhandenen Fahrer laufen den alten Weg. Der Name der Zeile: siehe `ui/championship/common.lua` unten.
* `ui/championship/standings.lua` + `track_card.lua`: eine Serie, die `continue()` ablehnen würde (dasselbe Urteil wie die Hinweiskarte des Hubs und die Zeile des Hauptmenüs: `main_menu.resumable`), bietet kein fokussiertes `NEXT RACE` an. Hauptaktion ist `CHAMPIONSHIP HUB` (dort steht der Grund), daneben `MY RACING CAREER`; Überschrift `SERIES ON HOLD`, die Streckenkarte sagt `ON HOLD` statt `UP NEXT`, die Zeile darunter `THE HUB SAYS WHY AND WHAT TO DO.` Laufende und beendete Serien: unverändert (Probe `K07`).
* Fixtures `racing.menu_series=roster:N` / `tracks:N` (`app/campaign_probe.lua`, nur mit `racing.menu_probe=1`): die bisherigen Ablehnungen nach N gefahrenen Rennen. Die Klassifikationen bleiben zum gespeicherten Kader stimmig, sonst machte der Lader daraus `recovery`.
* Probe `championship_overview_probe.py`: Fälle `hub-roster-partial`, `hub-tracks-partial`, `confirm-roster-partial`, `blocked-table`; Prüfungen `N04` (Platz und Punkte in der Hinweiskarte aus dem Orakel), `N05` (nur STANDINGS und BACK), `T01`–`T07`, `K07`. `championship-overview-smoke` fährt sie standardmäßig mit (22 Fälle mit `blocked-enter`, siehe F8.3).
* `tests/championship_hub.lua`: derselbe Fall ohne Attrappe (der Lader lässt `roster:2` / `tracks:2` aktiv, die echte Prüfung lehnt sie ab, Platz 3 mit 33 Punkten bleibt in der Karte, die Route zeigt die eigene Reihenfolge): **256 → 263 Behauptungen** (265 mit dem Namens-Test von F8.7). Mutation (Umbenennen in den Ergebniszeilen weggelassen) wird gefangen: `roster:2 passes the loader as an active series with two results`.
* `ui/championship/common.lua` `driver` (F8.7): ein unbekannter Fahrer erscheint mit seiner gespeicherten Id als Wörter (`ella_rune` → `Ella Rune`) statt als rohe Id; bekannte Fahrer unverändert; wirkt auch in den Karriere-Seiten.
* `app/championship_probe.lua` (der Dev-Bot von `championship-smoke`, nur mit `racing.championship_probe=1`): im Zustand `REWIND_OFFER` nimmt er `rewind_skip` (wie `menu_finish_probe.py` mit Esc), die Querprüfung gegen die echte Rennsitzung läuft im ersten Frame des Angebots (Ergebnis dort schon final, Sitzung noch da; ein Rennen ohne Highlights nutzt denselben Aufruf beim ersten RESULTS-Frame). Das ist **nicht Teil von Paket 08**, aber ohne ihn war der Fünf-Rennen-Test nicht ausführbar.

### F8.3 Die neuen Fälle (RAN, 1280×720; vorher = `held-before`: die drei UI-Dateien auf dem Stand `0170e72`, sonst Endstand)

| Fall | vorher | nachher |
|---|---|---|
| `hub-roster-partial` | 13 PASS | 13 PASS (Hub unverändert) |
| `hub-tracks-partial` | – | 13 PASS |
| `blocked-table` | `held-before`: 6 PASS, **2 FAIL (T07, E01)**; `o07`: 7 PASS, **1 FAIL (T07)** | 8 PASS, mit Audit (`L10`) 9 PASS (`standings_actions=["championship","career"]`) |
| `confirm-roster-partial` | – | 5 PASS (Frage „Replace saved progress?“, Esc lässt Profil und Karte unverändert, Start New startet Rennen 1) |
| `blocked-enter` (Enter auf dem fokussierten Knopf der Standings-Seite) | auf `o07` (nur O-06 behoben): 2 PASS, **1 FAIL (T09)**; auf `held-before`: 1 PASS, **2 FAIL (T09, E01)** | 3 PASS (Enter öffnet den Hub, kein Rennen) |
| `back` (laufende Serie, jetzt mit `K07`, `L10`) | – | 9 PASS (`standings_actions` beginnt mit `champ_continue`) |

Orakel und Karte stimmen überein: eine nicht fortsetzbare Serie nach 2 Rennen zeigt in der Hinweiskarte `YOUR SERIES: 3RD / 33 PTS AFTER 2 OF 5 RACES` (dieselbe Zahl wie die laufende Serie nach 2 Rennen: 3. mit 33, Spitzenreiter Tex Rivers 41), die Route zwei erledigte Karten (2ND / +20 PTS, 4TH / +13 PTS) und drei `ON HOLD`; bei `tracks-partial` in der **eigenen** Reihenfolge der Serie. GUI-Knoten (Grenze 1024): Hub `roster-partial` 111; Standings der gehaltenen Serie nachher 154 (laufende Serie 159); vorher bricht der Aufbau ab, es gibt keine Zeile. Bilder: `held-standings__1280x720__compare.jpg` (vorher | nachher), `after-hub-roster-partial__1280x720.jpg`; Rohdaten `artifacts/championship-overview/{held-before,held-after,smoke}__1280x720__*.json`.

### F8.4 Wiederholung bei entsperrtem Bildschirm (RAN; Überwachung: Stichprobe alle 2 s, Anzeige an und `kscreenlocker_greet` abwesend; jeder Schritt startet erst nach 10 s guter Anzeige)

| Lauf | Quellstand | Ergebnis | Dauer | schlechte Stichproben im Lauf |
|---|---|---|---|---|
| `championship-overview-smoke` (17 Fälle) | A | **PASS**, 160 Prüfungen, kein Wiederholen | 296 s | 0 |
| `championship-ui-smoke --device keyboard` | A | **PASS** | 130 s | 0 |
| `championship-ui-smoke --device gamepad` | A | **PASS** | 127 s | 0 |
| `driver-select-smoke --cases browse,leak` | A | **PASS** | 185 s | 0 |
| `smoke` | A | **PASS** (`RUNTIME PASS: five drivers, Bullet ground/ramp queries, three valid laps`) | 312 s | 0 |
| `championship-overview-smoke` (21 Fälle) | E | **PASS**, 200 Prüfungen, kein Wiederholen | 347 s | 0 |
| `championship-ui-smoke --device keyboard` | E | **PASS** | 133 s | 0 |
| `championship-ui-smoke --device gamepad` | E | **PASS** (nachgeholt 07:33, nachdem die Sperre von 07:21:31 gefallen war) | 140 s | 0 |
| `driver-select-smoke --cases browse,leak` | E | **PASS** (nachgeholt) | 123 s | 0 |
| Layout-Audit der **Standings-Seite** (`L10`, 1280×720): gehaltene Serie (`blocked-table`) und laufende Serie (`back`) | E | **PASS**, beide Seiten **gleich**: 84 Texte, 0 beschnitten, 0 am Rand, 0 zu klein, 0 Überlappungen, 0 überlaufend, Rand 17, kleinster Text 13,01 px; die gehaltene Seite hat also keinen Befund mehr als die laufende | 47 s (3 Fälle) | 0 |
| `blocked-enter` auf dem Endstand | E | **PASS** (3 Prüfungen) | – | 0 |
| Layout-Audit (`RIFF_CHAMP_OVERVIEW_AUDIT=1`) `hub-roster-partial`, `hub-tracks-partial` (1280×720) | E | **PASS**, je 15 Prüfungen: 0 beschnitten, 0 am Rand, 0 zu klein, 0 Überlappungen, Rand 16, kleinster Text 13,01 px (derselbe wie in F4.3), Mindestkontrast 5,18, 0 Texte unter der Schwelle, 38 Texte | 47 s (3 Fälle) | 0 |
| `championship-smoke` (fünf echte Rennen, siehe F8.5) | E | **PASS** | 520 s | 0 |
| `./tools/validate` (voll, `nice -n 10`) | E | **PASS**, Exit 0, 349 s: `LUA SUITE PASS: 121 modules in 329 s` (`CHAMPIONSHIP HUB PASS: 263`, `UI TEXT FIT 790 checks`), `VALIDATION PASS: … 475 Lua files, world config and gameplay`, `Ran 404 tests … OK` | 349 s | (nicht anzeigeabhängig) |
| `./tools/defold build` | E | **PASS** | 45 s | – |
| Semgrep (`tools/validation/security.yml`, `--error`) auf den 8 geänderten Dateien | E | **PASS**, Exit 0, keine Funde | – | – |

Damit sind die in F4.6 genannten Vorbehalte (`smoke`, beide `championship-ui-smoke`, `driver-select-smoke` unter Sperre) für Stand A **aufgehoben**: sie liefen sauber und ohne Drosselung durch; und der Befehl `championship-overview-smoke` ist **belegt** (J-11 erledigt). Auf Stand E sind damit alle Läufe der Tabelle bei entsperrtem Bildschirm gelaufen, außer `smoke` (nicht wiederholt: `game/main`, `game/core`, `game/render` sind unverändert). Der Bildschirm sperrte dazwischen zweimal (06:34–06:37 und ab 07:21): die Überwachung hat dann den jeweils nächsten Schritt zurückgehalten; **kein** Lauf der Tabelle enthält eine schlechte Stichprobe. Die Standings-Seite ist seit dem Nachtrag zum Nachtrag (`blocked-table`, `back` mit `L10`) vom Audit erfasst.

### F8.5 Fünf echte Rennen (RAN, `./tools/defold championship-smoke`, Bericht `artifacts/championship-overview/championship-smoke__native-report.json`)

Ausgabe: `CHAMPIONSHIP NATIVE PASS: five full races, twelve real results each, restart after race two, ceremony and career`. Fünf volle Rennen auf Warm-Up (3 Runden, 12 Fahrer) in der Reihenfolge Iron Chorus, Razorline Riot, Cathedral Circuit, Machine Reign, Frostfire Run, Neustart des Prozesses nach Rennen 2 (die Serie wird bei Rennen 3 fortgesetzt), Finale, Karriere; ein dritter Start prüft, dass die abgeschlossene Serie nach dem Neustart gleich bleibt und kein Rennen neu startet. **Unabhängig nachgerechnet** aus dem Bericht und `game/content/foundation/results.json` (nicht aus dem Spiel): 60 von 60 Zeilen (5 × 12) haben die Punkte der Tabelle `25, 20, 16, 13, 11, 9, 7, 5, 4, 3, 2, 1` zu ihrem Platz (alle 60 `finished`, kein DNF/DSQ in diesem Lauf), die Plätze jedes Rennens sind 1…12; die Summe der Spielerin (Imani Reed, Standardfahrer des Tests) ist **50 Punkte** und stimmt mit der Karriere-Zusammenfassung des Spiels (`points 50, best_finish 6, races 5`) überein; Meister ist **Leo Cruz mit 81** (vor Luca Moretti 72, Kira Pulse 70), wie das Spiel ihn meldet (`CHAMP_NATIVE_CHAMPION leo_cruz`).

Grenze dieses Belegs: der Bot fährt über die Flow-Befehle (`champ_start`, `champ_next`, `champ_continue`, `champ_ceremony`), nicht über Klicks im Hub; er belegt, dass der Hub (`CHAMPIONSHIP_SETUP`) in allen echten Serienzuständen ohne Skript- und Ressourcenfehler (`ERROR:SCRIPT` / `ERROR:RESOURCE` im Log: keiner) gebaut wird und dass Wertung, Reihenfolge und Fortsetzen unverändert stimmen. Die Eingabewege des Hubs belegen die Probe-Fälle (F4).

### F8.6 Offen nach dem Nachtrag

| ID | Status | Punkt |
|---|---|---|
| J-09 | `ERLEDIGT` | Nicht fortsetzbare Serie mit Ergebnissen jetzt in der Engine (F8.3), mit Lua-Test ohne Attrappe. |
| J-11 | `ERLEDIGT` | `championship-overview-smoke` belegt (F8.4). |
| J-12 | `ERLEDIGT` | O-06: Standings mit entferntem Fahrer brachen ab (latent: auf dieser Maschine gibt es keinen echten Fall, F8.7). |
| J-13 | `ERLEDIGT` | O-07: Standings einer nicht fortsetzbaren Serie boten `NEXT RACE` an; der Vorher-Stand ist jetzt archiviert (F8.1), das Layout-Audit der Seite und der neuen Hub-Zustände gelaufen (F8.4). Nur bei 1280×720 gemessen. |
| J-14 | `ERLEDIGT` | P-01: der Bot von `championship-smoke` kannte `REWIND_OFFER` nicht (nicht Paket 08, repariert, Befehl läuft); der Stillstand ist auf dem unveränderten Stand nachgemessen (F8.1). |
| J-15 | `ERLEDIGT` | `championship-ui-smoke --device gamepad` und `driver-select-smoke` auf Stand E nachgeholt (F8.4): beide PASS. |
| J-16 | `ERLEDIGT` | Ein unbekannter Fahrer erschien mit der rohen Id (`probe_removed_driver`): jetzt als Wörter (F8.7). Nur die Standings-Seite in der Engine gesehen, die Karriere-Seiten nicht. |
| J-17 | `INFO` | Echte alte Spielstände (4., 5. und 8. November, je eine beendete Serie) laden im heutigen Spiel, der Hub zeigt sie richtig und die Dateien bleiben byte-identisch (F8.7). Ein echter alter Spielstand einer laufenden oder nicht fortsetzbaren Serie liegt nicht vor. |
| J-05 | `OPEN` (Entscheidung) | unverändert: eine beendete Serie wird ohne Frage ersetzt. |
| J-10 | `NOT TESTED` | weiterhin: echte Gamepads, 2560×1600 nativ (auch nicht im verschachtelten Fenster versucht), Touch, Steam Deck, Windows/macOS, Release-Engine, GPU-Zeit/Draw Calls der Karte, Co-op-Tour, mehrere Welten, Sichtprüfung durch den Auftraggeber. |

Rückbau: `git revert 8d88331 1e680e0` (der Code und der Bot; die Dokumentation des Nachtrags liegt im Commit (3/3)). Schnelle Abschaltung ohne Revert: `ui/championship/standings.lua` die Zeile `local held=` auf `local held=false` setzen (die Seite bietet wieder `NEXT RACE`); in `presentation.lua` den Block `if head and not … then … end` entfernen (Kachel für entfernte Fahrer weg, die Seite bricht dann wieder ab); in `app/championship_probe.lua` den `REWIND_OFFER`-Zweig entfernen (`championship-smoke` bleibt dann wieder stehen).


### F8.7 Zweiter Blick (2026-11-15): echter Alt-Spielstand, Fehlerzeile bei O-07, lesbarer Name

Commits: `bfaff58` (Code und Probe), `3ecbfbe` (Startlimit der Probe zurück auf 50 s), dazu diese Dokumentation. Stand **E2** = E plus `ui/championship/common.lua` (lesbarer Name).

**1. Gibt es einen echten Alt-Spielstand für O-06? Nein, auf dieser Maschine nicht.** Gelesen wurden alle gespeicherten Profile des Spiels (497 Dateien, 4.–15. November): 310 Kader-Listen (`driver_ids`) von Meisterschaften, davon **280 gleich den heutigen zwölf Fahrern** und 30 die Fixtures der Probe (`probe_removed_driver`). Die am 2026-11-10 entfernten „Platzhalter“ (`825efb8`) waren 3D-Asset-Einträge (`driver_assets`, Fabriken, Meshes), **keine Kader-Fahrer**; die Formulierung in F8.1 („vor der Platzhalter-Bereinigung gespeichert“) war falsch und ist dort berichtigt. O-06 ist ein **latenter** Fehler (künftige Kaderänderung, fremder Spielstand, ein in der Karriere gespeicherter Meister, den es nicht mehr gibt), kein bisher aufgetretener. Stattdessen wurden **drei echte alte Spielstände** (Kopien unter neuem Namen im Speicherordner, die Originale blieben unberührt; Kopie und Original haben dieselbe MD5) vom heutigen Spiel geladen, Fall `legacy` (1280×720):

| Spielstand (geschrieben von) | Hub zeigt (SHELL_HUB_FACTS) | Route (Summe der Punkte) | Prüfungen |
|---|---|---|---|
| 2026-11-04 21:51 (`championship-probe-380433`) | `FINAL STANDING / 5 RACES`, **1ST, 83 PTS**, `YOU ARE THE CHAMPION`; Primär `START NEW CHAMPIONSHIP` (Finale schon gesehen), zweiter Knopf `WATCH THE FINALE` | 2ND +20, 4TH +13, 3RD +16, 1ST +25, 6TH +9 = **83** | 6 PASS |
| 2026-11-05 14:24 (`championship-probe-962111`) | **3RD, 63 PTS**, `CHAMPION VALEN KOA / 85 PTS` | 3RD +16, 3RD +16, 6TH +9, 4TH +13, 6TH +9 = **63** | 6 PASS |
| 2026-11-08 17:49 (`championship-probe-1895000`) | **1ST, 78 PTS**, `YOU ARE THE CHAMPION` | 2ND +20, 4TH +13, 5TH +11, 1ST +25, 6TH +9 = **78** | 6 PASS |

Geprüft je Spielstand: der Hub zeigt eine Serie (nicht „unlesbar“), die Route fünf Karten, STANDINGS öffnet die Seite (eines beendeten Satzes: `WATCH THE PODIUM` zuerst, `standings_actions=["champ_ceremony","career","championship"]`), **die Datei bleibt byte-identisch** (`G05`), kein Skript- oder Ressourcenfehler. Die Punkte der Karte stimmen in allen drei Fällen mit der **Summe der Punkte der Route** überein (unabhängige Gegenrechnung aus den Zeilen derselben Anzeige). **Grenze:** alle drei sind beendete Serien mit gesehenem Finale; ein echter alter Spielstand einer laufenden oder nicht fortsetzbaren Serie liegt nicht vor, diese Zustände sind nur mit Fixtures belegt. Bild: `legacy-nov04-save__1280x720__hub.jpg`, `legacy-nov08-save__1280x720__hub.jpg`. Rohdaten: `artifacts/championship-overview/final2-nov0{4,5,8}__1280x720__legacy.json`.

**2. Zeigte die Standings-Seite die Ablehnung als Fehlerzeile? Ja** (gemessen auf `champ-pkg08-o07-frozen`, O-06 behoben, Seite sonst alt): nach Enter auf dem fokussierten `NEXT RACE` steht oben links eine **orange Einzeile**, 18 px: „This series requires its original driver roster. Start a new championship.“ (derselbe Wortlaut wie bei O-04 auf dem Hub); die Seite bleibt, der Knopf bleibt fokussiert, kein Rennen. Bild: `o07-next-race-refused__1280x720.jpg`. Damit ist O-07 ohne Rest gemessen.

**3. Lesbarer Name.** `ui/championship/common.lua` `driver`: ein Fahrer, den das Spiel nicht kennt, erscheint mit seiner gespeicherten Id als Wörter (`probe_removed_driver` → `Probe Removed Driver`, `ella_rune` → `Ella Rune`, `driver_01` → `Driver 01`; Ids sind der kleingeschriebene Name mit Unterstrichen, `tex_rivers` ist „Tex Rivers“). Nichts wird nachgeschlagen oder erfunden; ein bekannter Fahrer behält seinen Anzeigenamen. Der Helfer wird auch von den Karriere-Seiten benutzt (gespeicherter Meister, bester Satz): dort ist ein entfernter Fahrer das wahrscheinlichere Szenario als in einer Serie. Lua-Test: **263 → 265 Behauptungen**; Mutation (Rückgabe der rohen Id) wird gefangen (`a departed driver reads as words: ella_rune`). Bild: `held-standings__1280x720__compare.jpg` (nachher, Zeile 12). Nur die Standings-Seite der Fixture wurde in der Engine gesehen, die Karriere-Seiten **nicht**.

| Lauf auf Stand E2 | Ergebnis |
|---|---|
| `./tools/validate` (voll, `nice -n 10`) | **PASS**, Exit 0, 355 s: `LUA SUITE PASS: 121 modules in 335 s` (`CHAMPIONSHIP HUB PASS: 265`, `UI TEXT FIT 790 checks`), `VALIDATION PASS: … 475 Lua files, world config and gameplay`, `Ran 404 tests … OK` |
| `./tools/defold build` / Archiv `champ-pkg08-final2-frozen` | **PASS** (57 s / 71 s) |
| Semgrep (`--error`) auf `common.lua`, `championship_hub.lua`, Probe | **PASS**, Exit 0, keine Funde |
| Probe auf dem Archiv (1280×720, `RIFF_CHAMP_OVERVIEW_AUDIT=1`): `hub-roster-partial` / `blocked-table` / `blocked-enter` / `back` | **PASS**: 15 / 9 / 3 / 9 Prüfungen (Audit der Standings-Seite gleich wie in F8.4) |
| Probe `legacy` ×3 auf dem Archiv | **PASS**, je 6 |
| `championship-ui-smoke --device keyboard` | **PASS** (134 s, 0 schlechte Stichproben) |
| `championship-overview-smoke` (22 Fälle), 1. Lauf | alle PASS, **aber unter einer dreiminütigen Sperre** (09:53–09:56, 85 schlechte Stichproben): als Zeitnachweis **nicht gezählt** |
| `championship-overview-smoke` (22 Fälle), Wiederholung im sauberen Fenster | **PASS**, 203 Prüfungen, 1 schlechte Stichprobe (10:02:28); der Fall `pad` brauchte **zwei Versuche**: der erste meldete `Timeout SHELL_STATE INTRO or TITLE` (der Start dauerte länger als das 30-s-Limit meiner neuen Startschleife; Ursache sonst nicht untersucht). Das Limit ist wieder das ursprüngliche von 50 s; `pad` und `mouse` danach einzeln über den Befehl: **PASS im ersten Versuch** |
| Nicht wiederholt auf E2 | `smoke`, `championship-smoke`, `championship-ui-smoke --device gamepad`, `driver-select-smoke` (Spielcode, Wertung und Hub unverändert; geändert ist nur der Name eines unbekannten Fahrers) |

# Teil G — Paket 11: Rennintro, Start-Countdown und Pausenmenü

Stand: 2026-11-15, Branch `ui-ux-sprint-2-package-11-intro-pause` (Ausgangspunkt `main @ 57e6eff`). Auftrag: einen unterbrechbaren Rennstart und ein sofort bedienbares Pausenmenü; **nur Präsentation und Eingabe-Urteil**, kein neues Kamera-/Rennsystem, keine neue Audio-Überblendung, kein Eingriff in Renn-Timing, Physik, KI, Wertung, Speicherformat. `game.project` (SHA-256 `ce8129984f02d4da…`) unverändert, kein Diff; im `game/core`, `game/main`, `game/render`, Content, Assets **nichts** geändert (`git diff 57e6eff -- game/core game/main game/render game/content assets game.project` ist leer).
Vorgehen wie in den Paketen 03–10: **erst am echten Code und in der echten Engine messen, dann nur ändern, was ein Befund belegt.**
Belegklassen: **RAN** = in der laufenden Engine gemessen (`tools/validation/intro_pause_probe.py`, 26 Fälle je Gerät, Rohdaten in `artifacts/intro-pause/`), **UNIT** = reiner Lua-Test, **CODE** = aus dem Quelltext gelesen.
Messaufbau: je Lauf **eine** Engine mit Wegwerf-Profil im verschachtelten X-Display (Tastatur über XTest, Controller über uinput, nie auf dem Desktop), der **echte Spielerweg** Streckenwahl → Schwierigkeit → Laden → Eröffnung; jeder weitere Fall beginnt wieder an einer neuen Eröffnung über Pause → RETRY → YES (auch dieser Weg ist Teil der Prüfung). Vorher = `build/intro-pause-pkg11-before-frozen` (Stand von `main @ 57e6eff`, nichts geändert), Nachher = `build/intro-pause-pkg11-after-frozen`. Der Probe wartet vor jedem Fall auf einen **entsperrten** Bildschirm und wiederholt einen Fall, wenn die Sperre währenddessen kam (ein gesperrter Bildschirm drosselt das verschachtelte Fenster auf etwa 1 fps; der erste Controller-Lauf wurde deshalb **abgebrochen und wiederholt**, nicht gewertet).

## G1. Befund vor der Änderung

### G1.1 Was es im Spiel gibt (CODE)

* **Ablauf** (`controller.script`, `app/flow.lua`, `main/shell.lua`, `core/race/manager.lua`, `core/race/intro.lua`): `RACE_LOADING` → `race_ready` → Shell-Befehl `present` → Zustand `RACE_INTRO` (Eröffnungsflug **7,8 s**: Flug 3,5 + Grid 2,8 + Anlauf 1,5; Manager-Phase `ready`) → `race_intro_done` → `RACE` mit Phase `countdown` (**3,0 s**, HUD `hud/w_start.lua`: drei Lichter, Ziffer 3-2-1, GO, Startkarte oben mit Strecke, Startplatz, Runden, Fahrer und Kart) → `racing`. Wartet das Grid auf eine Wetterentscheidung (`race.hold`, Paket 07), geht davor bis zu 10 s `ready` weiter. Der Manager bleibt die einzige Autorität: **keine** zweite Uhr, kein zweiter Countdown.
* **Überspringen** (`input_router.lua`, Zustand `RACE_INTRO`): Enter, A, Start (Confirm, nicht als zweiter Tipp eines Doppeltipps, Paket 02) und Esc/B (Back) → Befehl `skip_reveal` → Shell `start` → `manager.skip_intro` (idempotent: nur wenn die Phase `ready` und die Eröffnung nicht fertig ist) → Countdown. Ein Mausklick tat **nichts** (R-06 aus Paket 00). Fokusverlust des Fensters überspringt (ohne die Strecke als gesehen zu markieren) und öffnet Pause.
* **Pause** (`input_router.lua`, Zustand `RACE`): die Menge `pause` = Enter, Esc und die Start-Taste des Controllers; sie öffnet `flow.pause` (Rennen eingefroren: `race.paused`, Zeitfaktor 0, Rennaudio pausiert, Eingaben gelöscht). **Im Countdown und auf dem wartenden Grid** schluckt der Router vorher jede Taste der Menge `confirm` (Enter, A, **Start des Controllers**): „Wiederholte Skip-Eingaben dürfen Pause nicht öffnen“ (Kommentar im Code). Esc (`back`) ist keine Confirm-Taste und kommt durch.
* **Pausenmenü** (`ui/pause/*`): sechs Zeilen `RESUME`, `SETTINGS`, `RETRY`, `TRACK SELECT`, `CONTROLS`, `MAIN MENU`; die drei letzten zerstörerischen fragen zuerst (Dialog, `NO` = `KEEP RACE` voreingestellt, Esc/B/Start brechen ab); `RESUME` und Esc/B/Start lassen eine kurze Ausblendung laufen (`transition.lua`), dann `resume`. Nur das Gerät, das pausiert hat, bedient das Menü (`pause_owner`). Die Hinweisleiste folgt dem Gerät (`common/hints.lua`).
* **Skip-Hinweis der Eröffnung** (`ui/race/intro.lua`): fester Text `Skip Intro  /  ENTER / A`, 20 px, ohne Hinterlegung, unten rechts auf dem Streckenbild — schon im Paket-00-Inventar als „nicht gerätebewusst“ vermerkt.

### G1.2 Gemessene Befunde auf dem unveränderten Stand (RAN, 1280×720, `artifacts/intro-pause/cases-before-*.txt`)

| ID | Befund | Messung |
|---|---|---|
| **S-01** | **Esc im Takt zu drücken, um das Intro zu überspringen, öffnet das Pausenmenü im Countdown — mehrfach.** Der erste Esc ist ein Skip (Back), jeder weitere kommt im Zustand `RACE` an, wo Esc die Pause öffnet. Der Doppeltipp-Schutz aus Paket 02 gilt nur für Confirm-Tasten, nicht für Back. | Tastatur, Fall `I6b`: acht Esc-Tipps ab dem Eröffnungsflug → **3 Pause-Öffnungen** (`RACE > PAUSE > RACE > PAUSE > RACE > PAUSE`), **kein** `racing` in den 14 s danach, der Lauf endet in der Pause mit eingefrorenem Countdown. Controller (B ist keine Pause-Taste): derselbe Fall 0 Pausen. Dieselben acht Tipps mit Enter (`I6`): 0 Pausen, ein Countdown, ein GO |
| **S-02** | **Der Controller kann im Countdown nicht pausieren**: die Start-Taste gehört zur Confirm-Gruppe und wird dort verschluckt; ab GO pausiert sie. Die Tastatur (Esc) kann es. Ein Controller-Spieler kann also die drei Sekunden vor dem Start (und das Grid, das Paket 07 bis zu 10 s halten kann) nicht unterbrechen, obwohl derselbe Knopf eine Sekunde später pausiert. | Controller, Fall `C2`: Start 0,5 s nach Beginn des Countdowns → **Pause öffnet nicht**; Fall `C3`: sechs Start-Tipps → **0 Pausen**. Tastatur, Fall `C1` (Esc): Pause öffnet, Fortsetzen 0,23 s, aktiver Countdown 2,92 s |
| **S-03** | **Der Skip-Hinweis ist nicht gerätebewusst und schlecht lesbar**: ein fester Text „ENTER / A“ (auch für einen reinen Controller-Spieler, der ENTER nicht hat), 20 px, freier weißer Text auf dem hellen, unruhigen Streckenbild (Boden, Kart-Farben, weiße Linien). | Streifen direkt über und unter der Textzeile, 3 Größen × Flug/Grid/Anlauf = 9 Bilder (`artifacts/intro-pause/contrast.txt`): Kontrast von Weiß gegen das 90-%-Perzentil des Hintergrunds **unter 4,5 : 1 in 3 von 9 Bildern** (1,3 / 4,2 / 4,2), gegen das hellste Pixel in 8 von 9 (1,0–3,3). Der Text ist nicht das Maß: er wurde nicht ausgelesen, nur sein Hintergrund |
| **S-04** | **Ein Mausklick überspringt das Intro nicht** (R-06 aus Paket 00): kein Weg für einen reinen Maus-Spieler, und kein sichtbarer Hinweis darauf. | Fall `I9` (echter Klick, vom Engine-Log als `[click]` bestätigt): **kein** Countdown in den folgenden 4 s; die Eröffnung lief bis zu ihrem natürlichen Ende |
| – | Wortlaut: die Primäraktion der Pause heißt `RESUME`; der Auftrag nennt „Rennen fortsetzen“. | Wortlaut, kein Defekt: `RESUME RACE` (11 Zeichen, Grenze des Modells 14) |

**Richtig war schon (RAN, beide Geräte, vorher = nachher; Fälle in G4):** Skip durch Enter / A / Start / Esc / B im Flug, im Grid und im Anlauf (ein Countdown, ein GO, **0,24 s** bis zum Countdown, **3,0 s** bis GO); acht Enter-Tipps hintereinander (eine Skip-Wirkung); die natürliche Eröffnung bis zum Ende (`seen=true`, genau ein Countdown und ein GO); eine **gehaltene Gastaste** wird über Skip, Countdown und GO hinaus gesperrt (Gas gehalten: Drosselwert 0,0 und Geschwindigkeit 0,0, danach losgelassen und neu gedrückt: Drosselwert 1,0, 25,0 m/s); Pause öffnet in 0,23–0,24 s mit dem Fokus auf der ersten Zeile; **eine** Eingabe setzt fort (Esc, Start, B; Enter/A auf `RESUME`; Mausklick auf `RESUME` 0,46 s); zehn Esc-/Start-Tipps hintereinander wechseln fünfmal sauber `PAUSE`/`RACE`; schnelles Pausieren/Fortsetzen in der letzten Sekunde des Countdowns: ein GO, kein hängendes Pause; Abbrechen des RETRY- und des MAIN-MENU-Dialogs (Esc/B und `NO`): zurück auf die Zeile, die den Dialog geöffnet hat (3 bzw. 6), das Rennen bleibt pausiert und setzt mit **einer** Eingabe fort; ein zweites Confirm 0,12 s nach dem `YES` überspringt die **neue** Eröffnung nicht (Paket 02); `MAIN MENU` → `YES` führt in das Hauptmenü ohne Fehler.
**Nicht Teil dieses Pakets:** Einstellungen und Controls im Pausenmenü (unverändert, Paket 02, `menu-gamepad-smoke`).

## G2. Änderungen

| Datei | Änderung |
|---|---|
| `game/ui/race/intro.lua` | S-03: der Skip-Hinweis ist eine Taste samt Wort **für das benutzte Gerät** (`ENTER`, `A` oder `ENTER / A`, aus `common/hints.lua`, Rolle `confirm`, so kann er keine Eingabe nennen, die nicht überspringt) auf einer dunklen Platte (derselbe Ton wie die Karte links), rechts unten im HUD-Sicherheitsbereich (`frame.MARGIN.hud`, Unterkante über dem Mindestrand); darunter eine **3 Einheiten dünne Linie**, die zeigt, wie viel der 7,8 s noch fehlen (`session.intro.t / duration`, reine Darstellung). Rein berechnete `M.words(kind)` und `M.layout(frame, key_w, label_w)` (Unit-getestet); Neuberechnung bei Gerätewechsel und bei Fenstergrößenänderung. Knoten der Eröffnung 8 → **12** |
| `game/app/input_router.lua` | **S-04** `RACE_INTRO`: ein Klick überspringt wie Enter/A (ein Doppelklick auf den Knopf, der das Rennen gestartet hat, nicht: derselbe Doppeltipp-Schutz). **S-01** jeder Skip wird mit Zeit vermerkt (`state.skip_at`); Esc/Start/B im Zustand `RACE`, die innerhalb des Doppeltipp-Fensters (0,4 s, `focus.DOUBLE_TAP`) nach einem Skip oder nach der davor ignorierten Taste kommen, sind der Rest eines gehämmerten Skips und öffnen keine Pause; das Fenster folgt der **letzten** solchen Taste, ein gleichmäßiges Hämmern wird also ganz geschluckt, eine Taste nach einer Pause im Rhythmus ist Absicht. **S-02** Im Countdown (nicht auf dem wartenden Grid, dort heißt Start weiter START RACE) öffnet die Start-Taste des Controllers die Pause; Enter und A werden dort weiter verschluckt |
| `game/ui/pause/model.lua` | Primäraktion `RESUME` → `RESUME RACE` |
| `tests/ui_focus.lua` (139 → **169** Prüfungen), `tests/pause_model.lua` (69 → **71**) | Abschnitt 9 „Pause-Tasten rund um Eröffnung und Countdown“ (Klick-Skip und Doppelklick, Skip wird vermerkt, gehämmerter Skip öffnet nie Pause, Pause nach einer Pause im Rhythmus, ohne Skip sofort, Start pausiert den Countdown, A wird verschluckt, wartendes Grid: Start = START RACE; je für Controller **und** Tastatur), Hinweiswörter und Lage des Hinweises bei fünf Fenstergrößen. **Gegenprobe:** gegen den alten Router schlagen sie fehl (`a click skips the opening and the skip is recorded`) |
| `tests/test_validate_suite.py` | **neu gefundener, vorbestehender Fehler (kein Teil dieses Pakets):** der Wächter, der die Zahl der Lua-Module pinnt, stand seit Paket 10 auf 113 (`hud_tactics` ist das 114.); behoben, Datei besteht (7 Tests) |
| `tools/validation/intro_pause_probe.py`, `intro_pause_shots_probe.py`, `tools/defold` (`intro-pause-smoke`, `intro-pause-shots`) | Messwerkzeug (G4): Zustandsübergangs-Matrix, Bilder |
| `docs/race-intro.md`, diese Dokumentation | Wortlaut |

**Nicht geändert:** Renn-Timing, Phasen und Dauer der Eröffnung und des Countdowns (7,8 s, 3,0 s), Kamera, Audio (Ducking, Rennaudio), der Skip-Ablauf in `main/shell.lua` und `core/race/manager.lua`, der Pause-Ablauf in `app/flow.lua`/`pause_flow.lua`, Dialoge und Bestätigungen des Pausenmenüs, Einstellungen, Steuerung (`controls.input_binding`), die HUD-Ziffern/Lichter des Countdowns (gemessen sichtbar, siehe G3).

**Gestaltungsentscheidungen:**
* **Der Countdown selbst bleibt.** Er ist sichtbar (Ziffer, drei Lichter, GO, Startkarte; `countdown-3-2-1-go__1280x720__after.jpg`); ein Befund zur Lesbarkeit gab es nicht, und das Paket soll das Race-State-Timing nicht anfassen.
* **Ein Gerät, ein Wort.** Der Hinweis zeigt nur die Taste, die dieses Gerät braucht (Controller-Spieler sehen `A`), mit `both` (`ENTER / A`) nur, solange ein Controller angeschlossen ist und noch kein Gerät benutzt wurde. Die zweite Skip-Taste (Esc/B) steht nicht im Hinweis: die Menüs nennen sie auch nicht, und Back überspringt weiter.
* **Der Controller pausiert im Countdown mit Start**, nicht mit B: B ist im Rennen nirgends eine Pause-Taste (Gewohnheit: B = zurück im Menü). Auf dem **wartenden** Grid ändert sich nichts: dort ist Start = START RACE (Paket 07).
* **Der Schutz gegen gehämmerte Skips folgt der letzten Taste**, nicht nur dem Skip, sonst käme der dritte Esc-Tipp eines schnellen Hämmerns (0,3 s nach dem Skip) trotzdem durch.
* **Keine Bestätigung vor `RESUME RACE`**, die zerstörerischen Aktionen fragen weiter zuerst (Paket 02/Pause-Modell), `NO` bleibt der Standard.

## G3. Bilder (`screenshots/package-11/`, links vorher, rechts nachher; echter Spielerweg, nested Display)

| Bild | Inhalt |
|---|---|
| `intro-hint__1280x720__compare.jpg`, `…1280x800…`, `…1920x1080…` | Eröffnungsflug: vorher der freie weiße Text `Skip Intro / ENTER / A`, nachher Taste und Wort auf der dunklen Platte mit der Fortschrittslinie (Kamerapfad und Zeitpunkt sind je Lauf andere: die Eröffnung wählt die Flugbahn aus dem Rennen-Seed) |
| `intro-hint-grid__1280x720__compare.jpg` | dasselbe im Grid-Abschnitt (die Linie ist dort zur Hälfte gefüllt) |
| `intro-hint-keyboard-vs-pad__1280x720__after.jpg` | derselbe Hinweis für die Tastatur (`ENTER`) und für den Controller (`A`) |
| `countdown-3-2-1-go__1280x720__after.jpg` | der unveränderte Countdown 3 – 2 – 1 – GO im nachher-Stand: Ziffer, drei Lichter, Startkarte oben, GO |
| `pad-start-in-countdown__1280x720__compare.jpg` | Start des Controllers im Countdown (0,5 s nach seinem Beginn): vorher bleibt der Countdown ohne Reaktion stehen, nachher das Pausenmenü mit den Controller-Hinweisen |
| `pause__1280x720__compare.jpg` | Pausenmenü: `RESUME` → `RESUME RACE`, sonst unverändert |
| `pause-confirm__1920x1080__compare.jpg` | RETRY-Frage (`KEEP RACE` voreingestellt), unverändert |

Kontrast des Hinweises (`artifacts/intro-pause/contrast.txt`, Streifen neben der Textzeile bzw. in der Platte, 3 Größen × 3 Abschnitte): vorher in 3 von 9 Bildern unter 4,5 : 1 gegen das 90-%-Perzentil des Hintergrunds (Minimum 1,3 : 1); nachher in allen 9 Bildern **14,0 : 1 und besser** (Plattenfarbe, 10 % Durchscheinen des Bildes).

## G4. Testergebnisse

### G4.1 Zustandsübergangs-Matrix (RAN, `tools/validation/intro_pause_probe.py`, 1280×720)

`PASS`/`FAIL` = das Ergebnis des Falls, `n/a` = der Fall gilt für dieses Gerät nicht (Begründung unter der Tabelle). Eine Zeile je Zustandswechsel-Frage; „vorher“ = `main @ 57e6eff`, „nachher“ = dieser Branch. Rohdaten: `artifacts/intro-pause/results-*.json`, Fall-Zeilen `cases-*.txt`.

| Fall | vorher Tastatur | vorher Pad | nachher Tastatur | nachher Pad |
|---|---|---|---|---|
| `C1-pause-in-countdown-back` | PASS | n/a | PASS | n/a |
| `C2-pause-in-countdown-start` | n/a | FAIL | n/a | PASS |
| `C3-pause-burst-countdown` | PASS | PASS | PASS | PASS |
| `C4-confirm-ignored-in-countdown` | PASS | PASS | PASS | PASS |
| `C5-pause-around-go` | PASS | PASS | PASS | PASS |
| `C6-pad-reconnect-in-countdown` | – | PASS | n/a | PASS |
| `I1-skip-confirm` | PASS | PASS | PASS | PASS |
| `I2-skip-back` | PASS | PASS | PASS | PASS |
| `I3-skip-start` | PASS | PASS | PASS | PASS |
| `I4-skip-at-grid` | PASS | PASS | PASS | PASS |
| `I5-skip-at-rev` | PASS | PASS | PASS | PASS |
| `I6-skip-spam-confirm` | PASS | PASS | PASS | PASS |
| `I6b-skip-spam-back` | FAIL | PASS | PASS | PASS |
| `I7-natural-end` | PASS | PASS | PASS | PASS |
| `I8-held-throttle` | PASS | n/a | PASS | n/a |
| `I9-skip-click` | FAIL | FAIL | PASS | PASS |
| `P1-pause-start-resume-primary` | PASS | PASS | PASS | PASS |
| `P2-pause-resume-back` | PASS | PASS | PASS | PASS |
| `P2b-pause-resume-start` | PASS | PASS | PASS | PASS |
| `P2c-pause-click-resume` | PASS | n/a | PASS | n/a |
| `P3-toggle-burst` | PASS | PASS | PASS | PASS |
| `P4-retry-cancel-back` | PASS | PASS | PASS | PASS |
| `P5-retry-cancel-no` | PASS | PASS | PASS | PASS |
| `P6-exit-cancel-back` | PASS | PASS | PASS | PASS |
| `P7-retry-double-confirm` | PASS | PASS | PASS | PASS |
| `P8-exit-yes` | PASS | PASS | PASS | PASS |

**Lesehilfe.** Die **vier** `FAIL` des Standes vorher sind die Befunde: `I6b` Tastatur (S-01), `C2` Controller (S-02), `I9` Tastatur und Controller (S-04); S-03 (Hinweis) ist ein Bildbefund und steht nicht in der Matrix. `n/a`: `C1` Controller (B ist im Rennen keine Pause-Taste, Start ist es: `C2`), `C2` Tastatur (Enter ist Confirm und im Countdown verschluckt, die Tastatur pausiert dort mit Esc: `C1`; die erste Fassung des Falls erwartete fälschlich eine Pause mit Enter und ist nicht gewertet), `C6`/`I8` nur für den passenden Gerätetyp, `P2c` Controller (ein Zeiger bedient keine vom Controller geöffnete Pause). `C3` Controller vorher ist `PASS`, weil der Fall nur ein konsistentes Ende verlangt; die Fakten nennen **0 Pausen bei 6 Start-Tipps**. Der erste Entwurf von `I6` (Enter und Esc in einem Fall) wurde in `I6` (Enter/A) und `I6b` (Esc/B) getrennt und neu gemessen; vier Fälle des Controller-Laufs vorher (`C1`, `C6`, `P1`, `P2c`) kamen aus Fehlern des Probes (Gerätekenntnis, zwei Reconnect-Bestätigungen) und wurden nach der Korrektur des Probes wiederholt (`results-before-b-*.json`), `C4` Controller nachher ebenso (Start ist dort jetzt die Pause-Taste des Countdowns: der Fall schickt dem Controller nur A).

Die Fälle im Einzelnen (Fakten aus den Fall-Zeilen):
* **I1–I5 Skip** (Confirm, Back, Start; im Flug, im Grid, im Anlauf): je `countdown=1`, `racing=1`, `pause=0`, Zustandsfolge `RACE`; Countdown nach **0,22–0,25 s**, GO nach **3,0 s** (vorher und nachher gleich, beide Geräte).
* **I6 / I6b Hämmern** (acht Tipps ab dem Flug): `I6` Enter/A: eine Wirkung; `I6b` Esc: **vorher 3 Pausen und kein GO** (Tastatur), **nachher 0 Pausen, ein Countdown, ein GO**; Controller (B) vorher und nachher 0 Pausen.
* **I7 natürliche Eröffnung**: Countdown nach 6,94–6,96 s (ab `fresh()`), `seen=true`, ein Countdown, ein GO.
* **I8 gehaltenes Gas** (nur Tastatur; der Controller-Fall wäre eine Achse, die Sperre liegt in der Eingabeschicht): gehalten Drosselwert 0,0 / Geschwindigkeit 0,0 über zwei Messwerte nach GO; losgelassen und neu gedrückt Drosselwert 1,0 / 25,0 m/s: **die Sperre ist nicht dauerhaft**. Vorher gleich.
* **I9 Klick**: vorher **kein** Skip, nachher Countdown nach **0,47–0,48 s**.
* **C1/C2 Pause im Countdown** (Esc auf der Tastatur, Start auf dem Controller, 0,5 s nach Beginn; 2,0 s Pause; Fortsetzen): `opened=true`, Fortsetzen **0,23 s**, aktive Countdown-Zeit **2,92–2,93 s** (die pausierte Zeit zählt nicht mit), ein Countdown, ein GO. Controller vorher: `opened=false`.
* **C3 Hämmern der Pause-Taste im Countdown** (6 Tipps): nachher 3 Pausen und 3 Fortsetzen, endet im Rennen, ein GO; Controller vorher: 0 Pausen.
* **C4 Confirm im Countdown** (6 × Enter/A, Tastatur zusätzlich Enter): 0 Pausen, ein GO. **C5 Pause und Fortsetzen so schnell wie die Tasten gehen in der letzten Sekunde des Countdowns** (16 Tipps, 6 Pausen): endet im Rennen, **ein** GO, kein hängendes Pause.
* **C6 Controller gezogen und wieder gesteckt im Countdown** (nur Controller): `RACE > PAUSE > RECONNECT > RACE`, ein GO. Die Reconnect-Seite fragt **zweimal** (erste Bestätigung nimmt den Platz für den neuen Controller, die zweite führt zurück: `presses=2`, Absicht der Seite, nicht geändert).
* **P1/P2/P2b/P2c Fortsetzen mit einer Eingabe**: Pause öffnet in **0,23–0,25 s** mit dem Fokus auf Zeile 1 (`RESUME RACE`), eine Eingabe (Enter/A auf der Zeile, Esc, Start, B; Mausklick **0,46 s**) setzt in **0,23–0,25 s** fort. Ein Mausklick in einer **vom Controller geöffneten** Pause wirkt nicht (`pause_owner`, Absicht: nur das Gerät, das pausiert hat, bedient sie).
* **P3 Wechsel**: 10 Tipps → `PAUSE>RACE` fünfmal, immer abwechselnd, endet im Rennen.
* **P4/P5/P6 Abbruch** von RETRY (Esc/B und `NO`) und von MAIN MENU (Esc/B): der Dialog schließt, der Fokus kehrt auf die Zeile zurück (3 bzw. 6), das Rennen bleibt pausiert, **eine** Eingabe setzt fort: kein Soft-Lock.
* **P7 Doppelbestätigung**: RETRY → `YES`, ein zweites Confirm 0,12 s später: die neue Eröffnung läuft weiter (Zustand `RACE_INTRO`, kein Countdown in 1,5 s). **P8** MAIN MENU → `YES`: Hauptmenü, keine Engine-Fehler.

### G4.2 Weitere Prüfungen

| Prüfung | Ergebnis |
|---|---|
| Lua-Einzelmodule `ui_focus` (169), `pause_model` (71), `race_intro` (9531), `race_intro_shell`, `ui_layout` (159), `ui_text_fit` (1432), `ui_kit` (185), `ui_main_menu` (113), `grid_hold` (74), `grid_tyre_input` (15), `ui_motion`, `ui_accessibility` (22), `hud_ui` (1579) | **PASS** (je in eigenem Lua-Zustand wie in `./tools/validate`); `ui_focus`/`pause_model` schlagen gegen den alten Router bzw. die alte Beschriftung fehl (Gegenprobe) |
| Python: `tests.test_validate_suite` (7), `test_ui_layout_rules`, `test_ui_type_scale`, `test_qa_workflow`, `test_dev_tools` | **PASS** (nach der Korrektur der Modulzahl, siehe G2) |
| Gezielte Engine-Regression auf dem Endstand (kein `./tools/validate`, auf Anweisung) | `./tools/defold build` Exit 0 · `intro-lifecycle-smoke` **PASS** (89 s: Fokusverlust überspringt ohne „gesehen“, pausierter Countdown, Fortsetzen, Retry spielt die Eröffnung neu, neuer Skip, ein GO je Sitzung, Abbruch ins Menü) · `focus-gamepad-smoke` **PASS** (274 s, 39 Fälle, 0 fehlgeschlagen) · `menu-gamepad-smoke` **PASS** (133 s: A/B/Start, Pause/Fortsetzen, Bestätigungen, Controls/Settings, Trennen) · `input-smoke` **PASS** (79 s: Tastaturstart, Gas, Drift, Pause/Fortsetzen mit eingefrorener Szenerie, Recovery, Restart); Bildschirm bei allen vier entsperrt |
| **Nicht ausgeführt** | `./tools/validate` (auf Anweisung), `smoke`, `menu-smoke`, `menu-finish-smoke`, `coop-smoke`, Semgrep |
| GUI-Logik der Eröffnung mit einer Attrappen-`gui`-Umgebung (Wegwerf-Skript): Knoten, Plattenlage 490,5/−305 bei 1280×720 (rechter Rand 1228 = 1280 − 52, Unterkante 38 über dem Fensterrand), Linie 97,5 bei 195 Breite und `t/7,8 = ½`, Gerätewechsel `A` | PASS, nur zur Selbstkontrolle, nicht im Repository |
| Knoten und Bildzeit der Eröffnung (`SHELL_NODES`, `RACE_INTRO_PERF`) | Knoten **8 → 12**, Pause unverändert (70/76). Bildzeit, A/B im Wechsel, je 6 Läufe: Flug 8,08 → 8,28 ms, Grid 7,35 → 7,15 ms, Anlauf 8,00 → 7,91 ms (Mittel der Lauf-Mittel; Streuung der Läufe 7,4–9,3 ms): **nicht unterscheidbar**; ein einzelner Lauf je Variante hatte zuerst +1 ms gezeigt (`intro-cost.txt`), der A/B zeigt, dass das Streuung war (`ab-frame-times.txt`). Gemessen in einem verschachtelten Fenster mit Debug-Engine, **keine** Aussage über Steam Deck oder Release |

## G5. Offene Risiken und Entscheidungen

| ID | Status | Punkt |
|---|---|---|
| M-01 | `NOT TESTED` | **Co-op** (zwei Geräte): der Router ist derselbe Zweig, Start pausiert dort jetzt im Countdown auch; `coop-smoke` wurde nicht ausgeführt (Auftrag: keine Gesamt-Validierung), die Co-op-Eröffnung (ein Fenster, danach zwei Viewports) mit dem neuen Hinweis ist nicht gesehen |
| M-02 | `NOT TESTED` | echter Controller (nur der uinput-Xbox-Ersatz), **PlayStation-/Nintendo-Layout** (`A` ist eine Position, `common/hints.lua`), Steam Deck, 2560×1600; die Bilder gibt es bei 1280×720, 1280×800, 1920×1080 für die Tastatur, den Controller nur bei 1280×720 |
| M-03 | `OPEN` (Entscheidung) | **B pausiert im Rennen nicht**, nur Start (und Enter/Esc auf der Tastatur). Das ist die Gewohnheit der Menüs (B = zurück) und blieb; wer B als Pause will, ändert `pause` im Router |
| M-04 | `OPEN` (Entscheidung) | die **Reconnect-Seite fragt zweimal** (Platz nehmen, zurückkehren): Absicht der Seite, vom Paket nicht berührt; ein `RESUME` nach dem ersten Bestätigen wäre eine kürzere, aber andere Regel (Co-op-Plätze) |
| M-05 | `OPEN` | das Hämmern-Fenster ist das Doppeltipp-Fenster (0,4 s); ein Spieler, der **gewollt** innerhalb von 0,4 s nach dem Skip pausieren will, muss kurz warten (der Countdown dauert 3 s) |
| M-06 | `OPEN` | Pausenkarte rechts nennt weiter nur Modus, Strecke, Runden, Schwierigkeit, Assists; **Rennstand** (Runde, Platz, Zeit) erscheint dort nicht. Daten gibt es (`session.race.drivers`), es war kein Befund und nicht verlangt |
| M-07 | `INFO` | Esc/B im **Eröffnungsflug** überspringt (Pause öffnet dort nur der Fensterfokus-Verlust): das ist das dokumentierte Verhalten (`docs/race-intro.md`) und blieb |
| M-08 | `INFO` | Messwerte stammen aus dem verschachtelten Fenster mit der Debug-Engine; Kamera- und Audiozustand beim Skip sind nur durch die bestehenden Unit-Tests (`tests/race_intro.lua`, 9531 Prüfungen: Ducking wird bei Release gelöscht, Kamera wird zurückgesetzt) und durch **keine** Engine-Fehler im Lauf belegt, nicht durch Hören/Sehen |
| M-09 | `INFO` | vorbestehend, behoben: der Wächter `test_old_coverage_is_kept` stand seit Paket 10 auf 113 Lua-Modulen (es sind 114) |

## G6. Reproduzieren

```sh
export PATH="$PWD/build/scratch/bin:$PATH"            # nested-Xwayland-Ersatz für xvfb-run auf diesem Rechner
./tools/defold intro-pause-smoke                      # beide Geräte, 1280x720, alle Fälle (Tastatur ~15 min, Controller ~15 min)
./tools/defold intro-pause-smoke --devices pad --cases C,P4,I6b      # Präfixe der Fallnamen
./tools/defold intro-pause-shots --sizes 1280x720,1280x800,1920x1080 --devices keyboard
# gegen einen eingefrorenen Stand: ./tools/defold build --output build/<dir>, dann RIFF_PROJECT_FILE=build/<dir>/game.projectc und die Probe direkt:
# (cd tools/validation && RIFF_LABEL=<name> xvfb-run -a -s '-screen 0 1280x720x24' python3 intro_pause_probe.py <dmengine> 1280x720 keyboard all)
```
Der Probe wartet auf einen entsperrten Bildschirm; ein verschachteltes Fenster nie mit der echten Maus berühren (ein Zeiger über dem Fenster stört die Klick-Fälle).

---

# Teil H — Paket 12: Rennergebnisse und Meisterschafts-Zwischenwertung

Stand: 2026-11-15 (Nachtrag 2026-11-16), Branch `ui-ux-sprint-2-package-12-results-standings` (Ausgangspunkt `main @ 4298507`). Auftrag: Ergebnisse emotional und informativ zeigen, ohne die nächste Aktion hinter Dialogketten zu verstecken; **nur Präsentation und Eingabe-Urteil**, keine Änderung an Ergebnisberechnung, Punktevergabe, Meisterschaftswertung oder gespeicherten Renndaten. `game.project` (SHA-256 `ce8129984f02d4da…`) unverändert; in `game/core`, `game/main`, `game/render`, Content und Assets **nichts** geändert (`git diff 4298507 -- game/core game/main game/render game/content assets game.project` ist leer).
Vorgehen wie in den Paketen 03–11: **erst am echten Code und in der echten Engine messen, dann nur ändern, was ein Befund belegt.** Auf Anweisung („wenn du was findest gleich fixen, weiterhin keine vollständige Validierung“): gefundene Mängel wurden im selben Paket behoben; `./tools/validate`, `smoke`, `coop-smoke`, Semgrep wurden **nicht** ausgeführt.
Belegklassen: **RAN** = in der laufenden Engine gemessen (`tools/validation/results_standings_probe.py`, jetzt 21 Fälle), **UNIT** = reiner Lua-Test, **CODE** = aus dem Quelltext gelesen.
**Nachtrag 2026-11-16 (Folgeauftrag „fix das alles“):** die vier nach dem ersten Bericht offenen Punkte sind bearbeitet: **Z-07 in der Engine nach der Änderung bestätigt** (H4.3, `PASS`), **Riff-Rewind-Zugang** auf dem Quick-Race-Finish (Z-08, `SAVED HIGHLIGHTS`), **Rivalen-Zeile** aus der Live-Sitzung (Z-09, nur angezeigt, nicht gespeichert) und die **Karte mit Platzänderung in der Engine gesehen** (`finish-up` / `finish-down`). Stand des Nachtrags: Nachher = `build/results-pkg12-after6-frozen`, **21 Fälle, 113 Prüfungen, 0 Fehlschläge** bei 1280×720, die Fälle mit geändertem Layout zusätzlich bei 1280×800 und 1920×1080 (je 0 Fehlschläge).
Messaufbau: die echte RESULTS-Seite (3D-Podium, Ergebniskarte, Tabellen) einer **synthetischen** Serie: die Fixture `racing.show_review=results` beendet drei Rennen durch den echten `manager.accept` (Platz, Punkte, Tabelle sind die Produktionsregeln, die Rennen selbst sind synthetisch), `quick` zeigt das Quick-Race-Finish, `finale-results` (neu, nur Entwicklung) hat alle fünf Rennen. Je Fall **eine** Engine mit Wegwerf-Profil im verschachtelten X-Display (Tastatur über XTest, Controller über uinput, nie auf dem Desktop). Vorher = `build/results-pkg12-before-frozen` (`main @ 4298507`, nichts geändert), Nachher = `build/results-pkg12-after3-frozen`. Die erwarteten Zahlen (Platz, Punkte, Punkte des Rennens, Abstand) rechnet die Probe **unabhängig** aus der Punktetabelle (`results.json`) und dem dokumentierten Gleichstands-Urteil (`oracle()`); sie stimmten in allen fünf Meisterschaftsfällen mit denen des Spiels überein.

## H1. Befund vor der Änderung

### H1.1 Was es im Spiel gibt (CODE)

* **Datenquellen** (nicht ersetzt): `state.result` (das festgeschriebene Ergebnis: `standings` mit Platz, Status, `total_time`, `best_lap`, `championship_points`; `player_position`; `campaign`-Bericht) und, im Meisterschaftslauf, `rules.movements(run)` (Tabelle mit Punkten, letztem Rennen und Platzänderung). Die Ergebnisansicht liest sie nur.
* **Meisterschaftsrennen** (`ui/championship/finish.lua`): eine Seite mit dem echten 3D-Podium (die drei besten Fahrer, bestehende Podiums-Reaktionen aus `core/reactions/podium.lua` und die Clips `winner/cheer/proud/gutted`), Schlagzeile (Sieger), Karte **YOUR RACE** (Platz, Zeit, Punkte des Rennens, Serienplatz), Tafeln, `FULL RESULTS` (gleiche Seite: Rennergebnis und Meisterschaftstabelle nebeneinander), Primäraktion `NEXT RACE` bzw. nach Rennen fünf `CHAMPIONSHIP FINALE`, `PERFORMANCE` → Seite mit Fans/Score → `CHAMPIONSHIP STANDINGS` (Tabelle, Route, nächste Etappe, `NEXT RACE`). Die Zwischenwertung steht also **schon auf derselben Seite** (Overlay) und auf einer logisch folgenden (STANDINGS); ein Pflicht-Zwischenbildschirm existiert nicht.
* **Quick Race**: dieselbe Bühne und Karte mit den Ausgängen des Ergebnis-Modells (`RACE AGAIN` zuerst), dazu die gestuften Seiten PODIUM / RESULTS / PERFORMANCE / WHAT'S NEXT über `RESULTS` (`ui/results/*`). Co-op hat eigene Seiten und ist **nicht** Teil des Pakets.
* **Rivalen-Events** (Stand beim ersten Bericht): das festgeschriebene Ergebnis enthält keine Rivalitäts- oder Zwischenfall-Daten für die Anzeige (nur `telemetry.events` für Boni); als Ergebnisanzeige `NOT IMPLEMENTED`. **Nachtrag:** die **Live-Sitzung** hat sie sehr wohl: `session.rivalry.pairs` ist das kleine dauerhafte Verzeichnis jedes Fahrerpaares, das sich in diesem Rennen überworfen hat (`holder`, `target`, Spitzenwert 0…100, Zahl der Zwischenfälle; `core/ai/rivalry.lua`, `docs/rivalry.md`). `app/result.lua` liest beim Einfrieren des Ergebnisses das **stärkste Zerwürfnis des Spielers** (in beiden Richtungen, ab dem Niveau „rival“ = Spitzenwert 36) als **nur angezeigtes** Feld `result.rival`; es ist **nicht** Teil des festgeschriebenen Ergebnisses (`complete.commit` und `manager.accept` kopieren nur ihre Felder), nicht im Profil, nicht in der Meisterschaftszeile. Ohne Zerwürfnis gibt es keine Zeile, nichts wird erfunden. Die vorhandenen Fahrerreaktionen (Podium) bleiben unverändert.
* **Riff Rewind** (Stand beim ersten Bericht): das Angebot kommt **vor** den Ergebnissen (`REWIND_OFFER` → `REWIND_SAVE` → `RESULTS`, `app/rewind_flow.lua`), die Bibliothek ist über `TRACK SELECT` (SAVED HIGHLIGHTS) erreichbar; die Ergebnisseite hatte keinen Rewind-Knopf, und ein **siebter** Knopf passt bei 18 Einheiten und dem Fokus-Pfeil nicht in die Quick-Race-Reihe (Test in `ui_text_fit.lua`). **Nachtrag:** der Zugang liegt in der freien Spalte **links neben dem zweiten Podiumsplatz** (x 60…276, endet vor dem Plattenrand bei x 285), unter `FULL RESULTS`: Knopf `SAVED HIGHLIGHTS`, nur auf dem **Quick-Race-Finish**. Er öffnet die vorhandene Bibliothek; `BACK TO RESULTS` führt zu **demselben** Finish zurück (keine neue Enthüllung). Meisterschaft und Co-op bieten ihn **nicht** an (Begründung in H2). Die ausführliche Rewind-Oberfläche bleibt Paket 14.

### H1.2 Gemessene Befunde auf dem unveränderten Stand

| ID | Befund | Messung |
|---|---|---|
| **Z-01** | **Ein gehämmertes Enter startet das nächste Rennen, bevor die Ergebniskarte zu sehen ist.** Der erste Druck überspringt die Enthüllung (die Karte erscheint erst bei 2,9 s), jeder weitere macht, was der fokussierte Knopf sagt. Es gab keinen Schutz (die gestuften Seiten haben ihn: `GUARD` 0,3 s; Streckenwahl, Schwierigkeit, Hauptmenü, Zeremonie: `view.carried`; die Eröffnung: Paket 11). | RAN, Fall `mash-early`: fünf Enter-Tipps im Abstand 0,12 s ab dem ersten Bild → Ladevorgänge nach den Tipps **0, 1, 1, 1, 1** (`RACE_LOADING` nach dem **zweiten** Tipp). Dasselbe im **Quick-Race-Finish** (`quick-mash`): 0, 1, 1, 1, 1 — `RACE AGAIN` startet ein neues Rennen unbesehen |
| **Z-02** | **Die PERFORMANCE-Seite öffnet mit dem Fokus auf `MAIN MENU`.** Der Fokus ist ein Index, der beim Seitenwechsel mitgenommen wird: der Knopf `PERFORMANCE` ist auf der Finish-Seite der dritte, auf der neuen Seite ist der dritte `MAIN MENU` (Knöpfe dort: `CHAMPIONSHIP STANDINGS`, `RESULTS`, `MAIN MENU`). Ein zweiter Druck auf Enter verlässt die Meisterschaftsfolge. | RAN, Fall `standings-path`: `SHELL_FOCUS RESULTS 3` auf der geöffneten Seite, `performance_actions = champ_standings, results_next, main_menu`; Enter dort → `SHELL_STATE MAIN_MENU`. Bild: das gelbe Fokus-Band liegt auf `MAIN MENU`, nicht auf der Primäraktion |
| **Z-03** | **Die Ergebniszeile des nicht siegenden Spielers ist abgeschnitten**: „3:54.700 +10.200 BEHI…“ (das Quick-Race-Modell kürzt den Satz, das Meisterschafts-Modell nicht). | RAN, Bild `finish-p7__1280x720__compare.jpg` (links) |
| **Z-04** | **Die Karte nennt keinen Abstand zur Spitze**, obwohl das Modell ihn schon ausrechnet (`series.gap`, ungenutzt). Und die Standing-Zeile mit Platzänderung passt nicht in die Spalte: `SERIES #12 / 0 PTS  DOWN 1` ist **241** Einheiten breit, die Spalte **222** (`SERIES #10 / 99 PTS  DOWN 3`: 252); jeder Fahrer, der einen Platz verliert, sähe sie mit „…“ abgeschnitten. | UNIT/CODE (die Lato-Metrik des Tests, auf ±1 % gegen die Engine geprüft; die Fixture hatte in Rennen 3 keine Platzänderung, ein Engine-Bild des Abschneidens gab es deshalb nicht). **Nachtrag:** die Fixture kann jetzt eine Platzänderung erzeugen (`racing.show_place=N`); die Fälle `finish-up` (`UP 3 FROM #7`) und `finish-down` (`DOWN 2 FROM #1`) zeigen die Zeile in der Engine, gleich der unabhängigen Erwartung (H4.1, Bilder H3) |
| **Z-05** | **Die Fußzeile nennt eine Taste, die nichts tut**: `ESC / B  CLOSE TABLES` steht immer da, auch wenn keine Tabelle offen ist (Esc/B tut dort nichts, Fall `back-keys` B-03). | RAN, Bild `finish-win__1280x720__compare.jpg` (links, Fußzeile) |
| **Z-06** | **Der Fokus-Pfeil liegt auf dem ersten Buchstaben**: in der Knopfreihe des Quick-Race-Finish hat jeder Knopf 16 Einheiten Innenabstand, der Pfeil des Skins beginnt bei x + 17 und ist etwa 14 breit („RACE AGAIN“ liest sich „> ACE AGAIN“); der übrige Skin nimmt 38. | RAN, Bild `quick-race-again-arrow__1280x720__compare.jpg` (oben vorher) |
| **Z-07** | **Esc im Auslaufen nach dem Ziel verliert das Rennen** (R-01 aus Paket 00, P0, bis jetzt `OPEN`): in `RACE_FINISH` führte Back ins Hauptmenü, das Ergebnis wird aber nur festgeschrieben, solange der Zustand `RACE_FINISH` oder `RESULTS` ist (`app/results_flow.lua`). Ein Spieler, der am Ziel Esc hämmert, verliert Fans, Rekord und bei einer Meisterschaft die Punkte des Rennens. | RAN (Paket 00, 2026-11-13, n = 1): Esc 0,31 s nach `RACE_FINISH` → `MAIN_MENU`, keine `SHELL_RESULTS_FINAL`-Zeile, nach Neustart `fans=0`; ohne Esc `fans=692`. Hier erneut auf dem Vorher-Stand gemessen: siehe H4.3 |
| **Z-08** | **Die Ergebnisseite hatte keinen Zugang zu Riff Rewind** (N-08): wer ein gespeichertes Highlight sehen wollte, musste über `TRACK SELECT` gehen; ein siebter Knopf in der Quick-Race-Reihe passt nicht (Pfeil). | CODE + RAN (vorher: die Aktionsliste des Quick-Finish endete mit `tables`, kein `rewind_library`) |
| **Z-09** | **Kein Rivale in der Ergebnisansicht** (N-10): die Live-Sitzung kennt jedes Zerwürfnis (`rivalry.pairs`), die Ergebnisansicht zeigte keines. | CODE (Datenweg), Anzeige RAN mit synthetischem Rivalen, echter Datenweg UNIT + echter Lauf (H4.1) |
| – | Fixture, kein Spielfehler: `results_probe.lua` schrieb für den Spieler eine feste Zeit (3:42.816) statt der Zeit seiner Tabellenzeile (12. Platz: 4:03.200); Belegbilder zeigten so zwei verschiedene Zeiten. Behoben (nur Entwicklungs-Fixture). | RAN, Bild `last12-p1-final` der Vorher-Reihe |

**Richtig war schon (RAN, vorher = nachher):** Platz, Punkte, Zeiten und Abstände stimmen mit den Daten überein (`oracle()` für Sieg, 7. Platz, DNF, DSQ, Finale; vorher nur als Bild und Zahl in der Tabelle gelesen, die Diagnosezeile kam mit dem Paket); Enthüllung überspringbar (Enter/A/Esc/B, ein Klick); Esc/B auf der ruhigen Seite tut nichts, mit offenen Tabellen schließt es sie (`back-keys`); fünf Klicks auf `NEXT RACE` und fünf Enter nach der Enthüllung laden genau **ein** Rennen (`mash-click`, `mash-ready`, `quick-ready`); Controller (uinput): A in der Enthüllung überspringt nur, B ändert nichts, A auf `NEXT RACE` lädt genau eines (`pad-win`); fünf Enter auf der STANDINGS-Seite laden genau eines (`standings-path`, Doppeltipp-Schutz aus Paket 02); `DNF`/`DSQ` erscheinen als Wort (RAN, Bild der Tabellen), fehlende Zeiten als Strich und ein Gleichstand ohne erfundenen Abstand (UNIT, `championship_finish`); 12 Fahrer passen in die Tabellen (31 Einheiten je Zeile), alle echten Fahrernamen passen in Schlagzeile, Tafel (der eigene Spieler schrumpft `RHYTHM KAUR` auf 18,6 Einheiten, über der Untergrenze 18) und Tabellenzeilen.

## H2. Änderungen

| Datei | Änderung |
|---|---|
| `game/ui/championship/finish.lua` | **Z-01** ein Confirm, der der Rest eines gehämmerten ist, wird verschluckt: der Druck, der die Enthüllung überspringt, und die ihm im selben Rhythmus folgenden (je innerhalb des Doppeltipp-Fensters 0,4 s des vorigen, `focus.mashed`), außerdem der zweite Teil eines Doppeltipps auf einer eben betretenen Seite (`view.carried`); das Fenster folgt dem **letzten** verschluckten Druck, ein gleichmäßiges Hämmern wird also ganz geschluckt, ein Druck nach einer Pause im Rhythmus ist Absicht. Klicks werden nie so beurteilt (wie bisher: ein Klick in der Enthüllung überspringt und wirkt). **Z-02** zurück von der PERFORMANCE-Seite wird die Primäraktion fokussiert. **Z-05** die Fußzeile folgt dem Zustand der Tabellen. Knopfreihe aus `finish_model.exit_row` (**Z-06**). Probe-Zeile `SHELL_FINISH_FACTS` (nur mit `racing.menu_probe=1`) |
| `game/ui/championship/finish_model.lua` | **Z-03** der Satz „BEHIND THE WINNER“ entfällt in der Karte (der Abstand bleibt). **Z-04** `series.lead`/`line`/`move`: Abstand aus der Tabelle (Vorsprung auf den Zweiten für den Führenden, Rückstand auf den Ersten sonst) in Worten: `LEADING BY 13 PTS`, `49 PTS BEHIND 1ST`, `TIED FOR THE LEAD` / `TIED WITH 1ST` (ein Gleichstand wird als Gleichstand gesagt; die Reihenfolge entscheidet das dokumentierte Urteil in `core/championship/rules.lua`), Platzänderung als eigene Zeile `UP 2 FROM #6` / `DOWN 2 FROM #6`. `footer(label,open)`, `exit_row(count)`, `EXIT` |
| `game/ui/championship/finish_card.lua` | die Karte hängt an derselben Oberkante und wächst um eine Zeile je weiterer Aussage (Abstand, Platzänderung); gibt ihre Texte für die Probe zurück |
| `game/ui/common/focus.lua` | `mashed(double,young,last,now)`: reines Urteil, Unit-getestet |
| `game/ui/results/reveal.lua` | **Z-02** eine Meisterschaftsseite öffnet auf ihrer ersten Aktion. Die Quick-Race-Seiten behalten den mitgenommenen Fokus bewusst (ihr Seitenknopf liegt auf jeder Seite an derselben Stelle: Enter, Enter blättert) |
| `game/ui/race/screen.lua` | **Z-07** Back in `RACE_FINISH` tut nichts (`back_command`, rein und Unit-getestet: Eröffnung überspringt, Laden verlässt, die übrigen Race-Seiten behalten ihren Weg); das Auslaufen dauert 1,9 s, dann kommt `RESULTS`, das Back bis zum festgeschriebenen Ergebnis ohnehin ignoriert |
| `game/app/results_probe.lua`, `game/app/show_review_probe.lua` | nur Entwicklungs-Fixtures: Zeit und Bestzeit des Spielers aus seiner Tabellenzeile; neuer Modus `finale-results` (fünf Rennen, `racing.show_review`); **Nachtrag:** `racing.show_place=N` (der Spieler wird im letzten Fixture-Rennen N-ter, die Serienplätze ändern sich) und `racing.show_rival=<Fahrer>` bzw. `rival=<Fahrer>` (ein **synthetischer** Rivale für das Bild; der echte kommt aus der Live-Sitzung) |
| **Nachtrag** `game/app/result.lua` | **Z-09** `rival(session,player)`: das stärkste Zerwürfnis des Spielers aus `session.rivalry.pairs` (beide Richtungen zu einem Fahrer zusammengelegt, Spitzenwert ≥ Niveau „rival“, bei Gleichstand mehr Zwischenfälle, dann der niedrigere Startplatz; ein Fahrer, den die Sitzung nicht kennt, wird nie erfunden); `snapshot` setzt `result.rival` für Solo-Rennen. Reines Lesen, keine Regel, nichts gespeichert |
| **Nachtrag** `game/ui/championship/finish_model.lua`, `finish_card.lua`, `finish.lua` | `rival(result)`: zwei kurze Zeilen `RIVAL: JAX MONROE` / `2 PLACES AHEAD` (`1 PLACE`, `BEHIND`, `DID NOT FINISH`, `DISQUALIFIED`, `FINISHED 3RD` für einen Spieler, der nicht ins Ziel kam); die Karte hängt sie **unter** sich in die freie Spalte (Meisterschaft und Quick Race), mit gelbem Balken. **Z-08** `SIDE` (die Spalte x 60…276: `FULL RESULTS` und `SAVED HIGHLIGHTS`, je 216 breit statt 262, damit sie vor dem zweiten Podiumsplatz enden), `m.library` (nur Quick Race). Probe-Zeile `SHELL_FINISH_FACTS … rival=` |
| **Nachtrag** `game/app/rewind_flow.lua`, `game/ui/rewind/screen.lua` | **Z-08** `rewind_library` gilt auch in `RESULTS`, wenn das Ergebnis ein Quick-Race-Ergebnis ist (kein Meisterschafts- und kein Co-op-Ergebnis, kein ausstehendes Angebot); `rewind_library_return` auf `RESULTS`, `rewind_back` kehrt mit `flow.enter` (nicht `showcase`) zurück, das Ergebnis und die Bühne bleiben; ein geladenes Highlight löscht das Rückkehrziel (die Wiedergabe endet wie immer auf `TRACK SELECT`). Beschriftung `BACK TO RESULTS` |
| `tests/championship_finish.lua` (76 → **114**), `tests/ui_focus.lua` (169 → **174**), `tests/ui_text_fit.lua` (1432 → **20975**), `tests/results_model.lua` (379 → **382**), `tests/rewind_flow.lua` (+ 9 Prüfungen) | Abstand und Wortlaut gegen die echte Tabelle, Gleichstand, Platzänderung, Fußzeile, Mash-Urteil (fünf Tipps im Abstand 0,12 s: alle geschluckt; nach einer Pause nicht), fehlende Zeiten / Gleichstand im Rennen (kein erfundener Wert), alle Sätze in ihrer Spalte (0…125 Punkte; die Standing-Zeile; 144 Platzänderungen; die Knopfreihe samt Pfeil; alle zwölf echten Namen). **Gegenprobe:** gegen das alte Modell und den alten Fokus-Code schlagen sie fehl (`a trailing player's margin…`, `attempt to call a nil value (field 'mashed')`); ein erster Wortlaut (`LEVEL ON POINTS AT THE TOP`, 263 Einheiten) und `n PTS BEHIND THE LEADER` (242) wurden vom neuen Test abgelehnt und gekürzt. **Nachtrag:** Rivalen-Zeilen (alle zwölf echten Namen als Rivale × jedes Platzpaar × alle Stati, in der Spalte von 198 Einheiten; die Matrix macht den größten Teil der 20975), die Seitenknöpfe (`FULL RESULTS`, `CLOSE TABLES`, `SAVED HIGHLIGHTS` neben dem Pfeil, enden bei x 276), der Adapter (beide Richtungen, schwächer als „rival“, Gleichstand, fremdes Paar, unbekannter Fahrer), der Rewind-Weg (Quick Race ja; Meisterschaft, Co-op, ohne Ergebnis, ausstehendes Angebot nein; Rückkehr zum Finish; `TRACK SELECT`-Weg unverändert) |
| `tools/validation/results_standings_probe.py`, `tools/defold` (`results-standings-smoke`) | Messwerkzeug (H4) |
| `docs/ui-rework-2-0.md`, diese Dokumentation | Wortlaut |

**Nicht geändert:** Ergebnisberechnung, Punktetabelle, Tie-Break, Meisterschaftsverwaltung (`core/championship/*`), Speicherformat, Fahrerreaktionen des Podiums, Riff-Rewind-Aufnahme, -Wiedergabe und -Speicher (nur der **Einstieg** `rewind_library` und der Rückweg gelten auch auf dem Quick-Race-Finish), die KI und ihre Rivalität (nur gelesen), Co-op-Ergebnisse, die gestuften Seiten PERFORMANCE / WHAT'S NEXT (Inhalt), die STANDINGS-Seite.

**Gestaltungsentscheidungen:**
* **Die Zwischenwertung bleibt auf derselben Seite** (Overlay `FULL RESULTS`) und auf der folgenden STANDINGS-Seite; ein dritter Bildschirm wurde nicht gebaut. Die Karte nennt jetzt in drei Zeilen das Wichtigste (Punkte des Rennens, Serienplatz mit Punkten, Abstand), die Tabelle ist ein Druck entfernt.
* **Der Abstand sagt „1ST“**, nicht „LEADER“: der Satz muss in 232 Einheiten passen (`n PTS BEHIND THE LEADER` ist bis zu 242 breit), und „1ST“ ist die Zahl der Zeile darüber (`SERIES #7`).
* **Ein Gleichstand ist ein Gleichstand**: bei gleichen Punkten steht `TIED …`, kein Vorsprung von 0.
* **Ein gehämmertes Enter kostet höchstens einen Druck mehr.** Wer gewollt innerhalb von 0,4 s nach dem Überspringen `NEXT RACE` drücken will, muss kurz warten; die Karte ist dann schon zu sehen.
* **Die Platzänderung hat eine eigene Zeile**, statt Text zu kürzen: eine Karte, die für Auf- und Absteiger gleich aussieht, würde die Information gerade dann abschneiden, wenn sie am wichtigsten ist.
* **Der Rewind-Zugang nur im Quick-Race-Finish.** Eine Meisterschaft hat nach einem angesehenen Highlight kein `TRACK SELECT`, auf dem sie landen darf: `track_select` setzt dort den Meisterschaftsmodus zurück, die Wiedergabe endet aber direkt auf `TRACK SELECT`, und ein Rennen von dort würde über `flow.launch` mit dem Meisterschaftsmodus starten. Co-op hat eigene Seiten. Beides ist `NOT IMPLEMENTED`, nicht vergessen.
* **Der Rivale ist ein Zerwürfnis, kein Ergebnis.** Gezeigt wird nur, was die Sitzung wirklich verzeichnet (Niveau „rival“ oder mehr, in beiden Richtungen), mit dem Platz relativ zum Spieler aus der Klassifikation (`2 PLACES AHEAD`). Eine Wertung („du hast gewonnen / verloren“) oder eine Ursache („schob dich raus“) steht nicht da: die Sitzung speichert Spitzenwert und Zahl, nicht die Geschichte, und der Satz wäre erfunden.
* **Die Seitenknöpfe sind 216 statt 262 breit.** Mit den Rivalen-Zeilen rücken sie unter den Plattenrand des zweiten Podiumsplatzes (x 285); 216 endet bei x 276.
* **Der Pfeil bekommt seinen Platz** (38 Einheiten, der Wert des Skins) statt eines kleineren Pfeils; dafür sind die übrigen Ausgänge 18 statt 19 Einheiten (die Untergrenze).

## H3. Bilder (`screenshots/package-12/`, links vorher, rechts nachher; nested Display)

| Bild | Inhalt |
|---|---|
| `finish-win__1280x720__compare.jpg` | Sieg im Meisterschaftsrennen: vorher `SERIES #1 / 70 PTS`, Fußzeile mit `CLOSE TABLES`; nachher dazu `LEADING BY 13 PTS`, Fußzeile ohne die tote Taste |
| `finish-p7__1280x720__compare.jpg`, `…1280x800…`, `…1920x1080…` | 7. Platz: vorher die abgeschnittene Zeile `+10.200 BEHI…`, nachher `3:54.700   +10.200` und `49 PTS BEHIND 1ST` |
| `finish-dnf__1280x720__compare.jpg` | Ausfall: `70 PTS BEHIND 1ST` |
| `finish-final__1280x720__after.jpg` | Rennen 5 von 5: `CHAMPIONSHIP FINALE` als Primäraktion, `SERIES #1 / 120 PTS`, `LEADING BY 24 PTS` |
| `tables-open__1280x720__after.jpg` | `FULL RESULTS`: Rennergebnis und Meisterschaftstabelle nebeneinander, die Fußzeile nennt `Y / TAB / ESC / B  CLOSE TABLES` |
| `quick-p7__1280x720__compare.jpg`, `…1280x800…` | Quick-Race-Finish (7. Platz): Fokus-Pfeil vorher auf dem „R“, nachher davor |
| `quick-race-again-arrow__1280x720__compare.jpg` | Ausschnitt 2× (oben vorher, unten nachher) |
| `performance-focus__1280x720__compare.jpg` | PERFORMANCE-Seite: vorher Fokus (gelbes Band) auf `MAIN MENU`, nachher auf `CHAMPIONSHIP STANDINGS` |
| **Nachtrag** `finish-up__1280x720__after.jpg`, `finish-down__1280x720__after.jpg` | die Karte **mit Platzänderung** in der Engine: `UP 3 FROM #7` (Sieg im Rennen 3, Serienplatz 7 → 4) und `DOWN 2 FROM #1` (12. Platz, Serienplatz 1 → 3); die Karte wächst um die Zeile, nichts wird abgeschnitten |
| **Nachtrag** `finish-rival__1280x720__after.jpg` | Meisterschaft mit Rivalen-Zeilen unter der Karte (`RIVAL: JAX MONROE`, `6 PLACES BEHIND`; **synthetischer** Rivale der Fixture) |
| **Nachtrag** `quick-rival__1280x720__after.jpg`, `…1280x800…`, `…1920x1080…` | Quick-Race-Finish mit Rivalen-Zeilen, `FULL RESULTS` und `SAVED HIGHLIGHTS` in der Spalte links des zweiten Podiumsplatzes |
| **Nachtrag** `quick-library__1280x720__sequence.jpg` | drei Bilder: `SAVED HIGHLIGHTS` fokussiert (Tastatur), die Bibliothek mit `BACK TO RESULTS`, zurück auf dem selben Finish |

## H4. Testergebnisse

### H4.1 Engine-Matrix (RAN, `tools/validation/results_standings_probe.py`, 1280×720; Rohdaten `artifacts/results-standings/`, Zusammenfassung `cases.txt`)

`PASS`/`FAIL` = das Ergebnis der Prüfung, `N/A` = der Stand vor dem Paket druckt die Diagnose nicht, `–` = vorher nicht gemessen. Die Prüfungen F-03 … F-06 gab es bei den ersten Vorher-Läufen noch nicht; die Mängel dazu (Z-03, Z-05) stehen als Bilder in H3, die Zahlen (Z-04) aus dem Modell in H1.2.

| Fall | Was geprüft wird | vorher | nachher |
|---|---|---|---|
| `finish-win`, `finish-p7`, `finish-dnf`, `finish-dsq`, `finish-final` | die Seite bietet ihren nächsten Schritt zuerst (`NEXT RACE`, nach Rennen 5 `CHAMPIONSHIP FINALE`), `FULL RESULTS`, Details; Serienplatz, Punkte, Punkte des Rennens = unabhängige Punktetabelle (**5 von 5** gleich); der Abstand steht in Worten auf der Karte; die Zeile ist nicht abgeschnitten; die Fußzeile nennt nur wirkende Tasten | F-01, F-02 PASS; F-03 … F-06 –/`N/A` | **PASS** (6 von 6 je Fall) |
| `quick-win`, `quick-p7` | dasselbe für das Quick-Race-Finish (`RACE AGAIN` zuerst; Platz, Zeit, Abstand zum Sieger auf der Karte) | F-01, F-02 PASS; F-03 `N/A` | **PASS** (4 von 4) |
| `mash-early` | fünf Enter-Tipps im Abstand 0,12 s ab dem ersten Bild: höchstens ein Ladevorgang / keiner, bevor die Karte gesehen wurde | M-01 PASS, **M-02 FAIL** (Ladevorgänge nach den Tipps 0, **1**, 1, 1, 1) | **PASS** (0, 0, 0, 0, 0) |
| `quick-mash` | dasselbe im Quick-Race-Finish (`RACE AGAIN`, ab `SHELL_SCENE`) | **FAIL** (0, **1**, 1, 1, 1) | **PASS** (0, 0, 0, 0, 0) |
| `mash-ready`, `quick-ready` | fünf Enter-Tipps nach der Enthüllung: **genau ein** Ladevorgang | PASS | PASS |
| `mash-click` | fünf Klicks auf `NEXT RACE`: genau ein Ladevorgang | PASS | PASS |
| `standings-path` | PERFORMANCE öffnet **nicht** mit `MAIN MENU` im Fokus; fünf Enter auf STANDINGS: genau ein Ladevorgang | S-01, S-02 PASS, **S-03 FAIL** (Fokus 3 = `main_menu`) | **PASS** (Fokus 1 = `champ_standings`) |
| `back-keys` | Esc in der Enthüllung / mit offenen Tabellen / auf der ruhigen Seite: überspringt nur / schließt nur / nichts | PASS | PASS |
| `tables` | Tab, dann Esc: die Aktionen bleiben, nichts startet | – | **PASS** |
| `pad-win` (uinput-Xbox) | A in der Enthüllung überspringt nur, B ändert nichts, A auf `NEXT RACE`: genau ein Ladevorgang | PASS | PASS |
| **Nachtrag** `finish-up`, `finish-down` | die Karte sagt, wie sich der Serienplatz in diesem Rennen bewegt (`UP 3 FROM #7`, `DOWN 2 FROM #1`), gleich der **unabhängigen** Erwartung (`move_text`: Platz vor dem Rennen gegen Platz danach aus der Punktetabelle und dem Gleichstands-Urteil) | – (die Fixture konnte es nicht erzeugen) | **PASS** (9 von 9 je Fall) |
| **Nachtrag** `finish-rival`, `quick-rival` | die Karte nennt den Rivalen und wo er relativ zum Spieler ins Ziel kam, gleich der Klassifikation (`6 PLACES BEHIND`, `1 PLACE AHEAD`); ohne Rivalen steht keine Zeile (alle anderen Fälle: `rival=none`) | – | **PASS** (9 bzw. 6) |
| **Nachtrag** `quick-library` | `SAVED HIGHLIGHTS` ist ein Knopf des Quick-Finish, mit der Tastatur erreichbar (ein Druck auf Hoch von `RACE AGAIN`, Fokus 1 → 7), Enter öffnet die Bibliothek ohne Rennstart, Esc führt zum selben Finish zurück (keine neue Enthüllung, gleiche Aktionen), danach wiederholt Enter das Rennen (genau ein Ladevorgang); Meisterschaftsseiten bieten den Knopf nicht an (F-09) | – (Knopf fehlte, Z-08) | **PASS** (7 von 7) |

Zusammen **16 Fälle, 53 Prüfungen, 0 Fehlschläge** auf dem Nachher-Stand des ersten Berichts (strikter Lauf, jeder Fall ein eigener Prozess); **mit dem Nachtrag 21 Fälle, 113 Prüfungen, 0 Fehlschläge** (`after6`, `build/evidence/results-pkg12/matrix6/`; die Prüfungen F-07 … F-09 kamen zu den Finish-Fällen hinzu, die Rohdaten stehen in `artifacts/results-standings/followup/`); vorher: **3 Fehlschläge** (`mash-early` M-02 und `standings-path` S-03 in je zwei Läufen reproduziert, `quick-mash` Q-01 in einem gültigen Lauf; ein früherer `quick-mash`-Lauf maß zu früh, bevor die 3D-Bühne geladen war, und zählt nicht). Drei Fenstergrößen: `finish-win`, `finish-p7`, `quick-p7` bei **1280×720, 1280×800, 1920×1080**, vorher und nachher, je 0 Fehlschläge (nur die Bilder unterscheiden sich, H3). Nachtrag: `finish-p7`, `finish-rival`, `quick-p7`, `quick-rival`, `quick-library` bei **1280×800 und 1920×1080** (die Fälle mit geändertem Layout): je 0 Fehlschläge.
**Der echte Datenweg des Rivalen:** ein echtes Autoplay-Rennen mit zwölf Fahrern (`menu_finish_probe.py`, `after6`) läuft durch `app/result.snapshot` und damit durch `rival(session,1)` mit der echten `session.rivalry`: das Rennen lief mit der neuen Anzeige durch (`FINISH SHELL PASS`, `SHELL_RESULTS_FINAL fans=673 rows=12`, kein Skriptfehler, 0 gesperrte Messpunkte, 2026-11-16 06:31–06:36); die Aktionsliste des echten Finish endet mit `tables|rewind_library`, `SHELL_FINISH_FACTS … rival=none`: in diesem einen Rennen (WARM UP, Autoplay, n = 1) entstand **kein** Zerwürfnis auf Niveau „rival“, es gab also keine Zeile zu sehen. Ein echtes Zerwürfnis in der Engine ist **NOT TESTED**; der Datenweg ist dafür mit der echten Rivalitäts-Logik Unit-getestet (H4.2). Rohlog `artifacts/results-standings/followup/real_finish_after6.log`
**Gültigkeit der Anzeige (Nachtrag):** vor **jedem** Fall prüft der Läufer (`build/results-pkg12-add.sh`) mit `pgrep -f '^/usr/libexec/kscreenlocker_greet'`, ob der Bildschirm gesperrt ist, und nach jedem Fall noch einmal; ein Fall, der gesperrt endete, wird als ungültig wiederholt. In keinem der 31 Läufe war der Bildschirm gesperrt (0 Wiederholungen, `build/evidence/results-pkg12/matrix6*.log`).
**Gültigkeit der Anzeige (erster Bericht):** `pgrep -x kscreenlocker_g` war vor den Läufen leer (geprüft 21:35, 21:41, 21:44, 22:10 für die Läufe bis dahin); **nicht** durchgehend abgetastet. Ein Lauf bei gesperrtem Bildschirm (22:06–22:17, der erste Nachher-Lauf von H4.3) wurde als **ungültig** verworfen: das verschachtelte Fenster lief dort mit etwa 1 fps (das Esc kam 4,24 s statt 0,30 s nach dem Ziel an).
GUI-Knoten der Seite (`SHELL_NODES RESULTS`): Meisterschaft 397 → **398** (Sieg) und 395 → **396** (7. Platz), Quick Race 335 → 335 (erster Bericht); Grenze des Seitentests 1000. Nachtrag: Quick Race 335 → **341** (7. Platz; der Knopf `SAVED HIGHLIGHTS`), mit Rivalen-Zeilen 344, Meisterschaft mit Rivalen-Zeilen 398 → 401, `finish-up` 399 (alle Fälle der Matrix: 341…401); weiterhin weit unter der Grenze 1000.

### H4.2 Unit-Tests und Gegenprobe

| Test | Prüfungen vorher → nachher | Ergebnis |
|---|---|---|
| `tests/championship_finish.lua` | 76 → **91** → **114** | **PASS**: Abstand aus der echten Tabelle, Wortlaut, Gleichstand, Platzänderung, Fußzeile, fehlende Zeiten / Gleichstand im Rennen; Nachtrag: Rivalen-Zeilen (vorn, hinten, Einzahl, ausgefallen, disqualifiziert, Spieler ausgefallen, kein/unbekannter Rivale, kein Spieler), `m.library` nur im Quick Race, der Adapter `app/result.rival`, auch gegen die **echte** Rivalitäts-Logik (`core/ai/rivalry.lua`, echte Zwischenfälle: ein Zerwürfnis zweier anderer Fahrer ist nicht das des Spielers, drei Treffer des Spielers machen den Gegner zum Rivalen, der Spitzenwert wächst) |
| `tests/ui_focus.lua` | 169 → **174** | **PASS**: Mash-Urteil (fünf Tipps im Abstand 0,12 s alle geschluckt; nach einer Pause nicht; ein einzelner Druck nie) |
| `tests/ui_text_fit.lua` | 1432 → **1962** → **20975** | **PASS**: jeder Satz der Karte in seiner Spalte (0 … 125 Punkte, 144 Platzänderungen), alle zwölf echten Fahrernamen, die Knopfreihe samt Pfeil; Nachtrag: die Seitenknöpfe, die Rivalen-Zeilen aller zwölf Namen × aller Platzpaare × aller Stati (19 008 der Prüfungen) |
| `tests/rewind_flow.lua` | – → **+ 9** | **PASS**: Quick-Race-Finish öffnet die Bibliothek und kehrt zurück; Meisterschaft, Co-op, kein Ergebnis, ausstehendes Angebot nicht; der `TRACK SELECT`-Weg bleibt |
| `tests/results_model.lua` | 379 → **382** | **PASS**: Back im Auslaufen tut nichts, die anderen Race-Seiten behalten ihren Weg |
| Gegenprobe | – | gegen das alte Modell und den alten Fokus-Code **schlagen die neuen Tests fehl** (Nachtrag: `model.rival`, `model.SIDE`, `app.result.rival` und der `rewind_library`-Weg aus `RESULTS` gibt es dort nicht; `rewind_flow` lehnte ihn vorher ab) (`a trailing player's margin is the distance to the leader's points`, `attempt to call a nil value (field 'mashed')`, `field 'series_line'`) |

**Gezielte Regression nach dem Nachtrag** (nur was die Änderung berührt; Läufer mit Sperr-Überwachung alle 2 s, `artifacts/results-standings/followup/regression_after6.log`; 2026-11-16 06:37–06:48): `./tools/defold results-shots --sizes 1280x720 --cases podium_gold,podium_loss,gold,last12` **PASS** (Exit 0, 0 gesperrte Messpunkte), `./tools/defold championship-smoke` **PASS** (`CHAMPIONSHIP NATIVE PASS: five full races, twelve real results each, restart after race two, ceremony and career`, Exit 0, 0 gesperrte Messpunkte), das echte Autoplay-Finish (`menu_finish_probe.py` auf `after6`) **PASS** (H4.1). Neu gebaut wurde dabei auf dem Stand der Quelltexte des Nachtrags (`./tools/defold build` Exit 0).
`./tools/validate`, `smoke`, `menu-smoke`, `coop-smoke` und Semgrep wurden auf Anweisung **nicht** ausgeführt (**NOT RUN**).

### H4.3 Z-07 (R-01, Esc im Auslaufen nach dem Ziel): Engine-Messung

Messweg: ein **echtes** Autoplay-Rennen (WARM UP, Iron Chorus, 640×360, Wegwerf-Profil), danach Neustart auf demselben Profil und Lesen der gespeicherten Fans (`artifacts/measure/finish_back_probe.py` aus Paket 00; neu `artifacts/results-standings/finish_back_mash_probe.py`: acht Esc-Tipps im Abstand 0,15 s ab der ersten `RACE_FINISH`-Zeile, dann **Warten auf `SHELL_RESULTS_FINAL`**, erst danach Neustart und Profil lesen).

| Lauf | Stand | Ergebnis | Gültigkeit |
|---|---|---|---|
| `finish_back_probe.py hazard` (ein Esc 0,30 s nach `RACE_FINISH`) | vorher (`main @ 4298507`) | `RACE_FINISH → MAIN_MENU`, **keine** `SHELL_RESULTS_FINAL`-Zeile, nach Neustart `fans=0`, `iron_chorus=unlocked:-:-` | **RAN**, reproduziert den Befund aus Paket 00 (dort `fans=0` gegen 692 in der Kontrolle); n = 1, wie dort |
| dasselbe | nachher (`results-pkg12-after4-frozen`) | Zustände `RACE_FINISH → RESULTS`, aber das Esc kam erst **4,24 s** nach dem Ziel an und das Skript schloss die Engine 6 s später, **vor** der Wertung (die KI-Fahrer werden nach höchstens 20 s klassifiziert): `fans=0` sagt hier **nichts** | **ungültig**: der Bildschirm war gesperrt (≈ 1 fps), das Esc lag nicht im Auslaufen, und die Wartezeit fehlte; **nicht gewertet** |
| `finish_back_mash_probe.py` (acht Esc ab dem Ziel, Warten auf das Ergebnis) | nachher (`results-pkg12-after4-frozen`) | **`PASS`**: acht Esc-Drücke in 1,20 s ab der ersten `RACE_FINISH`-Zeile; Zustände danach `RACE_FINISH → REWIND_OFFER → RESULTS` (nie `MAIN_MENU`); `SHELL_RESULTS_FINAL fans=741 rows=12`; nach Neustart `fans=741`, `iron_chorus=unlocked`; Urteil `PASS: the race was committed (741 Fans) and nothing left the finish` | **gültig** (2026-11-16 05:58–06:02, Bildschirm vor dem Lauf 10 s entsperrt, alle 2 s abgetastet: **0** gesperrte Messpunkte); Rohlog `artifacts/results-standings/followup/z07_engine_after.log` |

**Was belegt ist:** der Befund auf dem Vorher-Stand (RAN: `fans=0`) und die Wirkung der Änderung in der Engine (RAN: dasselbe Rennen, acht Esc im Auslaufen, danach wird das Ergebnis festgeschrieben und gespeichert: 741 Fans) sowie als Code und Unit-Test (`tests/results_model.lua`: `back_command("RACE_FINISH")==nil`, die anderen Race-Seiten behalten ihren Weg). Grenze: n = 1 je Stand (ein Rennen, ein Lauf), der Nachher-Stand ist `after4` (die Änderung an `race/screen.lua` liegt seitdem unverändert; `after5`/`after6` bauen auf demselben Stand der Datei). Wiederholen (entsperrter Bildschirm, ≈ 4 min je Lauf):
`PATH=$PWD/build/scratch/bin:$PATH RIFF_PROJECT_FILE=<archiv>/game.projectc xvfb-run -a -s '-screen 0 640x360x24' python3 docs/engineering/ui-ux-sprint-2/artifacts/results-standings/finish_back_mash_probe.py <archiv>/engine/x86_64-linux/dmengine`
(Exit 0 und `FINISH_MASH VERDICT PASS` = das Rennen wurde festgeschrieben und nichts verließ das Finish).

## H5. Offene Risiken und Entscheidungen

| ID | Status | Punkt |
|---|---|---|
| N-14 | `ERLEDIGT` | **Z-07 in der Engine nach der Änderung** bestätigt (H4.3): 8 Esc im Auslaufen, danach 741 Fans festgeschrieben und gespeichert, 0 gesperrte Messpunkte |
| N-07 | `NOT TESTED` | **Co-op-Ergebnisse** (eigene Seiten, nicht Teil des Pakets), echter Controller (nur der uinput-Xbox-Ersatz), PlayStation-/Nintendo-Layout, Steam Deck, 2560×1600, Bilder des Controllers, Release-Engine. (Die Karte **mit Platzänderung** ist seit dem Nachtrag in der Engine gesehen: `finish-up`, `finish-down`.) |
| N-08 | `ERLEDIGT` (Quick Race) · `NOT IMPLEMENTED` (Meisterschaft, Co-op) | **Riff Rewind auf der Ergebnisseite**: das Quick-Race-Finish hat den Knopf `SAVED HIGHLIGHTS` (links, unter `FULL RESULTS`); er öffnet die vorhandene Bibliothek, Back kehrt zum selben Finish zurück. Eine Meisterschaft bietet ihn nicht an (die Wiedergabe endet auf `TRACK SELECT`, das mit dem Meisterschaftsmodus nichts zu tun haben darf); Co-op hat eigene Seiten. Die ausführliche Rewind-Oberfläche bleibt Paket 14. **Offen:** das Highlight selbst wurde in der Engine nicht abgespielt (die Bibliothek der Messläufe ist leer: `No saved highlights yet.`); der Weg Bibliothek → Wiedergabe → `TRACK SELECT` ist unverändert (`rewind_flow`-Test) und hier nicht neu gemessen |
| N-09 | `OPEN` (Entscheidung) | Das Hämmern-Fenster ist das Doppeltipp-Fenster (0,4 s). Esc auf der Seite „Performance“ führt zu `CHAMPIONSHIP STANDINGS` (vorwärts, wie bisher), Esc auf dem Finish tut nichts |
| N-10 | `ERLEDIGT` (Anzeige) · `NOT TESTED` (ein echtes Zerwürfnis in der Engine) | **Rivale in der Ergebnisansicht**: zwei Zeilen unter der Karte aus der Live-Sitzung (`result.rival`, nur angezeigt, nicht gespeichert; Niveau „rival“ oder mehr, beide Richtungen). Die Anzeige ist in der Engine mit einem **synthetischen** Rivalen gesehen (`finish-rival`, `quick-rival`); der echte Datenweg läuft in jedem echten Rennen durch den Adapter: ein echtes Autoplay-Rennen (n = 1) lief fehlerfrei durch, erzeugte aber **kein** Zerwürfnis auf Niveau „rival“ (`rival=none`); ein echtes Zerwürfnis in der Engine ist nicht erzwungen worden (`racing.rivalry_preset` setzt nur die lebenden Zeilen, nicht das Verzeichnis `pairs`), der Adapter ist dafür mit der **echten** Rivalitäts-Logik Unit-getestet (H4.2). Eine Wertung oder Ursache zeigt die Karte bewusst nicht |
| N-13 | `INFO` | **Zwei verschiedene Mash-Regeln** auf der Ergebnisseite: das Finish verschluckt den Rest eines gehämmerten Confirm (`focus.mashed`), die gestuften Seiten (PODIUM/RESULTS/PERFORMANCE/WHAT'S NEXT) haben einen festen Eingabeschutz von 0,3 s nach dem Seitenwechsel (`model.GUARD`). Beide wirken, sie sind nicht vereinheitlicht (ein Wechsel hätte die gemessenen Wege der Quick-Race-Seiten berührt) |
| – | `INFO` | Die Messwerte stammen aus dem verschachtelten Fenster mit der Debug-Engine und einer **synthetischen** Serie (drei bzw. fünf Rennen durch den echten `manager.accept`); der echte Fünf-Rennen-Lauf ist in H4.3 |

## H6. Reproduzieren

```sh
export PATH="$PWD/build/scratch/bin:$PATH"            # nested-Xwayland-Ersatz für xvfb-run auf diesem Rechner
python3 tools/validation/run_lua.py tests/championship_finish.lua   # CHAMPIONSHIP FINISH PASS: 114
python3 tools/validation/run_lua.py tests/ui_focus.lua              # UI FOCUS 174
python3 tools/validation/run_lua.py tests/ui_text_fit.lua           # UI TEXT FIT 20975 checks passed
python3 tools/validation/run_lua.py tests/rewind_flow.lua           # Rewind flow: … the Quick Race finish reaches the library and returns
python3 tools/validation/run_lua.py tests/results_model.lua         # RESULTS MODEL PASS: 382
./tools/defold results-standings-smoke --sizes 1280x720,1280x800,1920x1080     # 21 Fälle (finish-*/quick-win/quick-p7 bei jeder Größe)
./tools/defold results-standings-smoke --cases finish-p7,mash-early,standings-path
# gegen einen eingefrorenen Stand: ./tools/defold build --output build/<dir>, dann RIFF_PROJECT_FILE=build/<dir>/game.projectc und die Probe direkt
# (cd tools/validation && RIFF_RESULTS_STRICT=0 RIFF_RESULTS_EVIDENCE=<dir> xvfb-run -a -s '-screen 0 1280x720x24' python3 results_standings_probe.py <dmengine> 1280x720 <fall> <tag>)
# R-01 (Esc im Auslaufen): artifacts/measure/finish_back_probe.py <dmengine> hazard   (ein echtes Autoplay-Rennen, 640x360)
```
`RIFF_RESULTS_STRICT=0` zeichnet jeden Fall auf, ohne zu scheitern (für Messungen auf dem Vorher-Stand). Die Probe wartet nicht selbst auf einen entsperrten Bildschirm: bei `pgrep -x kscreenlocker_g` ≠ leer ist der Lauf ungültig (ein gesperrter Bildschirm drosselt das verschachtelte Fenster auf etwa 1 fps). Ein verschachteltes Fenster nie mit der echten Maus berühren.


# Teil I — Paket 13: Foto-Finish und Siegerehrung

Stand: 2026-11-16, Branch `ui-ux-sprint-2-package-13-photo-finish-podium` (Ausgangspunkt `main @ 7ae4741`). Auftrag: knappste Zieleinläufe, Fahreremotionen und Trophäenwirkung hochwertig präsentieren, **ohne neue Rennlogik**: nur vorhandene Foto-Finish-Daten und -Auslöser darstellen, keine neuen Schwellen, keine neuen Animationsassets, keine Stimmen. `game.project` (SHA-256 `ce8129984f02d4da…`), App-Manifest, `game/main`, `game/render`, Assets (und `game/content`, bis auf den im Nachtrag I7 umbenannten Schlüssel `limits.photo_gap` in `foundation/reactions.*`), Ergebnisberechnung, Punktewertung, Speicherformat, KI, Rivalitäten, Rewind-Aufnahme und Audio sind unverändert.
Vorgehen wie in den Paketen 03–12: **erst am echten Code und in der echten Engine messen, dann nur ändern, was ein Befund belegt.** Auf Anweisung („auch hier wieder keine vollständige Validierung und wenn du was findest gleich fixen“): gefundene Mängel wurden im selben Paket behoben; `./tools/validate`, `smoke`, `input-smoke`, `coop-smoke` und Semgrep wurden **nicht** ausgeführt.
Belegklassen: **RAN** = in der laufenden Engine gemessen (`tools/validation/finish_call_probe.py`), **UNIT** = reiner Lua-Test, **CODE** = aus dem Quelltext gelesen, **VIDEO** = aus einer Bildschirmaufnahme der Engine (ffmpeg x11grab) gemessen.
Messaufbau: die echte RESULTS-Seite mit dem echten 3D-Podium einer **synthetischen** Wertung (Fixtures `racing.show_review=quick|results|ceremony`); neu nur für Entwicklung: `racing.show_gap=<ms>` / `racing.show_gap2=<ms>` (Abstand 1.–2. und 2.–3., sonst 1,7 s), `racing.show_calm=1` (REDUCED MOTION und REDUCED STAGE FLASHES an). Ein Lauf = eine Engine mit Wegwerf-Profil. Vorher-Stand = `main @ 7ae4741` plus nur die Schalter `show_gap` / `show_gap2` (`build/finish-pkg13-before-frozen`; `show_calm` kam später dazu und wird nur nachher gebraucht).

## I1. Befund vor der Änderung

### I1.1 Was es im Spiel gibt (CODE)

* **Foto-Finish-Daten:** jeder Fahrer, der ins Ziel kommt, hat eine Zielzeit mit Unter-Tick-Genauigkeit (`race/manager.lua`: `finish_time = crossing_time`); `standings.snapshot` schreibt sie als `total_time` in das festgeschriebene Ergebnis. Die Platzfolge folgt dieser Zeit (`tests/final_polish.lua`: „photo finish follows sub-tick crossing time“).
* **Vorhandene Auslöser (zwei, mit verschiedenen Schwellen):** (1) **Riff Rewind** (`core/rewind/config.lua`, `detect.lua`): zwei Zielzeiten mit Abstand **< 0,05 s** (`photo_seconds`) sind ein Highlight `photo` (Beschriftung `PHOTO FINISH`), **< 0,4 s** (`close_finish_seconds`) ein Highlight `finish` (`RACE TO THE LINE`); sichtbar nur in der Rewind-Bibliothek. (2) **Fahrerreaktionen** (`reactions.json` `limits.photo_gap` = **0,4 s**, `controller.finish_clip`): ein Podiumsfahrer innerhalb von 0,4 s hinter dem Sieger wählt (wenn sein Profil `finish.lost_lead` hat) den sitzenden Ärger-/Fassungs-Clip nach dem Ziel; der Code nennt das Fenster „photo“, es ist aber die **Rewind-Schwelle für „close“**, nicht die für „photo“. Das Paket ändert keine der beiden (Reaktionslogik, Replay-Backend).
* **Podium:** `flow.podium` → `stage_data.race` → `ui/presentation/podium_scene.lua` (Auftritt 3., 2., Sieger bei 0,9 / 1,5 / 2,2 s Szenenzeit, danach die Reaktionen aus `core/reactions/podium.lua`); das Finale (`ceremony.lua`) mit Riesenpokal, Kranfahrt und Pokalheben (`actors.raise`, Clips `trophy_raise` / `trophy_hold`).
* **Rivalen:** `podium.plan` kannte nur die festen Paarungen (`relationships`, sechs kreative Entwürfe) und die Profile; das echte Zerwürfnis des Rennens (`result.rival`, seit Paket 12 auf der Karte als `RIVAL: …`) floss nicht in die Gesten ein.

### I1.2 Gemessene Befunde auf dem unveränderten Stand

| ID | Befund | Messung |
|---|---|---|
| **P13-01** | **Ein Foto-Finish steht nirgends auf dem Finish-Bildschirm.** Bei 31 ms zwischen 1. und 2. zeigen Karte, Plakette und Bühne dasselbe wie bei 1,7 s; die einzige Spur sind die Zahlen (`+0.031` auf der Platte des Zweiten). Dasselbe bei 20 ms für Platz 2 und in der Meisterschaft. Die Auslöser aus I1.1 sind für den Spieler unsichtbar. | RAN (`before`: `plain`, `photo-win`, `photo-second`, `champ-photo`): `call` fehlt in `SHELL_FINISH_FACTS`, kein Lichtblitz, 112–114 Akzentpixel im Plakettenrechteck (Grundrauschen aus Konfetti und Scheinwerfern) |
| **P13-02** | **Wer vom Quick-Race-Finish über `SAVED HIGHLIGHTS` zurückkehrt, sieht die ganze Enthüllung noch einmal** (Podiumsauftritte, Kamerafahrt, Konfetti, Fanfare, bei einem Foto-Finish auch den Lichtblitz). Der Bildschirm wird beim Verlassen verworfen und sein `carry` mit ihm; die Wiederholungs-Erkennung (`carry.result_id`) hat deshalb nur einen Neuaufbau **desselben** Bildschirms (PERFORMANCE und zurück) überlebt. **Der Paket-12-Check L-04 („nicht erneut enthüllt“) war ein Falsch-Positiv:** `SHELL_REVEAL ready` erscheint auch nach einer vollständigen Wiederholung, nur 3,4 s später. | RAN: L-04 mit der Szenenmarkierung (`SHOW_PERFORM … skipped=`) verschärft: auf dem Stand ohne Korrektur `false false false` (alle drei Plätze starten bei 0,9 / 1,5 / 2,2 s Szenenzeit neu), Fall `replay`: ein Lichtblitz je Rückkehr |
| **P13-03** | **Im Finale verlässt gehämmertes Esc/Enter die Zeremonie, bevor ihr Endzustand zu sehen ist.** Der erste Druck überspringt die Show, jeder weitere ist `CELEBRATE & CONTINUE` (`champ_done`: markiert die Zeremonie als gesehen und geht in den Hub). Fünf Esc-Tipps in 0,6 s führen **bis zum Titelbild** (Hub → Hauptmenü → Titel). Dasselbe wie Z-01 (Paket 12) auf der Rennseite, dort gab es den Schutz, hier nicht. | RAN (`before`: `finale-mash`: Zustandsfolge `[CHAMPIONSHIP_SETUP, MAIN_MENU, TITLE]`, 1 Skip; `finale-enter`: `[CHAMPIONSHIP_SETUP]`) |
| **P13-04** | **Im Finale ist die Platte des Champions in der Totalen verdeckt.** Die drei Namensplatten (250 Einheiten) hängen unter den echten Stufen; während der weiten Kameraeinstellung rücken die Stufen auf bis zu **175** Einheiten zusammen (t = 5,3 s; enger als eine Platte plus Abstand von 0,7 s bis 8,3 s, im Ruhebild sind es 287). „MIKA BLAZE 120 PTS / 4 WINS“ ist von 4,7 s (Einblendung) bis 8,3 s von den Platten des Zweiten und Dritten abgeschnitten – genau beim Pokalheben. | VIDEO/Bild `ceremony-wide__before` (t = 5,5 s) und UNIT (Maß aus `podium.plate` über das ganze Finale) |
| **P13-05** | **Ein übersprungenes Podium spielt die Einlaufanimation des Siegers trotzdem ab.** `podium_scene.update` startete bei `skipped` jeden Platz mit `perform(intro, hold)`; der Kommentar versprach „hält sofort die Endpose“. Folge: der Sieger jubelt nach Überspringen oder Wiederholung noch einmal von vorn. | CODE; nach der Korrektur RAN (`SHOW_PERFORM … skipped=true`) |
| **P13-06** | **Die Podiums-Gesten kennen das echte Zerwürfnis nicht** (siehe I1.1). | CODE; nach der Änderung RAN (`rival-third`, `rival-winner`) |

**Richtig war schon (RAN/CODE):** die Zielzeiten, Plätze und Abstände (Karte, Platten, Tabellen) stimmen mit den Daten überein; die Enthüllung ist mit Esc/Enter/A/Klick überspringbar (3,4 s); die Reaktionen der Zweit- und Drittplatzierten folgen dem tatsächlichen Ergebnis (nie fest, `tests/reactions.lua`); ein Wechsel zwischen Finish und PERFORMANCE lässt die 3D-Bühne bestehen (ein Aufbau, kein zweiter Fahrersatz); nach dem Skip startet keine Reaktion mehr; es gab in keinem Lauf einen Skriptfehler.

## I2. Änderungen

| Datei | Änderung |
|---|---|
| `game/ui/championship/close_finish.lua` (neu) | **P13-01** reine Funktion `of(result)`: der Ruf eines knappen Zieleinlaufs **aus den zwei vorhandenen Riff-Rewind-Grenzen** (`photo_seconds` 0,05 s, `close_finish_seconds` 0,4 s, beide strikt „kleiner als“, wie `rewind/detect.lua`) und **deren Beschriftungen** (`PHOTO FINISH`, `RACE TO THE LINE`). Nur die zwei Zweikämpfe des Podiums (1. gegen 2., 2. gegen 3.); ein Foto-Finish schlägt ein knappes, bei Gleichstand zählt der Sieg. Beide Fahrer müssen `finished` sein und Nachbarn der Klassifikation; ein fehlender oder negativer Abstand (Klassifikation folgt nicht den Zeiten) wird **nie** zu einem Ruf. Gleiche Zeiten: `SAME FINISHING TIME`, keine erfundene Spanne. |
| `game/ui/championship/finish_call.lua` (neu), `finish.lua`, `finish_model.lua` | **P13-01** die Plakette über dem Podium (`PHOTO FINISH` / `WIN BY 0.031 S`, Akzentlinie, die sich beim Auftritt des Siegers zeichnet; 6 GUI-Knoten, 0 nach einem gewöhnlichen Zieleinlauf); folgt der vorhandenen Enthüllungsuhr (kein Zeitgeber, kein Tween-Rückruf), bei übersprungener Enthüllung sofort da; `m.call` in `build` und `quick`; `SHELL_FINISH_FACTS` trägt `call=` |
| `game/ui/presentation/podium.lua`, `podium_scene.lua`, `championship/stage_data.lua` | **P13-01** `RACE_ENTER` (eine Quelle für die Auftrittszeiten von Szene **und** GUI), `flash(call,t,reduced)`: **ein** weicher Lichtblitz (Anstieg 0,07 s, Abklingen 0,38 s, Verstärkung 2,6, 1,6 s Obergrenze) als ein weiterer Lichtkegel, wenn der bessere der beiden Fahrer erscheint; **kein** Blitz mit REDUCED STAGE FLASHES / REDUCED MOTION und nach einem Überspringen; `stage_data.race` trägt `call` und `rival` |
| `game/ui/presentation/podium_scene.lua` | **P13-05** ein übersprungenes (oder wiederholtes) Podium hält die Endpose sofort (`perform(hold,hold)`) |
| `game/ui/championship/finish_model.lua`, `finish.lua` | **P13-02** `replay(carried,seen,race_id)` und `state.finish_seen`: ein erneut betretenes Finish gilt auch nach einem Umweg über einen anderen Bildschirm als Wiederholung (alles steht sofort, kein zweiter Blitz, keine zweite Reaktion) |
| `game/ui/championship/ceremony.lua` | **P13-03** der Esc/Enter, der die Show überspringt, und die ihm im selben Rhythmus folgenden (je innerhalb des Doppeltipp-Fensters 0,4 s des vorigen verschluckten) sind **eine** Absicht; ein Druck nach einer Pause wirkt wie bisher; Klicks werden nie so beurteilt. **P13-04** `podium.spread`: die Platten bleiben eine Platte plus 8 Einheiten auseinander, am Sieger verankert (im Ruhebild bewegt sich nichts) |
| `game/core/reactions/podium.lua` | **P13-06** `quarrel(podium,id)`: stehen die beiden eines echten Zerwürfnisses (`podium.rival`, aus `result.rival`) zusammen auf dem Rennpodium, zielt die Geste jedes der beiden auf den anderen (nicht auf den Sieger) und die Wahl bekommt die Stufe des Zerwürfnisses als `grudge` (`ai/rivalry.level(peak)`, mindestens 3), das `choice.lua` schon kennt: öfter Kopfschütteln, kein fröhliches Nicken, 12 % schnellere Geste. Ein Zerwürfnis mit jemandem, der nicht auf dem Podium steht, ein Spieler außerhalb und ein Streit zweier anderer ändern **nichts**; der Plan bleibt deterministisch; nichts wird zurückgeschrieben (rein visuell, **keine** Sprache, kein Funkspruch) |
| `game/app/results_probe.lua`, `show_review_probe.lua` | nur Entwicklungs-Fixtures: `racing.show_gap`, `show_gap2`, `show_calm` |
| `tests/championship_finish.lua` (114 → **1597**), `tests/reactions.lua` (1844 → **2437**), `tests/ui_text_fit.lua` (20975 → **20982**) | UNIT: Grenzen (strikt, auf eine Mikrosekunde), Rangfolge, Randfälle, Blitzform, Pool-Anzahl, Wiederholungs-Urteil, Plattenabstand über das ganze Finale, Zerwürfnis-Plan (Zielrichtung, kein Einfluss Dritter, mehr Kopfschütteln), Textbreiten der Plakette |
| `tools/validation/finish_call_probe.py`, `tools/defold` (`finish-call-smoke`), `tools/validation/results_standings_probe.py` (L-04) | Messwerkzeug (I4); L-04 prüft jetzt die Szenenmarkierung |
| `docs/character-reactions.md`, diese Dokumentation | Wortlaut |

**Nicht geändert (außer der Umbenennung eines Schlüssels, siehe I7):** Zielzeitmessung, Schwellen, Entscheidungen (die zwei Grenzen werden **gelesen**), Ergebnisberechnung, Punkte, Tie-Break, Speicherformat, KI und Rivalität (nur gelesen), Fahrphysik, Riff-Rewind-Aufnahme/-Wiedergabe, Reaktionsdaten (`reactions.json`: nur der Schlüssel `photo_gap` heißt seit dem Folgeauftrag `close_gap`, der Wert ist derselbe) und die Reaktionswahl (`choice.lua`), Animationsassets, Blender-Assets, Audio, die Fahrer-Clips; `game/core` ist nur an `core/reactions/{podium,controller,finish}.lua` berührt: der reine Podiumsplan der Präsentation (Lesezugriff auf `ai/rivalry.level`) und, im Folgeauftrag, die Umbenennung des Schlüssels `photo_gap` → `close_gap` (siehe I7).

**Gestaltungsentscheidungen:**
* **Die Wörter sind die des Rewind-Highlights.** `PHOTO FINISH` unter 0,05 s, `RACE TO THE LINE` von 0,05 bis unter 0,4 s: dieselben Grenzen und Beschriftungen wie in der Bibliothek, damit Bildschirm und gespeichertes Highlight nicht widersprechen. Es gibt keine eigene Schwelle und keine eigene Entscheidung.
* **Nur das Podium.** Ein knapper Zieleinlauf im Mittelfeld (der eigene 7. gegen den 8.) ist ein Rewind-Highlight, kein Podiumsmoment, und stünde über dem falschen Bild; die Plakette zeigt die Zweikämpfe um Platz 1 und 2 (Beschriftung `WIN BY …` / `2ND PLACE BY …`).
* **Der Blitz ist ein einzelnes Ereignis, kein Effekt-Dauerbetrieb.** Anstieg 0,07 s, Abklingen 0,38 s, einmal; Messung: Spitze +7,5 % der Gesamthelligkeit des Bildes (10 Bilder über +3 % im Podiumsausschnitt), ohne Wiederkehr. Die erste Fassung (Verstärkung 1,1) maß +3,0 % und war auf Standbildern nicht zu erkennen. Aus bei REDUCED STAGE FLASHES **und** bei REDUCED MOTION (dasselbe Urteil wie die Kamerafahrt).
* **Die Reaktionen nach der Enthüllung sind nicht Teil des überspringbaren Fensters, aber beendbar.** Sie beginnen frühestens bei 3,3 s (Fenster 3,4 s). Enter / A behalten auf der ruhigen Seite ihre Knopfbedeutung (ein Druck, der `RACE AGAIN` auslöst, darf nicht stattdessen die Gesten beenden); **Esc / B** tun dort sonst nichts und beenden jetzt die ausstehenden Gesten (Folgeauftrag, O-09).
* **Der Pokal im Finale bekommt einen einzigen Lichtschwenk** (Folgeauftrag, O-13), keinen neuen Effekt am Modell: das goldene Hauptlicht schwillt einmal warm an, wenn der Pokal oben ist (Szenenzeit 7,4 s). Der Zeitpunkt kommt aus den Clip-Daten (`trophy_raise`: Unterarm stoppt bei 3,5 s, Oberarm bei 2,9 s nach dem Start bei 4,4 s). Behoben bleibt außerdem, dass seine Platte beim Heben unlesbar war.
* **Die Schwelle heißt jetzt, was sie ist** (Folgeauftrag, O-07): `limits.close_gap` (0,4 s, Rewinds „close“) statt `photo_gap`; ein „photo“-Finish im Rewind-Sinn ist nur unter 0,05 s. Wert und Verhalten sind unverändert.

## I3. Bilder (`screenshots/package-13/`, links vorher, rechts nachher; nested Display)

| Bild | Inhalt |
|---|---|
| `photo-win__1280x720__compare.jpg` | Quick Race, 31 ms für den Sieg: vorher keine Spur (nur die Zahlen `+0.031`), nachher die Plakette `PHOTO FINISH` / `WIN BY 0.031 S` über dem Podium |
| `photo-second__1280x720__compare.jpg` | 20 ms um Platz 2 (der Spieler ist Dritter): `2ND PLACE BY 0.020 S` |
| `champ-photo__1280x720__compare.jpg` | dieselbe Plakette auf dem Finish eines Meisterschaftsrennens (Serienkarte und `NEXT RACE` unverändert) |
| `close-win__1280x720__after.jpg` | 240 ms: `RACE TO THE LINE` in Cyan (ein knapper, kein Foto-Finish) |
| `calm__1280x720__after.jpg` | REDUCED MOTION + REDUCED STAGE FLASHES: die Plakette steht da, es gibt keinen Lichtblitz |
| `photo-win__1280x800__after.jpg`, `photo-win__1920x1080__after.jpg`, `champ-photo__1280x800__after.jpg`, `champ-photo__1920x1080__after.jpg` | die Plakette bei den anderen Größen (nur nachher; auf dem Vorher-Stand wurden diese Größen nicht gemessen) |
| `flash__sequence.jpg` | sechs Bilder einer Aufnahme (Videozeit 2,0 / 2,15 / 2,25 / 2,4 / 2,6 / 3,0 s): der Lichtblitz beim Erscheinen des Siegers, danach fällt die Plakette ein |
| `finale-wide__1280x720__compare.jpg` | **Finale, Totale bei 5,5 s Szenenzeit:** vorher die Platte des Champions von den beiden anderen abgeschnitten („1 … MIKA BLAZE … 120 PTS / 4 WI…“), nachher drei lesbare Platten |
| `finale-wide__1280x800__after.jpg`, `finale-wide__1920x1080__after.jpg` | dasselbe bei den anderen Größen |
| `rival-third__1280x720__after.jpg` | Podium mit dem Spieler (2.) und seinem Rivalen (3.): ihre Gesten zielen aufeinander (Log in I4.1, Fall `rival-third`) |

## I4. Testergebnisse

### I4.1 Engine-Matrix (RAN, `tools/validation/finish_call_probe.py`, Stand `final2`; Rohdaten `artifacts/finish-call/`, Zusammenfassung `cases.txt`)

**31 Läufe, 119 Prüfungen, 0 fehlgeschlagen** (25 Fälle bei 1280×720, vier bei 1280×800, drei bei 1920×1080; Stand `final2`, gebaut aus dem committeten Baum `f23607a`). Vorher-Stand (`before`, acht Läufe): siehe I1.2; seine „FAIL“-Zeilen in `cases.txt` sind das, was dem unveränderten Spiel fehlt (kein `call=`, kein Blitz, keine Plakette), außer `plain`/C-03, das mit einer älteren, zu strengen Pixelschwelle lief (112 statt < 40 Akzentpixel Grundrauschen; die Schwelle ist jetzt 300).

| Fall | Prüft | Ergebnis |
|---|---|---|
| `plain` | gewöhnlicher Zieleinlauf (1,7 s): kein Ruf, kein Blitz, keine Plakette | **PASS** (5/5) |
| `photo-win` | 31 ms: `PHOTO_FINISH/WIN_BY_0.031_S`, genau **ein** Lichtblitz bei Szenenzeit 2,20 s (Soll 2,2), Plakette sichtbar (3.009 Akzentpixel gegen 114 im gewöhnlichen Fall), die Ausgänge unverändert | **PASS** (5/5), bei 1280×720, 1280×800, 1920×1080 |
| `photo-lose` | dasselbe Rennen, der Spieler Zweiter: der Ruf gehört dem Rennen, nicht dem Spieler | **PASS** |
| `close-win` | 240 ms: `RACE_TO_THE_LINE/WIN_BY_0.240_S` | **PASS** |
| `edge-photo` / `edge-close` | 49 ms → `PHOTO FINISH`, 51 ms → `RACE TO THE LINE` (die Grenze selbst, strikt, ist Unit-getestet) | **PASS** / **PASS** |
| `photo-second` | 20 ms um Platz 2: `2ND_PLACE_BY_0.020_S`, der Blitz bei 1,5 s (Auftritt des Zweiten) | **PASS**, bei allen drei Größen |
| `champ-photo` | dasselbe auf dem Meisterschafts-Finish | **PASS**, bei allen drei Größen |
| `calm` | REDUCED MOTION + FLASHES: Ruf und Plakette da, **kein** Blitz | **PASS** |
| `skip-early` | Esc in den ersten Bildern: kein Blitz, keine Reaktion danach, Plakette voll gezeichnet, alle Plätze starten „übersprungen“, nichts gestartet | **PASS** (5/5) |
| `skip-mid` | Esc direkt nach dem Blitz (in der Enthüllung): danach keine Reaktion, der eine Blitz war vor dem Skip | **PASS** (4/4) |
| `late-esc` | Esc nach der Enthüllung, während eine Reaktion läuft: keine Zustandsänderung, kein Ladevorgang, genau ein `SHOW_HUSH`, danach **keine** Reaktion mehr bis 10 s (vor dem Folgeauftrag spielten die geplanten Gesten zu Ende) | **PASS** (4/4) |
| `repeat` | PERFORMANCE und zurück, viermal: kein Rennstart, **ein** Szenenaufbau, drei Fahrer, kein zweiter Blitz | **PASS** (5/5) |
| `replay` | `SAVED HIGHLIGHTS` und zurück, dreimal: jede Rückkehr baut die Bühne neu, alle neun Auftritte „übersprungen“, kein zweiter Blitz, keine zweite Reaktion, `karts_live` stets 0 | **PASS** (7/7); **ohne** die Korrektur: 4 von 7 fehlgeschlagen |
| `pad` | virtuelles Pad: A überspringt, kein Blitz, keine Reaktion danach | **PASS** |
| `rival-third` / `rival-winner` | der Spieler (2.) mit Rivalen auf dem 3. / 1. Platz: die Gesten der beiden zielen aufeinander (`partner=`), Dritter → Spieler, nicht Sieger | **PASS** / **PASS** |
| `finale-mash` | fünf Esc in 0,6 s ab dem ersten Bild: **ein** Skip, keine Zustandsänderung | **PASS**; **vorher** `[CHAMPIONSHIP_SETUP, MAIN_MENU, TITLE]` |
| `finale-enter` | fünf Enter in 0,6 s | **PASS**; **vorher** `[CHAMPIONSHIP_SETUP]` |
| `finale-deliberate` | Esc, 1,5 s Pause, Esc: der zweite Druck geht weiter (die Sperre schluckt keinen gewollten Druck) | **PASS** (auch vorher) |
| `finale-plates` | die Totale bei 5,5 s als Bild (die Zahlen: I4.3) | Bilder |
| `finale-glint` / `finale-glint-calm` / `finale-glint-skip` | der Pokal-Schwenk: genau einer bei Szenenzeit 7,4–7,8 s; keiner mit REDUCED MOTION / REDUCED STAGE FLASHES; keiner nach einem frühen Skip | **PASS** / **PASS** / **PASS** (je 2/2) |

**Paket-12-Probe auf dem Endstand** (`results_standings_probe.py`, 1280×720, 14 Fälle: `finish-win`, `finish-up`, `quick-win`, `quick-p7`, `quick-library`, `quick-mash`, `quick-ready`, `mash-early`, `mash-ready`, `mash-click`, `back-keys`, `tables`, `standings-path`, `pad-win`): **53 Prüfungen, 0 fehlgeschlagen** (das Finish aus Paket 12 ist unverändert). Der dort verschärfte Check L-04 ist jetzt wirksam: ohne die Korrektur `performs=[false,false,false]` (**FAIL**), mit ihr `[true,true,true]` (**PASS**).

### I4.2 Der Lichtblitz (VIDEO, ffmpeg x11grab, 30 Bilder/s, 12 s, Helligkeit gegen den gleitenden Median von 1 s)

| Aufnahme | Spitze (ganzes Bild) | Podiumsausschnitt (380 × 300) |
|---|---|---|
| `photo-win`, Verstärkung 2,6 (Endstand) | **+7,5 %** bei 2,10 s, Anstieg in einem Bild, Abklingen in etwa 0,5 s | 70 → 78, +6,8 %, 10 Bilder über +3 % |
| `photo-win`, Verstärkung 1,1 (erste Fassung, verworfen) | +3,0 % | +2,8 % (nicht von Konfetti und Kamerafahrt zu trennen) |
| `plain` (1,7 s) | +1,0 % höchstens, kein Bild über +1,5 % | +2,9 % (Kamerafahrt, kein Ereignis) |
| `photo-win` + `calm` | +0,16 % | +0,4 % |

Ein einzelnes Ereignis (nie drei Blitze in einer Sekunde), kein Strobo; die Aufnahmen laufen im verschachtelten Fenster auf der echten iGPU (Engine-Log: `Vulkan device selected: AMD Radeon 890M Graphics (RADV STRIX1)`), nicht in Software-GL (so stand es im ersten Bericht fälschlich).

### I4.3 Plattenabstand im Finale (UNIT, `podium.plate` über das ganze Finale in 0,05-s-Schritten, beide Bewegungsarten)

Roh: engster Abstand der Plattenmitten **175** Einheiten bei 5,3 s, enger als eine Platte (250) plus Abstand (8) von 0,7 s bis 8,3 s; im Ruhebild 287. Nach `podium.spread`: nie unter 258, die Platte des Siegers bewegt sich nie, die anderen nur nach außen, Platten mit genug Platz bleiben stehen (Test in `championship_finish.lua`).

### I4.4 Reine Tests (UNIT, plain Lua)

| Datei | Vorher | Nachher | Neu geprüft |
|---|---|---|---|
| `tests/championship_finish.lua` | 114 | **1597** | Grenzen (49 ms, 50 ms, 0,4 s auf eine Mikrosekunde), Rangfolge photo > close, Sieg vor Platz 2, Randfälle (DNF, DSQ, Nicht-Nachbarn, negative und fehlende Zeiten, Gleichstand), `m.call` in beiden Modellen, `stage_data` (`call`, `rival`), Blitzform (eine Spitze, begrenzt, aus bei calm / Skip), Pool-Anzahl (4 → 5, nie 7), Wiederholungs-Urteil, Plattenabstand über das ganze Finale, Pokal-Schwenk (einmal, begrenzt, aus bei calm / Skip, kein weiterer Lichtkegel) |
| `tests/reactions.lua` | 1844 | **2437** | Podiumsplan mit Zerwürfnis: Zielrichtung, kein Einfluss Dritter, kaputte Eingaben, mehr Kopfschütteln als ohne (300 Läufe), deterministisch |
| `tests/ui_text_fit.lua` | 20975 | **20982** | Titel und Detailzeile der Plakette in 360 Einheiten, Lage zwischen Namensspalte und Rand |
| unverändert grün | | | `results_model` 382, `rewind` 191, `rewind_flow`, `ui_motion` 51, `ui_accessibility` 22, `ui_focus` 174, `championship_hub` 265, `final_polish` 286; Python: `test_ui_type_scale`, `test_ui_layout_rules`, `test_ui_rendered_size`, `test_reactions` (35 Tests) |

### I4.5 Nicht ausgeführt / `NOT TESTED`

`./tools/validate`, `./tools/defold smoke`, `input-smoke`, `coop-smoke`, Semgrep (auf Anweisung); `tests/reactions_isolation.lua` (179 s; der Podiumsplan ist rein, die Isolation betrifft die Rennsitzung); ein natürlich entstandenes Foto-Finish; echte Controller-Hardware; Steam Deck; 2560×1600; Release-Engine. Gemessene Werte stammen aus den hier genannten Läufen; es wurden keine Frame-Zeiten oder GUI-Knotenzahlen **gemessen** (die sechs Knoten der Plakette sind aus dem Quelltext gezählt, `finish_call.build`).

## I5. Offene Risiken und Entscheidungen

**Genehmigungspflichtige Diffs: keine.** (`game.project`, App-Manifest, `game/main`, `game/render`, `game/content`, Assets unberührt; `game/core` nur `core/reactions/podium.lua`, siehe I2.)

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

## I6. Reproduzieren

```sh
python3 tools/validation/run_lua.py tests/championship_finish.lua     # Grenzen, Ruf, Blitz, Wiederholung, Plattenabstand
python3 tools/validation/run_lua.py tests/reactions.lua                # Podiumsplan mit Zerwürfnis
python3 tools/validation/run_lua.py tests/ui_text_fit.lua              # Textbreiten der Plakette
./tools/defold finish-call-smoke                                       # alle Engine-Fälle bei 1280x720
./tools/defold finish-call-smoke --sizes 1280x720,1280x800,1920x1080 --cases photo-win,champ-photo,finale-plates
# gegen einen eingefrorenen Stand: ./tools/defold build --output build/<dir>, dann RIFF_PROJECT_FILE=build/<dir>/game.projectc und die Probe direkt
# (cd tools/validation && RIFF_FINISH_STRICT=0 RIFF_FINISH_EVIDENCE=<dir> xvfb-run -a -s '-screen 0 1280x720x24' python3 finish_call_probe.py <dmengine> 1280x720 <fall> <tag>)
```
`RIFF_FINISH_STRICT=0` zeichnet jeden Fall auf, ohne zu scheitern (für Messungen auf dem Vorher-Stand). Wie bei Paket 12 gilt: bei einem gesperrten Bildschirm (`pgrep -f '^/usr/libexec/kscreenlocker_greet'` ≠ leer) ist ein Lauf ungültig (etwa 1 fps im verschachtelten Fenster); die Hilfsskripte warten auf die Entsperrung und wiederholen einen Fall, der gesperrt lief. Ein verschachteltes Fenster nie mit der echten Maus berühren.

## I7. Nachtrag: Folgeauftrag „bitte fixen“ (dieselbe Sitzung)

Die sechs Risikopunkte des ersten Berichts wurden bearbeitet. Commit `f23607a` (Code, Tests, Werkzeug) und der Dokumentations-Commit dieses Nachtrags.

| Punkt | Ergebnis |
|---|---|
| **O-07** zwei „photo“-Schwellen | `photo_gap` → `close_gap` (JSON, Lua-Zwilling mit genau vier geänderten Zeichen, `controller.lua`, `finish.lua`, Test, Doku). Wert und Verhalten unverändert. **Berührt `game/content/foundation/reactions.*` (Reaktionsdaten) – auf deine ausdrückliche Anweisung.** |
| **O-08** Blitzstärke | Bleibt eine Zahl (`podium.FLASH.gain`), die du bestimmst. **Berichtigung:** der erste Bericht sagte „nur gegen Software-GL gesehen“; der Engine-Log zeigt die echte iGPU (AMD Radeon 890M, Vulkan/RADV). Nicht gesehen: Steam Deck. |
| **O-09** Reaktionen nach 3,4 s | Esc / B auf der ruhigen Seite beenden die ausstehenden Gesten und lassen die laufende in die Halteschleife zurückkehren (`state.podium_hush`, `driver_preview.settle`, Markierung `SHOW_HUSH`). Enter / A unverändert. Engine: `late-esc` PASS. |
| **O-12** Archiv ≠ Commit | Endmatrix neu auf einem aus dem Commit `f23607a` gebauten Archiv (`build/finish-pkg13-final2-frozen`): **31 Läufe, 119 Prüfungen, 0 fehlgeschlagen**. |
| **O-13** Trophäenwirkung | Einmaliger warmer Schwenk des goldenen Hauptlichts bei 7,4 s (`podium.GLINT`, gemessen +9,3 % im Podiumsausschnitt gegen dieselbe Aufnahme ohne Schwenk), Engine-Fälle `finale-glint` (genau ein Schwenk bei 7,4–7,8 s), `finale-glint-calm` und `finale-glint-skip` (keiner). Bild `finale-glint__sequence.jpg`. |
| O-11 / O-06 | **Nicht behebbar in dieser Sitzung** und weiter `NOT TESTED`: ein natürlich entstandenes Foto-Finish und ein echtes Zerwürfnis lassen sich nicht erzwingen, ohne die KI oder das Rennen zu verändern (außerhalb des Pakets); Steam Deck und echte Controller-Hardware gibt es hier nicht. |

Messung des Pokal-Schwenks (VIDEO, ffmpeg x11grab 30 Bilder/s, Ausschnitt 700 × 420 bei (290,100), Verhältnis Aufnahme mit / ohne Schwenk): 6,8 s 1,016 · 7,1 s 1,019 · 7,3 s 1,023 · **7,5 s 1,073 · 7,8 s 1,075** · 8,0 s 1,060 · 8,5 s 1,043 · 9,2 s 1,026 · 10 s 1,004; Spitze 1,093 bei 7,63 s.

# Teil J — Paket 14: Riff Rewind — Einstieg, Highlight-Auswahl und Playback-Bedienung

Stand: 2026-11-16, Branch `ui-ux-sprint-2-package-14-riff-rewind-access` (Ausgangspunkt `main @ e253d1d`). Auftrag: das vorhandene, **optionale** Highlight-System intuitiv steuern, **ohne das Speicherprinzip des Replays zu ändern** (kein Vollrennen-Replay, kein ungefragtes dauerhaftes Speichern, nur einmaliges Ansehen und danach Verwerfen). `game.project` (SHA-256 `ce8129984f02d4da…`), App-Manifest, `assets`, `game/content`, `game/worlds` und **jede Datei unter `game/core`** (Aufnahme, Erkennung, Auswahl, Wiedergabe-Backend, Speicherformat, Fahrphysik, KI, Wetter, Boxen, Wertung) sind unverändert (`git diff e253d1d -- game.project game/core game/content game/worlds assets` ist leer). Geändert sind nur die Darstellung und Bedienung der vier Rewind-Bildschirme, ein Schritt-Adapter der Wiedergabe in `game/main`, ein Entwicklungs-Fixture, Tests, Messwerkzeug und Dokumentation.
Vorgehen wie in den Paketen 03–13: **erst am echten Code und in der echten Engine messen, dann nur ändern, was ein Befund belegt.** Auf Anweisung („auch hier wieder gleich fixen wenn du was findest, und auch weiterhin keine vollständige validierung bis ich es sage“): gefundene Mängel wurden im selben Paket behoben; `./tools/defold build` lief (mehrfach, eingefrorene Archive); `./tools/validate`, `smoke`, `input-smoke`, `coop-smoke` und Semgrep wurden **nicht** ausgeführt (`NOT RUN`).
Belegklassen: **RAN** = in der laufenden Engine gemessen (`tools/validation/rewind_access_probe.py`), **UNIT** = reiner Lua-Test, **CODE** = aus dem Quelltext gelesen.
Messaufbau: jeder Fall ist **ein echtes Einrunden-Rennen des vollen Feldes** (zwölf Fahrer, Expert-Rundenbot, Iron Chorus, Seed 731) in einer Engine mit Wegwerf-Profil unter Xvfb; die Eingaben kommen aus den echten Geräten der Engine (XTest-Tastatur und -Zeiger, ein uinput-Gamepad). Die Highlights sind die, die der Rekorder im Rennen **selbst** behält (deterministisch gleich in jedem Lauf: `PERFECT LANDING`, `HEAVY CONTACT`, `SHORTCUT SURPRISE` ×2, `RACE TO THE LINE`). Der Schalter `racing.rewind_fixture="9:pass:2;…"` (nur Entwicklung, `racing.menu_probe=1`) kann zusätzlich echt aufgezeichnete Momente benennen; `racing.rewind_fixture=none` schließt den Rekorder von Anfang an (ein ruhiges Rennen: die leere Liste). Vorher-Stand = `main @ e253d1d` plus nur dieser Schalter, die Probe-Ausgaben und der Zustandsverlauf `SHELL_REWIND_STATE` (`build/rewind-pkg14-before2-frozen`, Bedienoberfläche unverändert).

## J1. Befund vor der Änderung

### J1.1 Was es im Spiel gibt (CODE)

* **Ablauf:** `RACE → RACE_FINISH` (Auslaufen 1,9 s) `→ RESULTS` (die Live-Tabelle, solange das Feld einläuft) `→` sobald klassifiziert (alle im Ziel oder 20 s nach dem letzten) wird das Ergebnis **einmal** festgeschrieben (`complete.commit`, unverändert), danach behält der Rekorder die Highlights (`recorder.finish`: höchstens sechs, je Art höchstens zwei, höchstens 36 s Quellmaterial). **Kein Highlight → kein Angebot** (`rewind_flow.finish` kehrt zurück). Sonst `REWIND_OFFER`, vor dem 3D-Podium, weil die Wiedergabe die Rennszene braucht und das Podium sie eintauscht.
* **Zustände:** `REWIND_OFFER` (WATCH / SKIP) → `REWIND_PLAY` → natürliches Ende oder Esc / B → `REWIND_SAVE` (DISCARD vorn, SAVE HIGHLIGHTS) → `RESULTS`. Skip und Discard verwerfen die Daten sofort (`recorder.discard`); Speichern geschieht **nur** mit `rewind_save` (acht lokale Dateien, nichts ungefragt). Die Bibliothek `REWIND_LIBRARY` erreicht man über `TRACK SELECT`, über die Speicherfrage (`MANAGE SAVED HIGHLIGHTS`, nur bei voller Bibliothek) und seit Paket 12 vom Quick-Race-Finish (`SAVED HIGHLIGHTS`).
* **Eingaben vor der Änderung:**

| Zustand | Enter / A | Esc / B | Space | Start (Pad) | Klick | Pfeile |
|---|---|---|---|---|---|---|
| `REWIND_OFFER` | fokussierter Knopf (WATCH vorn) | SKIP (verwirft) | = Enter | – | Knopf unter dem Zeiger | Fokus ↑↓ |
| `REWIND_PLAY` | **beendet den ganzen Zusammenschnitt** | **beendet ihn** | **beendet ihn** (= Enter) | Pause | **beendet ihn**, wohin auch immer geklickt | – |
| `REWIND_SAVE` | fokussierter Knopf (DISCARD vorn) | DISCARD | = Enter | – | Knopf unter dem Zeiger | Fokus ↑↓ |
| `REWIND_LIBRARY` | Knopf | BACK | = Enter | – | Knopf | Fokus ↑↓ durch `[Satz, DELETE, Satz, DELETE, …, BACK]` |

* **Was die Bildschirme zeigten:** das Angebot nur `RESULT / P1 / 70.365 s` und `Iron Chorus / 5 HIGHLIGHTS`; keine Liste, keine Hilfezeile (`custom_footer` war für alle vier gesetzt, aber nur die Wiedergabe hatte einen eigenen Hinweis), kein Wort darüber, dass SKIP endgültig verwirft; die Wiedergabe oben `RIFF REWIND` / Strecke, unten rechts `ESC / B SKIP HIGHLIGHTS`; die Speicherfrage dieselbe Zeile ohne Bibliotheksstand.
* **Die Wiedergabe selbst** (`core/rewind/playback.lua`, nicht geändert): eigene visuelle Sitzung, keine Rückwirkung auf die Rennsitzung (`REWIND_NATIVE isolation=PASS`), ein Schnitt je Highlight, Zeitlupe nur am Gipfel, `playback.advance(p)` springt zum nächsten Clip (das ruft der Spieler selbst am Ende eines Clips).

### J1.2 Gemessene Befunde auf dem unveränderten Stand

| ID | Befund | Messung |
|---|---|---|
| **P14-01** | **Das Angebot nennt nur die Zahl.** `5 HIGHLIGHTS`, aber nicht welche, von wem, wie lang; kein Wort, dass SKIP die Highlights endgültig verwirft und dass nichts gespeichert wird, wenn man nichts wählt; keine Hilfezeile. Wer das Angebot nicht kennt, entscheidet blind. | RAN (`before`: `offer`, 19 GUI-Knoten, Bild `offer__compare`) |
| **P14-02** | **Enter, A, Space und jeder Klick beenden in der Wiedergabe den ganzen Zusammenschnitt.** Das Angebot ist ein Zugang „ansehen“, aber ein einziger Tipp (auch ein Klick auf das Bild) wirft vier der fünf Highlights unbesehen weg und springt zur Speicherfrage. Es gibt **kein „nächstes Highlight“**. | RAN (`before`: `play-enter`, `play-space`, `play-click`: Zustandsfolge `[REWIND_SAVE]`, null `next`-Ereignisse) |
| **P14-03** | **Die Tastatur kann die Wiedergabe nicht pausieren** (R-20 aus Paket 00); die Maus hat in der Wiedergabe **keine Bedienelemente** (nur der Text `ESC / B SKIP HIGHLIGHTS`, der kein Knopf ist). Nur ein Pad hat mit Start eine Pause. | CODE (`input_router.lua`) und RAN (die drei Fälle oben) |
| **P14-04** | **Zwei Esc-Drücke 0,15 s nacheinander überspringen die Speicherfrage unbesehen:** der erste beendet die Wiedergabe, der zweite beantwortet die Frage, die der Spieler noch gar nicht sehen konnte, mit DISCARD. (Sicher im Ergebnis — nichts wird gespeichert —, aber die Frage wird nie gestellt.) | RAN (`before`: `play-escesc`: `[REWIND_SAVE, RESULTS]`) |
| **P14-05** | **Gehämmerte Tasten, während das Angebot erscheint, entscheiden für den Spieler.** Das Angebot kommt von selbst (bei der Klassifikation: alle im Ziel oder 20 s nach dem letzten Zieleinlauf, über der Live-Tabelle), mitten in das Hämmern des Spielers. Acht Enter im Abstand von 0,12 s ab dem ersten Bild des Angebots: `REWIND_OFFER → REWIND_PLAY → REWIND_SAVE → RESULTS` innerhalb von 3,5 s — das Replay wurde gestartet (nicht verlangt) und mit demselben Hämmern wieder beendet, die Frage mit DISCARD beantwortet; nichts davon gesehen. Acht Esc: das Angebot wird sofort verworfen. | RAN (`before`: `mash-enter`, `mash-esc`) |
| **P14-06** | **Bibliothek: DELETE ohne Rückfrage, einspaltiger Fokus, überdeckte Zeile.** Ein einziger Tipp auf DELETE löscht einen gespeicherten Satz endgültig (R-09 aus Paket 00). Der Fokus läuft als eine Spalte `[Satz, DELETE, Satz, DELETE, …]`: Rechts tut nichts, Runter geht vom Satz zu **seinem** DELETE statt zur nächsten Zeile. Die erste Zeile beginnt auf der Höhe der Unterzeile `Your saved race moments.` und **überdeckt** sie (Überlappung im Layout-Audit, `overlaps=1`); eine Fehlermeldung (`Replay is damaged …`) stand mittig über den Zeilen (y = 330). | RAN (`before`: `library`: `right: null, down: 2, up: 1`; ein Tipp, Datei weg) / Überlappung RAN auf dem Zwischenstand mit unveränderten Koordinaten (`after6`), Fehlerzeile CODE |
| **P14-07** | **Angebot, Speicherfrage und Bibliothek haben keine Hilfezeile** (`custom_footer=true` für alle vier, eigene Zeile nur in der Wiedergabe). Die Speicherfrage nennt nicht, wie viele der acht Plätze belegt sind; erst der Fehlertext nach dem Versuch sagt „library is full“. | RAN (Bilder `before`) / CODE |

**Richtig war schon (RAN/CODE):** ein ruhiges Rennen hat **kein** Angebot und nichts Offenes (`empty`: Zustandsfolge `[RACE_FINISH, RESULTS]`, `pending=false`); Speichern geschieht nur auf ausdrückliche Wahl (bis dahin 0 Dateien in allen Fällen), DISCARD ist der Standardfokus der Frage; die natürliche Wiedergabe von fünf Highlights dauerte **36,1 s** (`natural`) und endet in der Speicherfrage; `REWIND_NATIVE isolation=PASS` in jedem Lauf (die Wiedergabe verändert das fertige Rennen nicht, Mittel 1,0–1,5 ms je Bild); ein zweites Rennen mit demselben Bildschirm hat nichts vom ersten behalten (siehe J4); das Replay-Speicherprinzip selbst (Ringpuffer, höchstens sechs Clips, Verwerfen beim Entscheiden) ist unverändert und war nie Gegenstand eines Befunds.

## J2. Änderungen

| Datei | Änderung |
|---|---|
| `game/ui/rewind/model.lua` (neu, rein) | `rows(session)`: eine Zeile je **vom Rekorder behaltenem** Highlight (Beschriftung aus `core/rewind/config.lua`, nichts erfunden; Fahrer und ggf. zweiter Fahrer, Runde auf die Rennrunden begrenzt, Sekunden aus den echten Bildern); `estimate(rows)` (Titelkarte 1,15 s + Quellsekunden + Zeitlupen-Zuschlag 0,75 s je verlangsamtem Clip, **an einem gemessenen Lauf geeicht**: 33,5 s Quelle + 2 Zeitlupen → 36,1 s auf der Uhr); `swallow(carry, entered, now)` der Eintrittsschutz (0,5 s und eine Kette von 0,4 s); `progress(player)`, `segments(...)`; alle Texte der Bildschirme an einer Stelle (`PROMPT`, `HINT`, `WORDS`), damit die Tests sie gegen die Spalten messen |
| `game/ui/rewind/screen.lua` | **P14-01/07 Angebot und Speicherfrage:** links die Wahl (Ergebniszeile, Strecke und Zahl, WATCH HIGHLIGHTS / SKIP, **„SKIP DISCARDS THE HIGHLIGHTS FOR GOOD. NOTHING IS SAVED UNLESS YOU CHOOSE IT.“**), rechts **die Liste des Zusammenschnitts** (Nummer, Beschriftung, Fahrer / Runde, Länge; Kopfzeile `THE EDIT` / `ABOUT 36 SECONDS`), eine **Hilfezeile je Gerät**; die Speicherfrage zeigt dieselbe Liste (`WHAT WILL BE SAVED`) und `SAVED SETS n OF 8` (Dateiprüfung, kein Dekodieren) und bietet `MANAGE SAVED HIGHLIGHTS` schon bei voller Bibliothek an. **P14-02/03 Wiedergabe:** untere Leiste mit **NEXT HIGHLIGHT** (am letzten Clip `FINISH`), **PAUSE**, **END HIGHLIGHTS** (Zeiger, Tastatur, Pad: Fokus links/rechts, Enter/A wählt) und Hilfezeile; ein Segmentband über der Leiste (ein Segment je Highlight, das laufende füllt sich mit dem Clip); die Schnittblende dimmt nur noch das Bild, nicht die Bedienelemente; ein Klick **neben** die Knöpfe tut nichts mehr. **P14-04/05 Eintrittsschutz** für Angebot, Wiedergabe-Bestätigung und Speicherfrage (`model.swallow`). **P14-06 Bibliothek:** Fokus als Gitter (Satz / DELETE nebeneinander, Hoch/Runter behalten die Spalte, Links/Rechts wechseln sie, BACK zuletzt), **DELETE braucht einen zweiten Tipp** (erst `CONFIRM DELETE`, Esc, Weiterbewegen oder 4 s entschärfen), erste Zeile unter der Unterzeile, Fehlerzeile unter der Liste, leere Liste mit Erklärung. **Nebenfund:** Titelkarte und Schnittblenden der Wiedergabe lasen `REDUCED MOTION` nicht (kein Verweis im Code); jetzt `model.dims` (die Karte steht ganz und geht sofort, die Schnitte sind hart), UNIT-getestet |
| `game/app/rewind_flow.lua` | neue Befehle `rewind_next` (nur in `REWIND_PLAY`, → `shell_control`) und `rewind_pause` (nur dort, → `flow.pause`); alles andere unverändert (Skip, Watch, Save, Discard, Bibliothek, Beenden der Wiedergabe); Entwicklungs-Zustandsverlauf `SHELL_REWIND_STATE` (nur `racing.menu_probe=1`) |
| `game/app/input_router.lua` | **Space pausiert die Wiedergabe** (R-20); Enter / A bleibt Bestätigen (jetzt: der fokussierte Knopf, anfangs NEXT HIGHLIGHT), Esc / B beendet |
| `game/main/rewind.lua`, `game/main/shell.lua` | `next`: ein Schritt-Adapter, der **`playback.advance(p)`** ruft (dasselbe, was der Spieler am Ende jedes Clips selbst tut; am letzten Clip setzt er `done`, der Ablauf geht wie beim natürlichen Ende zur Speicherfrage); ein Befehl `rewind_next`; nichts wird aufgezeichnet, geändert oder gespeichert |
| `game/ui/common/hover.lua` | die vier Rewind-Bildschirme folgen dem Zeiger (Fokus folgt, gewählt wird per Klick) |
| `game/main/rewind_probe.lua`, `game/main/runtime.lua` (zwei Zeilen) | **nur Entwicklung:** `racing.rewind_fixture` (benennt echt aufgezeichnete Momente, oder `none`: der Rekorder bleibt zu) und die Zeile `REWIND_NATIVE next …`; ohne den Schalter und `racing.menu_probe=1` ein No-op |
| Tests | `tests/rewind_ui.lua` (neu, 55: Zeilen, Schätzung, Schutz, Fortschritt, Segmente, Gitterfokus, `playback.advance`), `tests/rewind_flow.lua` (+ NEXT/PAUSE), `tests/rewind_input.lua` (+ Space, Klick), `tests/ui_text_fit.lua` (+ Rewind-Block gegen die echten Lato-Breiten), `tests/ui_main_menu.lua` (Hover-Liste), `tests/test_rewind.py` (`test_ui_contract`) |
| Werkzeug | `tools/validation/rewind_access_probe.py` (echte Rennen, 18 Fälle), `./tools/defold rewind-access-smoke` |

**Bewusst nicht geändert:** `core/rewind/*` (Aufnahme, Erkennung, Auswahl, Wiedergabe, Speicherformat), die Zustandsmaschine des Rennendes (das Angebot bleibt **vor** dem Podium, weil die Wiedergabe die Rennszene braucht; siehe J5), die Pause der Wiedergabe (`ui/rewind/pause.lua`), `game.project`.

## J3. Bilder (`screenshots/package-14/`, links vorher, rechts nachher; echte Rennen, nested Display)

| Datei | Zeigt |
|---|---|
| `offer__1280x720__compare.jpg`, `offer__1280x800__compare.jpg`, `offer__1920x1080__compare.jpg` | das Angebot: vorher nur `Iron Chorus / 5 HIGHLIGHTS` und zwei Knöpfe, nachher die **Liste des Zusammenschnitts** (fünf Zeilen mit Beschriftung, Fahrer / Runde, Länge, `ABOUT 36 SECONDS`), der Hinweis, was SKIP tut, und die Hilfezeile |
| `play__1280x720__compare.jpg` | die Wiedergabe: vorher oben `RIFF REWIND` und unten rechts der Text `ESC / B SKIP HIGHLIGHTS`, nachher die untere Leiste `NEXT HIGHLIGHT` (fokussiert) / `PAUSE` / `END HIGHLIGHTS`, die Hilfezeile `ENTER NEXT / SPACE PAUSE / ESC END` und das Segmentband (das erste der fünf Segmente füllt sich mit dem Clip) |
| `save__1280x720__compare.jpg` | die Speicherfrage: vorher nur die Zahl, nachher dieselbe Liste (`WHAT WILL BE SAVED`), `SAVED SETS 0 OF 8` und die Hilfezeile |
| `library__1280x720__compare.jpg` | die Bibliothek mit einem Satz: vorher die erste Zeile **über** der Unterzeile, nachher unter ihr, mit Hilfezeile |

Dazu einzelne Nachher-Bilder: `save__pad__1280x720.jpg` (die Speicherfrage mit den Pad-Wörtern `A CHOOSE / B DISCARD`), `pause__1280x720.jpg` (die Pause der Wiedergabe nach Space), `library-empty__1280x720.jpg` (die leere Bibliothek mit Erklärung), `mash-enter__offer-stays__1280x720.jpg` (3,5 s nach acht Enter ab dem ersten Bild: das Angebot steht noch), `followup__second-offer__1280x720.jpg` (das Angebot des zweiten Rennens).

Die Rohbilder aller Fälle (auch Pause, Pad-Speicherfrage mit den Pad-Wörtern `A CHOOSE / B DISCARD`, leere Bibliothek, die Zustände nach gehämmertem Enter / Esc, zweites Angebot) liegen unter `build/evidence/rewind-pkg14/{before,final,final2}/` (gitignoriert); die Rohdaten der Läufe (JSON, Ausgaben) unter `artifacts/rewind-access/`.

## J4. Testergebnisse

### J4.1 Befund gegen Nachher (RAN, `rewind_access_probe.py`, 1280×720, echte Rennen)

| ID | Vorher (`before2`, unveränderte Oberfläche) | Nachher (Archiv aus dem committeten Stand) |
|---|---|---|
| P14-01 | Angebot: 19 GUI-Knoten, keine Liste, keine Hilfezeile, kein Wort zu SKIP | **PASS** (`offer`): fünf Zeilen, Beschriftungen genau die des Rekorders, in Spielreihenfolge (Werte 70, 75, 80, 80, 90 — der Zusammenschnitt steigert sich), Schätzung 36,1 s (Quelle 33,5 s), Layout-Audit `clipped=0 overlaps=0 edge=0` bei 1280×720, 1280×800, 1920×1080; **50** GUI-Knoten (+31); Speicherfrage 48 (vorher 18), Wiedergabe 33 (vorher 14) |
| P14-02 | Enter → `[REWIND_SAVE]`, Space → `[REWIND_SAVE]`, Klick auf das Bild → `[REWIND_SAVE]`, null `next` | **PASS** (`keys`, `mouse`, `pad`): Enter / A / Klick auf NEXT: genau ein Clip weiter (`next 1→2`); bis zum Ende fünf Schritte (`1→2 … 5→6 done`), dann die Speicherfrage; **ein Klick neben die Knöpfe tut nichts** (`MS-02`) |
| P14-03 | Tastatur: keine Pause; Maus: keine Bedienelemente | **PASS**: Space → `PAUSE` und wieder `REWIND_PLAY` (`K-05/06`), Start (Pad) ebenso (`PD-04/05`), Klick auf PAUSE → Pausenbild, RESUME → weiter (`MS-05/06`); Links / Rechts bzw. D-Pad bewegen den Fokus NEXT – PAUSE – END |
| P14-04 | Esc, 0,15 s später Esc → `[REWIND_SAVE, RESULTS]`: die Frage nie gesehen | **PASS** (`library` L-01, `pad` PD-06): Esc und 0,12 s später Esc → `REWIND_SAVE` **bleibt**; ein überlegtes Esc / B danach verwirft (`K-11`, `PD-08`) |
| P14-05 | acht Enter ab dem ersten Bild des Angebots → `[REWIND_OFFER, REWIND_PLAY, REWIND_SAVE, RESULTS]` (Replay gestartet und beendet, nichts gesehen); acht Esc → `[REWIND_OFFER, RESULTS]` (verworfen) | **PASS** (`mash-enter`, `mash-esc`): in beiden Fällen **bleibt** `REWIND_OFFER` stehen (`watched_unrequested=false`, `discarded_unseen=false`) |
| P14-06 | rechts: keine Bewegung, runter: vom Satz zu **seinem** DELETE; ein Druck auf DELETE → Datei weg; Überlappung `overlaps=1` | **PASS** (`library`): rechts → DELETE, runter → BACK, hoch → Satz; der erste Druck **armiert** (`CONFIRM DELETE`, Datei bleibt), Esc entschärft und bleibt in der Bibliothek, 4,6 s später ist es von selbst entschärft, zwei Drücke löschen; Layout-Audit `overlaps=0` |
| P14-07 | keine Hilfezeilen, kein Bibliotheksstand | **PASS** (Bilder, `offer`, `pad`): Hilfezeilen je Gerät (Tastatur-, Pad- und gemischte Wörter), `SAVED SETS 0 OF 8`; leere Bibliothek mit Erklärung (`library-empty`) |

### J4.2 Engine-Matrix (RAN, `tools/validation/rewind_access_probe.py`; Rohdaten `artifacts/rewind-access/`, Zusammenfassung `cases.txt`)

Archiv `final` = gebaut aus dem committeten Stand `e7ed721` (sauberer Baum für `game/`, `tests/`, `tools/`; die Probe selbst später nur um die Fälle `saved-play` und Wartezeiten ergänzt), `final2` = `954c04b` (mit der REDUCED-MOTION-Regel), `final3` = `70899a7` (nur ein Entwicklungs-Print mehr: das Etikett des armierten DELETE aus dem GUI-Knoten). Jede Zeile ein eigener Lauf mit Wegwerf-Profil, **echtes Einrunden-Rennen des vollen Feldes**; 1280×720 sofern nicht anders genannt.

| Fall | Größe | Prüfungen | Was gemessen wurde |
|---|---|---|---|
| `empty` | 1280×720 | 4 / 4 | (`racing.rewind_fixture=none`, ein ruhiges Rennen) `[RACE_FINISH, RESULTS]`: **kein Angebot**, `pending=false`, kein Replay gestartet |
| `offer` | 1280×720, 1280×800, 1920×1080 | je 9 / 9 | das Angebot (siehe J4.1 P14-01), Fokus auf WATCH, Esc verwirft: Ergebnisse, nichts offen, keine Datei |
| `mash-enter`, `mash-esc` | 1280×720 | je 2 / 2 | acht Tasten im Abstand 0,12 s ab dem ersten Bild des Angebots: **`REWIND_OFFER` bleibt** |
| `keys` | 1280×720, 1280×800, 1920×1080 | je 18 / 18 | Enter startet (die zweite Hälfte eines Doppeltipps überspringt nichts), Enter = NEXT (`1→2` … `5→6 done`), Links / Rechts bewegen den Fokus, Space pausiert und setzt fort, Layout-Audit Wiedergabe und Speicherfrage `0 / 0 / 0`, nichts geschrieben, ein überlegtes Esc verwirft (auf `final2` ebenfalls 18 / 18) |
| `pad` | 1280×720 | 15 / 15 | virtuelles Gamepad (uinput): A startet, A = NEXT, D-Pad, Start pausiert und setzt fort, B beendet, ein sofortiges zweites B beantwortet die Frage nicht, ein überlegtes B verwirft |
| `mouse` | 1280×720 | 17 / 17 | Hover fokussiert (SKIP, PAUSE, SAVE), Klick auf WATCH startet, **Klick auf das Bild tut nichts**, Klick auf NEXT / PAUSE / RESUME / END, Klick auf SAVE HIGHLIGHTS speichert **genau eine** Datei |
| `library` | 1280×720 | 19 / 19 | früh beenden (Esc, Esc) → Speicherfrage bleibt, Speichern, `SAVED HIGHLIGHTS`, Gitterfokus (rechts 2, runter 3, hoch 1), DELETE armiert, Esc entschärft, Selbstentschärfung nach 4 s, zwei Drücke löschen, BACK TO RESULTS, Layout-Audit `0 / 0 / 0` |
| `library-empty` | 1280×720 | 5 / 5 | die leere Bibliothek (von der Streckenwahl, ohne Rennen): Text, Fokus auf BACK, Esc zurück |
| `pause` | 1280×720 | 15 / 15 | Pause hält den Zusammenschnitt (`pending`, fünf Clips, der Spieler am Leben), SETTINGS und zurück, RESUME auf demselben Clip, END HIGHLIGHTS aus der Pause: Spieler gestoppt, Speicherfrage, nichts gespeichert, Discard |
| `followup` | 1280×720 | 13 / 13 | RACE AGAIN: **nichts vom ersten Rennen übrig** am Start des zweiten (`pending=false`, `error=nil`, kein Spieler, kein Bibliotheks-Rücksprung); dasselbe Angebot mit fünf Zeilen, Fokus auf WATCH, Skip: nichts gespeichert |
| `play-shot` | 1280×720 | 2 / 2 | das Bild der Wiedergabe |
| `natural` (`final2`) | 1280×720 | 4 / 4 | der Zusammenschnitt läuft **natürlich 36,2 s** (geschätzt 36,1 s; auf dem Vorher-Stand 36,1 s: dieselben fünf Clips) und endet in der Speicherfrage, nichts ohne Wahl geschrieben, Discard hinterlässt nichts |
| `saved-play` (`final2`) | 1280×720 | 8 / 8 | ein **gespeicherter Satz aus der Bibliothek**: dieselbe Wiedergabe mit NEXT und Space-Pause, **kein neues Ergebnis** (ein einziges `SHELL_RESULTS_FINAL` vor und nach dem Laden), END beendet auf der Streckenwahl (keine Speicherfrage), nichts offen, der Satz bleibt gespeichert |
| `library` (`final2`, `final3`) | 1280×720 | 19 / 19, 20 / 20 | Wiederholungen; auf `final3` zusätzlich `L-08b`: das Etikett des armierten Knopfs, aus dem GUI-Knoten zurückgelesen, ist `>  CONFIRM DELETE` |

Summe auf `final`: **16 Läufe, 175 Prüfungen, 0 Fehlschläge**; dazu `final2` (REDUCED-MOTION-Stand): `keys` 18 / 18, `natural` 4 / 4, `saved-play` 8 / 8, `library` 19 / 19, und `final3`: `library` 20 / 20 — **zusammen 21 Läufe, 244 Prüfungen, 0 Fehlschläge**. Ein **Bild des armierten DELETE** ist nicht in der Sammlung: der nested Xvfb lieferte im Lauf einen veralteten Bildschirm (die Aufnahme zeigte den Zustand vor dem Armieren, obwohl der GUI-Knoten schon `CONFIRM DELETE` trug); der Zustand ist durch das zurückgelesene Etikett belegt, nicht durch ein Bild. Jeder Lauf, in dem ein Zusammenschnitt **zu Ende** ging (alle außer `play-shot`, der mitten in der Wiedergabe endet), enthält `REWIND_NATIVE isolation=PASS` (die Wiedergabe verändert das fertige Rennen nicht; die Prüfung bricht sonst mit „Replay mutated completed race“ ab): Mittel 0,79–1,55 ms, Spitze 4,9–17,4 ms je dargestelltem Bild auf dem gemeinsam genutzten Messrechner (nested, Debug-Engine, Bildschirmaufnahmen im Lauf) — **kein A/B-Leistungsbefund**: der Wiedergabecode (`game/core/rewind`) ist unverändert, das GUI aktualisiert nur beim Wechsel einer Segmentbreite einen Knoten. Kein Lauf mit `ERROR:SCRIPT` oder `ERROR:RESOURCE` (Prüfung `Z-01` in jedem Lauf).

**Der Vorher-Stand** (`before2`, 1280×720, `RIFF_REWIND_NEW=0`, ohne Strikt-Modus): `offer` (+ 1280×800, 1920×1080), `empty`, `mash-enter`, `mash-esc`, `play-enter`, `play-click`, `play-space`, `play-escesc`, `play-shot`, `natural`, `library`; die Zahlen stehen in J1.2 und J4.1.

### J4.3 Reine Tests (UNIT, plain Lua)

| Test | Prüfungen |
|---|---|
| `tests/rewind_ui.lua` (neu) | **62**: Zeilen aus den behaltenen Highlights (nur vorhandene, Beschriftungen aus `config.lua`, Fahrer, Rundenbegrenzung, leere und fehlerhafte Eingaben), Länge, Gesamt- und Schätzdauer (auch gegen die gemessenen 35,83 s und 36,1 s), Eintrittsschutz (0,5 s, Kette 0,4 s, ein Hämmern mit 0,12 s Abstand beantwortet nie, ein Druck nach einer Pause schon), Fortschritt, Segmente, die Blenden (`dims`, mit und ohne REDUCED MOTION), die Quelltext-Zusagen der Bildschirme (NEXT / PAUSE / END, Hover, Schutz, Hinweis zu SKIP, Space-Pause), das Gitter der Bibliothek (ein Satz, drei Sätze, leer, BACK) und `playback.advance` clipweise bis `done` |
| `tests/rewind_flow.lua` | + NEXT / PAUSE gehören nur zur laufenden Wiedergabe (am Angebot und an der Speicherfrage verbraucht, nichts gesendet), das Ende der Wiedergabe führt zur Speicherfrage |
| `tests/rewind_input.lua` | + Space pausiert, Enter und Klick bleiben Bestätigen (mit Position) |
| `tests/ui_text_fit.lua` | **20982 → 21013** (+31): Rewind-Block gegen die echten Lato-Breiten (Knopfbeschriftungen, Hilfezeilen, Hinweise, die längste Beschriftung, die zwei längsten Fahrernamen mit `LAP 11`, die längste Strecke, Bibliothekszeile, `CONFIRM DELETE`) |
| `tests/ui_main_menu.lua` | 114 (die Hover-Liste um die vier Rewind-Bildschirme) |
| `tests/test_rewind.py` | 7 Tests (neu: `test_ui_contract`), alle **OK**; dazu `ui_focus` 174, `lobby_router`, `race_intro_shell`, `grid_hold`, `grid_tyre_input`, `ui_kit`, `ui_layout`, `pause_model`, `settings_model` **PASS** (so gestartet wie die Suite sie startet) |

### J4.4 Nicht ausgeführt / `NOT TESTED`

`./tools/validate` (Gesamtlauf), `./tools/defold smoke`, `input-smoke`, `coop-smoke`, `menu-gamepad-smoke`, Semgrep (**auf Anweisung nicht**); die älteren Proben `rewind_probe.py` (3 Runden, 285 s) und `rewind_library_probe.py` (angepasst, nicht gelaufen); `REWIND_PLAY` mit `REDUCED MOTION` in der Engine; Co-op-Angebot; Controller-Hardware; Steam Deck; 2560×1600; Release-Engine; eine Bibliothek mit mehreren Sätzen in der Engine (UNIT); natürlich entstandene Foto-Finish-, Boxen- und Drift-Highlights in dieser Matrix.

## J5. Offene Risiken und Entscheidungen

| # | Punkt | Status |
|---|---|---|
| 1 | **Zugang „aus der Ergebnisansicht“ selbst.** Das Angebot erscheint bei der Klassifikation, **vor** dem 3D-Podium, nicht als Knopf auf der Ergebnisseite. Grund (CODE, `results_flow.podium`): die Wiedergabe braucht die geladene **Rennszene**; das Podium tauscht sie gegen die Bühne. Ein Knopf `WATCH HIGHLIGHTS` auf dem Finish hieße, das Podium zu verzögern oder die Wiedergabe auf der Podiumsbühne laufen zu lassen — beides ist eine Änderung von Podium und Speicherprinzip, nicht dieses Pakets. Der freiwillige Zugang ist damit das Angebot (direkt nach dem Ziel, mit Ergebniszeile, WATCH / SKIP) und, für ein gespeichertes Set, `SAVED HIGHLIGHTS` auf dem Quick-Race-Finish (Paket 12). | `NOT IMPLEMENTED` (Entscheidung nötig) |
| 2 | **Meisterschaft und Co-op** erreichen die Bibliothek weiterhin nicht vom Finish (Wiedergabe endet auf `TRACK SELECT`, siehe Paket 12 N-08). | unverändert, `NOT IMPLEMENTED` |
| 3 | **Die Zeitschätzung** (`ABOUT 36 SECONDS`) ist an **einem** gemessenen Lauf geeicht (fünf Clips, 33,5 s Quelle, zwei Zeitlupen: 36,1 s auf der Uhr, geschätzt 36,1 s — das ist die Eichung selbst, kein unabhängiger Beweis). Unabhängig bestätigt: die früheren Messungen ohne Zeitlupe (35,83 s bei 5 × 6,95 s: Schätzung 35,9 s). Mit mehr Zeitlupen-Clips (Foto-Finish, Landung, Kontakte) kann die Abweichung wachsen; sie wird als `ABOUT` gezeigt, nie auf die Zehntel. | `INFO` |
| 4 | **Der Eintrittsschutz kostet einen absichtlich frühen Druck** (< 0,5 s nach dem Erscheinen von Angebot oder Speicherfrage; < 0,5 s nach dem Start der Wiedergabe für Bestätigen). Wer in dieser Zeit entscheidet, drückt einmal mehr. Klicks sind nie betroffen. Das Fenster ist eine Konstante (`model.GUARD`, `CHAIN`). | `INFO` |
| 5 | **Esc / B am Angebot verwirft weiter mit einem einzigen Druck** (ohne Rückfrage), jetzt mit dem Hinweis auf der Seite und der Hilfezeile. Eine Rückfrage vor dem Verwerfen wurde nicht eingebaut (ein Klick mehr für jeden, der nur weiter will; das Speicherprinzip „einmal ansehen, dann verwerfen“ bleibt). | Designentscheidung, `INFO` |
| 6 | **Space ist jetzt die Pause der Wiedergabe** (vorher = Enter = alles beenden). Wer Space aus Gewohnheit als Bestätigen drückt, pausiert statt zu springen; RESUME ist vorn, ein zweites Space setzt fort. Die Taste ist in der Hilfezeile genannt. Ein neuer Tastenbelag in `controls.input_binding` war nicht nötig. | `INFO` |
| 7 | **Entwicklungs-Fixture:** `racing.rewind_fixture` (zwei Zeilen in `game/main/runtime.lua`, sonst `game/main/rewind_probe.lua`) ist ohne `racing.menu_probe=1` ein No-op; es benennt nur echt aufgezeichnete Momente und erzeugt keine Aufnahme. | `INFO` |
| 8 | **`NOT TESTED`:** ein **natürlich** entstandenes Foto-Finish / Boxenstopp / Drift als Highlight in dieser Matrix (das Rennen liefert deterministisch Landung, Kontakt, zwei Abkürzungen, Ziellinie; die übrigen Arten sind Verträge in `tests/rewind*.lua`); **Co-op-Angebot** (zwei Spieler, zwei Geräte); echte Controller-Hardware (nur ein virtuelles uinput-Pad; Layout PlayStation / Switch); Steam Deck; 2560 × 1600; Release-Engine; Anzeige- und Zeigerbedienung über Touch; die Wiedergabe mit REDUCED MOTION in der Engine (die Blenden folgen der Einstellung seit 2b, UNIT-getestet; Zeitlupe und Kamera sind Backend und folgen ihr nicht); ein vollständiger Lauf von `./tools/validate`, `smoke`, `input-smoke`, `coop-smoke` und Semgrep (auf Anweisung). | `NOT TESTED` |
| 9 | Die Bibliothek ist mit **einem** gespeicherten Satz gemessen (Gitterbewegung bei mehreren Sätzen UNIT-getestet, `tests/rewind_ui.lua`). | `INFO` |

## J6. Reproduzieren

```
./tools/defold rewind-access-smoke                          # alle Fälle bei 1280x720, das Angebot zusätzlich bei den Größen aus --sizes
./tools/defold rewind-access-smoke --sizes 1280x720,1280x800,1920x1080 --cases offer
python3 tools/validation/run_lua.py tests/rewind_ui.lua     # reine Tests
RIFF_QA_LUA='luajit -joff' python3 -m unittest discover -s tests -p test_rewind.py
python3 tools/validation/run_lua.py tests/ui_text_fit.lua   # Lua 5.4: braucht string.unpack
# gegen einen eingefrorenen Stand: ./tools/defold build --output build/<dir>, dann RIFF_PROJECT_FILE=build/<dir>/game.projectc und die Probe direkt
# (cd tools/validation && RIFF_REWIND_STRICT=0 RIFF_REWIND_NEW=0 RIFF_REWIND_EVIDENCE=<dir> xvfb-run -a -s '-screen 0 1280x720x24' python3 rewind_access_probe.py <dmengine> 1280x720 <fall> <tag>)
# RIFF_REWIND_NEW=0: der Stand vor Paket 14 (kein Listen-/Leistentest, die Fälle messen nur, was er tut)
```
Fälle: `empty`, `offer`, `mash-enter`, `mash-esc`, `play-enter` / `play-click` / `play-space` / `play-escesc` / `play-shot` (nur für den Vorher-Stand gedacht), `natural`, `keys`, `pad`, `mouse`, `library`, `library-empty`, `pause`, `followup`. Ein Fall ist ein echtes Einrunden-Rennen (etwa 100 s plus Laden) mit zwölf Fahrern, `pad` braucht `/dev/uinput`; die Probe gehört in `xvfb-run` (sie injiziert Tasten) und nie auf den Desktop. Auf einem gesperrten oder abgeschalteten Bildschirm ist jeder Lauf ungültig (der Läufer `build/rewind-pkg14-run2.sh` prüft anchored `pgrep -f '^/usr/libexec/kscreenlocker_greet'` vor und nach jedem Fall).

# Teil K — Paket 15: Metal-World-1-Demo-Finale

Stand: 2026-11-16, Branch `ui-ux-sprint-2-package-15-demo-finale` (Ausgangspunkt `main @ 309d2fe`). Auftrag: den Abschluss der fünften Demo-Strecke als hochwertigen, **optionalen** Höhepunkt inszenieren: die vollendete Metal-World-1-Meisterschaft mit der vorhandenen Trophäeninszenierung, einer Statistik über die fünf Strecken und einer kurzen, freigegebenen Vorschau; kommende Musikwelten und ein Steam-Wunschlistenhinweis **nur** mit im Projekt nachweislich freigegebenem Material; überspringbar, nicht aufdringlich, ohne mehrfaches Bestätigen; Controller, Speichern / Fortsetzen und Rückkehr ins Hauptmenü absichern. `game.project` (SHA-256 `ce8129984f02d4da…`), App-Manifest, `assets`, `game/content`, `game/worlds` und **jede Datei unter `game/core`** (Meisterschaftsregeln, Speicherformat, Karriere, Wertung, KI, Wetter, Boxen, Replay) sind unverändert (`git diff 309d2fe -- game.project game/core game/content game/worlds assets` ist leer). Kein Blender-Asset, keine neue Abhängigkeit.
Vorgehen wie in den Paketen 03–14: **erst am echten Code und in der echten Engine messen, dann nur ändern, was ein Befund belegt.** Auf Anweisung („auch hier noch keine vollständige validierung und wenn du was findest gleich fixen“): gefundene Mängel wurden im selben Paket behoben; `./tools/defold build` lief, `./tools/validate`, `smoke`, `input-smoke`, `coop-smoke` und Semgrep wurden **nicht** ausgeführt (`NOT RUN`).
Belegklassen: **RAN** = in der laufenden Engine gemessen (`tools/validation/demo_finale_probe.py`), **UNIT** = reiner Lua-Test, **CODE** = aus dem Quelltext gelesen.
Messaufbau: jeder Fall ist eine Engine mit Wegwerf-Profil unter Xvfb (verschachteltes Xwayland, Radeon 890M über Vulkan); die Eingaben kommen aus den echten Geräten der Engine (XTest-Tastatur und -Zeiger, ein uinput-Gamepad). Das Finale ist der **echte** Bildschirm `CHAMPIONSHIP_CEREMONY` mit der echten 3D-Bühne; seine Daten kommen aus einer gespeicherten Serie: entweder fünf synthetische Rennen, die der Fixture durch die **Produktionsregeln** (`manager.accept`, `career.complete`) schickt (`racing.show_review=ceremony`), oder die Serie `racing.menu_series=done`, die ebenso durch `manager.accept` läuft und vom Hauptmenü aus erreicht wird. Was der Bildschirm sagt, liest die Probe aus den Zeilen der Engine (`SHOW_RECAP`, `SHOW_RECAP_VIEW`, `SHOW_FOOTER`, nur mit `racing.menu_probe=1`) und vergleicht es mit einem **in der Probe unabhängig geschriebenen Orakel** (Punktetabelle, Art, wie die Fixtures die Rennen klassifizieren), nie mit dem Modell unter Test. Die fünf Strecken stehen in `foundation/championships.json`, die Punkte in `foundation/results.json`.

## K1. Befund vor der Änderung

### K1.1 Was es im Spiel gibt (CODE)

* **Weg:** Rennen 5 → `RESULTS` mit der Primäraktion **CHAMPIONSHIP FINALE** (`champ_ceremony`, nur bei `run.completed` und gespeichert; kein Selbststart) → `CHAMPIONSHIP_CEREMONY` (Szenenzeit 9,5 s: Trophäe, Kran, Platz 3, 2, Sieger mit Pokal, Konfetti, sechs Feuerwerke) → **CELEBRATE & CONTINUE** (`champ_done`: `ceremony_seen = true`, speichern) → Hub (neue Meisterschaft vorn, **WATCH THE FINALE** als zweite Zeile) → BACK → Hauptmenü. Die Show ist mit einem Esc / Enter überspringbar, gehämmerte Eingaben werden als eine Absicht geschluckt (Paket 13), der Ton `trophy_unlocked` und der Karriere-Eintrag (`career.complete`: Titel, Siege, Podien, `trophy`) kommen aus den Produktionsregeln.
* **Echte Datenquellen** für Gewinner, Statistik und Trophäe, alle schon vorhanden und unverändert: der gespeicherte Lauf (`manager.active`: `track_ids[5]`, `results[i].rows` = je Fahrer `driver_id`, `position`, `status`, `points`; `completed`, `champion_id`, `ceremony_seen`, `difficulty`, `instance_id`); die Serientabelle (`rules.table`: Punkte, Siege, Podien); der Karriere-Eintrag (`profile.career.worlds[welt][stufe]`: `titles`, `race_wins`, `podiums`, `best_points`, `trophy`); die Welt (`worlds.get`: `trophy_name` = „Metal Champion Trophy“); die Strecken (`catalog.track`: Name, Vorschaubild); die Fahrer (`definitions.driver`: Anzeigename).
* **Kein** freigegebenes Material zu kommenden Welten und **keine** Store-Adresse: siehe [11-open-issues.md](11-open-issues.md) Q1 (Suche in `game/`, `game.project`, `README.md`, `CHANGELOG.md`, `docs/`: kein Treffer; das Spiel ruft nirgends `sys.open_url` auf).
* **Was das Finale zeigte:** die Überschrift (WORLD CHAMPION, Name, Punkte, Siege), drei Namensplaketten auf den Stufen, die eigene Urteilskarte (`1ST / 120 PTS / 4 WINS / TITLE WON`), und auf Wunsch (`FULL STANDINGS`) die zwölfzeilige Serientabelle **allein**, zentriert.

### K1.2 Gemessene Befunde auf dem unveränderten Stand (RAN, eingefrorenes Archiv von `main @ 309d2fe`, 1280×720)

| ID | Befund | Messung |
|---|---|---|
| **P15-01** | **Das Finale sagt nichts über die fünf Rennen, die zum Titel geführt haben.** Wer gewann welche Strecke, wie war die eigene Platzierung dort, wie viele Siege und Podien hatte die Saison, und ob die Trophäe dieser Serie gehört, steht nirgends: die Ebene zeigt nur die Tabelle, die Karte nur Platz, Punkte und Siege. Der Trophäenstatus (neu verdient / schon im Raum / nicht gewonnen) war nur als Ton beim ersten Mal und im Karriere-Menü sichtbar. | CODE, Bild `finale-recap__1280x720__compare.jpg` (links) |
| **P15-02** | **Die Fußzeile nennt `Y / TAB  FULL STANDINGS`, und beide Tasten tun nichts** (R-07 aus Teil A, seit Paket 03 bekannt und offen). Gemessen am Mittelfeld des Bildes (Mittelwert der Helligkeit, wo die Ebene steht): vor Tab 67,35, nach Tab 67,13 (keine Änderung), nach dem Knopf 15,18. Derselbe Fehler auf dem **Rennziel** (`Y / TAB  FULL RESULTS`): 64,23 / 65,16 / 46,41. Ursache: `nav.paging` war für das Finale falsch, und `menu_tab` wurde nur in Einstellungen und Hub zu `page_next`; `pad_recover` (Y) gar nicht. Paket 12 hatte die Fußzeile des Rennziels nur um den `CLOSE TABLES`-Zustand bereinigt. | RAN (`before_tab`, Vorher-Archiv) |
| **P15-03** | **Die Fußzeile sagt in jedem Zustand `ESC / B  SKIP SHOW`.** Nach der Show (oder übersprungen) verlässt Esc das Finale zum Hub (`champ_done`, wie CELEBRATE & CONTINUE), mit offener Ebene schließt es nur die Ebene. Ein Spieler, der Esc für „Tabelle schließen“ nimmt (so steht es im Rennziel), liest `SKIP SHOW` und weiß nicht, dass er das Finale verlässt. | CODE, Bild (`before` mit offener Ebene: `ESC / B  SKIP SHOW`) |

| **P15-04** | **„1 WINS“.** Plakette, Urteilskarte und Überschrift des Finales schrieben `n WINS` auch für einen einzigen Sieg (`1 WINS`; im Bild der gespeicherten Serie: `83 PTS / 1 WINS`, `YOU WON THE TITLE / 83 POINTS / 1 WINS`). | RAN (Bild `finale-recap-restart__…`, zuerst gesehen im Lauf der Serie) |

**Richtig war schon (RAN/CODE):** ein einziges Esc überspringt die Show, gehämmerte Esc / Enter verlassen das Finale nicht (`finish-call-smoke finale-mash`, `finale-enter`: Paket 13); die Show startet erst nach ausdrücklichem **CHAMPIONSHIP FINALE**; eine beendete Serie wird im Hauptmenü nicht als `CONTINUE CHAMPIONSHIP` angeboten; ein nicht angesehenes Finale steht im Hub vorn (**WATCH THE FINALE**), ein gesehenes dahinter; die Zeremonie lässt sich erneut ansehen und steht dann sofort im Endzustand; Speichern und Laden der Serie samt `ceremony_seen` und Karriere-Eintrag.

## K2. Änderungen

| Datei | Änderung |
|---|---|
| `game/ui/championship/ceremony_model.lua` | `stages(run)`: ein Eintrag je Rennen der Serie **in Streckenfolge** (Streckenname und Vorschaubild aus dem Katalog, der als Erster Klassifizierte als Gewinner, die eigene Platzierung und Punkte; `DNF` / `DSQ` als Wort, kein Gewinner, wenn niemand ins Ziel kam, ein Rennen ohne Ergebnis als „nicht gefahren“ ohne erfundene Zahl); `trophy(run, world, profile, champion)`: `earned` (diese Serie hat sie gewonnen: `bucket.trophy.instance_id == run.instance_id`) / `held` (schon im Raum) / `open` (nicht gewonnen: was sie verdient), **kein** Anspruch bei einem Titel ohne Karriere-Eintrag; `footer(open, running)`; alle Wörter und die Maße der Spalte (`WORDS`, `RECAP`) an einer Stelle, damit `tests/ui_text_fit.lua` sie messen kann. `you.podiums` kommt zu `you`. |
| `game/ui/championship/finish_tables.lua` | Die Ebene hat links eine Spalte `THE FIVE STAGES` (fünf Zeilen: Streckenbild, Name, **WINNER <Name>** / **WINNER YOU** golden, Platz und `+n PTS`; ein goldener Balken, wo der Spieler gewann), darunter `YOUR SEASON` mit drei Kacheln (`STAGE WINS`, `PODIUMS`, `POINTS`) und die Trophäenzeile (Gold bei `EARNED`); rechts bleibt die zwölfzeilige Serientabelle. Das Rennziel (Rennergebnis links, Tabelle rechts) ist unverändert. |
| `game/ui/championship/ceremony.lua` | Der Knopf heißt `RECAP & STANDINGS` / `CLOSE RECAP`; die Fußzeile folgt dem Zustand (`SKIP SHOW` / `CLOSE RECAP` / `CONTINUE`); Probe-Zeilen `SHOW_RECAP`, `SHOW_RECAP_VIEW`, `SHOW_FOOTER` (nur mit `racing.menu_probe=1`). |
| `game/ui/common/navigation.lua`, `game/app/input_router.lua` | **P15-02:** `nav.tabs` (Finale und Rennziel mit 3D-Podium): Tab und Y (`pad_recover`, oberer Knopf) werden dort zu `page_next`; `nav.paging` gilt zusätzlich im Finale (RB / LB / Bild-Tasten). Alle anderen Bildschirme unverändert (Test: Tab / Y tun dort weiter nichts). |
| `game/ui/championship/ceremony_model.lua`, `ceremony.lua` | **P15-04:** `ceremony_model.wins(n)` (`1 WIN`, sonst `n WINS`) für die Plakette, die Urteilskarte und die Überschrift. |
| `game/ui/championship/finish.lua` | nur die Probe-Zeile `SHELL_FINISH_TABLES open=…` beim Umschalten (nur mit `racing.menu_probe=1`). |
| `tests/championship_finish.lua`, `tests/ui_text_fit.lua`, `tests/championship_setup.lua` | siehe K4.4 |
| `tools/validation/demo_finale_probe.py` (neu), `tools/defold` (`demo-finale-smoke`), `tools/validation/results_standings_probe.py` (Fälle `tables`, `tables-quick`: T-02 prüft jetzt, dass Tab die Tabellen wirklich öffnet; T-01 bestand vorher auch dort, wo nichts aufging) | siehe K4 |

**Entscheidungen, die ich getroffen habe:** (1) Der Rückblick sitzt in der **bestehenden** optionalen Ebene (Taste, Klick, Esc wie bisher) statt als zusätzlicher Bildschirm oder Pflichtseite: nichts Neues zu bestätigen, nichts Aufdringliches, ein Esc und ein Enter bringen weiter wie zuvor. (2) Als „kurze, freigegebene Vorschau“ dienen die **fünf echten Streckenbilder** der Welt (dieselben wie in der Streckenwahl); mehr ist im Projekt nicht freigegeben (Q-01, Q-02: `BLOCKED`, nichts nachgebaut). (3) Die Statistik zeigt Plätze, Punkte, Gewinner, Siege und Podien, **keine** Zeiten, weil die Serie keine speichert (Q-06). (4) Der Knopf heißt nicht mehr `FULL STANDINGS`, weil die Ebene jetzt beides trägt.

## K3. Bilder (`screenshots/package-15/`, nested Display)

| Datei | Zeigt |
|---|---|
| `finale-recap__1280x720__compare.jpg` | links vorher (`main @ 309d2fe`, `FULL STANDINGS` offen: die Tabelle allein, Fußzeile `ESC / B  SKIP SHOW`), rechts nachher (`RECAP & STANDINGS` offen: die fünf Strecken, Gewinner, Saison, Trophäe `EARNED`, daneben die Tabelle) |
| `finale-closed__1280x720__compare.jpg` | links vorher, rechts nachher: das Finale mit geschlossener Ebene, Knopf und Fußzeile |
| `finale-recap__1280x800__after.jpg`, `finale-recap__1920x1080__after.jpg` | der Rückblick bei den zwei weiteren Größen (der Rahmen hält 16:9, bei 1280×800 mit Rand) |
| `finale-recap-lost__1280x720__after.jpg` | der Titel geht an Kira Pulse, der Spieler wird Zweiter: 0 Etappensiege, 5 Podien, 96 Punkte, die Trophäenzeile sagt, was sie verdient, und behauptet sie nicht |
| `finale-recap-series__1280x720__after.jpg` | eine **echte gespeicherte Serie** vom Hauptmenü aus (Mika: 2., 4., 1., 6., 3.; Gewinner der Rennen Kira Pulse, Tex Rivers, Mika, Rhythm Kaur, Zoe Volt) |
| `finale-recap-calm__1280x720__after.jpg` | REDUCED MOTION + REDUCED STAGE FLASHES: derselbe Rückblick |
| `finale-recap-restart__1280x720__after.jpg` | nach dem **Neustart der Engine** auf demselben Profil, vom Hub aus erneut angesehen: die gesehene Show steht sofort im Endzustand (Fußzeile `ESC / B  CONTINUE`), `1 WIN` |

## K4. Testergebnisse

### K4.1 Engine-Matrix (RAN, `demo_finale_probe.py`, Rohdaten `artifacts/demo-finale/`, Zusammenfassung `cases.txt`)

104 Prüfungen, **0 Fehlschläge**, in 9 Läufen:

| Fall | Größe | Prüfungen | Was bestätigt wird |
|---|---|---|---|
| `recap` | 1280×720, 1280×800, 1920×1080 | je 13 | **R01** fünf Etappen (Strecke : Gewinner : eigene Platzierung : Punkte), Saison (4 / 5 / 120) und Trophäe (`earned`) gleich dem Orakel; **R02** fünf Strecken in der Reihenfolge der Meisterschaft; **R03** Fußzeile `SKIP SHOW` während der Show; **R04** 485 GUI-Knoten (< 500); **R05** ein Esc überspringt einmal; **R06** danach `ESC / B  CONTINUE`; **R07** der Rückblick öffnet sich nie von selbst; **R08** Tab öffnet; **R09** Fußzeile `CLOSE RECAP`; **R10** Esc bei offener Ebene schließt nur sie; **R11** Tab auf, Tab zu; **R12** Enter auf CELEBRATE & CONTINUE verlässt zum Hub; **R13** kein Skript-/Ressourcenfehler |
| `recap-calm` | 1280×720 | 13 | dieselben Prüfungen mit REDUCED MOTION + REDUCED STAGE FLASHES (323 Knoten: kein Konfetti, keine Feuerwerke) |
| `recap-lost` | 1280×720 | 14 | der Titel geht an Kira Pulse: Orakel für Etappen, Saison (0 / 5 / 96) und Trophäe (`open`, `WIN THE TITLE ON HEADLINER TO EARN IT`); **R14** das Finale nennt den echten Champion und den echten Platz 2 |
| `skip` | 1280×720 | 4 | **Esc + Enter sind die einzigen zwei Eingaben bis zum Hub**, der Rückblick wird nie geöffnet, die Show einmal übersprungen |
| `pad` | 1280×720 | 7 | nur uinput-Pad: A überspringt, **Y** öffnet, **B** schließt nur den Rückblick, **RB** öffnet, **LB** schließt, A führt zum Hub; keine Tastatureingabe |
| `mouse` | 1280×720 | 5 | Klick auf RECAP & STANDINGS öffnet (der Knopf heißt dann CLOSE RECAP), Klick schließt, Klick auf CELEBRATE & CONTINUE verlässt |
| `series` | 1280×720 | 22 | eine **echte gespeicherte Serie**: Hauptmenü → WORLD CHAMPIONSHIP → WATCH THE FINALE (V01) → Rückblick gleich dem Orakel (V03) → Tab, Esc, Enter → Hub (V05–V08) → Esc → Hauptmenü ohne `CONTINUE CHAMPIONSHIP` (V10, V11); erneut ansehen vom Hub (W1–W5: die gesehene Show steht sofort im Endzustand, derselbe Rückblick, zwei Esc zurück ins Hauptmenü); dann **Neustart der Engine auf demselben Profil** (die Serie wird vom Datenträger geladen): kein `CONTINUE`, der Hub merkt „gesehen“ und derselbe Rückblick (V19, L1–L5, V28) |

Die Werkzeugaufrufe (`./tools/defold demo-finale-smoke`) wiederholen einen Fall bis zu dreimal (bekannte Xwayland-Eingabeflaute im verschachtelten Display). `series` brach in zwei von vier ersten Versuchen mit „no engine acknowledgement of Escape“ ab (die Taste, die das Intro eines frischen Profils überspringt, wurde in der ersten Sekunde des neuen Fensters nicht gesehen; der zweite Versuch lief jeweils durch). Die Probe wiederholt diese Taste jetzt selbst (bis zu viermal); danach bestand der Fall im ersten Versuch (22 von 22). Die 104 Prüfungen oben stammen aus den Läufen auf dem **Endstand des Codes** (`1280×720`: alle sieben Fälle, `1280×800` und `1920×1080`: `recap`; `series` im Anschluss mit der gehärteten Probe).

### K4.2 Zwei Befunde der Proben selbst (zuerst falsche Erwartungen, nicht Spielfehler)

| Was | Ursache | Behoben |
|---|---|---|
| Die gespeicherte Serie `done` ist **kein** verlorener Titel | Der Spieler (Mika: 2., 4., 1., 6., 3. = 83 Punkte) gewinnt die Meisterschaft, weil sich die elf anderen die übrigen Plätze rotierend teilen; die erste Erwartung („Trophäe nicht beansprucht“) war falsch, die Trophäe ist `EARNED`. Das Orakel bestimmt den Champion jetzt selbst aus der Punktetabelle; der Fall „Titel verloren“ ist `recap-lost` | Probe |
| Die Spielstand-Datei ist kein JSON | ein Vorher/Nachher-Vergleich der Datei war nicht möglich; stattdessen der Neustart derselben Engine auf demselben Profil (`series` V19, L1–L5), der Laden **und** Speichern über den echten Weg beweist | Probe |

### K4.3 Regression der angrenzenden Probes (RAN, Endstand, 1280×720)

| Probe | Ergebnis |
|---|---|
| `results-standings-smoke --cases tables,tables-quick,back-keys,quick-mash` | **PASS**: Tab öffnet die Tabellen des Rennziels (Meisterschaft und Quick Race) und Esc schließt sie (T-02); Esc schließt nur die Tabellen (B-02), fünf Enter starten nichts (Q-01) |
| `finish-call-smoke --cases finale-mash,finale-enter,finale-deliberate,finale-plates,champ-photo` | **PASS** (5 Fälle): fünf Esc / Enter im Finale überspringen einmal und verlassen nichts, ein Esc nach einer Pause geht weiter, die drei Plaketten, der Foto-Finish-Hinweis |
| `championship-overview-smoke --cases finale,pad-done` | **PASS** (5 + 6 Prüfungen): Hub → Finale → zurück, mit dem Pad |
| `championship-smoke` (**fünf echte, beschleunigte Rennen**, Neustart nach Rennen 2, Finale, Karriere) | **PASS** (`CHAMPIONSHIP NATIVE PASS: five full races, twelve real results each, restart after race two, ceremony and career`, rund 10 Minuten). Das Finale dieser **echten** Serie (Imani Reed, WARM-UP) meldet in `resume-final.log` und, nach dem Neustart vom Datenträger, in `verify-completed.log` **dieselben** Zeilen: Gewinner der fünf Rennen `leo_cruz`, `rhythm_kaur`, `imani_reed` (der Spieler), `luca_moretti`, `luca_moretti`; eigene Platzierungen 6., 4., 1., 4., 11. mit 9 + 13 + 25 + 13 + 2 Punkten; Saison **1 Sieg / 1 Podium / 62 Punkte**, Trophäe `open` (`WIN THE TITLE ON WARM-UP TO EARN IT`, der Champion ist `leo_cruz`, der Spieler Vierter). Die Saison deckt sich mit dem Karriere-Eintrag, den die Probe unabhängig meldet (`CHAMP_NATIVE_PASS`: 62 Punkte, 1 Rennsieg, 1 Podium, 5 Rennen); 480 GUI-Knoten |

### K4.4 Reine Tests (UNIT, plain Lua)

| Suite | Vorher → Nachher | Neu |
|---|---|---|
| `tests/championship_finish.lua` | 1597 → **1634** | fünf Etappen in Streckenfolge mit echtem Bild; Gewinner je Rennen; eigene Platzierung und Punkte; Summe der Etappenpunkte / Siege / Podien = Saison der Tabelle; Trophäe `open` / `earned` / `held` / ohne Eintrag (kein Anspruch); Welt ohne Trophäenname und fehlendes Profil bauen; DNF / DSQ / `disqualified` als Wort, ein Rennen ohne Ziel (kein Gewinner), eine nicht gefahrene Etappe (keine erfundene Zahl); die drei Fußzeilen; `1 WIN` / `0 WINS` / `4 WINS` |
| `tests/ui_text_fit.lua` | 21013 → **21055** | jeder Streckenname (21 Einheiten in 290), jede Gewinnerzeile mit dem längsten Fahrernamen, `12TH` / `DNF` / `DSQ` / `1ST`, die längsten Punkte, Kachelzahlen und -beschriftungen, Trophäentitel und jede Zeile `WIN THE TITLE ON <Stufe> TO EARN IT`, Fußzeilen aller Zustände, Knopfworte, und die Geometrie (Reihen unter der Kopfzeile, Saison unter der fünften Reihe, Trophäe 24 Einheiten über dem Rand der Ebene, die drei Zonen einer Reihe ohne Überlappung) |
| `tests/championship_setup.lua` | 79 → **84** | Tab und Y tun auf Bildschirmen ohne `nav.tabs` nichts; mit `nav.tabs` öffnen beide; Bestätigen / Zurück behalten ihre Bedeutung; RB / LB / Bild-Tasten mit `nav.paging` |
| geprüft, unverändert grün | | `ui_focus` 174, `ui_main_menu` 114, `results_model` 382, `championship_hub` 265, `rewind_input`, `input_devices` 33, `settings_model` 65, `credits_ui` 52, `grid_tyre_input` 15, `grid_hold` 74, `ui_layout` 159, `ui_contrast` 58, `ui_accessibility` 22, `ui_motion` 51, `ui_kit` 185, `tests/test_validate_suite.py` (7) |

### K4.5 GUI-Knoten (RAN, derselbe Fixture, 1280×720; `SHELL_NODES CHAMPIONSHIP_CEREMONY`)

| Stand | Knoten |
|---|---|
| vorher (`main @ 309d2fe`) | **429** (`10-performance.md`: 429 bei 1280×800, gleich) |
| nachher | **485** bei allen drei Größen (+56; Richtwert für Stage-Screens < 500, Grenze von `shell.gui` 1024) |
| nachher, Titel verloren / echte gespeicherte Serie | 481 / 482 |
| nachher, REDUCED MOTION | 323 |

Die Bildzeit wurde **nicht** gemessen (`NOT MEASURED`): die Ebene liegt in einer abgeschalteten Gruppe, die erst mit Tab / Klick sichtbar wird; die Show selbst ist unverändert.

### K4.6 Nicht ausgeführt / `NOT TESTED`

`./tools/validate`, `smoke`, `input-smoke`, `coop-smoke`, Semgrep (auf Anweisung); die Co-op-Tour (eigene Abschlussseiten); echte Controller-Hardware (nur ein virtuelles uinput-Xbox-Pad), PlayStation-/Switch-Layout; Steam Deck; 2560×1600; Release-Engine; Windows / macOS; Sichtprüfung durch den Auftraggeber; der Zustand `held` der Trophäe in der Engine (nur UNIT); `REDUCED MOTION` über die Einstellungsseite statt über den Fixture-Schalter; das Verhalten bei sehr vielen Fahrern oder einer Welt mit anderer Streckenzahl (die Meisterschaft hat fest fünf Rennen: `worlds.get` verlangt `#c.races == 5`).

## K5. Offene Risiken und Entscheidungen

1. **`BLOCKED` (Q-01, Q-02): Wunschlistenhinweis und Weltenvorschau.** Nichts davon wurde gebaut, auch nicht als Platzhalter. Brauchbar wird es mit: der vom Auftraggeber bestätigten Store-Adresse, der Entscheidung, ob und wo das Spiel einen externen Browser öffnen darf (es tut das heute nirgends), und einer freigegebenen Weltenliste (Name, Genre, Bild, Text, Quelle, Lizenz) als Inhaltsdatei. Die Stelle ist die Unterkante der Trophäenzeile im Rückblick; kein Pflichtklick, kein neuer Bildschirm.
2. **Die Statistik zeigt keine Zeiten** (Q-06): die Serie speichert nur Platz und Punkte. Rundenzeiten über die fünf Strecken bräuchten eine Erweiterung des Speicherformats (außerhalb des Pakets, Migration nötig).
3. **Der Rückblick ist optional und versteckt** hinter einer Taste (Tab / Y / Klick), damit das Finale nicht aufdringlich wird; wer die Fußzeile nicht liest, findet ihn nicht. Der Knopf `RECAP & STANDINGS` steht in der Knopfreihe und ist mit den Pfeilen fokussierbar. Ob der Rückblick nach der Show von selbst erscheinen soll, ist eine Geschmacksentscheidung des Auftraggebers (einfach: `self.tables_open` beim Eintritt auf `true`, nach dem Ende der Show).
4. **Tab / Y auf dem Rennziel** wirken jetzt auch dort (Quick Race und Meisterschaft): das ist die Behebung von R-07 auch außerhalb des Finales, in der Engine gemessen (`tables`, `tables-quick`). Andere Bildschirme mit `Y / TAB` in der Fußzeile gibt es nicht (Suche im Quelltext).
5. **GUI-Knoten 429 → 485** (Q-07): im Richtwert, aber nahe daran; ein weiterer Block in der Zeremonie sollte die Konfetti- oder Feuerwerkszahl senken statt weitere Knoten zu addieren.
6. **Trophäe `held`** nur UNIT-getestet (Q-08).

## K6. Reproduzieren

```
./tools/defold demo-finale-smoke --sizes 1280x720,1280x800,1920x1080       # 9 Läufe, 104 Prüfungen (Evidenz: build/evidence/demo-finale-smoke, RIFF_FINALE_EVIDENCE)
./tools/defold demo-finale-smoke --cases series                            # die echte gespeicherte Serie mit Neustart
./tools/defold results-standings-smoke --cases tables,tables-quick         # Tab öffnet die Tabellen des Rennziels
./tools/defold championship-smoke                                          # fünf echte Rennen bis zum Finale (SHOW_RECAP steht im Log: build/evidence/championship/resume-final.log)
for t in championship_finish ui_text_fit championship_setup; do python3 tools/validation/run_lua.py tests/$t.lua; done
```
Entwicklung: `racing.show_review=ceremony` mit `racing.show_champion=<Fahrer>` (der Titel geht an einen anderen), `racing.show_calm=1`, `racing.show_tables=1` (Ebene beim Eintritt offen), `racing.menu_series=done` (gespeicherte beendete Serie), alle nur mit isoliertem Profil (`racing.preferences=show-review-…` für die Fixtures). Das Vorher-Archiv: `git checkout --detach 309d2fe`, `./tools/defold build --output build/pkg15-before-frozen`, zurück auf den Branch.

# Teil L — Paket 16: Einstellungen, Bedienungsoptionen und sichere Persistenz

Stand: 2026-11-16, Branch `ui-ux-sprint-2-package-16-settings` (Ausgangspunkt `main @ e9e9c43`). Auftrag: vorhandene Optionen sinnvoll gruppieren, korrekt anwenden und verlässlich speichern, **ohne** Save-Kompatibilität zu gefährden. Nichts wird entfernt, nichts wird eine Attrappe; neue Schlüssel, Migrationen und `game.project` sind ausdrücklich ausgeschlossen.
Vorgehen wie in den Paketen 03–15: **erst am echten Code und in der echten Engine messen, dann nur ändern, was ein Befund belegt.** Auf Anweisung („auch hier wieder keine vollständige Validierung und wenn du was findest gleich fixen“): gefundene Mängel wurden im selben Paket behoben; `./tools/validate`, `smoke`, `input-smoke`, `coop-smoke` und Semgrep wurden **nicht** ausgeführt.
Belegklassen: **RAN** = in der laufenden Engine gemessen, **UNIT** = reiner Lua-Test, **CODE** = aus dem Quelltext gelesen. Der Stand der Einstellungen selbst (Tabelle aller Optionen, Wirkzeitpunkte, Speicherregeln) steht in [05-accessibility.md](05-accessibility.md) Abschnitt 6.

## L1. Befund vor der Änderung

### L1.1 Was es im Spiel gibt (CODE, UNIT)

* **29 sichtbare Optionen** in fünf Kategorien (AUDIO 8, CONTROLS 5, GRAPHICS 6, GAMEPLAY 3, ACCESSIBILITY 7), dazu 8 Tastatur- und 4 Controller-Belegungen mit `RESET BINDINGS`, drei Vorgaben für Audio, `DRIVING ASSISTS`, `REPLAY INTRO`, `VIEW CREDITS`, `CHECK FOR UPDATES`, `RESET <KATEGORIE>` und `RESET ALL`. Eine versteckte Option (`graphics.auto_level`, der von AUTO gelernte Wert) ist kein Wunsch des Spielers und steht nicht in der Oberfläche.
* **Keine toten Controls (UNIT):** `tests/settings_persistence.lua` prüft für jede Option, dass sie genau einmal in ihrer Kategorie vorkommt, ein Etikett, eine Hilfezeile und eine Beschreibung hat, dass jeder Wähler **alle** Werte mit den Pfeilen erreicht und in beiden Richtungen zum Anfang zurückkehrt und für jeden Wert einen lesbaren Text zeigt. Jede der 29 Optionen hat einen Verbraucher im Spiel (Code geprüft: Lautstärken über `audio.service`, Steuerung über `kart/input_preferences`, Grafik über `render/quality` und `sys.set_vsync_swap_interval`, Anzeige über `preferences/display`, Kamera `core/camera/chase`, Reaktionen `core/reactions/level`, HUD `ui/hud/layout` / `hud` / `coop/hud`, Barrierefreiheit `common/calm`, `button_style`, `render/lighting` / `atmosphere`, `ui/common/motion`).
* **Anwendung und Speicherung:** jede Änderung läuft über `save_settings` → `preferences.apply` → `preferences.save`; beim Start wird das Profil geladen und angewendet (`controller.script` `init`). Aus dem Hauptmenü und aus der Pause erreichbar (Pause: Controller des Pausenbesitzers allein).
* **Kamerawackeln** gibt es nicht (die Verfolgerkamera hat keins; „SPEED CAMERA“ steuert nur die Sichtfeldweitung): kein Regler, keine Attrappe.

### L1.2 Gemessene und gefundene Befunde auf dem unveränderten Stand

| ID | Befund | Beleg |
|---|---|---|
| **P16-01** (= **F-09** / **G-12**, seit Paket 04 offen) | **Der Tausch-Dialog für Belegungen öffnet mit dem Fokus auf der Zerstörungsaktion.** `./tools/defold settings-smoke` scheiterte mit `Preference did not apply: Return` (`settings_probe.py:61`). Ursache: **ein** Druck auf S kommt als zwei Aktionen an, `brake` (Menü: nach unten) und `key_s` (die Taste, die die Belegung aufnimmt). Die Aufnahme endet mit `key_s`; die Taste ist noch gedrückt, und ihre Wiederholung zählt als **neuer** Druck nach unten, weil der Aufnahmemodus den Navigationszustand nur löschte, die gehaltene Richtung aber nicht vormerkte. Der Dialog `SWAP BINDINGS?` stand damit nicht auf `KEEP BINDINGS` (Absicht: `default=dialog_no`), sondern auf `SWAP BINDINGS`; ein Enter danach hätte getauscht. Betroffen sind genau die am häufigsten umbelegten Tasten (W / A / S / D und die Pfeile) | **RAN** (Auszug aus dem Engine-Log: [artifacts/settings/before-swap-dialog-focus.txt](artifacts/settings/before-swap-dialog-focus.txt): `SHELL_FOCUS SETTINGS 21` ohne eine gelogte Taste, vor dem Loslassen von S); **UNIT** (`ui_focus` Abschnitt 9: ohne den Fix rot) |
| **P16-02** | **REDUCED MOTION gilt in den Einstellungen selbst nicht.** Der Kategoriewechsel verschiebt das Feld um 12 Einheiten (`settings/screen.lua`), der Schalterknopf und die Lautstärkebalken gleiten (`settings/widgets.lua`); das ist genau das „Gleiten“, das die Option überall sonst durch eine Überblendung ersetzt (`motion.travel`). Ausgerechnet der Bildschirm, der den Schalter trägt, ignorierte ihn | **CODE** (Vergleich mit `chrome.lua`, `banner.lua`, `main_menu/panels.lua`) |
| **P16-03** | **Kamera und HUD sind in der Oberfläche nicht auffindbar.** SPEED CAMERA steht unter GAMEPLAY („Your race experience“), HUD SCALE und HUD DETAIL unter ACCESSIBILITY („Comfort and clarity“); wer nach „Kamera“ oder „HUD“ sucht, rät eine Kategorie | **CODE** (die Zeilen unter den Kategorietiteln, Bilder in L3) |
| **P16-04** | **RACE INTRO sagt `APPLIES NOW`**, gilt aber erst beim nächsten Rennstart (`race_options.intro_mode()` wird beim Start gelesen) | **CODE** |

**Richtig war schon (UNIT / CODE):** Voreinstellungen, Bereinigung jedes Wertes, beschädigte Behälter, alte und teilweise Stände, Wiederherstellung aus der Sicherung, Schutz vor einem Stand einer neueren Spielversion, Zurücksetzen ohne Fortschritt (siehe L4.2); alle Texte der Optionen passen in ihre Spalten (`ui_text_fit`); die Wirkung der Controller-Eingaben (`settings-gamepad-smoke`, **RAN PASS** auf dem unveränderten Stand) und der HUD-Größe aus der Pause (`settings-hud-smoke`, **RAN PASS** auf dem unveränderten Stand).

## L2. Änderungen

| Datei | Änderung |
|---|---|
| `game/app/input_router.lua` | **P16-01:** der Aufnahmemodus ruft `navigation.observe` vor `navigation.clear`; eine gehaltene Richtungstaste bleibt damit gesperrt, bis sie losgelassen wird (derselbe Mechanismus wie bei Bildschirmwechseln). Drei Zeilen, gilt nur für `SETTINGS` mit offener Aufnahme. |
| `game/ui/settings/screen.lua`, `widgets.lua` | **P16-02:** das 12-Einheiten-Gleiten beim Kategoriewechsel über `motion.travel`; Schalterknopf und Lautstärkebalken springen bei REDUCED MOTION auf ihren Wert. |
| `game/ui/settings/model.lua`, `detail.lua` | **P16-03:** GAMEPLAY „Race, camera and drivers“, ACCESSIBILITY „HUD, motion and clarity“, die Beschreibungen daneben nennen Kamera und HUD. **P16-04:** `effect` für RACE INTRO = `APPLIES FROM YOUR NEXT RACE`. Keine Zeile verschoben (die Probes navigieren positionsbasiert). |
| `game/app/settings_probe.lua`, `game/app/controller.script` | nur Entwicklung (`racing.settings_probe=1` und `racing.settings_save=hostile\|old\|partial`): schreibt vor dem Laden einen beschädigten, alten oder teilweisen Spielstand, damit die Engine ihn über die **echte** Migration und Bereinigung lädt. Eine bewachte Zeile in `init`. |
| `tools/validation/settings_save_probe.py`, `tools/defold` | `./tools/defold settings-save-smoke`: Engine mit dem Fixture, erste `SHELL_PREFERENCES`-Zeile gegen ein **in der Probe geschriebenes Orakel**, eine Änderung in den Einstellungen, Neustart auf demselben Profil, Vergleich. |
| `tests/settings_persistence.lua` (neu, 1930), `tests/ui_focus.lua` (174 → 179), `tests/ui_text_fit.lua` (21055 → 21061), `tests/settings_model.lua` (65 → 66), `tests/test_validate_suite.py`, `tools/validation/lua_modules.py` | siehe L4.2; das neue Modul ist das 115. der Lua-Suite |

**Entscheidungen, die ich getroffen habe:** (1) **Keine Umgruppierung der Kategorien.** Kamera und HUD in eigene Kategorien zu ziehen hieße Zeilen zu verschieben; die Probes (und die Gewohnheit der Spieler) navigieren positionsbasiert, und eine siebte Kategorie passt nicht in die feste Schiene. Stattdessen nennen die Kategorien jetzt, was in ihnen steht. (2) **Keine Umbenennung** der Optionen („Kamerawackeln“, „HUD-Größe“, „Bewegungsreduktion“ sind die deutschen Arbeitsnamen des Auftrags; im Spiel stehen `SPEED CAMERA`, `HUD SCALE`, `REDUCED MOTION`, jeweils mit Hilfezeile, siehe 05 Abschnitt 6.1). (3) **Keine neue Option, kein neuer Schlüssel, keine Migration:** alles, was der Auftrag nennt, hat ein vorhandenes System, außer dem Kamerawackeln, das es nicht gibt. (4) Der Fix des Tausch-Dialogs liegt im **Router** (dort entsteht der Fehler), nicht im Dialog; der Dialog bleibt auf `KEEP BINDINGS` vorfokussiert.

## L3. Bilder (`screenshots/package-16/`, nested Display, 2026-11-16)

Vorher-Bilder gibt es nur für den Fehler selbst als Log (L1.2): die Änderungen der Texte stehen im Diff (L2); ein Vorher-Bild des Tausch-Dialogs wurde nicht aufgenommen, weil die Probe auf dem unveränderten Stand an genau diesem Schritt abbrach, bevor sie ein Bild machte.

| Datei | Zeigt |
|---|---|
| `swap-dialog-keep-focused__1280x720__after.jpg`, `…__1280x800__after.jpg` | Controls › Keyboard, S wurde für ACCELERATE gedrückt (S gehört zu BRAKE / REVERSE): der Dialog `SWAP BINDINGS?` steht auf **KEEP BINDINGS** (P16-01, behoben); Fußzeile `ARROWS CHOOSE / ENTER CONFIRM / ESC CANCEL` |
| `accessibility__1280x720__after.jpg`, `…__1280x800__after.jpg`, `…__1920x1080__after.jpg` | ACCESSIBILITY mit der neuen Zeile „HUD, motion and clarity“, HUD SCALE 110 %, alle Schalter ON, HUD DETAIL COMPACT; kein Etikett abgeschnitten (REDUCED BRIGHT EFFECTS, REDUCED MOTION mit „Calmer menus and race HUD“) |
| `gameplay__1280x720__after.jpg` | GAMEPLAY mit „Race, camera and drivers“ und der Beschreibung „Race intro, camera and driver reactions…“: SPEED CAMERA ist unter dem Namen „camera“ zu finden |
| `hostile-save-defaults__1280x720__after.jpg` | die ACCESSIBILITY-Seite **nach dem Laden des beschädigten Spielstands** (`racing.settings_save=hostile`): alles auf den Voreinstellungen |
| `old-save-mixer-kept__1280x720__after.jpg` | AUDIO nach dem Laden des **alten** Spielstands (nur fünf Lautstärken, kein `version`-Feld): 42 / 50 / 25 / 90 / 10 % behalten, Vorgabe `CUSTOM`, alles andere Voreinstellung |
| `partial-save-reduced-motion__1280x720__after.jpg` | ACCESSIBILITY nach dem Laden des **teilweisen** Spielstands: REDUCED MOTION ON (die eine gültige Wahl), alles andere Voreinstellung |

Die Bilder sind einzeln geprüft: die `import`-Hilfe des nested Displays gibt oft das **vorherige** Bild zurück (byteweise gleich); in den ersten drei Läufen von `settings-smoke` waren dadurch mehrere Dateien Doppelgänger (z. B. `accessibility` = `gameplay`). Die gemeinsame Funktion `shot()` der Settings-Probe nimmt jetzt neu auf, bis sich das Bild vom vorigen unterscheidet (`settings_probe.py`), die Save-Probe nutzt sie.

## L4. Testergebnisse

### L4.1 Engine (RAN, Linux, Debug-Engine, nested Display, Radeon 890M über Vulkan, Rohdaten und Zusammenfassung `artifacts/settings/runs.txt`)

| Probe | Größe | Vorher (unverändert, `main @ e9e9c43`) | Nachher |
|---|---|---|---|
| `settings-smoke` (alle sechs Kategorien, Tastatur, Vorgaben, Belegung aufnehmen / **Tausch** / abbrechen, Zurücksetzen mit Rückfrage, **Neustart der Engine und Vergleich aller Einstellungen**) | 1280×720 | **FAIL** (`Preference did not apply: Return`, P16-01) | **PASS**, 270 GUI-Knoten (Grenze der Probe 380) |
| dieselbe Probe | 1280×800 | NOT RUN | **PASS**, 270 Knoten |
| dieselbe Probe | 1920×1080 | NOT RUN | **PASS**, 270 Knoten |
| `settings-save-smoke` (neu): **beschädigter**, **alter** und **teilweiser** Spielstand, geladen über die echte Migration und Bereinigung, Vergleich mit einem in der Probe geschriebenen Orakel; eine Änderung; **Neustart auf demselben Profil** | 1280×720 | – | **PASS** (`hostile`, `old`, `partial`) |
| `settings-gamepad-smoke` (virtuelles uinput-Xbox-Pad: Achsen, Aufnahme / Konflikt, Zurücksetzen, Trennen / Verbinden, Geräte-Hinweise, Zeiger und Rad) | 1280×720 | PASS | **PASS**, 281 Knoten |
| `settings-hud-smoke` (HUD SCALE 120 % aus den Einstellungen, **Einstellungen aus der Pause**, Solo und Co-op, STRONG UI FOCUS) | 1280×720 | PASS | **PASS** |
| `settings_failures_probe.py` (Speichern schlägt fehl und wird wiederholt, geschütztes Profil, Anzeigemodus `LATER`, Neustart der Engine) | 1280×720 | NOT RUN | **PASS** (vier Teile) |

Die Läufe bei 1280×720 und 1920×1080 wurden mit dem **Endstand der Probe** (`shot()` ohne Doppelgänger) wiederholt: **PASS**, 270 Knoten, keine zwei byteweise gleichen Bilder; ein Versuch (15:20) wurde vom Wächter als ungültig verworfen (der Bildschirm sperrte erneut) und wiederholt.

Was die Läufe über die Auftragspunkte sagen: **alle bisherigen echten Optionen erreichbar** (jede Seite, alle Zeilen, scrollbar, Tastatur, Zeiger, Pad); **Änderungen werden angewendet und nach dem Neustart wiederhergestellt** (`settings-smoke` am Ende, `settings-save-smoke` je Fall); **Einstellungen aus Pause und Hauptmenü** (`settings-hud-smoke`: Pause → Einstellungen → HUD SCALE 100 % → zurück ins Rennen, danach Hauptmenü → Einstellungen); **Controller- / Tastaturwechsel** (Fußzeile und Hinweise wechseln, `settings-gamepad-smoke`); **alte Saves bleiben verwendbar, Fehlerwerte führen zu sicheren Voreinstellungen** (`settings-save-smoke`, Bilder in L3).

**Ein ungültiger Versuch, kein Befund:** der erste Lauf mit dem Fix (14:32) scheiterte schon im **Hauptmenü** (jedes Runter bewegte den Fokus zweimal): der Bildschirm war seit 14:31:38 **gesperrt** (`kscreenlocker_greet`), ein gesperrter Bildschirm drosselt das verschachtelte Spielfenster auf ein Bild pro Sekunde (bekannte Falle dieses Rechners). Die Läufe wurden danach von einem Wächter-Skript wiederholt, das einen Schritt nur bei wachem, entsperrtem Bildschirm startet. **Ein Fehler meiner Probe, kein Spielfehler:** das erste `settings-save-smoke` scheiterte an meinem Orakel (ein Regler außerhalb des Bereichs wird auf den Rand begrenzt, `steering_deadzone=99` → 0,4, nicht auf die Voreinstellung); das Spiel verhielt sich wie in `tests/settings_model.lua` seit jeher geprüft, die Probe wurde korrigiert.

### L4.2 Reine Tests (UNIT, plain Lua, 2026-11-16)

| Suite | Vorher → Nachher | Neu |
|---|---|---|
| `tests/settings_persistence.lua` | – → **1930** | Voreinstellungen jeder Option; **17 feindliche Werte** für jede Option, an drei Stellen gelesen (`schema.clean`, Behälter, Wurzel); fehlende Schlüssel und Gruppen; beschädigte Behälter und Belegungen; alter Stand (nur fünf Lautstärken) und teilweiser Stand mit ausgemusterten und unbekannten Schlüsseln; **Neustart über das echte `profile.save` / `profile.load`** mit jeder Option auf einem Nicht-Standardwert, zweimal geladen; Zurücksetzen; beschädigte Datei → Sicherungskopie (und geschützt); fehlschlagende Platte → sichtbar, Wahl gilt im Speicher; Stand einer neueren Version → geschützt; jede Option genau einmal erreichbar, jede Wählerstufe erreichbar |
| `tests/ui_focus.lua` | 174 → **179** | Aufnahme: die Wiederholung der Taste, die die Aufnahme beendet, ist keine neue Richtung (Tastatur und Pfeile); nach dem Loslassen navigiert dieselbe Taste wieder |
| `tests/ui_text_fit.lua` | 21055 → **21061** | die Zeile unter dem Kategorietitel passt in das Optionsfeld |
| `tests/settings_model.lua` | 65 → **66** | RACE INTRO nennt den nächsten Rennstart |
| geprüft, unverändert grün | | `ui_main_menu` 114, `pause_model` 71, `controls_model` 100, `credits_ui` 52, `ui_accessibility` 22, `ui_motion` 51, `ui_contrast` 58, `ui_layout` 159, `ui_kit` 185, `grid_tyre_input` 15, `grid_hold` 74, `lobby_router` 50, `display_mode` 35, `tests/test_validate_suite.py` 7 |

**Mutationsprüfung (UNIT):** die neuen Prüfungen schlagen an: ohne `navigation.observe` im Router rot (`ui_focus`: „the OS repeat of the key that ended the capture is not a new direction“); mit einem Schema, das Regler nicht begrenzt, rot (`audio.master survives hostile value -1`); mit einem Schema, das eine Kategorie nicht speichert, rot (`a partial save keeps what it has`).

### L4.3 Nicht ausgeführt / `NOT TESTED`

`./tools/validate`, `smoke`, `input-smoke`, `coop-smoke`, Semgrep (auf Anweisung); **REDUCED MOTION auf dem Einstellungsbildschirm in der Engine** (P16-02 ist **CODE** + `motion.travel`, das in `ui_motion` / `ui_accessibility` geprüft ist; der Versatz des Feldes wurde nicht gemessen); echte Controller-Hardware, PlayStation- / Switch-Layout (nur das virtuelle Xbox-Pad); Steam Deck; 2560×1600; Windows / macOS (V-SYNC / FRAME LIMIT sind nur auf Desktop-Systemen angeboten, geprüft ist Linux); Hörprobe der Lautstärken (Probes laufen mit `sound.device=null`, geprüft sind die Werte und `SHELL_VOLUME`); Release-Engine; Sichtprüfung durch den Auftraggeber.

## L5. Offene Risiken und Entscheidungen

1. **Keine Umgruppierung in eigene Kategorien KAMERA und HUD** (Entscheidung des Pakets, nicht des Auftraggebers): die Schiene hat sechs feste Plätze (`sections.rail`: y = 515 − 70·(i−1), BACK bei y = 99), zwei weitere Kategorien passen nicht ohne neues Layout, und die Probes navigieren positionsbasiert. Wer die Trennung will, braucht Layout, Probe-Anpassung und die Entscheidung, wohin DRIVER REACTIONS und RACE INTRO gehören. `OPEN`.
2. **Einstellbare Menü-Textgröße** gibt es weiter nicht (`NOT IMPLEMENTED`, O-02): die 18-Einheiten-Untergrenze bleibt die Lesbarkeitsgarantie; HUD SCALE deckt nur das Rennen ab.
3. **Kamerawackeln** existiert im Spiel nicht und wird nicht vorgetäuscht.
4. **Der Controller-Test zeigt ein nicht gemapptes HID als „Controller“**: auf dieser Maschine das Tastaturmodul des Laptops (`Framework Laptop 16 Keyboard Module - ISO System Control`, Status `NO CONTROLLER MAPPING`, sichtbar auf der Controls-Seite jeder Probe-Aufnahme). Das ist wahr (ein unbekanntes Gerät ist angeschlossen, A-04), liest sich aber für einen Spieler ohne Controller wie ein Fehler. Eine Anzeige „NO CONTROLLER“ plus Zeile „1 UNMAPPED INPUT DEVICE“ wäre ehrlicher; nicht geändert, weil es eine Entscheidung zur Gerätelogik von A-04 berührt. `OPEN`.
5. **Der Fix liegt im Router für alle Aufnahmen**: er gilt nur im Zustand `SETTINGS` bei offener Aufnahme; gehaltene Richtungstasten werden bis zum Loslassen ignoriert (wie bei Bildschirmwechseln). Eine Taste, die gehalten wird, während die Aufnahme endet, löst also nichts mehr aus; nach dem Loslassen navigiert sie normal.
6. **Das Fixture `racing.settings_save`** ist Entwicklungs-only (`racing.settings_probe=1` nötig) und schreibt nur, wenn noch keine Datei existiert; es berührt ein Wegwerf-Profil (`racing.preferences=<Name>`), nie das echte. Eine bewachte Zeile in `controller.script`.
7. **Engine-Beweise brauchen einen entsperrten Bildschirm** (siehe L4.1). Läufe auf einem gesperrten oder abgeschalteten Bildschirm sind kein Beleg.

**Genehmigungspflichtige Diffs: keine.** `game.project` (SHA-256 `ce8129984f02d4da…`), App-Manifest, `assets`, `game/content`, `game/worlds` und **jede Datei unter `game/core`** sind unverändert (`git diff e9e9c43 -- game.project game/core game/content game/worlds assets` ist leer); keine Migration, kein neuer Schlüssel, kein Eingriff in das Speicherformat.

## L6. Reproduzieren

```
./tools/defold settings-smoke                                   # 1280x720: sechs Kategorien, Tausch, Zurücksetzen, Neustart (Evidenz: build/evidence/settings/1280x720, Log build/evidence/shell/)
xvfb-run -a -s '-screen 0 1280x800x24'  python3 tools/validation/settings_probe.py build/engines/debug/combined/x86_64-linux/dmengine 1280x800
xvfb-run -a -s '-screen 0 1920x1080x24' python3 tools/validation/settings_probe.py build/engines/debug/combined/x86_64-linux/dmengine 1920x1080
./tools/defold settings-save-smoke                              # beschädigter / alter / teilweiser Spielstand + Neustart (Fälle: python3 tools/validation/settings_save_probe.py <engine> 1280x720 hostile,old)
./tools/defold settings-gamepad-smoke && ./tools/defold settings-hud-smoke
python3 tools/validation/settings_failures_probe.py <engine> 1280x720
for t in settings_persistence settings_model ui_focus ui_text_fit; do python3 tools/validation/run_lua.py tests/$t.lua; done
```
Auf diesem Rechner mit `PATH=$PWD/build/scratch/bin:$PATH` (der `xvfb-run`-Ersatz) und **nur bei entsperrtem Bildschirm**. Entwicklung: `racing.settings_probe=1 racing.settings_save=hostile|old|partial racing.preferences=<Wegwerfname>` (Fixture, schreibt nur, wenn die Datei fehlt), `racing.menu_reduced=1` (REDUCED MOTION im Probe-Profil).


# Teil M — Paket 17: Credits, Nebendialoge und die Reduktionsoptionen in den Oberflächen (Stand 2026-11-16)

Auftrag: alle im Sprint überarbeiteten Oberflächen barrierearm, robust und ohne Fokus-Sackgassen abrunden; Credits und die vorhandenen Nebendialoge an Designsystem, Controller-Back und responsives Layout angleichen, **ohne Inhalte zu erfinden**; die vorhandenen Reduktionsoptionen dort anwenden, wo sie fehlten. Die vollständige Matrix und der Reduktionsvertrag stehen in [05-accessibility.md](05-accessibility.md) Abschnitt 7, die offenen Punkte in [11-open-issues.md](11-open-issues.md) Teil S, der Rückbau in [12-rollback.md](12-rollback.md). Schutzregeln eingehalten: `game.project`, App-Manifeste, `game/core`, `game/content`, `game/worlds`, `assets`, Speicherformat, Fahrphysik, KI, Wetter, Reifen, Rewind-Backend und Musik sind unverändert (Abschnitt M6).

## M1. Befund vor der Änderung

Gemessen mit einem Quelltext-Census aller 22 UI-Verzeichnisse und einem Gegenbeweis je Verdacht (`tests/ui_calm.lua` mit aufzeichnendem `gui`-Ersatz; er ist ohne die Korrekturen rot). Die acht Befunde P17-01 … P17-08 stehen mit Messwerten in [05-accessibility.md](05-accessibility.md) 7.2; in Kurzform:

1. **Ein Pflichtblitz** im Eröffnungs-Intro (Vollbild, Alpha bis 0,65) und ein Lichtbalken-Durchlauf galten für alle, auch bei REDUCED STAGE FLASHES / REDUCED MOTION.
2. **Credits** glitt beim Abschnittswechsel 14 Einheiten, mit handgerechnetem Zeitwert statt `motion.seg` / `motion.travel`.
3. **16 Gleitwege** gingen an `motion.travel` vorbei; bei REDUCED MOTION blieb ein 80-ms-Gleiten.
4. **Schläge, Pulse und Wackeln** ohne `calm()`: Ergebnis-Wellenform und Pokalglanz (2,7 / 2,2 Hz), Banner-Balken, Fokus-Halo (Atmen und Gleiten), Hintergrund-Equalizer, Regler, Logoglühen, Minimap-Halo, Groove-Meter (Beat-Welle, 14-Hz-Wackeln, 2-Hz-Puls), Warn-Callout (2,5 Hz), Co-op-Lobby, Lade-Punkte.
5. **REDUCED BRIGHT EFFECTS** wirkte von allen Menüs nur auf Credits.
6. **Credits waren nicht robust:** eine nicht ladbare Lizenzdatei löste einen Lua-Fehler aus (der Bildschirm war dann nicht mehr bedienbar), fehlende Felder ebenso; die Listenzeile sagte `ENTER` zu einem Spieler mit Pad.
7. Das Wackeln der Streckenwahl war von Hand geschrieben und ignorierte REDUCED MOTION.
8. **Credits: die Fußnote stand auf der unteren Rahmenlinie** (zweite Zeile der Musik-Seite, einzige Zeile der Listenansicht). Gefunden beim Durchsehen der Aufnahmen; das Layoutaudit prüft Text nur gegen Text und war grün.

Gegenprobe der **unverändert guten** Dinge (nichts gefunden, nichts geändert): kein Pflichtinhalt hängt an Hover (`hover.lua` bewegt nur den Fokus; Wahl bleibt der Klick), jede Statusanzeige trägt ein Wort, alle Dialoge haben die sichere Wahl voreingestellt und Zurück als Abbruch, keine Zeitgrenze in einem Menü, kein Text unter 18 Einheiten, 0 Befunde im Layoutaudit (M5).

## M2. Credits

**Inhalt unverändert** (`game/content/credits.lua`: sechs Bereiche, zehn Drittanbieter-Einträge, 27 Lizenztexte; nichts hinzugefügt, nichts erfunden). Der Bildschirm gehört zur **Setup-Familie** (abgeschrägte Flächen mit Cyan/Magenta, wie Hauptmenü, Streckenwahl, Schwierigkeit und Assists); diese Familie und der Core-Stil (Einstellungen, Pause) teilen Tokens und Fokusmechanik und sind absichtlich nicht verschmolzen (C-05, [02-design-system.md](02-design-system.md) Teil A). Das war der Prüfmaßstab für „an das Designsystem angleichen": Credits **ist** bereits Teil des Systems; geändert wurde nur, was davon abwich.

| Kriterium | Befund | Ergebnis |
|---|---|---|
| Schrift ≥ 18 Einheiten, Layout 1280×800, 1280×720, 1920×1080 | 3 Läufe, 0 abgeschnitten, 0 am Rand, 0 Überlappungen, 0 zu klein; Knoten 191 | **PASS** (Engine, `layout-shots` Fall `credits`; kleinste Versalienhöhe 13,01 px, Kontrast ≥ 7,72:1) |
| Controller | LB / RB wechseln den Bereich, D-Pad scrollt, A öffnet, B geht **eine** Ebene zurück (Leser → Detail → Liste → Bereiche → Hauptmenü bzw. Einstellungen) | **PASS** (Engine, `menu-gamepad-smoke` auf dem Endstand: „credits bumpers and disconnect", echter Linux-Joystick-Treiber über ein virtuelles uinput-Xbox-Pad; keine echte Hardware) |
| Tastatur / Maus | Pfeile / WASD, Enter, Esc, Bild auf / ab, Mausrad im Leser und in der Liste, Klick auf jede Zeile, `BACK`-Knopf. Nichts hängt am Hover | **PASS** (Engine, `credits`-Probe von `shell-shots`: sechs Bereiche, alle zehn Einträge, alle Lizenzdateien, Rad, Klick, Zurück) |
| REDUCED MOTION | Der Inhalt glitt beim Wechsel **immer** (Quelltext: `(1-k)*14` ohne `motion.travel`; der Altstand wurde in der Engine nicht mit der Option gemessen). **Endstand in der Engine:** ohne Option 11,80 Einheiten im ersten Bild und 0,187 s, mit REDUCED MOTION **0,00 Einheiten**, Alpha 1,00 nach 0,097 s (P17-02) | **PASS** (Engine, `calm-smoke`) |
| Fehlende Lizenzdatei | vorher `error("Missing bundled license …")`; nachher sagt der Leser `THIS NOTICE FILE COULD NOT BE LOADED.`, nennt die Datei, und `Back` geht weiter (P17-07) | **PASS** (UNIT, 8 Prüfungen; ein Lauf in der Engine mit absichtlich fehlender Datei: `NOT TESTED`) |
| Fehlende Felder eines Eintrags | `NOT RECORDED` statt Fehler; ohne Dateien ist `READ LICENSE / NOTICES` gesperrt (bleibt fokussierbar, liefert keinen Befehl) | **PASS** (UNIT) |
| Fußnote gegen Rahmenlinie | **vorher** stand die Fußnote auf der Linie (Musik-Seite: zweite Zeile, Liste: die Zeile) und wurde durchgestrichen; **nachher** 138 / 108 (Zähler 134), Abstand zur Linie ≥ 4 Einheiten; die Werte stehen in `credits/layout.lua` (P17-08) | **PASS** (Bild vorher / nachher, 1280×800 und 1280×720; UNIT: 6 Prüfungen, `credits_ui` jetzt 58) |
| Hilfeleiste je Gerät | Tastatur / Pad / beide, drei Einträge (Bereiche), im Leser `SCROLL` / `PAGE` / `BACK` bzw. `NOTICE` | unverändert; die Zeile `UP / DOWN BROWSE ENTER DETAILS` in der Liste nannte `ENTER` auch für Pad-Spieler und sagt jetzt `SELECT AN ENTRY FOR ITS DETAILS` |

Bilder: `screenshots/package-17/credits-list-note-off-the-frame__1280x800__compare.jpg`, `credits-music-note-off-the-frame__1280x800__compare.jpg`, `credits-reader__1280x800__compare.jpg` (vorher / nachher), `credits-{list,music,reader}__1280x720__after.jpg`, `hud-wrongway-reduced-motion__1280x720__after.jpg` (HUD-Warnung mit REDUCED MOTION). Ein bekannter Rest: die Knöpfe `READ LICENSE / NOTICES` und `<` `>` am unteren Rand des Panels berühren die Rahmenlinie mit ihrer Unterkante (sie liegen darin, nichts wird durchgestrichen); die Zeile `LINES a - b / n` darüber lässt keinen Platz, sie höher zu setzen.

## M3. Nebendialoge: Bestandsaufnahme

Jeder vorhandene Dialog und jede Zusatzseite, mit Familie, Vorgabe, Zurück und Beleg. Keiner wurde neu gebaut; neu ist nur die Zeile „Beleg in Paket 17".

| Dialog / Seite | Code | Familie | Voreingestellt | Zurück (B / Esc) | Beleg |
|---|---|---|---|---|---|
| `QUIT RIFF RACERS?` | `main_menu/panels.lua`, `common/dialog.lua` | Core (einheitlich seit dem Folgeauftrag) | `STAY` | schließt, Fokus zurück auf QUIT | E·04 |
| Pause: `RETRY`, `TRACK SELECT`, `MAIN MENU` (+ Reconnect-Ausstieg `KEEP RACE`) | `pause/screen.lua`, `reconnect.lua`, `common/dialog.lua` | Core | `KEEP RACE` / `NO` | schließt, Fokus zurück auf die öffnende Zeile (Fokusmodell, Paket 02) | E·S2 (`menu-gamepad-smoke`), E·02 |
| Einstellungen: `RESET ALL`, Kategorie, Belegungen, Tausch (`SWAP BINDINGS?`), Aufnahme (`BIND …`), `RESTART FOR …?` | `settings/dialogs.lua`, `dialog_copy.lua` | Core (Karte mit Akzentkante und Kicker seit dem Folgeauftrag) | `KEEP …` / `LATER` / `CANCEL` | bricht ab (Aufnahme: Esc oder Pad-Start) | E·16 (`settings-smoke`, `settings-gamepad-smoke`) |
| `Replace saved progress?` (Meisterschaft) | `championship/setup.lua`, `common/dialog.lua` | Core (vorher Altbau-Look, C-05 erledigt) | `Keep It` | `champ_cancel` | E·08; Kontrast des Altbau-Looks 6,10:1 / 13,79:1 (vorher), der neue Look: Beschriftung dunkel auf Cyan (primär) und `action.danger` auf der Core-Fläche, Token-Werte ≥ 5,59:1 (`token-contrast-p17.txt`); Bild `screenshots/package-17/dialog-championship-replace__1280x720__after.jpg` |
| Speicherstatus `NOT SAVED` / `PROFILE PROTECTED` + `RETRY SAVE` | `settings/screen.lua`, `common/status.lua`, `common/banner.lua` | Core | – | – | E·16 (`settings-save-smoke`) |
| Riff Rewind: Angebot, Speicherfrage, Bibliothek, `DELETE` mit zweitem Tipp | `rewind/screen.lua` | Core | `SKIP` / erste Wahl | beendet bzw. kehrt zurück | E·14 |
| Credits + Lizenzleser | `credits/*` | Setup | Abschnitt 1 | eine Ebene zurück | **E** (M2) |
| Controls + Controller-Test | `controls/*` | Core (Pilot Paket 01) | – | zurück | E·01, E·S2 |
| Hilfeseite | `help` (Zustand `HELP`) | Core | `BACK` | zurück | **E** (Layout, 3 Größen) |
| Reconnect (`RECONNECT CONTROLLER`) | `reconnect.lua` | Core | – | öffnet die Ausstiegsfrage | C; E·S2 (Trennen / Neuverbinden im Menü) |

Gemeinsame Regeln, die in allen Zeilen gelten und **geprüft** sind: die sichere Wahl ist vorbelegt; Zurück bricht ab und ändert nichts; keine Zeitgrenze; der Text beginnt bei 18 Einheiten; das Veil hinter einem Dialog schluckt Eingaben (Fokus bleibt im Dialog); gedrückt gehaltene Richtungstasten springen nicht in die gefährliche Wahl (F-09, Paket 16).

## M4. Änderungen (Dateien)

| Gruppe | Dateien |
|---|---|
| Intro | `intro/{timeline,screen,genres}.lua` |
| Credits | `credits/{screen,content,layout}.lua`, `tests/credits_ui.lua` |
| Gleitwege über `motion.travel` | `results/{performance,field,panels,upnext,hero}.lua`, `coop/select.lua`, `championship/{finish,ceremony}.lua`, `pause/screen.lua`, `assists/screen.lua`, `race/intro.lua`, `title/screen.lua`, `intro/screen.lua` |
| Ruhige Pfade (`calm()`) | `results/{hero,banner}.lua`, `common/{controls,slider,widgets}.lua`, `common/setup/scene.lua`, `title/{screen,ambience}.lua`, `main_menu/{hud,ambience}.lua`, `coop/lobby.lua`, `race/screen.lua`, `hud/{w_groove,w_callouts,w_position,w_map,callouts}.lua`, `track_select/screen.lua` (Wackeln über `transition.shake`) |
| REDUCED BRIGHT EFFECTS in allen Menüs | `main_menu/ambience.lua`, `title/ambience.lua`, `credits/screen.lua` (Sonderfall entfernt) |
| Tests, Probe, Werkzeug | `tests/ui_calm.lua` (neu, das 116. Lua-Modul), `tests/test_ui_reduced_motion.py` (neu, 4 Tests), `tests/test_validate_suite.py` (Zählstand 116), `tools/validation/{lua_modules,calm_probe}.py`, `tools/defold` (`calm-smoke`) |
| Dokumentation, Belege | `docs/engineering/ui-ux-sprint-2/*`, `docs/settings.md`, `CHANGELOG.md`, `artifacts/accessibility/`, `screenshots/package-17/` |

Die Entwicklungs-Ausgaben `SHELL_INTRO_LIGHT` und `SHELL_CREDITS_SLIDE` erscheinen nur mit `racing.menu_probe=1`.

## M5. Tests und Nachweise

Alle Engine-Läufe: Radeon 890M, verschachteltes Xwayland unter Xvfb, **nur bei entsperrtem Bildschirm**; jeder Lauf stand unter einem Anzeigewächter (alle 2 s: kein `kscreenlocker_greet`, `card1-eDP-1/dpms` = On; Ergebnis aller Läufe: 0 schlechte Proben, siehe die Zahlen unten). Anzeigewert gültig = Lauf gültig.

| Lauf | Ergebnis | Aussage |
|---|---|---|
| `tests/ui_calm.lua` (neu, 2870 Prüfungen) | **PASS** (LuaJIT und `tools/validation/run_lua.py`); **ohne** die Korrekturen rot (`git stash push -- game`: `calm intro has no flash and no sweep at t=5.29`) | Intro, Ergebnis-Hero und -Banner (Wendepunkte des Verlaufs ≥ 3 ohne, **0** mit Option), Gleitwege (ohne Option > 5 Einheiten, mit Option **0**), Fokus-Halo, Equalizer, Falschweg-Warnung, REDUCED BRIGHT EFFECTS (Summe der Alphas × 0,5), Credits ohne Lizenzdatei |
| `tests/test_ui_reduced_motion.py` (neu, 4 Tests) | **PASS** | keine nackte Verschiebung im Quelltext; 21 animierte Module lesen die Optionen; kein handgeschriebenes Wackeln |
| bestehende UI-Module: `ui_accessibility` 22, `ui_contrast` 58, `credits_ui` 58 (+6), `ui_kit` 185, `ui_focus` 179, `ui_motion` (UI_THEME 438, UI_FEEDBACK 51), `ui_layout` 159, `ui_text_fit` 21061, `hud_ui` 1579, `hud_tactics` 162, `hud_detail` 23 | **PASS** | keine Regression |
| Python: `test_ui_reduced_motion`, `test_validate_suite` (Zählstand 116), `test_ui_layout_rules`, `test_ui_type_scale`, `test_credits_parse`, `test_ui_rendered_size` | **PASS** (34 Tests) | |
| `./tools/defold calm-smoke` (neu) | **PASS** (Endstand, Wächter 65 Proben, 0 schlechte): Intro ohne Option Blitz 0,631 / 17 Sweep-Bilder / Logo 1,385, **mit REDUCED MOTION 0,000 / 0 / 1,000**; Credits-Wechsel ohne Option 11,80 Einheiten (0,187 s), **mit Option 0,00 Einheiten** (0,097 s) | Engine-Beweis für P17-01 und P17-02. Ein erster Lauf scheiterte an einem **Messfehler der Probe** (der unsichtbare Logo-Knoten startet mit Skalierung 1,4 bei Alpha 0; behoben: nur sichtbare Bilder zählen), danach PASS im zweiten und im Endlauf; die Werte schwanken mit der Bildzeit (Blitz 0,631–0,665, Sweep 15–17 Bilder), mit der Option sind sie immer exakt 0 |
| `./tools/defold layout-shots` (17 Fälle × 3 Größen = 51 Läufe: Titel, Hauptmenü, Streckenwahl, Schwierigkeit, Assists, Einstellungen ×6, Credits, Hilfe, Dialog-Seite, Ergebnisse ×3) | **PASS**, 0 abgeschnitten, 0 am Rand, 0 Überlappungen, 0 zu klein, 0 zu niedriger Kontrast; kleinster Kontrast **5,39:1** (Hilfe), kleinste Versalienhöhe **11,66 px** (Titel, 1280-Breite), **17,48 px** bei 1920×1080 | `artifacts/accessibility/layout-p17.json` (Wächter 130 Proben, 0 schlechte) |
| `layout-shots --strict --cases credits,help` auf dem **Endstand** (nach der Fußnoten-Korrektur), 1280×800, 1280×720, 1920×1080 | **PASS** (6 Läufe, `--strict`) | Credits: Kontrast ≥ 7,72:1 |
| `layout-shots` mit **REDUCED MOTION** (`racing.menu_reduced=1`): 15 HUD-Kontexte bei 1280×720 (`hud_race`, `hud_callouts` ×7, `hud_wrongway`, `hud_s120_callouts` ×3, `hud_pit`, `hud_core_long_s120`) | **PASS**: 0 Engine-Fehler, 0 abgeschnitten, 0 am Rand, 0 Überlappungen; Falschweg-Warnung im Bild gut lesbar | die geänderten HUD-Pfade laufen in der Engine; `contrast_min` über dem 3D-Bild (3,06–5,94:1) ist dort **kein Beleg** (S-13) |
| `./tools/defold shell-shots --cases credits`, 1280×800 und 1280×720, vorher und nachher | **PASS**, 191 Knoten (unverändert) | sechs Bereiche, zehn Einträge, alle Lizenzdateien, Tastatur, Maus, Rad, Zurück |
| `./tools/defold menu-gamepad-smoke` | **PASS** (Wächter 71 Proben) | Credits-Bumper, Pause, Rückfragen, Trennen |
| `./tools/defold settings-gamepad-smoke` | **PASS** (281 Knoten; Wächter 65 Proben) | Trennen / Neuverbinden, Geräte-Hinweise, Maus und Rad |
| `./tools/defold focus-gamepad-smoke` | **PASS**, 39 Fälle, 0 fehlgeschlagen (Wächter 147 Proben) | Fokusmodell |
| `./tools/validate`, `smoke`, `input-smoke`, `coop-smoke`, Semgrep | **NOT TESTED** (Anweisung des Auftraggebers: keine vollständige Validierung) | |

Reproduktion (entsperrter Bildschirm, `PATH` mit dem `xvfb-run`-Ersatz des Repositories wie in den Paketen davor):

```sh
for t in ui_calm ui_accessibility ui_contrast credits_ui ui_kit ui_focus ui_motion hud_ui hud_tactics hud_detail; do python3 tools/validation/run_lua.py tests/$t.lua; done
python3 -m unittest tests.test_ui_reduced_motion tests.test_validate_suite tests.test_ui_layout_rules tests.test_ui_type_scale tests.test_credits_parse tests.test_ui_rendered_size
./tools/defold calm-smoke
./tools/defold layout-shots --sizes 1280x800,1280x720,1920x1080 --cases title,main_menu,track_select,difficulty,assists,settings_all,credits,help,dialog,results
RIFF_EXTRA_CONFIG=--config=racing.menu_reduced=1 ./tools/defold layout-shots --sizes 1280x720 --cases hud_race,hud_callouts,hud_wrongway,hud_s120_callouts,hud_pit,hud_core_long_s120
./tools/defold menu-gamepad-smoke && ./tools/defold settings-gamepad-smoke && ./tools/defold focus-gamepad-smoke
./tools/defold shell-shots --sizes 1280x800,1280x720 --cases credits
```

Belege: `artifacts/accessibility/` (`token-contrast-p17.txt`, `layout-p17.json`, `calm-smoke.log`, `controller/*.log`), `screenshots/package-17/`.

## M6. Risiken und Grenzen

* **Freigaben:** keine nötig. `git diff d2478fe afb7e07 -- game.project game/core game/content game/worlds assets` ist leer (Pakete 17 selbst). Der Folgeauftrag (unten, M7) hat im Auftrag des Auftraggebers **zwei Beschreibungstexte** in `game/core/preferences/schema.lua` geändert (nur Text; kein Schlüssel, Wertebereich, Format, keine Migration); `game.project`, `game/content`, `game/worlds` und `assets` blieben unberührt.
* **Optisch verändert, wenn eine Option an ist:** ein ruhiger Pfad zeigt einen festen Wert statt des Pulses (der Wert ist die Mitte des bisherigen Verlaufs, bei der Falschweg-Warnung der **hellste**, damit sie nicht gedimmt erscheint). **Ohne Option** ist alles formelgleich geblieben, ausgenommen das Streckenwahl-Wackeln (quadratisches statt lineares Abklingen, gleiche Dauer und Amplitude) und die Zeile `SELECT AN ENTRY FOR ITS DETAILS` in der Credits-Liste.
* **REDUCED BRIGHT EFFECTS** halbiert jetzt das Menülicht auf allen Bildschirmen, die es zeichnen; die Beschreibung der Option nennt es seit dem Folgeauftrag (M7).
* Zwei Dialoglooks (C-05) und der Disabled-Kontrast (C-04): im Folgeauftrag behoben (M7).
* `calm()` liest zweimal pro Aufruf die Einstellung; der Aufruf steht in Pulsschleifen des HUD **einmal je Bild und Widget** (`still`), nicht je Balken. Eine Messung der HUD-Kosten wurde nicht gemacht: `NOT TESTED` (der Aufruf ist eine Tabellensuche).
* Nicht in der Engine geprüft: ein Lauf mit absichtlich fehlender Lizenzdatei, REDUCED MOTION an den übrigen Bildschirmen (Matrix 7.3), echte Controller-Hardware.

## M7. Folgeauftrag „fix das" (2026-11-16): die offenen Punkte S-04, S-12, C-04, C-05 und die Menü-Textgröße

Auftrag des Auftraggebers: die fünf Punkte, die der Abschlussbericht von Paket 17 als offen nannte, beheben. Ergebnis je Punkt (Messwerte und Dateien in [05-accessibility.md](05-accessibility.md) 7.1, 7.2 und 7.5):

| Punkt | Ergebnis | Eingriff |
|---|---|---|
| **S-12** getrennte Optionen | **erledigt** | `common/calm.lua` (`flashes()`, `motion()`, `calm()`), zehn Stellen von `calm()` auf `calm.flashes()` umgestellt (reine Helligkeit: Fokus-Halo, Regler, Co-op-Glühen, Minimap-Halo, Groove-Schimmer und -Puls, Warn-Callout, Titel- und Menü-Glühen, Intro-Blitz und -Glühen, Pokalglanz), `intro/timeline.lua` (Blitz nur bei `flashes`, Sweep bei einer von beiden), Entwicklungsschalter `racing.menu_reduced=1/2/3` (`app/campaign_probe.lua`). **Kein Schema-Eingriff.** Engine-Beweis in vier Modi (`calm-smoke`) |
| **S-04** Optionstexte | **erledigt** | zwei Beschreibungen (REDUCED STAGE FLASHES, REDUCED BRIGHT EFFECTS) in `game/core/preferences/schema.lua`, **nur Text** (Schlüssel, Wertebereiche, Voreinstellungen, Format und Migration unverändert) |
| **C-04** Disabled-Kontrast | **erledigt** | ein Token (`common/tokens.lua`): 3,79 → 4,70:1; Wertpin und Untergrenze in `tests/ui_kit.lua` auf 4,5:1, `tests/ui_contrast.lua` +2 |
| **C-05** zwei Dialoglooks | **erledigt** | `common/dialog.lua`: der Altbau-Zweig ist weg, ein Pfad für alle; `settings/dialogs.lua` + `dialog_copy.lua`: dieselbe Karte mit Akzentkante und Kicker; `tests/settings_model.lua` +6 |
| **O-02 / S-09** Menü-Textgröße | **nicht gebaut** (begründet) | siehe 05 Abschnitt 7.4: feste Koordinatenlayouts, neuer Schlüssel, 17 Oberflächen neu zu setzen und 51 Läufe neu zu messen; ein Feature, kein begrenzter Fehler. Eine ehrliche Teillösung (nur einzelne Texte größer) würde Menüs ungleich machen und ist nicht als Lösung ausgegeben |

Geänderte Dateien: `game/core/preferences/schema.lua` (Text), `game/app/campaign_probe.lua` (Entwicklungsschalter), `game/ui/common/{calm,dialog,tokens,controls,slider}.lua`, `game/ui/{intro,title,main_menu,coop,results,hud,settings}/*`, `tests/{ui_calm,ui_kit,ui_contrast,settings_model}.lua`, `tools/validation/calm_probe.py`, Dokumentation.

Tests: `ui_calm` 544 Prüfungen (auf dem Stand davor rot), `ui_kit` 185, `ui_contrast` 60, `settings_model` 72, `settings_persistence` 1930, `ui_text_fit` 21061, `credits_ui` 58, `ui_focus` 179, `ui_layout` 159, `hud_ui` 1579, `hud_tactics` 162, `hud_detail` 23, `championship_hub` 265, `pause_model` 71, dazu 34 Python-Tests: alle PASS (Lua-Runner des Projekts). **Engine:** `calm-smoke` in vier Modi PASS (Anzeigewächter 82 Proben, 0 schlechte; Werte in 05 P17-09). **Engine für C-05, C-04 und S-04 (Bildschirm entsperrt, Wächter 83 / 82 / 125 Proben, 0 schlechte):** `championship-overview-smoke --cases confirm-damaged,confirm-roster,pad-roster` (1280×720) **16 Prüfungen, 0 Fehlschläge** (die Meisterschafts-Frage mit dem neuen Look: Enter, Esc, `Start New`, nur Pad); `settings-smoke` PASS, 270 Knoten, alle Dialogarten im Bild, Beschreibungen höchstens 7 Zeilen (Kapazität des Panels); `shell-shots --cases pause` PASS bei 1280×800 und 1280×720; `focus-gamepad-smoke` **39 Fälle, 0 fehlgeschlagen**; `layout-shots --strict`, 17 Fälle × 3 Größen = 51 Läufe: **0 Befunde**, kleinster Kontrast 5,39:1. Logs: `artifacts/accessibility/followup/`, `layout-p17-followup.json`; Bilder: `screenshots/package-17/dialog-*`. Bewusst offen: der Lauf der Einstellungen-Dialoge bei 1280×800 und 1920×1080 (`settings-smoke` lief nur bei 1280×720; die Karte steht in Leinwandkoordinaten und ist von der Fenstergröße unabhängig: `NOT TESTED`).
