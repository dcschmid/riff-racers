# 01 — UI-Audit (Umsetzungspaket 00: Repository-Audit und belastbare UI-Baseline)

Stand: 2026-11-12/13. Baseline-Commit: **`main @ 9c41263`** (Arbeitsbranch `ui-ux-sprint-2-package-00-baseline`, bis auf Dokumentation identisch). Dieses Paket ändert **keinen** Spiel-, UI-, Daten- oder
Projektcode (siehe [11-open-issues.md](11-open-issues.md) Abschnitt „Freigaben"). Die Kapitel unten beschreiben den **Ist-Zustand vor jeder weiteren UI-Änderung**.

Gleichzeitig ersetzt dieses Dokument die Sprint-2-Fassung (Stand `406a0d0`). Deren Befundtabelle A-01 … A-09 ist als [Anhang A](#anhang-a-historische-befunde-aus-sprint-2-stand-406a0d0) erhalten.

## 0. Was „Baseline" hier heißt, und was die Angaben wert sind

* **Baseline-Definition.** Die Sprint-2-/2b-Dokumente liegen schon auf `main` (`65bdcd0`, `76650ae`, `9c41263`). Eine Vorher-Baseline „vor der ersten UI-Änderung" gibt es deshalb nicht mehr; die Zeit vor Sprint 2
  ist `406a0d0`. Seitdem haben 25 Dateien unter `game/` und `native/` ihren Inhalt geändert (Ergebnisse, Settings, Weltauswahl, Hauptmenü-Panels, HUD-Detail, Display/WM-Fullscreen, Input-Router,
  `controller.script`, Tokens). `git diff 406a0d0 HEAD` über die Spiellogik-Pfade (`core/ai`, `kart`, `pit`, `weather`, `championship`, `rewind`, `audio`, `race`, `racers`, `scoring`, `progression`,
  `worlds`, `content`, `assets`) ist leer. **Die Baseline dieses Pakets ist `main @ 9c41263`**; alle Messungen und Bilder gelten für diesen Stand (Engine-Build `0.1.0-dev-9c41263`, `dirty=false`).
* **Beleg-Klassen** (jede Aussage trägt eine):
  * **CODE** – aus dem Quelltext belegt (`Datei:Zeile`), nicht ausgeführt. Drei Rohinventare (Shell, HUD/Sonderzustände, Daten/Konflikte) liegen unter [`artifacts/`](artifacts/);
    ihre Kernaussagen wurden von Hand gegengeprüft (Abschnitt 2).
  * **RAN** – eine Probe oder Messung wurde in diesem Paket tatsächlich ausgeführt; Ergebnis, Datum und Größe stehen dabei. `RAN-PASS` / `RAN-FAIL`.
  * **NOT TESTED** – weder ausgeführt noch bebildert; kein Wert wird behauptet.
  * **BLOCKED** – nicht ausführbar (Grund steht dabei). **NOT IMPLEMENTED** – existiert im Spiel nicht und wird nicht nachgebaut.
* **Umgebung der RAN-Läufe** (Details in [10-performance.md](10-performance.md)): Fedora 44, Radeon 890M (Vulkan, iGPU), verschachteltes Xwayland (privates Display, auf dem KDE-Desktop sichtbar), **eine Engine
  zur Zeit**, vsync an, `racing.preferences=<Name>` isoliert die Speicherstände. Die Shot-Probes laufen mit `./tools/defold <name>-shots` (DEBUG-Engine, `racing.menu_probe=1`); gemessen wurde auf einem Rechner
  mit anderen Prozessen (`loadavg` steht in 10).
* Keine Steam-Deck-Voreinstellung, kein Controller-Hardwaretest: Gamepad-Pfade sind nur über die virtuellen Pads der Probes geprüft.

## 1. Befund vor Änderung (Kurzfassung)

1. **27 echte `state.current`-Werte** + 3 reservierte, nie betretene (`DRIVER_SELECT`, `KART_SELECT`, `TIME_TRIAL`), 57 Tabellenzeilen inklusive Unterstufen/Seiten, 116 Kanten E01 … E116
   ([03-navigation-flow.md](03-navigation-flow.md)). Jede Seite hat einen Aufrufer außer `BOOT`.
2. **Renn-HUD:** 28 Modulen, 14 Widgets, 9 Ankergruppen (die Doku sagt 7), 534 Knoten + Wurzel = **535 `HUD_NODES`** von `max_nodes: 1024`; die Minimap allein sind 270. **RAN**: `hud-shots` meldet 535 in allen drei Größen.
3. **Die Probe-Suite ist nur eingeschränkt belastbar.** Im ersten Durchgang (ohne Anzeigewache) schlugen von 11 Läufen 5 fehl; die Ursache für den größten Teil war ein **ausgeschalteter oder gesperrter Bildschirm** (KWin gibt den verschachtelten Fenstern dann nur 1 Bild/s, Abschnitt 10.1 und
   [10-performance.md](10-performance.md) A2). Unter gültiger Anzeige blieben **drei reproduzierbare Fehlschläge, alle Probe-Defekte und kein Spielfehler**: `coop-shots` (feste Controller-Namen, Host-Gamepad), `show-review` (Warte-Reihenfolge im Fall `missing-ceremony`) und `settings-hud-smoke`
   (veraltete Grenze 256 statt 1024); sie sind auf Zuruf des Benutzers in einem eigenen Commit behoben (Abschnitt 10.3). Dazu zwei weiterhin wirkungslose Prüfungen (R-03).
4. **Ein ungesicherter Pfad zum Verlust eines Rennergebnisses ist zur Laufzeit bestätigt (R-01, P0, RAN):** Esc 0,31 s nach dem Zieleinlauf (`RACE_FINISH`) führt ohne Dialog ins Hauptmenü, das Ergebnis wird **nicht** gespeichert (Neustart auf demselben Profil: 0 Fans, kein Bestwert); der Kontrolllauf ohne Esc speichert 692 Fans und einen Eintrag. Je ein Lauf je Variante; die Breite des Zeitfensters ist nicht gemessen.
5. **Barrierefreiheit im Rennen:** das HUD liest `reduced_flashing` nie, vier Dauer-Animationen ignorieren REDUCED MOTION (R-04, CODE).
6. **Zwei Shell-Texte liegen unter dem 18-Einheiten-Boden** (`title/hud.lua:19` mit 16, `main_menu/hud.lua:15` mit 17); der statische Test erfasst sie nicht (R-05, CODE).
7. **Maus:** kein Hover irgendwo; ein Klick auf eine Schwierigkeitsstufe wählt nur aus; Klick überspringt das Renn-Intro nicht; Lobby und Reconnect ignorieren die Maus (R-06, CODE).
8. **Daten-Rückverfolgung ist vollständig:** 12 Fahrer (`racers.json`), 5 Metal-World-Strecken (`tracks.json`), 5 Schwierigkeiten (`difficulties.json`) mit allen Lesestellen in Abschnitt 8.
9. **Spiellogik, Speicherformat, `game.project`, App-Manifeste:** unverändert gegenüber `406a0d0`; `game.project`-Hash und Diff-Basis stehen in [11-open-issues.md](11-open-issues.md).

## 2. Gegenprüfung der Kernaussagen (von Hand am Code, 2026-11-12)

Die drei Rohinventare wurden durch Code-Lesen erzeugt; folgende Aussagen wurden unabhängig davon am Quelltext nachgeprüft. Treffer = die Zeile steht im Repository so da.

| # | Aussage | Beleg | Ergebnis |
|---|---|---|---|
| 1 | 12 Fahrer, ein Datensatz | `game/content/racers.json` `drivers` = 12 Schlüssel (Skript gezählt); `racers.lua` generiert | bestätigt |
| 2 | 5 Strecken, Anzeigenamen weichen für #3/#4 ab | `tracks.json`: `cathedral_of_ash` → „Cathedral Circuit", `machine_reign` → „Thunderforge" (Skript gelistet) | bestätigt |
| 3 | 5 Schwierigkeiten mit 3/5/7/9/11 Runden | `foundation/difficulties.json`: warm_up 3, opening_act 5, headliner 7, encore 9, legendary_set 11 (Skript gelistet) | bestätigt |
| 4 | Knotenbudget-Assertion in `menu_probe.py` wirkungslos | Zeile 138 filtert `line.startswith('SHELL_NODES')`; Engine-Zeilen beginnen mit `DEBUG:SCRIPT:` → `all(...)` über leere Menge ist `True` | bestätigt |
| 5 | `settings_hud_probe.py` prüft veraltet `<=256` | Zeile 70: `assert combined and max(combined)<=256`; HUD hat 535 (RAN) | bestätigt (RAN: `settings-hud-smoke` scheiterte mit `[580]`; Abschnitt 10.3) |
| 6 | `RACE_FINISH` + Back → `main_menu` ohne Wache | `game/ui/race/screen.lua`: `elseif name=="back" then view.send(... or "main_menu")`; für `RACE_FINISH` greift weder `RACE_INTRO` noch `RACE_LOADING` | bestätigt als Code **und zur Laufzeit** (RAN, Abschnitt 10 / R-01) |
| 7 | Klick auf Schwierigkeit startet nicht | `game/ui/difficulty/screen.lua:74`: `if action and action.x then select(self,self.focus) else setup.leave(self,"launch_race")` | bestätigt |
| 8 | HUD liest `reduced_flashing` nicht | `grep reduced_flashing game/ui/hud*` ohne Treffer | bestätigt |
| 9 | Texte < 18 am Titel/Hauptmenü | `title/hud.lua:19` `16/56`; `main_menu/hud.lua:15` `17/56` | bestätigt |
| 10 | Race-Intro-Standard ist „ALWAYS SHOW" | `core/preferences/schema.lua:28` (Text: „ALWAYS SHOW plays the opening cinematic at every race start") | bestätigt |

## 3. Screen-Inventar (Shell, Menüs, Ergebnisse)

Spalten: **Pfad** (View-Modul unter `game/ui/`), **Zweck**, **Aufrufer → Ziele** (Kanten-IDs der [Matrix](03-navigation-flow.md)), **Eingabe** (K Tastatur, P Controller, M Maus; „Back" = Esc/B), **Status**.
Status = Beleg-Klasse + was in diesem Paket tatsächlich lief. Die ausführliche Zeile je Screen (Fokus, Text, Layout, Abhängigkeiten) steht in
[`artifacts/inventory-shell-9c41263.md`](artifacts/inventory-shell-9c41263.md) Abschnitt A (A01 … A57).

| Screen / Stufe | Pfad | Zweck | Aufrufer → Ziele | Eingabe-Besonderheit | Status |
|---|---|---|---|---|---|
| `BOOT` | `app/state.lua`, `controller.script` | Startwert, keine GUI | → INTRO / TITLE (E01–E04) | – | CODE |
| `INTRO` | `intro/*` | 7,8 s Markenintro (erster Start, „Replay Intro") | BOOT, SETTINGS → TITLE / SETTINGS (E05–E07) | jede Eingabe überspringt | CODE; RAN `title-shots` 3 Größen PASS (Intro-Zwischenbilder teils `SKIPPED late`, siehe 09) |
| `TITLE` | `title/*` | Logo, „PRESS ANY KEY / BUTTON" | INTRO, MAIN_MENU → MAIN_MENU (E08, E09) | Text 16 Einh. (R-05) | CODE; RAN `title-shots` PASS |
| `MAIN_MENU` | `main_menu/*` | Hub, 7 feste Einträge (+ CONTINUE CHAMPIONSHIP bei laufender Serie) | TITLE, Back-Pfade → Rennen/Meisterschaft/Karriere/Co-op/Settings/Credits/QUIT (E10–E17) | 230 ms Leave-Animation; QUIT ohne Bestätigung (R-09); „ON THE GRID" 17 Einh. | CODE; RAN `menu-shots` PASS 1280×800/1280×720/1920×1080 (Knoten 95) |
| `TRACK_SELECT` Stufe `world` | `track_select/{screen,world,rail}` | Weltfortschritt (1 Welt: Metal) | CHANGE WORLD, Ergebnisse → Stufe track (E19–E22) | Back → Hauptmenü/Co-op-Select, **nicht** zurück zur Stufe (R-21) | CODE; RAN `select-shots` siehe Abschnitt 10 |
| `TRACK_SELECT` Stufe `track` | `track_select/track,rail` | Streckenschiene + RACE SETUP | Hauptmenü, Ergebnisse, Rewind → DIFFICULTY, SAVED HIGHLIGHTS (E18, E23) | links/rechts wechselt Strecke; gesperrt: Button „LOCKED" fokussierbar | CODE; RAN `select-shots` siehe Abschnitt 10 |
| `DIFFICULTY` | `difficulty/*` | 5 Stufen wählen + starten | TRACK_SELECT, Ergebnisse, Co-op → RACE_LOADING / ASSISTS (E24–E28) | links/rechts wählt und **speichert sofort**; Enter/A auf Stufe startet; Klick wählt nur (R-06) | CODE; RAN `setup-shots` PASS 3 Größen (Knoten 128) |
| `ASSISTS` | `assists/*` | zwei Assist-Schalter | DIFFICULTY, SETTINGS (E29, E30) | links/rechts/Bestätigen schaltet | CODE; RAN `setup-shots` PASS |
| `RACE_LOADING` | `race/screen.lua` (Altbau-Ansicht) | Ladeanzeige | flow → RACE_INTRO / TRACK_SELECT (E31–E33) | nach 20 s Zeile „Loading is taking longer…" | CODE; **keine Bildabdeckung** (R-11) |
| `RACE_INTRO` | `race/intro.lua`, `core/race/intro.lua` | 7,8 s Streckenvorstellung | → RACE (E34–E36) | **nur Enter/A/Start/Esc/B** überspringen; Klick und andere Tasten nicht (R-08) | CODE; RAN `hud-shots` (`live-intro-covered`) |
| `RACE` | `hud.gui` + `ui/hud/*` | Fahren; HUD | → PAUSE, RECONNECT, RACE_FINISH, Neustart (E37–E41) | Esc/Enter/Start pausiert; R startet sofort neu | CODE; RAN `hud-shots` PASS 3 Größen (535 Knoten) |
| `RACE_FINISH` | `race/screen.lua` | 1,9 s Auslaufen; HUD-Zielkarte (solo) | → RESULTS (E42); Back → MAIN_MENU (E43) | **Back unbewacht** (R-01, Ergebnisverlust RAN) | CODE; RAN `finish_back_probe` hazard/control (Abschnitt 10) |
| `RESULTS` Warteraum `standings` | `results/screen.lua` | Live-Wertung bis zur Klassifizierung (≤ 20 s) | → nächste Seite (E44) | Back wirkt erst bei `results_final` | CODE |
| `RESULTS` solo `podium` / `results` / `performance` / `next` | `championship/finish*`, `results/{reveal,hero,panels,field,performance,upnext}` | 3D-Podium, Ergebnis mit WIN MARGIN/GAP, Wertung, „Was kommt" | → RACE_LOADING / DIFFICULTY / TRACK_SELECT / MAIN_MENU (E58–E65) | Reveal 3,4 s: erste Bestätigung überspringt; Hinweis „Y / TAB FULL RESULTS" ist tot (R-07) | CODE; RAN `results-shots` 1280×800 PASS (Fälle gold, silver, bronze, fail12, last12, grid5, upgrade, gold_replay, world, perfect, full, Podium, Persist, Speicherfehler-Hinweis, Pad-Back); `gold` 1280×720 und 1920×1080 PASS (Abschnitt 10.2) |
| `RESULTS` Meisterschaft (Finish, `results`, `performance`) | `championship/finish*`, `results/*` | Podium + NEXT RACE / FINALE | → RACE_LOADING, STANDINGS, CEREMONY (E66–E68) | Back überspringt/schließt Tabelle, verlässt nie | CODE; RAN `show-review` Fälle `results`, `standings`, `ceremony` 1280×800 PASS (nach Probe-Fix), weitere Größen Abschnitt 10.2 |
| `RESULTS` Co-op `performance` / `rewards` / `actions` | `coop/results.lua`, `results/screen.lua` | Team-Ergebnis, Challenges, Aktionen | → RACE_LOADING / COOP_LOBBY (E69) | Back = Bestätigen des fokussierten Knopfs | CODE |
| `REWIND_OFFER` | `rewind/screen.lua` | Highlights ansehen? | RESULTS → REWIND_PLAY / RESULTS (E45–E47) | – | CODE; ältere Logs desselben Tages vorhanden, in diesem Paket nicht ausgeführt: `NOT TESTED` |
| `REWIND_PLAY` | `rewind/screen.lua` | Wiedergabe mit Letterbox | → REWIND_SAVE / TRACK_SELECT / PAUSE (E48–E50) | **nur `pad_start` pausiert**, Enter überspringt (R-20) | CODE; `NOT TESTED` |
| `REWIND_SAVE` | `rewind/screen.lua` | Speichern/Verwerfen | → RESULTS / REWIND_LIBRARY (E53–E55) | Standardfokus = **DISCARD** (sicher) | CODE; `NOT TESTED` |
| `REWIND_LIBRARY` | `rewind/screen.lua` | gespeicherte Highlights | → RACE_LOADING / zurück (E56, E57) | **DELETE ohne Bestätigung** (R-09) | CODE; `NOT TESTED` |
| `PAUSE` (+ Bestätigungsdialog, Replay-Variante) | `pause/*`, `rewind/pause.lua`, `common/dialog.lua` | 6 Einträge; RETRY/TRACK SELECT/MAIN MENU mit NO als Standard | RACE, REWIND_PLAY, Fokusverlust → RACE / SETTINGS / HELP / … (E70–E78) | nur das Gerät des Pausierenden steuert | CODE; RAN `shell-shots` Fall `pause` PASS in 1280×800 / 1280×720 / 1920×1080 (Knoten 270 max) |
| `HELP` (Controls) | `controls/*` | Tasten-/Controller-Tabelle | PAUSE → PAUSE (E74, E75) | nur Back-Knopf | CODE; RAN `shell-shots` (Pause → Controls, Bild `pause-controls-keyboard`) PASS in allen drei Größen (1280×720 im 2. Versuch) |
| `RECONNECT` (+ Exit-Dialog) | `reconnect.lua`, `input_router.lua` | Controller verloren | RACE/PAUSE → … (E79–E81) | Router-gesteuert, Maus ignoriert | CODE; `coop-smoke` in diesem Paket nicht ausgeführt: `NOT TESTED` |
| `SETTINGS` (AUDIO, CONTROLS ×3 Reiter, GRAPHICS, GAMEPLAY, ACCESSIBILITY mit HUD DETAIL, CREDITS-Kategorie) + 6 Dialogarten | `settings/*`, `core/preferences/*` | Einstellungen; 7 Sichtzeilen | MAIN_MENU, PAUSE → zurück, ASSISTS, CREDITS, INTRO (E15, E30, E72/E73, E112, E113, E115) | Tab/PgUp/PgDn/LB/RB = Kategorie; Mausrad im Optionskasten; **kein Ziehen** | CODE; RAN `shell-shots` Fall `settings` PASS in allen drei Größen (270 max), `setup-shots` Fall `settings` PASS |
| `CREDITS` (Sektionen, Liste, Detail, Lizenzleser) | `credits/*` | 6 Sektionen, 10 Drittanbieter-Einträge | MAIN_MENU, SETTINGS → zurück | Mausrad nur im Leser/Liste | CODE; RAN `shell-shots` Fall `credits` 1280×800 PASS („six sections, ten entries, all legal resources", 191 Knoten) |
| `CAREER` (Übersicht, Welt, Trophäenraum) | `career/*` | Rekordkarten, Karriere-Punkte, Trophäen | MAIN_MENU, Meisterschaft → … (E13, E101, E105–E110) | – | CODE; RAN `show-review` Fall `career` 1280×800 PASS (nach Probe-Fix), weitere Größen Abschnitt 10.2 |
| `CHAMPIONSHIP_SETUP` (Hub, `driver`, `world`, `confirm`, keine Welt) | `championship/{setup,hub,driver_select,world_cards}` | Serien-Hub, 4×3 Fahrerwahl mit 3D-Vorschau | MAIN_MENU → RACE_LOADING / STANDINGS / CEREMONY (E12, E88–E98) | Tab/LB/RB fokussieren nur die Hauptaktion (R-07) | CODE; RAN `show-review` Fälle `selection`, `world`, `standings`, `ceremony`, `trophy`, `ai-ceremony`, `missing-ceremony` 1280×800 PASS (nach Probe-Fix), weitere Größen Abschnitt 10.2 |
| `CHAMPIONSHIP_STANDINGS` | `championship/standings.lua` | Tabelle, nächste Etappe | → RACE_LOADING / CEREMONY / CAREER (E96, E99–E102, E111) | – | CODE; `show-review` Fall `standings` 1280×800 PASS |
| `CHAMPIONSHIP_CEREMONY` | `championship/ceremony*.lua` | Finale (Reveal, 3 Plaketten, Tabelle) | → Hub / CAREER (E97, E100, E103, E104) | Hinweis „Y / TAB FULL STANDINGS" tot (R-07); `champ_classification` hat keinen Sender | CODE; `show-review` Fälle `ceremony`, `ai-ceremony`, `trophy` 1280×800 PASS |
| `COOP_LOBBY` | `coop/{screen,lobby,card}` | Geräte beitreten, bereit | MAIN_MENU, Co-op → COOP_SELECT (E82, E83) | Router verarbeitet rohe Gerätetasten; **Maus ignoriert** (R-06) | CODE; RAN `coop-shots` 3 Größen FAIL (Host-Gamepad, Probe-Defekt), nach Probe-Fix 1280×800 PASS (Abschnitt 10.2/10.3) |
| `COOP_SELECT` | `coop/select.lua` | Einzelrennen / Tour / Fortsetzen / Lobby | → TRACK_SELECT / DIFFICULTY / RACE_LOADING / COOP_LOBBY (E84–E87) | Back → Lobby | CODE |
| `DRIVER_SELECT`, `KART_SELECT`, `TIME_TRIAL` | – | reserviert (`M.future`, `flow.lua:9`) | kein Aufrufer | – | **NOT IMPLEMENTED** (als Zustandsname vorhanden, nie betreten) |

**Nicht vorhanden und bewusst nicht erfunden:** eigene Fahrerwahl für Quick Race (`NOT IMPLEMENTED`, Entscheidung aus [ui-rework-2-0.md](../../ui-rework-2-0.md)), Zeitfahren (`NOT IMPLEMENTED`), Wunschlisten-Hinweis
und Vorschau kommender Welten (`BLOCKED`: keine verifizierte Store-Adresse / keine freigegebene Weltenliste im Repository, wie im Sprint-2-Audit; in diesem Paket nicht erneut geprüft außer durch
`grep`-freie Sichtung: unverändert).

## 4. Renn-HUD (Widgets, Optionen, Knoten)

Vollständige Tabelle mit `Datei:Zeile`, Sichtbarkeitsbedingung und Datenquelle: [`artifacts/inventory-hud-special-9c41263.md`](artifacts/inventory-hud-special-9c41263.md) Abschnitt 1. Kurzform:

| Gruppe | Widget (Datei `ui/hud/`) | Zeigt | Knoten (CODE, Summe stimmt mit RAN 535 überein) |
|---|---|---|---:|
| alle | 9 Ankergruppen, 4 Schattenpools | – | 13 |
| TL | `w_position`, `w_rivals`, `w_debug` (nur F1 in Dev-Engine) | Platz, Rundenanzeige, Rivalen vorn/hinten | 25 + 8 + 9 |
| TR | `w_times`, `w_weather` | Zeit/Runde/Beste, Wetterwörter mit Straßennotiz | 18 + 28 |
| BL | `w_groove` | Groove-Meter, Riff-Score, Drift | 39 |
| BR | `w_speed`, `w_pit` | Tempo, Boxenanzeige und Assistent | 39 + 3 |
| TC | `w_callouts`, `w_start` (Startkarte) | Hinweise in 2 Lanes | 17 + 6 |
| BC | `w_guidance` | Prüfpunktpfeil | 8 |
| MM | `w_map` | Minimap (120 + 120 Segmente, 12 Rivalenpunkte) | **270** |
| GP | `w_tyres` | Reifenwahl auf der Startaufstellung | 23 |
| C | `w_start` (Countdown), `w_finish` | Countdown/GO, Zielkarte | 10 + 18 |
| Summe | | | **534 (+ Wurzel = 535 `HUD_NODES`)** |

* Optionen mit Wirkung auf das HUD: HUD SCALE (90/100/110/120, wirkt auf Gruppen), **HUD DETAIL** (FULL/COMPACT, nur Solo-HUD), REDUCED MOTION (nur über `motion.seg`),
  Assists (Prüfpunkt, STUCK). **Ohne Wirkung auf das HUD:** `reduced_flashing`, `high_contrast`.
* Sichtbarkeit: versteckt bei Pause, Reconnect, Ergebnissen, Rewind, Laden, Intro; im Solo-`RACE_FINISH` sichtbar (Zielkarte), im Co-op nicht.
* **Co-op-HUD** (`coop/hud.lua`, 44 Knoten, nur Kästen und Text): Position/Runde, Zeit, Wetter+Straße, Groove-Text, Score, Tempo, Führung, Banner, gemeinsamer Countdown. **Es fehlen** Karte, Callouts, Boxen-/Reifenpanel und HUD DETAIL (R-12).
  Die Solo-Szene wird im Co-op trotzdem gebaut (534 Knoten, deaktiviert) → abgeleitet **580** von 1024 (CODE, nicht gemessen).
* Overlays im Rennen/nach dem Rennen: Pit-Assistent, Reifen-/Wetterwahl, Callouts, Startkarte, Zielkarte (solo), Co-op-Zielüberlagerung („THE CROWD GOES WILD" für jeden Platz), Fortschrittsbanner (nur Ergebnisse),
  Pause, Rewind-Teile, Reconnect, Laden, Renn-Intro, Software-GPU-Banner (15 s, nicht dev-gesperrt).

## 5. GUIs und Zustände, die nicht aus dem Hauptmenü erreichbar sind

Alle Dev-Schalter laufen über `build_info.dev_config` und sind in Beta/Stable inert; **`BUILD_CHANNEL` ist derzeit `"dev"`**, ein Build aus diesem Stand ist ein Debug-Build mit allen Schaltern (CODE, `core/version.lua:5`).

| Gruppe | Zugang | Status |
|---|---|---|
| F1-Debug-Overlay, Wetter-Debugtasten F10–F12/Home/Insert | F1 in Dev-Engine, `racing.debug=1` | CODE; inert in Release |
| `racing.devtools=1` (Aufnahme End, Marker Entf, Perf) | Dev-Engine | keine GUI; Ausgabe sind `RR_*`-Logzeilen; **RAN** (Perf-Sampler in 10) |
| `racing.hud_preview=<Szenario>` (16 Namen), `racing.hud_detail`, `racing.hud_vector_font` | Dev-Engine + `racing.boot_mode=race` | RAN über `hud-shots` (17 Vorschauen); `hud_vector_font` war ein Pilot, nicht aktiv; in Paket 18 zurückgebaut (06-vector-fonts.md Teil B) |
| Show-/Results-/Campaign-Fixtures und 12 `game/app/*_probe.lua` | `racing.*_probe=1` | treiben die echten Screens, bauen keine eigene GUI |
| Art-Review-Kameras (`racing.showcase`, `photo`, `review_*`) | Dev-Engine | HUD aus |
| `game/ui/showcase/` und `game/ui/presentation/` (+ `app/presentation.collectionproxy`) | **normaler Spielinhalt** (3D-Hintergrund von Titel/Menü/Auswahl, Hub, Fahrerwahl, Podium, Karriere, Finale) | shipped; 154 von 167 Dateien in `presentation/` sind generiert (Konfliktfläche, Abschnitt 11) |
| `benchmarks/defold-1.14.1/probes/feature-probe/probe.gui` | eigenes Projekt | nicht im Spiel (`max_nodes: 128`) |
| Automation-Bridge | `./tools/defold build --bridge` | keine GUI, nur Zustandskanal |
| **`.delta/`** (774 MB) | Checkout alter Stand (`021da78`) | **Falle:** enthält eine alte `game/ui`; nicht im Build, nicht in `.gitignore` (nur `.git/info/exclude`) → `grep`/`find` über das Repo trifft sie (R-15) |

## 6. Sonderzustände (leer, Fehler, Dialoge, Laden)

Vollständige Tabellen: [`artifacts/inventory-hud-special-9c41263.md`](artifacts/inventory-hud-special-9c41263.md) Abschnitt 4. Abdeckung durch vorhandene Probes; **in diesem Paket gelaufen** ist nur, was Abschnitt 10 als RAN führt.

| Zustand | Code | Bildabdeckung durch eine vorhandene Probe | In diesem Paket |
|---|---|---|---|
| Frisches Profil, gesperrte Strecken, keine Trophäen | `track_select/track.lua:28-36` | `select_shots_probe` (fresh/mixed/perfect) | RAN-PASS (`select-shots`, drei Größen, Abschnitt 10.2) |
| Keine Meisterschaft/keine Karriere | `championship/setup.lua`, `career/*` | `championship_ui_probe` | NOT TESTED |
| Keine installierte Welt | `championship/setup.lua:11-12` | keine | nicht erzwingbar (1 Welt) |
| Leere Saved Highlights | `rewind/screen.lua:29` | teilweise (`deleted`) | NOT TESTED |
| Kein Gamepad | Settings > Controls, Lobby | `settings_probe`, `coop_shots_probe` | `coop-shots` RAN-FAIL → nach Probe-Fix 1280×800 PASS (Abschnitt 10.3) |
| Speicherfehler (Settings, nach Rennen), Profil geschützt | `flow.lua:191-194`, `status.lua`, `results/model.lua:14-16` | `settings_failures_probe`, `results_shots_probe` (`save-pending`) | `results-shots`: die ersten vier Fälle liefen, `save-pending` nicht (FAIL vorher) – NOT TESTED |
| Controller ohne Mapping | `input_router.lua:37-56` | nur headless (`tests/lobby_router.lua`) | CODE |
| Controller im Rennen getrennt | `RECONNECT` | `coop_probe` | NOT TESTED |
| Anzeige-/WM-Fehler | `display.lua:104-121` | `settings_failures_probe` (`display`) | NOT TESTED |
| Software-GPU | `graphics_panel.lua:62-69` | `graphics_probe --software-diagnostic` | NOT TESTED |
| Rennen lädt nicht / lädt zu lange | `controller.script:114-116`, `race/screen.lua:18` | **keine** | NOT TESTED (R-11) |
| Replay beschädigt / Roster inkompatibel | `rewind_flow.lua:48,76` | keine | NOT TESTED |
| Audio-Gerät fehlt | keine UI | – | alle QA-Läufe nutzen das Null-Gerät: nicht prüfbar |
| Dialoge (Pause ×3, Reconnect, Settings ×6, Meisterschaft „replace", Rewind SAVE) | siehe Inventar 4.3 | `shell_shots_probe`, `settings_probe`, `coop_probe`, `championship_ui_probe` | Pause-Dialoge in drei Größen RAN-PASS (`shell-shots`: Retry, Track Select, Main Menu, Bilder `pause-confirm-*`); Rest NOT TESTED |
| Dialoge **ohne** Bestätigung | `flow.lua:143` QUIT, `rewind_flow.lua:88-89` DELETE | – | CODE (R-09) |

## 7. Eingabewege und Fokus

* **Tastatur** (`controls.input_binding`): Pfeile/WASD, Enter und Space = Bestätigen, Esc = Zurück, Tab nur in SETTINGS und CHAMPIONSHIP_SETUP, PgUp/PgDn wo `nav.paging`. Halten wiederholt nach 0,32 s alle 0,1 s (`navigation.lua`, Spielzeit).
* **Controller:** D-Pad/Stick (≥ 0,55), A, B, Start, LB/RB (Seiten/Sektionen nur wo `paging`/`credits` gesetzt). **Y und X sind keine Menüeingaben.**
* **Maus/Touch:** nur ein Klick (`click`) → „confirm" mit Koordinaten; Treffertest `view.hit`; **kein Hover**; Mausrad nur in SETTINGS und CREDITS.
* **Fokusmodell:** eine lineare Liste `view.buttons`, auf/ab mit Umlauf; drei Fokus-Hinweise (Kernbalken, Setup-Skin mit „>", Cursor-Halo); Fokus nie nur über Farbe; STRONG UI FOCUS (`high_contrast`) fügt eine 4-px-Leiste hinzu.
* Eingabezählung vom Hauptmenü aus (CODE): Quick Race bis Countdown **3** Bestätigungen (+1 Intro-Überspringen; +1 bei laufender Serie; Maus: 4 Klicks), Meisterschaft fortsetzen 1, neue Meisterschaft 3,
  Settings 4, Credits 3, Saved Highlights 3 (4 bei Serie). Tabelle in [03-navigation-flow.md](03-navigation-flow.md).

## 8. Fahrer, Strecken und Schwierigkeiten bis zu den Datenquellen

Vollständige Lesestellen-Tabellen: [`artifacts/inventory-data-conflicts-9c41263.md`](artifacts/inventory-data-conflicts-9c41263.md) Abschnitte A–C.

**Zwölf Fahrer.** Einzige Wahrheit: `game/content/racers.json` (`drivers`, `driver_assets`, `karts`, `entries`, `race_entries`); `game/content/racers.lua` ist generiert; `core/racers/definitions.lua` baut Reihenfolge
und Verfügbarkeit. Der einzige Fahrer-Wahlbildschirm ist die Meisterschaft (`championship/driver_select.lua` ← `hub_model.lua:24` ← `rules.grid()` ← `definitions.order`); Quick Race und Co-op nehmen Einträge aus
`entries` (`roster.lua:14-18`, `coop_flow.lua:11-15`). Alle 12 sind `available=true`.

| Platz | id | Anzeigename | Kart (fest) |
|---:|---|---|---|
| 01 | `mika_blaze` | Mika Blaze | Hard Rock Kart |
| 02 | `kira_pulse` | Kira Pulse | Pulse Kart |
| 03 | `tex_rivers` | Tex Rivers | Backroad Kart |
| 04 | `nia_solara` | Nia Solara | Indie Pop Kart |
| 05 | `rhythm_kaur` | Rhythm Kaur | Dance Fusion Kart |
| 06 | `zoe_volt` | Zoe Volt | Drum & Bass Kart |
| 07 | `jax_monroe` | Jax Monroe | Punk Rock Kart |
| 08 | `luca_moretti` | Luca Moretti | Italo Disco Kart |
| 09 | `leo_cruz` | Leo Cruz | Latin Pop Kart |
| 10 | `sage_chen` | Sage Chen | Lo-fi Kart |
| 11 | `valen_koa` | Valen Koa | Percussion Kart |
| 12 | `imani_reed` | Imani Reed | Neo Soul Kart |

Weitere Zwölferlisten **außerhalb** von `racers.json` (müssten bei einer Rosteränderung mitgepflegt werden): `show_presentation.py:7`, `ui/presentation/{catalog,palette}.lua`, `content/driver_bios.lua`,
`foundation/{personalities,progression}.json`, `championship/art.atlas` (24 Porträts), `assets/processed/ui/career-art.json`. Harte 12er-Prüfungen im Kern: `championship/manager.lua:12`, `save.lua:23`;
UI-Texte „12 DRIVERS"/„TWELVE DRIVERS"/„OF 12" (R-22). Kein Platzhalter und keine Alt-Fahrer sind erreichbar (CODE, `grep` über `game/` ohne Treffer); alte Blender-Meister liegen noch unter `assets/blender/`.

**Fünf Strecken der Metal World** (`worlds.json`: `metal` „Heavy Metal"; `tracks.json`, Reihenfolge = Freischaltkette = UI-Reihenfolge = `championships.json`):

| # | id | Anzeigename | Kursintensität | Proxy | Vorschau |
|---:|---|---|---:|---|---|
| 1 | `iron_chorus` | Iron Chorus | 2 | `#race_iron_chorus` | `iron-chorus.png` |
| 2 | `razorline_riot` | Razorline Riot | 4 | `#race_razorline_riot` | `razorline-riot.png` |
| 3 | `cathedral_of_ash` | **Cathedral Circuit** | 3 | `#race_cathedral_of_ash` | `cathedral-of-ash.png` |
| 4 | `machine_reign` | **Thunderforge** | 4 | `#race_machine_reign` | `machine-reign.png` |
| 5 | `frostfire_run` | Frostfire Run | 5 | `#race_frostfire_run` | `frostfire-run.png` |

`foundation/tracks.json` und `foundation/progression.json` führen #3 und #4 vertauscht (`machine_reign` vor `cathedral_of_ash`); kein UI-Leser (R-19). Freischaltung: Strecke 1 offen, sonst vorherige Strecke mit Platz ≤ 3
(`foundation/progression.json:8`, `campaign.lua:59-72`). Harte „5" in UI-Texten/Schleifen: `world_cards.lua:20,24`, `standings.lua:13,33`, `track_select/world.lua:75-76`, `career/*`.

**Fünf Schwierigkeiten** (`foundation/difficulties.json` → `difficulties.lua` → `core/race/difficulty.lua`): `warm_up` 3 Runden, `opening_act` 5, `headliner` 7 (Standard, `difficulty.lua:3`), `encore` 9,
`legendary_set` 11; je 12 Rennfahrer; ändern Rundenzahl, KI-Stärke, Fans-Faktor (0,75 / 1 / 1,25 / 1,5 / 2) und Etikett. Lesestellen im UI: `difficulty/{screen,model,cards,detail}`, `championship/hub*.lua`
(`TIER_DESC` mit den fünf ids hartcodiert), `track_select/track.lua:16`, Pause, Ergebnisse, Karriere.

## 9. Layout, Skalierung, Text

* Referenzfläche 1280×720, Wurzelknoten `ADJUST_FIT`; Skalierung `u = min(w/1280, h/720)`; 1280×800 hat 40 Einheiten Zusatzhöhe oben und unten (16:10), 1920×1080 `u = 1,5`.
* **Sichere Ränder sind dreifach definiert und nicht abgeglichen** (CODE): HUD 52/38 (`hud/layout.lua:11`), `frame.safe` 70 links/44 rechts/34 unten/40 oben (`frame.lua:25-27`, nur Intro, Titel, Hauptmenü),
  `tokens.space.safe=52` (ohne Verwendung gefunden). Altbau-Screens (Fuß `view.footer`, Meisterschafts-Finish, Rewind, Laden) nutzen feste Canvas-Werte y=30/60 und liegen im Letterbox-Bereich (R-10).
* Mindesttextgröße 18 Einheiten: Shell durch `view.text` erzwungen, **Ausnahmen** Titel 16 und „ON THE GRID" 17; HUD nur Konvention + `ui.put`-Boden, vom statischen Test ausgenommen
  (`tests/test_ui_type_scale.py:19-23`); bei HUD SCALE 90 % ist das kleinste Label 16,2 Einheiten (R-05).
* Schriften: `hud_display` (Lato Black Italic, DF 56), `hud_label` (Lato Bold, DF 22), `hud_display_vector` (nur Pilot; in Paket 18 entfernt). `shell.gui` deklariert `display` + `label`.
* Knotenbudgets: `hud.gui` 1024 (535 gemessen), `shell.gui` 1024 (höchste Werte aus alten Logs: CEREMONY 433, RESULTS 403, SETTINGS 312; in diesem Paket gemessen: siehe 10). Richtwert Sprint 2: Stage-Screens < 500.
* Getestete Größen: Geometrie-Tests (`tests/hud_ui.lua`: 1280×720, 1920×1080, 2560×1440, 2560×1080, 1024×768, 1280×800, 980×650 bei Skalierung 0,9/1,0/1,2); Engine-Bilder dieses Pakets: **1280×800, 1280×720, 1920×1080**.

## 10. Probe-Ergebnisse (RAN)

### 10.1 Zwei Durchgänge, unterschiedlich belastbar

* **Durchgang 1 (2026-11-12, 21:10–22:32, 11 Läufe, ohne Anzeigewache).** Fünf Läufe schlugen fehl (`select-shots`, `shell-shots`, `show-review`, `coop-shots`, `results-shots`), `pit-shots` meldete „ok" mit `states=0/9`. In diesen Stunden war der Bildschirm zeitweise aus oder gesperrt
  (siehe [10-performance.md](10-performance.md) A2: 1 Bild pro Sekunde, Tastendrücke gehen verloren). Mehrere Bildsätze dieses Durchgangs enthalten **byte-identische Bilder unter verschiedenen Namen** (z. B. alle vier Zeitpunkte `gold-p1-t1/t2/t3/final`).
  **Dieser Durchgang wird nicht als Funktionsbeleg gewertet und seine Bilder werden nicht in [09-visual-comparison.md](09-visual-comparison.md) verwendet.** Die Dateien liegen nur lokal und sind per `.gitignore` vom Repository ausgeschlossen.
* **Durchgang 2 (2026-11-13, ab 02:09).** Jeder Schritt lief unter der **Anzeigewache** (Bildschirm 10 s lang an und entsperrt vor dem Start, alle 2 s geprüft, Versuch bei einem schlechten Zeitpunkt verworfen und wiederholt). **13 Versuche** (Stand 11:20) wurden wegen ausgefallener Anzeige verworfen und wiederholt; sie stehen unten nicht als Ergebnis.
  Auch in diesem Durchgang ging die Anzeige mehrfach aus (die Kette wartete bis zu 2,8 h), obwohl der Benutzer die Einstellung später änderte; die Sperre selbst wurde nie unterdrückt.

### 10.2 Ergebnis je Probe und Größe (nur gültige Läufe des Durchgangs 2)

`PASS` = Probe Exit 0 unter gültiger Anzeige. `FAIL` = Exit ≠ 0 unter gültiger Anzeige (reproduziert, wenn „×" angegeben). Bildordner: `build/evidence/<probe>/<Größe>/` (lokal, nicht im Repository); ausgewählte Blätter in [09-visual-comparison.md](09-visual-comparison.md).

| Probe (`./tools/defold …`) | 1280×800 | 1280×720 | 1920×1080 | Einzelheiten |
|---|---|---|---|---|
| `title-shots` | **PASS** | **PASS** | **PASS** | Intro-Zwischenbilder `intro-4/5/6/7/9` werden in **allen** drei Größen mit `SKIPPED late frame` (1,2–5,9 s zu spät) übersprungen: auch unter gültiger Anzeige, also **kein Anzeigeartefakt** (R-17 bleibt) |
| `menu-shots` | **PASS** | **PASS** | **PASS** | Knoten MAIN_MENU 95 (auch in den Menü-Läufen, A4) |
| `select-shots` | **PASS** | **PASS** | **PASS** | Knoten fresh 153, mixed 159, perfect 169; 1280×800 erst im 2. Versuch (1. Versuch verworfen) |
| `setup-shots` | **PASS** | **PASS** | **PASS** | Knoten difficulty 128, assists 128, settings 127, rebuild 129; 1280×720 im 2. Versuch |
| `shell-shots` (Pause samt Dialogen und Controls, Settings, Credits) | **PASS** | **PASS** | **PASS** | Pause/Settings 270 Knoten, Credits 191; 1280×720 im 2. Versuch |
| `results-shots` (1280×800: 11 Fälle + Podium, Persist, Speicherfehler-Hinweis, Pad-Back) | **PASS** | **PASS** (nur `gold`) | **PASS** (nur `gold`) | Knoten 137–179; 1280×800 im 4. Versuch (3 verworfen), `gold` im 2. Versuch |
| `hud-shots --cases live,preview` | **PASS** (im 2. Lauf; der 1. Lauf stürzte nach `live ok` mit `Unable to create engine web-server (-1)` ab, nicht reproduziert) | **PASS** | **PASS** | HUD 535 Knoten, 17 Vorschau-Szenarien |
| `pit-shots` | **PASS** (`states=9/9 shots=7 lanes driven=2`) | NOT TESTED | NOT TESTED | der Wert `0/9` aus Durchgang 1 war ein Anzeigeartefakt, **kein** Probe-Defekt |
| `coop-shots` | Vorher **FAIL** (×3 Größen); nach Probe-Fix **PASS** (`lobby` 186, `select` 183, `controllers` 185 Knoten) | Vorher **FAIL**; nach Fix **PASS** | Vorher **FAIL**; nach Fix **PASS** | siehe 10.3 |
| `show-review` | Vorher **FAIL** (×3 Größen, `missing-ceremony`); nach Probe-Fix **PASS 9/9 Fälle** | Vorher **FAIL**; nach Fix **PASS** (2. Versuch, 1. verworfen) | Vorher **FAIL**; nach Fix **PASS** | siehe 10.3 |
| `settings-hud-smoke` (nur 1280×720) | – | Vorher **FAIL** (veraltete Assertion); nach Fix **PASS** (Knoten 535) | – | siehe 10.3 |
| Menü-Wege `ui_baseline.py menu` | **PASS** (`a2` und `b2`; je Lauf 1 Versuch gültig, `b2` im 2. Versuch) | **PASS** | **PASS** | Wege INTRO → TITLE → MAIN_MENU → TRACK_SELECT → DIFFICULTY → RACE → PAUSE → RACE und SETTINGS, je 5 Wiederholungen; frühere Fehlläufe siehe 10.3 |
| `finish_back_probe.py` hazard / control | – | – | – | **R-01 bestätigt** (10.4); Fenster 640×360 |

### 10.3 Fehlschläge unter gültiger Anzeige und ihre Ursachen

1. **`coop-shots`, alle drei Größen, jedes Mal gleich** (`Timeout p2=joined:CONTROLLER 1`, das Log zeigt `p2=joined:CONTROLLER 2`). **Ursache belegt im Engine-Log:** das Framework-Tastaturmodul dieses Rechners meldet sich als echtes Gamepad 0
   (`Gamepad 0 'Framework Laptop 16 Keyboard Module - ISO System Control'`, Rohbelegung), das virtuelle Pad der Probe ist Gamepad 1 und heißt deshalb `CONTROLLER 2`; die Probe nahm feste Namen `CONTROLLER 1`/`2` an (`game/core/input/devices.lua:36`: Label = Index + 1).
   Das ist ein **Host-Effekt dieses Rechners, kein Spielfehler**. **Behoben** auf Zuruf des Benutzers (Probe-Fix, eigener Commit): die Probe liest die Anzahl vorhandener Host-Gamepads aus dem Engine-Log und leitet die Namen ab.
2. **`show-review`, alle drei Größen, jedes Mal gleich** (`Timeout SHOW_PODIUM` im Fall `missing-ceremony`, nach vier bestandenen Fällen). **Ursache (Code und Log-Reihenfolge):** `Run.wait` sucht ab dem Cursor der letzten Fundstelle; `SHOW_PODIUM` steht im Log vor `SHOW_T 3.5` (Zeilen 292–294 gegen 303),
   die Probe wartete aber erst danach darauf. **Probe-Ablauffehler, kein Spielfehler.** **Behoben** (Warten auf `SHOW_PODIUM` vor `SHOW_T 1.5`).
3. **`settings-hud-smoke`:** `AssertionError: ('combined Solo/Co-op GUI node budget', [580])` an `settings_hud_probe.py:70` (Grenze 256, gemessen 580). **Veraltete Assertion**, das tatsächliche Limit von `hud.gui` ist 1024. **Behoben** (Grenze 1024, mit Kommentar).
4. **Menü-Läufe (mein Messskript, nicht Spiel):** `M-1280x800-a` brach nach dem ersten Settings-Besuch ab (Fokus im Hauptmenü springt auf den ersten Eintrag zurück, das Skript drückte blind Enter); korrigiert in `ui_baseline.py`.
   `M-1280x800-b` brach nach 29 s mit `Escape: no marker SHELL_STATE TITLE` ab (Überspringen des Intros direkt nach dem Start); Ursache **nicht isoliert**, ein späterer Lauf mit demselben Skript lief durch.
5. **`hud-shots` 1280×800, erster Lauf:** Engine-Absturz beim Start der Vorschau, `Unable to create engine web-server (-1)`; ein zweiter Lauf bestand. Ursache **nicht isoliert** (ein einzelner Fehlschlag).

### 10.4 R-01: Verlust des Rennergebnisses bei Esc in `RACE_FINISH` (RAN)

`artifacts/measure/finish_back_probe.py`, Fixture wie `tools/validation/menu_finish_probe.py` (echtes Autoplay-Rennen, WARM UP, isolierter Speicherstand, Fenster 640×360), 2026-11-13 10:04–10:13, Anzeige gültig:

| Variante | Zustandsfolge nach `RACE_FINISH` | `SHELL_RESULTS_FINAL` | nach Neustart auf demselben Profil |
|---|---|---|---|
| hazard: Esc 0,31 s nach `RACE_FINISH` | `RACE_FINISH → MAIN_MENU` | **keine** Zeile | `fans=0`, `iron_chorus=unlocked:-:-` |
| control: kein Esc, Ergebnisfluss läuft durch | `RACE_FINISH → REWIND_OFFER` | `fans=692 rows=12` | `fans=692`, `iron_chorus=unlocked:11:-` |

Je **ein** Lauf je Variante. Nicht gemessen: Breite des Zeitfensters (Code: 1,9 s Auslaufen + Wertungswartezeit), Controller-B statt Esc, Co-op.

### 10.5 Folgerung für die Belastbarkeit (zu R-02, R-03)

Die Shot-Probes sind unter gültiger Anzeige **überwiegend belastbar**: 9 von 12 Probe-Gruppen bestanden unter gültiger Anzeige (Titel, Menü-Bilder, Auswahl, Setup, Shell, Ergebnisse, HUD erst im 2. Lauf, Pit, Menüwege erst nach Skriptkorrektur); die drei übrigen Fehlschläge waren Probe-Defekte (Host-Gamepad-Annahme, Warte-Reihenfolge, veraltete Assertion) und sind behoben. Die Mehrzahl der Fehlschläge aus Durchgang 1 war ein Anzeige-/Timing-Artefakt (nicht isoliert bewiesen, aber durch die gültigen Wiederholungen gestützt). **Dauerhaft bleibt:** die Probes sind zeitempfindlich (siehe 10-performance.md A2) und brauchen eine eingeschaltete, entsperrte Anzeige;
`menu_probe.py:138` bleibt eine wirkungslose Prüfung (R-03); die Intro-Zwischenbilder fehlen weiterhin (R-17).

## 11. Priorisierte Problem- und Risikokarte

Priorität: **P0** bestätigter Datenverlust/Blockade; **P1** wahrscheinlicher Spielerschaden oder Verlust der Prüfbarkeit, nicht oder nur teilweise verifiziert; **P2** Qualitäts-/Wartungsrisiko; **P3** Pflege.
„Beleg" = Beleg-Klasse aus Abschnitt 0. Die Risiko-IDs `R-xx` werden in [11-open-issues.md](11-open-issues.md) fortgeführt (Status, nächster Schritt, Freigabebedarf). Es gibt **ein P0**: R-01 (Verlust des Ergebnisses eines Rennens, zur Laufzeit nachgewiesen, aber nur der Speicherstand dieses einen Rennens, kein Verlust des Profils).

| ID | P | Befund | Beleg | Auswirkung | Betroffene Stelle |
|---|---|---|---|---|---|
| R-01 | **P0** | `RACE_FINISH` + Esc/B sendet `main_menu` ohne Wache; Ergebnis wird nur in `results_flow.lua:27-36` committet | CODE + **RAN** (hazard/control, je n = 1, Esc nach 0,31 s) | **bestätigt:** das Ergebnis eines beendeten Rennens (Fans, Bestwert) geht verloren, wenn Esc in der Auslaufphase gedrückt wird (Kontrolle: 692 Fans gespeichert, Gefahrenlauf: 0). Fensterbreite (Code: 1,9 s + Wertungswartezeit) und Controller-B nicht getestet | `ui/race/screen.lua`, `results_flow.lua` |
| R-02 | **P1** | Die Shot-Probes sind zeitempfindlich: bei ausgeschaltetem/gesperrtem Bildschirm laufen die verschachtelten Fenster mit 1 Bild/s, Läufe schlagen fehl oder liefern doppelte Bilder (5 von 11 im ersten Durchgang); es gibt keine Prüfung, die das erkennt | RAN | Änderungen an Menüs können nur bei eingeschalteter, entsperrter Anzeige gegen Bilder/Probes geprüft werden; ein stiller Fehlschlag ist möglich | `tools/validation/*_probe.py` |
| R-03 | P2 | Probe-Defekte: `menu_probe.py:138` (Prüfung über leere Menge, bleibt), `settings_hud_probe.py:70` (`<=256` gegen 580, **behoben**), `coop_shots_probe.py` (feste Controller-Namen, **behoben**), `show_review.py` Fall `missing-ceremony` (Warte-Reihenfolge, **behoben**); `pit-shots` zeigte unter gedrosselter Anzeige `states=0/9`, unter gültiger Anzeige `9/9` (Anzeigeartefakt, kein Defekt) | CODE + RAN | falsches Sicherheitsgefühl, solange `menu_probe.py:138` offen ist | `tools/validation/` |
| R-04 | **P1** | HUD liest `reduced_flashing` nie; Dauerschleifen (`w_map.lua:41`, `w_groove.lua:74/48/51`, `w_position.lua:55`, `w_callouts.lua:62`) ignorieren REDUCED MOTION; Optionstext verspricht Wirkung im HUD | CODE | Barrierefreiheitsversprechen nicht eingelöst | `ui/hud/*`, `schema.lua:36` |
| R-05 | P2 | Titel 16 und „ON THE GRID" 17 unter dem 18er-Boden; statischer Test sieht nur `/22`-Literale; HUD-Boden nur Konvention; HUD SCALE 90 % → 16,2 | CODE | Lesbarkeit; Testlücke | `title/hud.lua:19`, `main_menu/hud.lua:15`, `test_ui_type_scale.py` |
| R-06 | P2 | Maus: kein Hover; Klick auf Stufe wählt nur; Klick überspringt Intro nicht; Lobby/Reconnect ohne Maus; kein Ziehen in Settings | CODE | reine Mausspieler müssen Enter nutzen | `view.lua`, `difficulty/screen.lua:74`, `input_router.lua:6` |
| R-07 | P2 | Tote Hinweise „Y / TAB FULL RESULTS" (Quick-Race-Podium) und „Y / TAB FULL STANDINGS" (Finale); Tab/Y im Hub fokussieren nur die Hauptaktion | CODE | irreführende Fußzeile | `finish.lua:101`, `ceremony.lua`, `input_router.lua:145-146`, `hub.lua:151-154` |
| R-08 | P2 | Renn-Intro 7,8 s, Standard ALWAYS SHOW, nur Enter/A/Start/Esc/B überspringen; Doku (`game-flow.md`) sagt 1,2 s | CODE | Wartezeit bei jedem Start und Retry | `core/race/intro.lua:48`, `schema.lua:28`, `input_router.lua:120-126` |
| R-09 | P2 | QUIT und Rewind-DELETE ohne Bestätigung; R startet sofort neu (dokumentiert); REWIND_SAVE fokussiert DISCARD zuerst | CODE | versehentliche Aktion | `flow.lua:143`, `rewind_flow.lua:88-89` |
| R-10 | P2 | Sichere Ränder dreifach, Altbau-Screens nutzen feste Canvas-Werte statt Fensterkante | CODE; Bilder in 09 | Ränder unterscheiden sich je Screen und Seitenverhältnis | `hud/layout.lua`, `frame.lua`, `tokens.lua`, `view.footer` |
| R-11 | P2 | Ladefehler: nur weiche 20-s-Zeile, harter Fehler ohne UI, keine Bildabdeckung | CODE | Spieler sieht bei Ladefehler nur „taking longer" | `controller.script:114-116`, `loader.lua` |
| R-12 | P2 | Co-op-HUD ohne Karte, Callouts, Boxen-/Reifenpanel, HUD DETAIL; Solo-Szene im Co-op doppelt gebaut (580 abgeleitet) | CODE | Funktionslücke und Speicher/Knoten | `coop/hud.lua`, `hud.gui_script:14,44-47` |
| R-13 | P3 | Veraltete Dokumente: `docs/hud.md` (3 Widersprüche: kein Minimap, 256 vs. 1024 Knoten, 7 vs. 9 Gruppen), `docs/game-flow.md` (D01–D04), `docs/ui-ux-audit-inventory.md` (D23–D37) | CODE | falsche Entscheidungsgrundlage | `docs/` |
| R-14 | P2 | Knotenbudgets: HUD 535 von 1024 (52 %), Minimap 270 davon; CEREMONY 433 / RESULTS 403 nahe am Richtwert < 500; keine Prüfung außerhalb der Probes | RAN (HUD), Logs (Shell) | Spielraum für HUD-Erweiterungen begrenzt | `hud.gui:7`, `shell.gui:11` |
| R-15 | P3 | `.delta/` (774 MB) mit altem Quellstand; nur lokal ausgeschlossen | CODE | irreführende `grep`/`find`-Treffer | `.git/info/exclude` |
| R-16 | P2 | Konfliktflächen mit Blender/MCP/Asset-Pipeline: generierte `presentation/*`, Hash-/Zählpins, gemeinsam editierte Dateien (Details 11) | CODE | Merge-Konflikte, Gate-Fehler | `game/ui/presentation/`, `validate.py:174/178`, `tests/*` |
| R-17 | P3 | Intro-Zwischenbilder `intro-4/5/6/7/9` werden in allen drei Größen auch unter gültiger Anzeige als `SKIPPED late frame` (1,2–5,9 s) übersprungen | RAN | Bildsatz des Intros lückenhaft | `title_shots_probe` |
| R-18 | P2 | DISPLAY MODE: BORDERLESS nur mit Linux/X11-EWMH; Wechsel von/zu WINDOWED startet die Engine neu (Dialog) | CODE | plattformabhängig; nur Linux geprüft | `settings/model.lua:41-50`, `display.lua` |
| R-19 | P3 | `foundation/{tracks,progression}.json` führen Strecken 3 und 4 vertauscht (ohne UI-Leser) | CODE | Verwechslungsgefahr bei Datenänderungen | `foundation/*.json` |
| R-20 | P2 | REWIND_PLAY nur mit `pad_start` pausierbar; Enter überspringt | CODE | Tastaturnutzer können nicht pausieren | `input_router.lua:113` |
| R-21 | P3 | Back-Ziele weichen von älteren Docs ab (Track-Stufe → Hauptmenü; COOP_SELECT → Lobby) | CODE | Doku-Fehler, kein Spielfehler | `track_select/model.lua:56` |
| R-22 | P2 | Harte Zahlen 12/5 in UI-Texten, Schleifen und Kern-Prüfungen | CODE | jede Roster-/Streckenänderung braucht UI-Edits | siehe Abschnitt 8 |
| R-23 | P3 | `./tools/defold show-review` schreibt ohne `RIFF_SHOW_EVIDENCE` nach `~/Downloads/Riff Racers/Championship-UI-Review/after/` (außerhalb des Repositorys) | RAN | unbeabsichtigte Dateien außerhalb des Arbeitsbaums (einmal 25 Dateien / 108 MB, verschoben) | `tools/validation/show_review.py:7` |
| R-24 | P3 | Probes und Messskripte lassen isolierte Speicherstände in `~/.local/share/riff_racers/` zurück | RAN | Müll im Benutzerverzeichnis (30 Dateien, gelöscht) | `tools/validation/*_probe.py` |

## 12. Entscheidungsbedarf und Freigaben

* **Nichts in diesem Paket erfordert eine Freigabe:** keine Änderung an `game.project`, App-Manifesten, Abhängigkeiten, `assets/source`, Spielcode.
* **Spätere Pakete würden Freigaben brauchen**, wenn sie (a) `game.project` oder die App-Manifeste berühren (z. B. neue GUI-Grenzen), (b) `game/ui/presentation/*` oder `assets/licenses/registry.json` ändern (Konflikt mit der parallelen Blender-/Asset-Pipeline),
  (c) neue Blender-Assets benötigen. Siehe [11-open-issues.md](11-open-issues.md).

---

## Anhang A: Historische Befunde aus Sprint 2 (Stand `406a0d0`)

Die folgende Tabelle ist die Befundtabelle der Sprint-2-Fassung. **Alle neun Punkte sind in `main @ 9c41263` im Code behoben** (Zeilen siehe [`artifacts/inventory-shell-9c41263.md`](artifacts/inventory-shell-9c41263.md) D19);
den Status führt [11-open-issues.md](11-open-issues.md). Sie ist hier nur erhalten, weil spätere Dokumente auf die IDs verweisen.

| ID | Schwere | Screen | Befund (Stand `406a0d0`) | Stand `9c41263` (CODE) |
|---|---|---|---|---|
| A-01 | S1 | Weltauswahl „Perfect World" | Chip und Caption überlagerten sich | `track_select/world.lua:41-60` |
| A-02 | S2 | Weltauswahl | Caption ohne Hintergrund über hellem Billboard | `world.lua:41-60` |
| A-03 | S2 | Weltauswahl | „NEXT UP" ohne Abstand zum Streckennamen | `world.lua:41-60` (gemessener Abstand) |
| A-04 | S2 | alle Footer | Dauerhafte „UNMAPPED INPUT DEVICE"-Zeile schon beim Verbinden | `input_router.lua:46-57` (nur bei Tastendruck, löscht sich) |
| A-05 | S3 | Hauptmenü mit Serie | „Continue Championship" an Position 2 | `main_menu/panels.lua:17-19` (Position 1, vorfokussiert) |
| A-06 | S3 | Gesperrte Strecke | `text.disabled` 3,61:1 | `common/tokens.lua:6` (146/158/184) |
| A-07 | S3 | Settings-Kopfzeile | Text über Equalizer-Balken | `settings/screen.lua:31-33` (Balken ausgeblendet) |
| A-08 | S3 | Ergebnisse | viel leere Fläche | `results/field.lua:16-31`, `model.lua:52-69`, `panels.lua:12-20` |
| A-09 | S3 | Anzeigemodus | „FULLSCREEN" = rahmenloses Fenster | `wm_fullscreen.lua`, `display.lua:19-24`, `controller.script:26-28` |

Gemessene Lesbarkeit aus Sprint 2 (OS/2-Tabelle der Lato-Dateien, `tests/test_ui_rendered_size.py`, **CODE-Rechnung, nicht in diesem Paket neu gemessen**): kleinster UI-Text (18 Einheiten) bei 1280×800
(Skalierung 1,0) Versalhöhe 13,0 px, x-Höhe 9,2 px; kleinster wählbarer HUD-Text (HUD SCALE 90 %) 11,7 px / 8,3 px. Kontrast (`tests/ui_contrast.lua`): alle Text- und Aktionsrollen ≥ 4,5:1.
