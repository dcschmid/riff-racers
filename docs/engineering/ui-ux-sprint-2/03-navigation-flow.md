# 03 — Navigationsfluss, Transition-Matrix und Eingabezahlen (Paket 00, Baseline)

**Stand:** 2026-11-12, `main @ 9c41263` (Branch `ui-ux-sprint-2-package-00-baseline`, Quellcode unverändert gegenüber `main`). Diese Fassung **ersetzt** die Fassung von Sprint 2
(`git show 9c41263:docs/engineering/ui-ux-sprint-2/03-navigation-flow.md`), weil sie belegbare Fehler enthielt (Abschnitt 7).

**Belegklasse:** Alles in diesem Dokument ist **aus dem Code abgeleitet** (`CODE`): Zustandsmaschine `game/app/{state,flow,championship_flow,pause_flow,results_flow,rewind_flow,coop_flow,results_nav,input_router}.lua`,
Dispatcher `game/ui/shell.gui_script`, Screens `game/ui/*`. Zusätzlich sind die Zustandsnamen, die ein Lauf tatsächlich durchlaufen hat, durch die `SHELL_STATE`-Marker der Messläufe dieses Pakets belegt (`ENGINE`, siehe [10-performance.md](10-performance.md) Abschnitt 4).
Das Roh-Inventar mit Datei:Zeile je Kante steht in [artifacts/inventory-shell-9c41263.md](artifacts/inventory-shell-9c41263.md) (Abschnitt B, Kanten E01–E116). Zehn Kernaussagen habe ich am Code gegengeprüft (siehe [01-ui-audit.md](01-ui-audit.md) Abschnitt 2); der Rest ist **nicht** einzeln nachgeprüft.
Nicht belegt sind Laufzeitverhalten und Optik bei Sonderfällen, soweit nicht ausdrücklich als `ENGINE` oder `BILD` markiert.

## 1. Zustände

`state.current` kennt **27 lebende Werte** (`BOOT`, `INTRO`, `TITLE`, `MAIN_MENU`, `TRACK_SELECT`, `DIFFICULTY`, `ASSISTS`, `RACE_LOADING`, `RACE_INTRO`, `RACE`, `RACE_FINISH`, `RESULTS`, `REWIND_OFFER`, `REWIND_PLAY`, `REWIND_SAVE`, `REWIND_LIBRARY`, `PAUSE`, `HELP`, `RECONNECT`, `SETTINGS`, `CREDITS`, `CAREER`,
`CHAMPIONSHIP_SETUP`, `CHAMPIONSHIP_STANDINGS`, `CHAMPIONSHIP_CEREMONY`, `COOP_LOBBY`, `COOP_SELECT`) und **drei reservierte, nie betretene** (`DRIVER_SELECT`, `KART_SELECT`, `TIME_TRIAL`, `M.future` in `flow.lua:9`): diese sind **NOT IMPLEMENTED**.
Viele Zustände haben Unterstufen (TRACK_SELECT: `world`/`track`; RESULTS: 11 Seiten; CHAMPIONSHIP_SETUP: `setup`/`driver`/`world`/`confirm`; CAREER: Übersicht/Welt/Trophäe; SETTINGS: 8 Kategorien plus Dialoge; CREDITS: 4 Ebenen). Sie sind in der Matrix als Selbstkante (●) auf der Diagonalen sichtbar.
`RACE_LOADING`, `RACE_INTRO`, `RACE_FINISH` und `RECONNECT` werden von `game.ui.race.screen` bzw. `game.ui.reconnect` gezeichnet; `BOOT` und `RACE` bauen keine Shell-Ansicht (`shell.gui_script:27`, das HUD übernimmt).

## 2. Transition-Matrix (Zustand → Zustand)

Zeile = Ausgangszustand, Spalte = Zielzustand (Nummern aus der ersten Spalte). ● = mindestens eine Kante im Code. Aus den 116 Kanten E01–E116 des Inventars wurden 124 Zustandspaare abgeleitet (eine Kante mit mehreren Zielen zählt je Ziel), davon **104 verschiedene** Paare.
Erzeugt per Skript aus der Kantenliste (kein Handeintrag). Kanten, die den Prozess verlassen (`QUIT` → `sys.exit`, E17) oder die Engine neu starten (Anzeigemodus-Wechsel von/zu WINDOWED, E115), stehen **nicht** in der Matrix, ebenso der Fensterfokusverlust (E116, Pause aus RACE / RACE_INTRO / REWIND_PLAY).

| # | Von \ Nach | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 | 27 | Σ |
|--:|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|--:|
| 1 | `BOOT` |  | ● | ● |  | ● |  |  | ● |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 4 |
| 2 | `INTRO` |  |  | ● |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | ● |  |  |  |  |  |  |  | 2 |
| 3 | `TITLE` |  |  |  | ● |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 1 |
| 4 | `MAIN_MENU` |  |  | ● |  | ● |  |  | ● |  |  |  |  |  |  |  |  |  |  |  | ● | ● | ● | ● |  |  | ● |  | 8 |
| 5 | `TRACK_SELECT` |  |  |  | ● | ● | ● |  |  |  |  |  |  |  |  |  | ● |  |  |  |  |  |  |  |  |  |  | ● | 5 |
| 6 | `DIFFICULTY` |  |  |  |  | ● |  | ● | ● |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | ● | ● | 5 |
| 7 | `ASSISTS` |  |  |  |  |  | ● |  |  |  |  |  |  |  |  |  |  |  |  |  | ● |  |  |  |  |  |  |  | 2 |
| 8 | `RACE_LOADING` |  |  |  |  | ● |  |  |  | ● | ● |  |  |  | ● |  |  |  |  |  |  |  |  |  |  |  |  |  | 4 |
| 9 | `RACE_INTRO` |  |  |  |  |  |  |  |  |  | ● |  |  |  |  |  |  | ● |  |  |  |  |  |  |  |  |  |  | 2 |
| 10 | `RACE` |  |  |  |  |  |  |  |  | ● | ● | ● |  |  |  |  |  | ● |  | ● |  |  |  |  |  |  |  |  | 5 |
| 11 | `RACE_FINISH` |  |  |  | ● |  |  |  |  |  |  |  | ● |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 2 |
| 12 | `RESULTS` |  |  |  | ● | ● | ● |  | ● | ● | ● |  | ● | ● |  |  |  |  |  |  |  |  |  |  | ● | ● | ● |  | 11 |
| 13 | `REWIND_OFFER` |  |  |  |  |  |  |  |  |  |  |  | ● |  | ● |  |  |  |  |  |  |  |  |  |  |  |  |  | 2 |
| 14 | `REWIND_PLAY` |  |  |  |  | ● |  |  |  |  |  |  |  |  |  | ● |  | ● |  |  |  |  |  |  |  |  |  |  | 3 |
| 15 | `REWIND_SAVE` |  |  |  |  |  |  |  |  |  |  |  | ● |  |  |  | ● |  |  |  |  |  |  |  |  |  |  |  | 2 |
| 16 | `REWIND_LIBRARY` |  |  |  |  | ● |  |  | ● |  |  |  |  |  |  | ● |  |  |  |  |  |  |  |  |  |  |  |  | 3 |
| 17 | `PAUSE` |  |  |  | ● | ● |  |  |  | ● | ● |  |  |  | ● | ● |  |  | ● | ● | ● |  |  |  |  |  |  |  | 9 |
| 18 | `HELP` |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | ● |  |  |  |  |  |  |  |  |  |  | 1 |
| 19 | `RECONNECT` |  |  |  | ● |  |  |  |  |  | ● |  |  |  |  |  |  | ● | ● | ● |  |  |  |  |  |  |  |  | 5 |
| 20 | `SETTINGS` |  | ● |  | ● |  |  | ● |  |  |  |  |  |  |  |  |  | ● |  |  |  | ● |  |  |  |  |  |  | 5 |
| 21 | `CREDITS` |  |  |  | ● |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | ● |  |  |  |  |  |  |  | 2 |
| 22 | `CAREER` |  |  |  | ● |  |  |  | ● |  |  |  |  |  |  |  |  |  |  |  |  |  | ● | ● |  |  |  |  | 4 |
| 23 | `CHAMPIONSHIP_SETUP` |  |  |  | ● |  |  |  | ● |  |  |  |  |  |  |  |  |  |  |  |  |  |  | ● | ● | ● |  |  | 5 |
| 24 | `CHAMPIONSHIP_STANDINGS` |  |  |  |  |  |  |  | ● |  |  |  |  |  |  |  |  |  |  |  |  |  | ● | ● |  | ● |  |  | 4 |
| 25 | `CHAMPIONSHIP_CEREMONY` |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | ● | ● |  |  |  |  | 2 |
| 26 | `COOP_LOBBY` |  |  |  | ● |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | ● | 2 |
| 27 | `COOP_SELECT` |  |  |  |  | ● | ● |  | ● |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | ● |  | 4 |
| | **Σ eingehend** | 0 | 2 | 3 | 11 | 10 | 4 | 2 | 9 | 4 | 6 | 1 | 4 | 1 | 3 | 3 | 2 | 6 | 2 | 3 | 5 | 2 | 4 | 5 | 2 | 3 | 4 | 3 | 104 |

**Lesehilfe.** Einziger Zustand ohne eingehende Kante ist `BOOT` (Startzustand). Jeder andere Zustand ist erreichbar, und jeder hat mindestens einen ausgehenden Übergang, es gibt also **keine Zustandssackgasse** auf der Ebene der Zustandsmaschine. Dass ein *Spieler* aus einer Lage nicht mehr herauskommt, ist damit nicht ausgeschlossen: siehe die Prüfpunkte in Abschnitt 6.

## 3. Ausgehende Übergänge je Zustand (mit Kanten-ID)

| Von | Nach (Kanten-ID im Roh-Inventar) |
|---|---|
| `BOOT` | `INTRO` (E01), `TITLE` (E02), `TRACK_SELECT` (E03), `RACE_LOADING` (E04) |
| `INTRO` | `TITLE` (E05), `SETTINGS` (E06) |
| `TITLE` | `MAIN_MENU` (E08) |
| `MAIN_MENU` | `TITLE` (E09), `TRACK_SELECT` (E10), `RACE_LOADING` (E11), `CHAMPIONSHIP_SETUP` (E12), `CAREER` (E13), `COOP_LOBBY` (E14), `SETTINGS` (E15), `CREDITS` (E16) |
| `TRACK_SELECT` | `DIFFICULTY` (E18), `TRACK_SELECT` (E19+E20), `MAIN_MENU` (E21), `COOP_SELECT` (E22), `REWIND_LIBRARY` (E23) |
| `DIFFICULTY` | `RACE_LOADING` (E24), `COOP_LOBBY` (E25), `ASSISTS` (E26), `TRACK_SELECT` (E27), `COOP_SELECT` (E28) |
| `ASSISTS` | `DIFFICULTY` (E29), `SETTINGS` (E29) |
| `RACE_LOADING` | `RACE_INTRO` (E31), `TRACK_SELECT` (E32), `REWIND_PLAY` (E33), `RACE` (E04) |
| `RACE_INTRO` | `RACE` (E34+E35), `PAUSE` (E36) |
| `RACE` | `PAUSE` (E37+E38), `RECONNECT` (E39), `RACE_INTRO` (E40), `RACE` (E40), `RACE_FINISH` (E41) |
| `RACE_FINISH` | `RESULTS` (E42), `MAIN_MENU` (E43) |
| `RESULTS` | `RESULTS` (E44+E58), `REWIND_OFFER` (E45), `RACE_LOADING` (E59+E67+E69), `RACE_INTRO` (E60), `RACE` (E60), `DIFFICULTY` (E61+E62), `TRACK_SELECT` (E63+E64), `MAIN_MENU` (E65), `CHAMPIONSHIP_STANDINGS` (E66), `CHAMPIONSHIP_CEREMONY` (E68), `COOP_LOBBY` (E69) |
| `REWIND_OFFER` | `REWIND_PLAY` (E46), `RESULTS` (E47) |
| `REWIND_PLAY` | `REWIND_SAVE` (E48), `TRACK_SELECT` (E49), `PAUSE` (E50) |
| `REWIND_SAVE` | `RESULTS` (E53+E54), `REWIND_LIBRARY` (E55) |
| `REWIND_LIBRARY` | `REWIND_SAVE` (E56), `TRACK_SELECT` (E56), `RACE_LOADING` (E57) |
| `PAUSE` | `REWIND_PLAY` (E51), `REWIND_SAVE` (E52), `RACE` (E70+E76), `RECONNECT` (E71), `SETTINGS` (E72), `HELP` (E74), `RACE_INTRO` (E76), `TRACK_SELECT` (E77), `MAIN_MENU` (E78) |
| `HELP` | `PAUSE` (E75) |
| `RECONNECT` | `PAUSE` (E79), `HELP` (E79), `RACE` (E79), `RECONNECT` (E80), `MAIN_MENU` (E81) |
| `SETTINGS` | `INTRO` (E07), `ASSISTS` (E30), `PAUSE` (E73), `MAIN_MENU` (E112), `CREDITS` (E113) |
| `CREDITS` | `SETTINGS` (E114), `MAIN_MENU` (E114) |
| `CAREER` | `CAREER` (E105+E106+E107+E108), `MAIN_MENU` (E109), `CHAMPIONSHIP_SETUP` (E110), `RACE_LOADING` (E110) |
| `CHAMPIONSHIP_SETUP` | `RACE_LOADING` (E88+E90), `CHAMPIONSHIP_SETUP` (E89+E91+E92+E93+E94+E95), `CHAMPIONSHIP_STANDINGS` (E96), `CHAMPIONSHIP_CEREMONY` (E97), `MAIN_MENU` (E98) |
| `CHAMPIONSHIP_STANDINGS` | `RACE_LOADING` (E99), `CHAMPIONSHIP_CEREMONY` (E100), `CAREER` (E101), `CHAMPIONSHIP_SETUP` (E102+E111) |
| `CHAMPIONSHIP_CEREMONY` | `CHAMPIONSHIP_SETUP` (E103), `CAREER` (E104) |
| `COOP_LOBBY` | `COOP_SELECT` (E82), `MAIN_MENU` (E83) |
| `COOP_SELECT` | `TRACK_SELECT` (E84), `DIFFICULTY` (E85), `RACE_LOADING` (E86), `COOP_LOBBY` (E87) |

## 4. Eingabezahlen der Kernpfade vom Hauptmenü (Tastatur / Controller, Standardfokus)

Zählung: Bestätigungen plus Richtungseingaben; die Animationen (Hauptmenü 230 ms, Setup 200 ms) zählen nicht, Halten einer Richtung (Wiederholung 0,32 s, dann 0,1 s) ebenfalls nicht. `CODE`.

| Ziel | Ohne laufende Serie | Mit laufender Serie | Standardfokus belegt durch |
|---|---:|---:|---|
| Quick Race bis zum Countdown | **3** Bestätigungen (QUICK RACE; RACE SETUP; Enter auf der vorfokussierten Stufe) **+ 1** zum Überspringen des Rennintros | **4** (1× Runter + 3) **+ 1** | `track_select/screen.lua:22`, `difficulty/screen.lua:43` (Stufe `headliner`) |
| Quick Race mit Maus | **4 Klicks**: Ein Klick auf eine Stufe wählt sie nur aus und startet nie (`difficulty/screen.lua:74`), START RACE muss geklickt werden | 4 | – |
| Meisterschaft starten | **3** (Runter, WORLD CHAMPIONSHIP, START) | n. a. | `hub.lua:88-91` |
| Meisterschaft fortsetzen | n. a. (Hauptmenü zeigt sie dann) | **1** (CONTINUE CHAMPIONSHIP ist Punkt 1 und vorfokussiert) | `main_menu/panels.lua:17-19` |
| Einstellungen öffnen | **4** (3× Hoch über den Umlauf, Bestätigen) | **4** | `settings/screen.lua:45` |
| Credits öffnen | **3** | **3** | `credits/screen.lua:49` |
| Gespeicherte Highlights (Saved Highlights) | **3** | **4** | `track.lua:36-37`, `screen.lua:29` |

**Rennintro:** Es ist inzwischen ein **7,8 s langes Kamerafilm** (Flug 3,5 s, Startaufstellung 2,8 s, Anlauf 1,5 s; `core/race/intro.lua:48`), Standardwert der Einstellung RACE INTRO ist **ALWAYS SHOW** (`schema.lua:28`), und **Retry zeigt es erneut** (`flow.lua:183`). Überspringen geht nur mit frischem Enter/A/Start oder Esc/B, nicht mit Leertaste, anderen Tasten oder Mausklick (`input_router.lua:120-126`). Die Aussage „1,2 s Landmarken-Einstellung, Retry ohne" in `docs/game-flow.md:34-37` ist veraltet (der 1,2-s-Wert ist nur noch die Rückfalllösung ohne Intro, `controller.script:107`).

## 5. Eingabegeräte (global)

| Gerät | Was wirklich behandelt wird (`CODE`) |
|---|---|
| Tastatur | Pfeile/WASD = Richtung; Enter und Leertaste = Bestätigen; Esc = Zurück; Tab nur in SETTINGS und CHAMPIONSHIP_SETUP; Bild hoch/runter nur dort, wo `nav.paging` gesetzt ist (`navigation.lua:3-9,72`, `input_router.lua:145-147`) |
| Controller | D-Pad und Stick (Schwelle 0,55; Wiederholung 0,32 s, dann 0,1 s), A = Bestätigen, B = Zurück, Start, LB/RB nur wo `nav.paging` oder `nav.credits` gesetzt ist. **Y und X sind keine Menü-Eingaben** (`navigation.lua:3-9`) |
| Maus / Touch | **Nur Klick** (`MOUSE_BUTTON_1`, `TOUCH_MULTI`): fokussiert und aktiviert die Schaltfläche unter dem Zeiger (`view.lua:149-165`). **Kein Hover, keine Zeigerbewegung irgendwo** (Grep über `game/ui` findet nur einen Kommentar in `difficulty/detail.lua:1`). Rad nur in SETTINGS (`settings/screen.lua:136-141`) und CREDITS (`credits/screen.lua:122,130`). Lobby, RECONNECT und RACE_INTRO ignorieren Klicks (Klick gehört nicht zur `confirm`-Menge, `input_router.lua:6`) |
| Fokusmodell | eine lineare Liste `view.buttons` mit Umlauf (`view.lua:111-118`); Fokus nie nur über Farbe: Balken, Pfeil, Unterstreichung, Halo; STRONG UI FOCUS fügt einen 4-px-Balken hinzu |

## 6. Prüfpunkte statt „Sackgassen" (Lage des Spielers)

Keine Zustandssackgasse (Abschnitt 2). Folgende Stellen sind für den Spieler trotzdem auffällig oder riskant; die Priorisierung steht in [01-ui-audit.md](01-ui-audit.md) Abschnitt 10:

1. **`RACE_FINISH` + Zurück → Hauptmenü ohne Dialog** (`race/screen.lua:50`, E43). In der 1,9-s-Auslaufphase nach dem Zieleinlauf sendet Esc/B `main_menu`. Das Ergebnis wird nur im Pfad `results_flow.lua:27-36` festgeschrieben. **Zur Laufzeit bestätigt** (RAN 2026-11-13: Esc 0,31 s nach `RACE_FINISH` → `MAIN_MENU`, kein `SHELL_RESULTS_FINAL`, nach Neustart 0 Fans; Kontrolllauf ohne Esc: 692 Fans gespeichert). Ein Lauf je Variante; Fensterbreite und Controller-B `NOT TESTED`.
2. **Rennintro per Mausklick nicht überspringbar**, Lobby und RECONNECT nur per Tastatur/Controller bedienbar.
3. **Tote Hinweise (behoben in Paket 15, siehe Teil I):** „Y / TAB FULL STANDINGS" (Zeremonie) und „Y / TAB FULL RESULTS" (Quick-Race-Podium) zeigten eine Taste, die dort nichts tat (`nav.paging` ist für beide Zustände falsch, `input_router.lua:145-146`); es hilft nur die Schaltfläche. Im Meisterschafts-Hub verschieben Tab/LB/RB den Fokus nur auf die Hauptaktion (`hub.lua:151-154`).
4. **Zurück-Verhalten je Screen** weicht an mehreren Stellen vom alten Dokument ab (Abschnitt 7).
5. **Standardfokus der Rewind-Speicherabfrage = DISCARD** (sicher), aber **Rewind-Bibliothek DELETE und Hauptmenü QUIT haben keine Bestätigung** (`rewind_flow.lua:88-89`, `flow.lua:143`).
6. **Fehlerpfad Laden:** Nach 20 s in `RACE_LOADING` erscheint nur eine feste Zeile („Loading is taking longer than expected."); ein harter Ladefehler hat keine weitere Oberfläche und **keinen Screenshot-Probe** (`controller.script:114-116`, `race/screen.lua:18`).

## 7. Korrekturen gegenüber der Fassung vom 2026-11-12 (Sprint 2)

| Alte Aussage (Zeile) | Befund im Code |
|---|---|
| TRACK_SELECT Zurück „→ Hauptmenü / Welt" (14) | Zurück führt **immer** ins Hauptmenü bzw. COOP_SELECT (`track_select/screen.lua:91`, `model.lua:56`); die Weltstufe erreicht man nur über CHANGE WORLD |
| RESULTS Zurück „→ Seite zurück / Menü" (21) | gestufte Solo-Seiten: Zurück = TRACK_SELECT (`results/reveal.lua:133`); Meisterschaftsseiten: Zurück = Wertung; **3D-Podien (Quick Race und Meisterschaft) verlassen sich nie durch Zurück** (nur Reveal überspringen, dann Tabelle schließen, `championship/finish.lua:159-166`); Co-op: Zurück = Bestätigen der fokussierten Aktion (`results/screen.lua:88-92`) |
| CHAMPIONSHIP_SETUP „Tabelle (Y/Tab)" (23) | Tab/LB/RB bewegen nur den Fokus auf die Hauptaktion (`hub.lua:151-154`); die Tabelle ist die Schaltfläche `champ_table` und existiert nur bei laufender Serie; Y ist keine Menü-Eingabe |
| RACE_LOADING/RACE_INTRO Zurück „–" (17) | RACE_LOADING Zurück = TRACK_SELECT (`race/screen.lua:50`); RACE_INTRO Zurück = Intro überspringen (`input_router.lua:123-124`) |
| COOP_LOBBY/COOP_SELECT Zurück „→ Menü" (27) | nur die Lobby führt ins Hauptmenü (`input_router.lua:31`); COOP_SELECT führt zur Lobby (`coop_flow.lua:18-20`) |
| „Einzelrennen: 3 Bestätigungen, optional Intro" (36) | stimmt ohne Serie; mit Serie +1 (Quick Race ist dann Punkt 2); mit Maus 4 Klicks; das Intro ist ein 7,8-s-Film (Abschnitt 4) |
| „Nach dem Ergebnis fortfahren: 1" (40) | erst nach dem Podium-Reveal (≈ 3,4 s) bzw. nach der 0,3-s-Schutzzeit; vorher wird die Bestätigung als „überspringen" verbraucht, es sind dann **2** (`finish.lua:135,154-157`, `results/model.lua:102-107`) |
| „Keine automatische, irreversible Aktion; Retry/Track Select/Main Menu fragen mit NO" (49) | die Taste **R im Rennen startet sofort neu** (bewusst, `game-flow.md:41-42`), und Zurück in `RACE_FINISH` verlässt ohne Dialog (Abschnitt 6) |
| FULLSCREEN und BORDERLESS ohne Neustart (55) | stimmt, aber BORDERLESS wird nur angeboten, wenn `display.wm_listed()` (Linux/X11-Fenstermanager) ja sagt (`settings/model.lua:41-50`) |
| Matrix (Abschnitt 1) | fehlten: `RACE_FINISH`, Warteraum `RESULTS/standings`, Co-op-Seiten (`performance`, `rewards`, `actions`), Hub-Schritte `driver`/`world`/`confirm`/„no world", CAREER-Unterseiten, PAUSE-Replay-Variante, SETTINGS-Dialoge |

Nicht widersprochen und bestätigt: „Continue Championship" an erster Stelle und vorfokussiert (`panels.lua:17-19`; nimmt die erste Welt mit laufender, nicht abgeschlossener Serie); Fußzeilenwarnung zu ungemappten Geräten erscheint nur bei bewusster Taste dieses Geräts (`input_router.lua:46-52`, gelöscht bei der nächsten gemappten Eingabe `:56`).
Zwei Wortlaute existieren: „UNMAPPED INPUT DEVICE / SETTINGS > CONTROLS" (Standardfußzeile, `status.lua:4`) und „Controller setup needed / Settings > Controls" (Meisterschaft/Karriere/Wertung/Zeremonie/Finish, `championship/presentation.lua:83`).

## 8. Grenzen dieses Dokuments

* **Laufzeit:** Die Matrix sagt, welche Kanten der Code anlegt, nicht, ob jede im Spiel ohne Fehler läuft. Gelaufen sind in diesem Paket (RAN, Anzeige gültig, 2026-11-13) die Wege des Messskripts `ui_baseline.py menu` (INTRO → TITLE → MAIN_MENU → TRACK_SELECT → DIFFICULTY → TRACK_SELECT → MAIN_MENU → SETTINGS → MAIN_MENU, dann RACE_LOADING → RACE_INTRO → RACE → PAUSE → RACE) in 1280×800, 1280×720 und 1920×1080, je mit 5 Wiederholungen der Übergänge (Latenzen in [10-performance.md](10-performance.md) A7), außerdem der Weg `RACE → RACE_FINISH → MAIN_MENU` (Esc, R-01) und die Zustände der Shot-Probes (Titel, Auswahl, Setup, Shell/Pause/Settings/Credits/Help, Ergebnisse, Co-op-Lobby, show-review; Abschnitt 10 in [01-ui-audit.md](01-ui-audit.md)). Kanten, die keiner dieser Läufe betritt, bleiben `CODE`.
* **Nicht getestet (`NOT TESTED`):** Wechsel Controller ↔ Maus ↔ Tastatur im selben Menü, echte Hardware-Controller, Co-op-Rennen und -Ergebnisse. Die Co-op-Lobby und -Auswahl liefen nur über virtuelle uinput-Pads (`coop-shots`, 1280×800, nach dem Probe-Fix).
* Das Inventar wurde nicht vollständig nachgeprüft: Zehn Aussagen sind von Hand am Code nachgeprüft (siehe 01 Abschnitt 2), die übrigen stehen unter „code-abgeleitet, nicht einzeln nachgeprüft".

---

# Teil B — Controller-First-Navigation und Fokusmanagement (Paket 02)

**Stand:** 2026-11-13, Branch `ui-ux-sprint-2-package-02-controller-focus` (Basis `main @ edeedcc`). Teil A oben (Paket 00) bleibt unverändert.
**Belegklassen:** `CODE` = aus dem Quelltext gelesen; `UNIT` = `tests/ui_focus.lua` (reines Lua, Teil von `./tools/validate`); `ENGINE` = nativer Lauf von `./tools/defold focus-gamepad-smoke`
(echter Linux-Joystick-Treiber über ein virtuelles uinput-Xbox-Pad, Xvfb, 1280×720; Fälle und Messwerte in [04-controller-validation.md](04-controller-validation.md) Teil B).
`NOT TESTED` heißt: nicht ausgeführt. Keine Zahl in diesem Teil ist geschätzt.

## B1. Befund vor der Änderung

Das Menü-Eingabesystem war vor diesem Paket bereits solide (Release-Gate je Gerät, Analogschwelle 0,55, Wiederholung 0,32 s / 0,1 s, Neutralzustand über Bildschirmwechsel, Trennen/Neuverbinden).
Die Messung auf dem unveränderten Stand (`build/evidence/focus-before/`, Belege im Repository: `artifacts/focus/`; 24 Fälle) fand **vier Fehler** (sechs fehlschlagende Fälle) und eine Lücke, alle `ENGINE`:

| # | Befund | Messwert auf dem Ausgangsstand | Ursache (`CODE`) |
|---|---|---|---|
| F1 | **Fokus springt nach der Rückkehr auf Zeile 1.** Hauptmenü → SETTINGS → B: Fokus nicht mehr auf SETTINGS. Ebenso CREDITS. | M3: erwartet Zeile 5, gemessen **1**; M5b: erwartet 6, gemessen **1** | `main_menu/panels.lua` baute die Liste jedes Mal mit `focus=1`; der Fokus wurde nur bei einem Neuaufbau desselben Bildschirms übernommen (`shell.gui_script:refresh`). Das hatte schon Paket 00 beim Messskript bemerkt ([01-ui-audit.md](01-ui-audit.md) 10.3 Nr. 4) |
| F2 | **Zwei gleichzeitig gehaltene Richtungen wechseln sich beim Wiederholen ab.** D-Pad unten gehalten, Stick oben dazu: Fokus springt hoch-runter-hoch. Gleiches gilt für W und S (Tastatur-Rollover) und für einen diagonal gehaltenen Stick. | M7: Schrittfolge `[6,1,1,6,1,1,6,1,6,1,6,1,1,6,1]` (6 = hoch, 1 = runter, 7 Zeilen); Lua-Probe auf `navigation.lua`: `tick:up tick:down tick:up tick:up tick:down …` | `navigation.update` ließ **jede** gehaltene Richtung mit eigenem Zeitgeber wiederholen (`held` je Taste, Reihenfolge von `pairs`) |
| F3 | **Ein Doppeltipp über einen Bildschirmwechsel wählt eine Zeile des neuen Menüs.** A auf dem Titel, 300 ms später nochmals A: das Hauptmenü ist 0,35 s nach dem ersten Tipp da und startet QUICK RACE. Ebenso: JA im Pause-Dialog (MAIN MENU) doppelt getippt. | M10: Zustände `MAIN_MENU, TRACK_SELECT`; P8: `MAIN_MENU, TRACK_SELECT` (Wechsel nach 0,14–0,31 s) | Kein Bildschirm kennt die Bestätigung, die ihn herbeigeführt hat. Die Zeitspanne bis zum Zustandswechsel (0,14–0,38 s) liegt genau im Bereich eines Doppeltipps |
| F4 | **Derselbe Doppeltipp überspringt das Rennintro.** JA bei RETRY, zweiter Tipp 60 ms später: das 7,8-s-Intro endet sofort. | P9: Zustände `RACE_INTRO, RACE` innerhalb 2 s | Router, Zustand `RACE_INTRO`: jede frische Bestätigung überspringt (`input_router.lua`) |
| Lücke | Kein Fehler, aber **nicht vorhanden**: ein Fokusmodell mit Regeln für unsichtbare/deaktivierte Elemente, Modal-Stapel und Wiederherstellung. Der Fokus ist eine nackte Zahl `view.focus`; `view.move` rechnet `±1` modulo Knopfzahl. Es gibt **keine** Regel, die Fokus auf einem unsichtbaren Element verhindert (bisher existiert auch keins; die Regel ist vorbeugend). | `CODE` | `view.lua` |

**Nachtrag (Folgeauftrag, 2026-11-13): weitere Ziele eines Doppeltipps gemessen** (derselbe Stand nach den vier Commits, ohne weiteren Schutz; `ENGINE`):

| Fall | Messwert |
|---|---|
| T1 Doppeltipp (≈ 0,3 s) auf QUICK RACE | Zustände `[TRACK_SELECT, DIFFICULTY]`: der zweite Tipp wählt RACE SETUP auf der gerade erschienenen Streckenwahl |
| T2 Doppeltipp auf RACE SETUP | `[DIFFICULTY, RACE_LOADING, RACE_INTRO]`: der zweite Tipp **startet das Rennen** mit der Standardstufe, ohne dass sie je zu sehen war |
| T3 Doppeltipp (60 ms) auf JA bei TRACK SELECT | `[TRACK_SELECT, DIFFICULTY]` |
| P10 Maus-Doppelklick auf JA (MAIN MENU), Pause per Tastatur | `SHELL_SEND`: `[main_menu, coop_lobby]`: der zweite Klick traf die Hauptmenü-Zeile unter dem Zeiger (Mausklicks wurden nicht als Bestätigung aufgezeichnet) |
| C1 Doppeltipp (≈ 0,3 s) auf WORLD CHAMPIONSHIP | `SHELL_SEND [championship, champ_start]`, Zustände `[CHAMPIONSHIP_SETUP, RACE_LOADING]`: der zweite Tipp **startet die Serie** auf der Hub-Hauptaktion |
| C2 Doppeltipp auf MY RACING CAREER | `[career, career_world:metal]`: der zweite Tipp öffnet eine Welt |
| C3 Doppeltipp auf CO-OP | Lobby zeigt `p1=joined:CONTROLLER 1`: der zweite Tipp lässt einen Fahrer beitreten, den der Spieler nie gesehen hat |
| C4 Doppeltipp auf CONTINUE in der Co-op-Lobby (beide bereit) | `[COOP_SELECT, TRACK_SELECT]`, gesendet `coop_single`: der zweite Tipp wählt einen Modus |
| C5 Doppeltipp auf SETTINGS | **kein Effekt gemessen** (ein Aufbau, ein Fokusereignis, kein Dialog): der zweite Tipp traf den Bildschirm offenbar vor seiner Sichtbarkeit oder wirkte nicht; Schutz nur der Einheitlichkeit halber |
| C6 Doppeltipp auf CREDITS | zwei Aufbauten (`SHELL_CREDITS_MODE` ×2): der zweite Tipp wählte die erste Sektion erneut (unsichtbar, aber ein echter Neuaufbau) |
| C7 Doppeltipp auf SAVED HIGHLIGHTS | `[rewind_library, rewind_back]`, Zustände `[REWIND_LIBRARY, TRACK_SELECT]`: der zweite Tipp drückte BACK, die Bibliothek schloss sich sofort wieder |
| C8 Doppeltipp auf DRIVING ASSISTS | **kein Effekt gemessen** (ein Aufbau, keine Hilfe umgeschaltet) → **kein** Code geändert |
| Sperre nach dem Senden im Pause-Dialog (P7, P10, mit und ohne Sperre gemessen) | **kein Unterschied**: mit `racing.focus_sent_guard=0` und mit 0,6 s gleiche Zahl gesendeter Befehle (`main_menu` einmal, der zweite Tipp/Klick landet immer erst nach dem Wechsel auf dem neuen Bildschirm) → Sperre **entfernt** |

Nicht als Fehler befunden (`ENGINE`, auf dem Ausgangsstand bestanden): Pause-Dialog öffnet auf NO (P2), B und A-auf-NO brechen ab und der Fokus kehrt auf die auslösende Zeile zurück (P3, P4), drei schnelle Tipps auf RETRY senden nie den Neustart (P5), JA-Doppeltipp sendet MAIN MENU einmal (P7),
gehaltene Richtung wiederholt mit der vorgesehenen Rate und endet mit dem Loslassen (M6/M6b), Trennen/Neuverbinden des Pads (M8/M8b), Wechsel Tastatur ↔ Pad (M9).

## B2. Tatsächliche Eingabebelegung (Menüs)

Quelle: `game/main/controls.input_binding`, `game/ui/common/navigation.lua`, `game/app/input_router.lua`. Die Tabelle nennt die Belegung **wie sie im Code steht**; Buchstaben sind keine Aussage über das Gerät (siehe B6).

| Rolle im Menü | Tastatur | Controller (Position / Defold-Eingang) | Aktion in `navigation.lua` |
|---|---|---|---|
| Richtung | Pfeile, W A S D | D-Pad (`GAMEPAD_LPAD_*`), linker Stick (`GAMEPAD_LSTICK_*`, Schwelle 0,55) | `up/down/left/right` aus `throttle/brake/left/right`, `menu_*`, `pad_*` |
| Bestätigen | Enter (`start`); Leertaste (`drift`) bestätigt in der Navigation, steht aber **nicht** im Bestätigungs-Satz des Routers | **unterer** Flächenknopf (`GAMEPAD_RPAD_DOWN` → `pad_confirm`); Start (`pad_start`) | `confirm` |
| Zurück | Esc (`back`) | **rechter** Flächenknopf (`GAMEPAD_RPAD_RIGHT` → `pad_back`) | `back` |
| Pause / Fortsetzen | Esc, Enter (`pause`-Satz des Routers, nur im Rennen) | Start; in PAUSE setzt Start fort, im Dialog zählt Start als NO | `resume` über den Router |
| Seite / Abschnitt | Bild hoch/runter, Tab (nur SETTINGS und CHAMPIONSHIP_SETUP) | LB (`pad_remix`), RB (`pad_drift`) nur wo `nav.paging` oder `nav.credits` gesetzt ist | `page_prev/next`, `section_prev/next` |
| Maus / Touch | linke Taste / `TOUCH_MULTI` (`click`): fokussiert und aktiviert die Schaltfläche unter dem Zeiger; Rad nur in SETTINGS und CREDITS | – | `confirm` mit `x`,`y` |
| ohne Menüfunktion | `R` (Neustart, nur Rennen), `Q`, Rücktaste | linker und oberer Flächenknopf (`pad_west`, `pad_recover`): in Menüs nur „beliebige Taste“ (Titel) | `any` |

Die Rollen sind jetzt auch im Code benannt: `navigation.role(action)` (`confirm`/`back`) und `navigation.direction(action)`. Das Modul `common/hints.lua` hängt jede Hinweis-Rolle an die echten Eingänge;
`tests/ui_focus.lua` liest `controls.input_binding` und prüft für jeden dort genannten Eingang, dass er existiert **und** dass `navigation.lua` die Aktion tatsächlich so versteht (ein Hinweis kann keine nicht belegte Aktion mehr nennen).

## B3. Fokusmodell (`game/ui/common/focus.lua`, reines Lua, 66 Zeilen)

Der Fokus bleibt die Zahl `view.focus` (so rechnen alle Bildschirme und die Knopfstile weiter); das Modell entscheidet **wohin** er geht. Es kennt keine `gui`-Aufrufe.

| Regel | Umsetzung | Beleg |
|---|---|---|
| Ein Element ist fokussierbar, wenn es nicht `hidden` ist und nicht `disabled`, **oder** `disabled` mit `explain=true` | `focus.focusable` | `UNIT` |
| Initialfokus: das gewünschte Element (Kennung **oder** Index), sonst das erste fokussierbare; nichts fokussierbar → kein Fokus statt eines ungültigen Index | `focus.resolve(items,want)` | `UNIT`, `ENGINE` M2/M3 |
| Nachbarn: auf/ab mit Umlauf, links/rechts innerhalb eines Laufs ohne Umlauf; beides überspringt nicht fokussierbare Elemente; steht der Fokus auf einem Element, das es nicht mehr gibt oder das gesperrt wurde, geht er zum Nachbarn | `focus.step`, `focus.row`, `focus.nearest` | `UNIT` |
| Modal: öffnen merkt die **Kennung** des öffnenden Elements, schließen liefert sie zurück; die Liste darf sich dazwischen neu aufbauen | `focus.open/close/depth` | `UNIT`, `ENGINE` P2b/P3/P3b |
| Ein Dialog öffnet immer auf seiner ersten (ungefährlichen) Schaltfläche | Pause-Dialog: `focus.resolve(items,"confirm_no")` | `UNIT`, `ENGINE` P2 |
| Doppeltipp: zwei Bestätigungen (Enter, A, Start **oder Mausklick/Touch**) im Abstand < 0,4 s sind **ein** Wille; der Router schickt das Urteil als Feld `double` mit der Bestätigung | `focus.double_tap`, `input_router`, `controller.script` | `UNIT`, `ENGINE` M10/P8/P9/P10 |
| Eintrittsschutz: ein Bildschirm, der beim Bestätigen etwas **startet**, verwirft ein Doppeltipp-Urteil, solange er jünger als 0,6 s ist (`state.entered_at`, gesetzt bei jedem echten Zustandswechsel in `flow.enter`). Später im Leben des Bildschirms gilt eine schnelle zweite Bestätigung als gewollt. | `focus.carried`, `view.carried(action)` | `UNIT`, `ENGINE` M10, P8, T1, T2, T3, P10 |

**Deaktiviert vs. unsichtbar.** Der Bestand kennt sechs Stellen, an denen ein deaktiviertes Element fokussierbar bleibt (`grep disabled game/ui`): gesperrte Strecke („LOCKED“), die Einstellungszeilen REPLAY INTRO und VIEW CREDITS während eines Rennens („AVAILABLE AFTER THIS RACE“), die Credits-Dateipfeile an den Rändern, Co-op „CONTINUE“, gesperrte Co-op-Modi und ungültige Einträge der Rewind-Bibliothek. Dort kann man lesen, **warum** etwas nicht geht.
Das bleibt so (`explain` ist der Standard von `view.items` für Schaltflächen, die mit `disabled` gebaut wurden). Neu ist `skip=true` an einem Knopf (deaktiviert **und** nicht fokussierbar) und `hidden=true` (nie fokussierbar).
**In keinem Spielbildschirm gibt es ein überspringbares oder unsichtbares Element.** Der native Beleg liegt deshalb im nur in Entwicklungs-Builds vorhandenen QA-Blatt (`common/kit_sheet.lua`, Seite `racing.ui_kit_page=focus`: NORMAL, EXPLAINS = deaktiviert und lesbar, SKIPPED = deaktiviert und unfokussierbar, HIDDEN = nicht gezeichnet, LAST): `ENGINE` K1–K3, D-Pad ×5 besucht `2, 5, 1, 2, 5`, nie die Zeile 3 oder 4; aufwärts `2, 1, 5`. Das QA-Blatt ist kein Spielinhalt und keine Attrappe eines Features.

## B4. Wiederholung und Richtungswechsel (`common/navigation.lua`)

* Gehaltene Richtung: erster Schritt sofort, Wiederholung nach 0,32 s, dann alle 0,1 s (unverändert, `ENGINE` M6: 7 Schritte in 1,0 s, keiner nach dem Loslassen M6b).
* **Neu:** Es wiederholt immer nur **eine** Richtung, die zuletzt gedrückte (`seq` je gehaltener Richtung; `navigation.owner`). Die ältere Richtung wirkt beim Drücken der neuen einmal (der Tastendruck ist echt) und schweigt dann.
  Wird die neueste losgelassen, übernimmt die noch gehaltene wieder, **mit frischer Anfangsverzögerung** (kein Stoß). Belegt `UNIT` (Rollover, Diagonale, Loslassen, Richtungswechsel) und `ENGINE` M7: Schrittfolge nachher `[6,6,6,6,6,6,6,6]`, nur „hoch“.
* Gerätewechsel: ein Druck auf einem anderen Gerät übernimmt die Wiederholung (`self.source`), das alte schweigt (`UNIT`); Trennen räumt Wiederholung und Release-Gates des Geräts (`UNIT`, vorher schon).
* Ein Bildschirmwechsel blockiert eine noch gehaltene Richtung bis zum Loslassen (unverändert, `UNIT`).

## B5. Doppeleingaben

| Fall | Schutz | Fenster | Beleg |
|---|---|---|---|
| zwei Tipps auf dieselbe Zeile (Hauptmenü) | der Bildschirm sperrt sich, sobald die Zeile gewählt ist (`leave_at`, bestand schon) | bis zum Wechsel | `ENGINE` M5 (60 ms): genau ein `SHELL_STATE CREDITS` |
| zweiter Tipp oder Klick erreicht einen **neuen** Bildschirm, der etwas startet: **Hauptmenü, Streckenwahl, Schwierigkeit, Meisterschaft (Hub, Fahrerwahl, Weltauswahl, Tabelle, Zeremonie), Karriere, Co-op-Auswahl, Einstellungen, Credits, Rewind-Bibliothek/-Angebot/-Speichern** | `view.carried(action)`: das Urteil `double` **und** Bildschirm jünger als 0,6 s | 0,4 s nach der vorigen Bestätigung, 0,6 s nach dem Bildschirmwechsel | `ENGINE` M10, P8, T1, T2, T3, P10, C1, C2, C4, C6, C7: vorher je ein ungewollter Folgebildschirm oder Neuaufbau (bei T2 und C1 der Rennstart), nachher nur der gewollte; C5 und C8 ohne gemessenen Effekt |
| zweiter Tipp erreicht die **Co-op-Lobby** (dort verarbeitet der Router die Bestätigung, nicht ein Bildschirm) | Router: `focus.carried(state.confirm_double,state.entered_at,now())` vor dem Beitreten | wie oben | `ENGINE` C3 (vorher beigetreten, nachher niemand), `UNIT` |
| zweiter Tipp erreicht das Rennintro | Router überspringt bei `double` nicht | 0,4 s | `ENGINE` P9: vorher `RACE_INTRO, RACE`, nachher nur `RACE_INTRO` |
| Ergebnisse | **eigener** Eintrittsschutz des Bildschirms (`results/model.lua` `GUARD=.3`, „A fixed entry guard prevents carry-over presses“) | 0,3 s | `CODE`, nicht verändert; nativ `NOT TESTED` |
| Pause-Dialog: zweiter Tipp/Klick nach dem Senden | **kein Schutz nötig**: der zweite Tipp landet immer nach dem Wechsel auf dem neuen Bildschirm | – | `ENGINE` P7 und P10, mit und ohne die entfernte Sperre gleich |
| Zurück (B/Esc) und Richtungen | **nie** verworfen | – | Zurück: `UNIT` (Router, RACE_INTRO); Richtungen: `ENGINE` M6/M7 (sie laufen nicht durch den Schutz) |

**Entscheidung des Projektinhabers (2026-11-13):** Streckenwahl **und** Schwierigkeit werden geschützt; im Folgeauftrag davon (auf Zuruf) auch Meisterschaft, Karriere und Co-op. Folge: Auf diesen zwei Bildschirmen geht schnelles Durchdrücken QUICK RACE → RACE SETUP → START mit weniger als 0,4 s zwischen den Bestätigungen **nicht mehr**
(die zweite und dritte Bestätigung innerhalb von 0,6 s nach dem Bildschirmwechsel wird verworfen), ab 0,4 s Abstand schon. Innerhalb eines Bildschirms (Welt- und Streckenstufe der Streckenwahl) greift der Schutz nicht, weil dort kein Zustandswechsel stattfindet.
Für die Messskripte heißt das: nach einem Bildschirmwechsel, der mit einer Bestätigung begann, vor der nächsten Bestätigung 0,6 s warten (angepasst: 12 Probes, siehe 04 Teil B Abschnitt B3).

**Grenzen.** (1) Aufgezeichnet werden Enter, A, Start und Mausklick/Touch; die Leertaste nicht (sie wird einzeln beurteilt, `UNIT`). (2) Die Fenster 0,4 s und 0,6 s decken die gemessenen Wechselzeiten (Xvfb 0,14–0,38 s, echte GPU 0,15 s für JA → Hauptmenü); ein bewusster zweiter Tipp später wirkt normal.
Auf einer sehr langsamen Anzeige (CPU-Rasterisierung bei 2560×1600: 0,62 s) kann der Wechsel länger dauern als das Fenster; M10 ist dort „nicht anwendbar“ (04 B4). (3) **Bewusst ohne Schutz:** der Assists-Bildschirm (C8: kein Effekt gemessen) und alle Bildschirme, die nicht durch eine Bestätigung betreten werden (Rennende → Rewind-Angebot/Ergebnisse, die Ergebnisse haben zudem einen eigenen Schutz); der Anschluss wäre je Bildschirm eine Zeile
(`if name=="confirm" and view.carried(action) then return end`), jeweils mit eigener Probe-Abdeckung. **Nicht gemessen** (`NOT TESTED`).

## B6. Hinweise aus der Eingabearchitektur (`common/hints.lua`)

Die drei Wortlisten (Tastatur / Controller / beides) der Hinweisleiste werden aus Rollen (`move`, `confirm`, `back`, `resume`) erzeugt statt je Bildschirm von Hand getippt. Jede Rolle nennt ihre echten Eingänge; `tests/ui_focus.lua` prüft sie gegen `controls.input_binding` und `navigation.lua`.
Die erzeugten Wörter sind **wertgleich** zu den bisherigen Literalen (Hauptmenü-Fußzeile, Pause, Pause-Dialog), per Test festgenagelt: auf dem Bildschirm ändert sich nichts (Vorher-/Nachher-Bilder in 04).

**Bewusst nicht geändert:** die Buchstaben `A`/`B`. Es gibt keine Controller-Familienerkennung; `A`/`B` sind auf Xbox-Layout und Steam Deck richtig und auf PlayStation- oder Nintendo-Pads nur Positionen (die Controls-Seite zeichnet sie deshalb als Rautenglyphe nach Lage).
Die Buchstaben stehen jetzt an **einer** Stelle (`hints.FACE`); ein Wechsel auf Lagewörter oder einen Familiensatz wäre eine Änderung dieser Tabelle, braucht aber Hardwaretests (siehe [04](04-controller-validation.md) Abschnitt 5) und ist **nicht Teil dieses Pakets**.

## B7. Pilot-Integrationen

**Pilot-Menü: Hauptmenü** (`main_menu/panels.lua`, `main_menu/screen.lua`). Allein mit Controller erreichbar (Intro: B, Titel: A) und verlassbar (B → Titel, A auf einer Zeile; QUIT beendet den Prozess und wurde **nicht** ausgeführt).
* Beim ersten Aufbau eines Besuchs fokussiert das Menü die zuletzt gewählte Zeile (`state.menu_return`, die Befehlskennung; ein Besuch über den Titel setzt auf Zeile 1 zurück; fehlt die Zeile, z. B. eine abgeschlossene Serie, ist es Zeile 1).
* Auf/ab läuft über das Modell, Hinweise über `hints`, Doppeltipp-Verwurf über `action.double`.
* GUI-Knoten unverändert (95, `SHELL_NODES MAIN_MENU` vorher und nachher, `ENGINE`).

**Streckenwahl und Schwierigkeit** (Folgeauftrag): `track_select/screen.lua` und `difficulty/screen.lua` verwerfen in `confirm` ein von `view.carried` erkanntes Doppeltipp-Urteil. Sonst unverändert.

**Pilot-Dialog: Bestätigungsdialog der Pause** (`pause/screen.lua`, `pause/model.lua`). Er ersetzt die Liste im selben Bildschirm (alle drei Varianten RETRY / TRACK SELECT / MAIN MENU).
* Öffnen merkt die auslösende **Kennung** im Modal-Stapel (statt eines Index in `carry`), Abbrechen löst sie gegen die neu aufgebaute Liste auf; Standardfokus NO über `focus.resolve`.
* Hinweise über `hints` (wertgleich). Eine zunächst eingebaute Sperre nach dem Senden wurde **entfernt**: gemessen mit und ohne Sperre (Pad und Maus) gab es keinen Unterschied.
* Rückkehr aus CONTROLS/SETTINGS auf die auslösende Zeile (`state.pause_focus`, bestand, jetzt über `focus.resolve`).
* GUI-Knoten unverändert (Liste 76, Dialog 70; `ENGINE`).

## B8. Nicht migriert und offen

* **Alle übrigen Bildschirme** (Streckenwahl, Schwierigkeit, Meisterschaft u. a.) nutzen weiter `view.move` (das jetzt über das Modell läuft, aber ohne neue Regeln wirkt: nichts dort ist `hidden` oder `skip`) und ihre eigenen Rückkehr-Indizes. Sie wurden nicht migriert.
* **Doppeltipp-Anschluss:** Hauptmenü, Streckenwahl, Schwierigkeit, Meisterschaft, Karriere, Co-op (Lobby und Auswahl), Einstellungen, Credits, Rewind und Rennintro; Ergebnisse haben einen eigenen Schutz; Assists bewusst nicht (B5).
* **Familien-Glyphen** (B6) und **echte Hardware** (04 Abschnitt 5, manuelle Fälle).
* Das Hauptmenü zeigt die Hauptaktion (Zeile 1) immer in Cyan (`primary=i==1`); steht der Fokus auf einer anderen Zeile, trägt diese nur Balken und hellere Fläche (Bild `main-menu-after-settings.png`). Das war schon vorher bei jeder manuellen Bewegung nach unten so; durch die Wiederherstellung ist der Zustand jetzt häufiger sichtbar. Kein Befund aus diesem Paket, aber ein Gestaltungspunkt für ein Menü-Paket.
* R-07 (tote Hinweise „Y / TAB FULL …“) lag außerhalb der Piloten und ist **in Paket 15 behoben** (Finale und Rennziel, Teil I).


---

# Teil C — Paket 04: Hauptmenü (Stand 2026-11-14)

Ergänzung zu Abschnitt 4 und 5 dieses Dokuments; die Messung und die Begründung stehen in [07-menu-improvements.md](07-menu-improvements.md) Teil B.

## C1. Eingabezahlen vom Hauptmenü, gemessen (`menu_entry_probe.py`, vorher = nachher)

| Ziel | Eingaben | Beleg |
|---|---:|---|
| Serie fortsetzen (fortsetzbar, vorfokussiert) bis `RACE_LOADING` | 1 | RAN, 3 Größen, 0,224 s |
| Quick Race bis `RACE_LOADING` | 3 | RAN |
| World Championship neu bis `RACE_LOADING` | 3 (Runter, Enter, Enter) | RAN |
| Quick Race mit einer Serie, die der Ablauf **ablehnt** | vorher 4, nachher 3 (die Zeile fehlt) | CODE/RAN |

## C2. Korrekturen zu Abschnitt 5 (Eingabegeräte)

* **Maus:** Zeigerbewegung fokussiert den Knopf unter dem Zeiger (`hover`, `app/input_router.lua`) im **Hauptmenü, Pausenmenü (Liste und Dialog) und Driving Assists** (die Liste steht in `ui/common/hover.lua`); ein Klick wählt weiter. Alle anderen Screens: weiterhin nur Klick, kein Hover (Begründung je Screen in `hover.lua`).
* **QUIT:** `quit` ist keine Kante mehr vom Hauptmenü zum Prozessende, sondern führt über die Frage `QUIT RIFF RACERS?` (Zeile 1 des Dialogs STAY, Zurück schließt); Eingaben bis zum Beenden: Hoch, Enter, Rechts, Enter (vorher Hoch, Enter).
* **Zustandsübergänge:** keine neue Kante; `MAIN_MENU` bleibt bei einer abgelehnten Fortsetzung stehen (kein Zustandswechsel) und nimmt jetzt Eingaben wieder an. Die reservierten Zustände `DRIVER_SELECT`, `KART_SELECT`, `TIME_TRIAL` bleiben `NOT IMPLEMENTED`.


---

# Teil D — Paket 05: Fahrerwahl (Stand 2026-11-14)

Ergänzung zu Abschnitt 4 und 5; Messung und Begründung in [07-menu-improvements.md](07-menu-improvements.md) Teil C.

## D1. Fokusgraph der Fahrerwahl (`hub_model.grid_move`, `tests/ui_driver_select.lua`)

Vierzehn Knoten: die zwölf Fahrerkarten (4 Spalten × 3 Zeilen, Nummer = Rosternummer), **SELECT** (13, unter der Bühne) und **BACK** (14, unter dem Raster, neu). Der Fokus **wählt** bei den Karten sofort (`champ_driver:<id>`, die Bühne wechselt im nächsten Frame); SELECT und BACK wählen nichts.

| von | ← | → | ↑ | ↓ |
|---|---|---|---|---|
| Karte (Spalte 1–4, Zeile 1–3) | wie bisher: innerhalb der Zeile, mit Umlauf | wie bisher | Zeile darüber; aus Zeile 1 nach **BACK** (Spalte 1–2) oder **SELECT** (Spalte 3–4) | Zeile darunter; aus Zeile 3 nach **BACK** (Spalte 1–2) oder **SELECT** (Spalte 3–4) |
| SELECT (13) | BACK | SELECT | Karte des Fahrers auf der Bühne | SELECT |
| BACK (14) | BACK | SELECT | Karte des Fahrers auf der Bühne | BACK |

Bestätigen: auf einer Karte wählt den Fahrer und geht in den Hub (Tastatur/Pad); ein Mausklick auf eine Karte zeigt zuerst, der zweite wählt (unverändert); SELECT wählt den gezeigten Fahrer; **BACK = Esc/B: zurück in den Hub mit dem Fahrer von vorher** (`champ_driver_cancel`).
Eingabezahlen vom Hub: Fahrerwechsel mit der Tastatur 1 Taste je Karte (Richtung) + 1 (Enter), Zurück 1, Wiedereintritt fokussiert die Karte des gewählten Fahrers (RAN, `R01`/`R02`/`D04`).

Zustandsübergänge: **keine neue Kante** (`CHAMPIONSHIP_SETUP` mit `champ_step=driver` bleibt in derselben Zeile; `champ_driver_cancel` war bereits erlaubt). `DRIVER_SELECT`/`KART_SELECT` bleiben reservierte, nie betretene Zustände: `NOT IMPLEMENTED`.

# Teil E — Paket 11: Eröffnung, Countdown und Pause (Stand 2026-11-15)

Die Zustände und Eingaben rund um den Rennstart, **nach** diesem Paket (die Änderungen gegenüber `main @ 57e6eff` sind fett). Gemessen in der Engine: [07-menu-improvements.md](07-menu-improvements.md) Teil G, Matrix G4.1, Rohdaten `artifacts/intro-pause/`.

## E1. Zustandsfolge

`RACE_LOADING` → (`race_ready`, `present`) → `RACE_INTRO` (Phasen `fly` 3,5 s → `grid` 2,8 s → `rev` 1,5 s) → `race_intro_done` → `RACE`: Manager-Phase `countdown` (3,0 s, die Eröffnung kann **übersprungen** werden: `skip_reveal` → `start`) → `racing`. Optional vor dem Countdown: `ready` mit `race.hold` (bis 10 s, Paket 07). Pause: `RACE` → `PAUSE` (→ `SETTINGS` / `ASSISTS` / `HELP` und zurück; `RECONNECT` bei verlorenem Gerät) → `RACE` über `flow.resume` (Ausblendung 0,23 s). Fokusverlust: `RACE_INTRO` → (Skip ohne „gesehen“) → `PAUSE`.

## E2. Wirkung jeder Taste je Zustand (Tastatur / Controller)

| Zustand | Enter / A | Esc / B | Start (Controller) | Klick |
|---|---|---|---|---|
| `RACE_INTRO` | Skip (nicht als zweiter Tipp eines Doppeltipps) | Skip | Skip (wie Confirm) | **Skip** (nicht als Doppelklick) |
| `RACE` · `ready` + Hold | Enter/A/Start: `grid_start` (START RACE) | Esc: Pause · B: nichts | `grid_start` | Karte/START RACE |
| `RACE` · `countdown` | verschluckt | Esc: Pause (**nicht** in 0,4 s nach einem Skip) · B: nichts | **Pause** (nicht in 0,4 s nach einem Skip) | Karte (Reifen) |
| `RACE` · `racing` | Enter: Pause · A: Spieleingabe, keine Pause | Esc: Pause (nicht in 0,4 s nach einem Skip) · B: Spieleingabe, keine Pause | Pause | – |
| `PAUSE` (Liste) | Zeile wählen · `RESUME RACE` = fortsetzen | Fortsetzen | Fortsetzen | Zeile (nur Gerät, das pausiert hat) |
| `PAUSE` (Dialog RETRY / TRACK SELECT / MAIN MENU) | `NO` = abbrechen · `YES` = ausführen | abbrechen | abbrechen (= `NO`) | Knopf |
| `RECONNECT` | erst Platz nehmen, dann zurück (zwei Bestätigungen) | Verlassen fragen | wie Enter/A | – |

„Tastatur: Enter pausiert im `countdown` nicht“ ist Absicht (Enter ist Confirm); die Tastatur pausiert dort mit Esc.

## E3. Prüfpunkte (kein Soft-Lock)

| Lage | Weg heraus (gemessen, `intro_pause_probe.py`) |
|---|---|
| Eröffnung | eine Skip-Taste (Enter, A, Start, Esc, B, Klick) an jeder Stelle: Countdown nach 0,24 s, GO nach 3,0 s, genau ein Countdown und ein GO; acht Tipps hintereinander ändern nichts |
| Countdown pausiert | eine Eingabe (Esc, Start, B, Enter/A auf `RESUME RACE`) setzt fort, die pausierte Zeit zählt nicht mit (aktiver Countdown 2,92–2,93 s) |
| Dialog geöffnet | Esc/B oder `NO`: zurück auf die öffnende Zeile, das Rennen bleibt pausiert, danach **eine** Eingabe zum Fortsetzen |
| RETRY bestätigt | neue Eröffnung; ein zweites Confirm 0,12 s später überspringt sie nicht |
| Controller verloren im Countdown | `RECONNECT`, zwei Bestätigungen am neuen Gerät, zurück im Countdown, ein GO |

---

# Teil F — Paket 12: Rennergebnis und Zwischenwertung (Stand 2026-11-16, mit Nachtrag: Riff-Rewind-Weg vom Quick-Race-Finish)

Die Zustände und Eingaben der Ergebnisseiten, **nach** diesem Paket (Änderungen gegenüber `main @ 4298507` sind fett). Gemessen in der Engine: [07-menu-improvements.md](07-menu-improvements.md) Teil H, Matrix H4.1, Rohdaten `artifacts/results-standings/`.

## F1. Seitenfolge

```
RACE ─ (Ziel) ─► RACE_FINISH ─► [REWIND_OFFER ─► (REWIND_PLAY ─► REWIND_SAVE)] ─► RESULTS
RESULTS (Meisterschaft):  Finish ──PERFORMANCE──► Seite „Performance“ ──CHAMPIONSHIP STANDINGS──► STANDINGS ──NEXT RACE──► nächstes Rennen
                          Finish: NEXT RACE (oder CHAMPIONSHIP FINALE nach Rennen 5) · FULL RESULTS (Overlay: Rennergebnis + Tabelle) · PERFORMANCE
RESULTS (Quick Race):     Finish (RACE AGAIN · DIFFICULTY · TRACK SELECT · NEXT TRACK/WORLD SELECT · RESULTS · MAIN MENU · FULL RESULTS · **SAVED HIGHLIGHTS**)
                          ──RESULTS──► Seiten RESULTS ► PERFORMANCE ► WHAT'S NEXT ► PODIUM (Kreis; jede Seite hat dieselben Ausgänge)
                          **──SAVED HIGHLIGHTS──► REWIND_LIBRARY ──BACK TO RESULTS (Esc / B)──► dasselbe Finish (keine neue Enthüllung)**
                                                       └─ ein Highlight wählen ─► Wiedergabe ─► TRACK SELECT (wie immer, nicht mehr das Finish)
```
Das Angebot von Riff Rewind liegt **vor** den Ergebnissen; die Bibliothek erreicht man über `TRACK SELECT` **und, seit dem Nachtrag, vom Quick-Race-Finish** (`SAVED HIGHLIGHTS`, Spalte links neben dem zweiten Podiumsplatz). Eine Meisterschaft und Co-op bieten ihn nicht an: die Wiedergabe endet auf `TRACK SELECT`, das mit einem laufenden Meisterschaftsmodus nichts zu tun haben darf (`rewind_flow.command`: nur ein Quick-Race-Ergebnis ohne ausstehendes Angebot). Die ausführliche Rewind-Oberfläche folgt in Paket 14.

## F2. Wirkung jeder Taste auf dem Finish (Tastatur / Controller)

Quelle: Quelltext (`finish.lua`, `reveal.lua`); die in der Engine gemessenen Fälle stehen in F3.

| Lage | Enter / A | Esc / B | Y / Tab | Klick |
|---|---|---|---|---|
| Enthüllung läuft (bis 3,4 s, ohne Überspringen) | **überspringt nur** (auch der erste Druck eines Hämmerns) | überspringt nur | Tabellen auf/zu | überspringt und wirkt auf den Knopf unter dem Zeiger |
| gleich danach, **im Rhythmus des Hämmerns** (Abstand < 0,4 s zum vorigen verschluckten Druck) | **verschluckt** (Z-01) | – | – | – |
| ruhige Seite | der fokussierte Knopf (zuerst `NEXT RACE` / `CHAMPIONSHIP FINALE` / `RACE AGAIN`) | nichts | Tabellen auf | Knopf |
| Tabellen offen | wie auf der ruhigen Seite (der Knopf `CLOSE TABLES` schließt) | Tabellen zu | Tabellen zu | Knopf |
| Seite „Performance“ (Meisterschaft) | **öffnet auf `CHAMPIONSHIP STANDINGS` (Z-02)**; die Seite hat `RESULTS` und `MAIN MENU` | `CHAMPIONSHIP STANDINGS` | – | Knopf |
| Seite „Performance“ → `RESULTS` (zurück) | **das Finish öffnet auf der Primäraktion (Z-02)** | – | – | – |
| Quick-Race-Seiten | der Seitenknopf liegt auf jeder Seite an derselben Stelle (Enter, Enter blättert); der Fokus wird bewusst mitgenommen | `TRACK SELECT` | – | Knopf |
| Quick-Race-Finish: `SAVED HIGHLIGHTS` | mit der Tastatur ein Druck auf Hoch von `RACE AGAIN` (Fokus 1 → 7), Enter öffnet die Bibliothek, **kein** Rennstart | in der Bibliothek: zurück zum Finish | – | Knopf |

Die Fußzeile des Finish **nennt nur Tasten, die wirken** (Z-05): `ENTER / A  <Primäraktion>    Y / TAB  FULL RESULTS`, bei offenen Tabellen `… Y / TAB / ESC / B  CLOSE TABLES`.

## F3. Prüfpunkte (kein Soft-Lock, kein unbeabsichtigter Start)

| Lage | Verhalten (gemessen, `results_standings_probe.py`) |
|---|---|
| fünf Enter-Tipps im Abstand 0,12 s ab dem ersten Bild (Meisterschaft **und** Quick Race) | **0** Ladevorgänge (vorher 1, nach dem zweiten Tipp) |
| fünf Enter-Tipps nach der Enthüllung | genau **ein** Ladevorgang (`NEXT RACE` bzw. `RACE AGAIN`) |
| fünf Klicks auf `NEXT RACE` | genau ein Ladevorgang |
| fünf Enter-Tipps auf der STANDINGS-Seite | genau ein Ladevorgang (Doppeltipp-Schutz aus Paket 02) |
| Controller (uinput): A in der Enthüllung / B auf der ruhigen Seite / A auf `NEXT RACE` | überspringt nur / nichts / genau ein Ladevorgang |
| Esc in der Enthüllung / mit offenen Tabellen / auf der ruhigen Seite | überspringt nur / schließt nur / nichts |
| Quick-Race-Finish → `SAVED HIGHLIGHTS` → Esc | `REWIND_LIBRARY`, dann dasselbe Finish (Zustandsfolge `[REWIND_LIBRARY]`, `[RESULTS]`, 0 Ladevorgänge, dieselben sieben Aktionen); danach wiederholt Enter das Rennen (genau ein Ladevorgang) (`quick-library`). **Korrektur (Paket 13):** die damalige Angabe „`SHELL_REVEAL ready` sofort“ war ein Falsch-Positiv: die ganze 3D-Enthüllung lief nach dem Zurückkehren noch einmal ab (alle drei Podiumsplätze starteten bei 0,9 / 1,5 / 2,2 s Szenenzeit), `ready` erschien erst nach deren Ende. Behoben und mit der Szenenmarkierung `SHOW_PERFORM … skipped=true` geprüft, siehe Teil G |
| Esc im Auslaufen nach dem Ziel (`RACE_FINISH`, acht Drücke in 1,2 s) | nichts: `RACE_FINISH → REWIND_OFFER → RESULTS`, das Ergebnis wird festgeschrieben (741 Fans), Engine-Lauf `finish_back_mash_probe.py` |

# Teil G — Paket 13: Foto-Finish und Siegerehrung

Stand: 2026-11-16. Dieselbe Seite, dieselben Tasten wie in Teil F; was neu ist, ist die **Zeitachse der Bühne** und was ein Überspringen, ein spätes Esc und ein erneutes Betreten damit tun. Quelle: Quelltext (`finish.lua`, `podium_scene.lua`, `podium.lua`); gemessen mit `tools/validation/finish_call_probe.py` (Details: [07-menu-improvements.md](07-menu-improvements.md) Teil I).

## G1. Zeitachse des Rennpodiums (Szenenzeit, `podium.RACE_ENTER`)

| t | Bühne (3D) | Bildschirm (GUI) |
|---|---|---|
| 0,2 – 3,2 s | Kamerafahrt von links unten auf die Frontansicht | Schlagzeile (0,2 s) |
| 0,9 / 1,5 / 2,2 s | der Dritte, der Zweite, der Sieger treten auf und spielen ihre Einlaufanimation | Namensplatten 0,3 s später |
| **2,2 s** | **bei einem Foto-/Fast-Foto-Finish: ein einzelner weicher Lichtblitz** (`podium.flash`, kein Blitz mit REDUCED STAGE FLASHES / REDUCED MOTION) | **Plakette `PHOTO FINISH` / `RACE TO THE LINE` ab 2,55 s** (fällt ein, die Linie zeichnet sich in 0,7 s) |
| 2,9 – 3,5 s | – | Ergebniskarte |
| ab 3,3 s | Reaktionen der Zweit- und Drittplatzierten (Gesten, aus `core/reactions/podium.lua`), danach ein zweiter Zug | – |
| **7,4 s (Finale)** | **der Pokal ist oben: einmaliger warmer Schwenk des goldenen Hauptlichts** (`podium.glint`, nicht bei REDUCED STAGE FLASHES / REDUCED MOTION, nicht nach einem Skip) | – |
| **3,4 s** | – | **Ende der Enthüllung**: alle Steuerelemente sind bedienbar, `SHELL_REVEAL ready` |

## G2. Überspringen, spätes Esc, erneutes Betreten

| Lage | Wirkung | Gemessen (Fall) |
|---|---|---|
| Esc / Enter / A in der Enthüllung (< 3,4 s) | überspringt nur: Kamera, Platten, Plakette und Karte stehen sofort, **kein** Lichtblitz (mehr), **keine** Reaktion (mehr); jeder noch nicht aufgetretene Platz hält **sofort** seine Endpose (vorher spielte er seine Einlaufanimation noch einmal ab) | `skip-early`, `skip-mid`, `pad` |
| Esc / B nach der Enthüllung, während eine Reaktion läuft (ruhige Seite, Tabellen zu) | kein Zustandswechsel, kein Ladevorgang; **beendet die noch ausstehenden Gesten** und lässt die laufende in die Halteschleife zurückkehren (`state.podium_hush`; Enter / A behalten ihre Knopfbedeutung, mit offenen Tabellen schließt Esc nur diese) | `late-esc` |
| `PERFORMANCE` und zurück (Meisterschaft) | die 3D-Bühne bleibt bestehen (ein einziger Aufbau, keine zweiten Fahrer, keine zweite Einlaufanimation) | `repeat` |
| **`SAVED HIGHLIGHTS` und zurück (Quick Race)** | die Seite wird neu aufgebaut und gilt jetzt als **Wiederholung** (`state.finish_seen`): alle drei Plätze starten „übersprungen“, kein zweiter Lichtblitz, keine zweite Reaktion, keine zweite Enthüllung, `karts_live` bleibt 0 (**vorher: die ganze Enthüllung lief erneut ab**) | `replay`, `quick-library` (L-04) |
| REDUCED MOTION / REDUCED STAGE FLASHES | Plakette steht da, **kein** Lichtblitz, Kamera ohne Fahrt (bereits vorhanden) | `calm` |

# Teil H — Paket 14: Riff Rewind — Zustände, Tasten und Schutz

Stand: 2026-11-16. Dieselbe Zustandsmaschine wie in Teil A (Kanten E45–E57, E70–E78 unverändert, **keine neue Kante, kein neuer Zustand**); neu ist die Belegung der Tasten in den vier Rewind-Bildschirmen und was sie gegen gehämmerte Eingaben schützt. Quelle: Quelltext (`ui/rewind/{screen,model,pause}.lua`, `app/{rewind_flow,input_router}.lua`); gemessen in `tools/validation/rewind_access_probe.py` (siehe 07 Teil J).

## H1. Wirkung jeder Taste je Zustand

| Zustand | Enter / A | Esc / B | Space | Start (Pad) | ←/→ (Pfeile, D-Pad) | ↑/↓ | Klick | Zeiger bewegt |
|---|---|---|---|---|---|---|---|---|
| `REWIND_OFFER` | fokussierter Knopf (**WATCH HIGHLIGHTS** vorn, SKIP) | **SKIP** (verwirft) | = Enter | – | – | Fokus | Knopf unter dem Zeiger | Fokus folgt |
| `REWIND_PLAY` | fokussierter Knopf der unteren Leiste (anfangs **NEXT HIGHLIGHT**) | **END HIGHLIGHTS** (→ Speicherfrage) | **Pause** (neu, vorher = Enter = alles beenden) | Pause | Fokus **NEXT – PAUSE – END** | – | Knopf unter dem Zeiger (**ein Klick daneben tut nichts**, vorher beendete er alles) | Fokus folgt |
| `PAUSE` (Wiedergabe) | RESUME / SETTINGS / END HIGHLIGHTS / CONTROLS | RESUME | = Enter (Space nimmt die Wiedergabe wieder auf, solange RESUME fokussiert ist) | RESUME | – | Fokus | Knopf | Fokus folgt (vorhanden) |
| `REWIND_SAVE` | fokussierter Knopf (**DISCARD** vorn, SAVE HIGHLIGHTS, MANAGE SAVED HIGHLIGHTS bei voller Bibliothek) | **DISCARD** | = Enter | – | – | Fokus | Knopf | Fokus folgt |
| `REWIND_LIBRARY` | Knopf: Satz laden, **DELETE (erst `CONFIRM DELETE`, dann löschen)**, BACK | entschärft ein armiertes DELETE, sonst BACK | = Enter | – | Satz ↔ DELETE derselben Zeile | Zeile hoch/runter, **Spalte bleibt**; BACK zuletzt | Knopf | Fokus folgt |

Schutz gegen gehämmerte Tasten (`ui/rewind/model.lua` `swallow`): Angebot, Wiedergabe (nur Bestätigen) und Speicherfrage **schlucken** jeden Tastendruck (Enter / A / Space / Esc / B) in den ersten **0,5 s** nach dem Betreten und jeden weiteren, der **< 0,4 s** nach dem zuletzt geschluckten kommt (die Kette folgt dem Hämmern; ein Druck nach einer Pause im Rhythmus ist eine Antwort). Klicks sind nie geschluckt. Das Angebot erscheint von selbst (bei der Klassifikation: alle im Ziel oder 20 s nach dem letzten Zieleinlauf), die Speicherfrage nach dem Ende der Wiedergabe: ohne diesen Schutz beantwortete das Hämmern des Spielers beide.

## H2. Zustandsfolgen (RAN, `rewind_access_probe.py`, 1280×720)

| Eingabe | Zustandsfolge (der Rest der Spalte ist `REWIND_NATIVE`/`SHELL_REWIND_STATE`) |
|---|---|
| Ziel, fünf Highlights | `RACE_FINISH → RESULTS` (Live-Tabelle) `→ REWIND_OFFER` (bei der Klassifikation) |
| Ziel, **kein** Highlight (`racing.rewind_fixture=none`) | `RACE_FINISH → RESULTS`, kein Angebot, `pending=false` |
| Enter am Angebot, Enter, Enter, Enter, Enter, Enter (NEXT je 0,75 s) | `REWIND_OFFER → REWIND_PLAY → REWIND_SAVE`; `REWIND_NATIVE next` 1→2, 2→3, 3→4, 4→5, 5→6 (**done**) |
| Esc in der Wiedergabe, 0,12 s später Esc | `REWIND_PLAY → REWIND_SAVE` (die Frage bleibt stehen) |
| acht Enter / Esc im Abstand 0,12 s ab dem ersten Bild des Angebots | `REWIND_OFFER` bleibt (nichts gestartet, nichts verworfen) |
| Space → Down → Return → Esc → Esc | `REWIND_PLAY → PAUSE → SETTINGS → PAUSE → REWIND_PLAY` (derselbe Zusammenschnitt, fünf Clips, der Spieler am Leben) |
| Space → Down, Down → Return | `REWIND_PLAY → PAUSE → REWIND_SAVE` (der Spieler gestoppt, `pending=true`) |
| Speicherfrage → Discard / Save | `REWIND_SAVE → RESULTS`; Save: genau eine Datei, Discard: keine |
| Quick-Race-Finish → `SAVED HIGHLIGHTS` → DELETE, DELETE | `RESULTS → REWIND_LIBRARY` (BACK TO RESULTS), die Datei erst nach dem zweiten Tipp weg |
| zweites Rennen (RACE AGAIN) | gleiche Bildschirme, derselbe Ablauf, **nichts** vom ersten Rennen übrig (`pending=false`, `error=nil`, kein Spieler, kein Bibliotheks-Rücksprung) |

# Teil I — Paket 15: Meister-Finale — Zustände, Tasten und der Weg zurück

Stand: 2026-11-16. Dieselbe Zustandsmaschine wie in Teil A (`RESULTS → CHAMPIONSHIP_CEREMONY` E66–E68, `CHAMPIONSHIP_CEREMONY → CHAMPIONSHIP_SETUP / CAREER` E97, E100, E103, E104 unverändert, **keine neue Kante, kein neuer Zustand**); neu ist, was die Tasten im Finale tun, und dass das Finale seinen Rückblick in **derselben** optionalen Ebene trägt wie bisher die Tabelle (`tables_open`). Quelle: `game/ui/championship/ceremony.lua`, `game/ui/common/navigation.lua`, `game/app/input_router.lua`; gemessen mit `tools/validation/demo_finale_probe.py`.

## I1. Der Weg (CODE, RAN)

`RESULTS` (Rennen 5, `run.completed`, gespeichert) → Primäraktion **CHAMPIONSHIP FINALE** (`champ_ceremony`; kein Zwang, kein Selbststart) → `CHAMPIONSHIP_CEREMONY` (3D-Show 9,5 s Szenenzeit, `podium.FINAL.done`) → **CELEBRATE & CONTINUE** (`champ_done`, markiert die Zeremonie gesehen und speichert) → Hub (`CHAMPIONSHIP_SETUP`: neue Meisterschaft vorn, **WATCH THE FINALE** als zweite Zeile) → BACK / Esc → `MAIN_MENU`. Eine nicht angesehene Zeremonie bleibt im Hub vorn (**WATCH THE FINALE** primär), das Hauptmenü bietet für eine beendete Serie **kein** `CONTINUE CHAMPIONSHIP` an (`model.resumable`: `run.completed` → nein). Wiederholter Aufruf: ja, vom Hub aus; eine gesehene Show steht sofort im Endzustand (`state.ceremony_skip = run.ceremony_seen`), der Rückblick ist derselbe.

## I2. Wirkung jeder Taste im Finale

| Taste | Show läuft (vor 9,5 s, nicht übersprungen) | Show vorbei oder übersprungen, Rückblick zu | Rückblick offen |
|---|---|---|---|
| Enter / A | überspringt die Show (nur das; Folgedrücke im Takt 0,4 s werden verschluckt) | fokussierter Knopf (**CELEBRATE & CONTINUE** zuerst, dann **RECAP & STANDINGS**, **MY RACING CAREER**) | derselbe fokussierte Knopf |
| Esc / B | überspringt die Show (einmal, gehämmert nur einmal) | **verlässt das Finale zum Hub** (dasselbe wie CELEBRATE & CONTINUE; die Fußzeile sagte bisher auch hier `SKIP SHOW`) | **schließt nur den Rückblick** |
| **Tab / Y** (neu) | öffnet den Rückblick über der Show | öffnet ihn | schließt ihn |
| **RB / LB / Bild↓ / Bild↑** (neu) | wie Tab / Y | wie Tab / Y | wie Tab / Y |
| Klick | Knopf unter dem Zeiger (überspringt dabei die Show und wirkt, wie bisher) | Knopf unter dem Zeiger | Knopf unter dem Zeiger |
| ←/→ (Pfeile, D-Pad) | Fokus der drei Knöpfe | Fokus | Fokus |

Fußzeile (`ceremony_model.footer`): `ENTER / A  CONTINUE    Y / TAB  RECAP & STANDINGS    ESC / B  SKIP SHOW` solange die Show läuft; `… ESC / B  CONTINUE` danach; `… Y / TAB  CLOSE RECAP    ESC / B  CLOSE RECAP` bei offenem Rückblick. **Tab und Y taten im Finale bisher nichts** (R-07 aus Teil A: `nav.paging` war dort falsch, und `menu_tab` wurde nur in Einstellungen und Hub zu `page_next`); jetzt öffnet `nav.tabs` (Finale und Rennziel mit 3D-Podium) die Ebene, `nav.paging` gilt zusätzlich für das Finale (Schultertasten, Bild-Tasten).

## I3. Prüfpunkte (RAN, `demo_finale_probe.py`)

| Prüfpunkt | Fall | Ergebnis |
|---|---|---|
| Esc + Enter sind die **einzigen zwei Eingaben** bis zum Hub; der Rückblick öffnet sich nie von selbst | `skip` S01–S03 | siehe 07 K4 |
| Tab öffnet, Tab schließt, Esc mit offenem Rückblick schließt **nur** den Rückblick (das Finale bleibt, nichts wird gespeichert oder verlassen) | `recap` R08–R11 | siehe 07 K4 |
| Controller ohne Tastatur: A überspringt, Y öffnet, B schließt nur den Rückblick, RB öffnet, LB schließt, A führt zum Hub | `pad` P01–P06 | siehe 07 K4 |
| Zeiger: Klick auf RECAP & STANDINGS öffnet, CLOSE RECAP schließt, CELEBRATE & CONTINUE verlässt | `mouse` M01–M04 | siehe 07 K4 |
| Echte gespeicherte Serie: Hauptmenü → Hub → Finale → Rückblick → Hub → Hauptmenü; erneut ansehen; **Neustart derselben Engine auf demselben Profil** (Laden vom Datenträger): kein `CONTINUE`, Hub merkt „gesehen“, derselbe Rückblick | `series` V01–V28 | siehe 07 K4 |
| Gehämmertes Esc / Enter im Finale (fünf Drücke in 0,6 s) überspringt einmal und verlässt nichts (Paket 13, nach dieser Änderung erneut gemessen) | `finish-call-smoke finale-mash`, `finale-enter`, `finale-deliberate` | siehe 07 K4 |

