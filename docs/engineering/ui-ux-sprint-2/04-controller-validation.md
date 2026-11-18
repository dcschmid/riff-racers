# 04 — Controller-Validierung (Phase I, L2)

Stand: 2026-11-12. Alle Läufe: Radeon 890M (Vulkan), verschachteltes Xwayland, **echter Linux-Joystick-Treiber über ein virtuelles uinput-Xbox-Pad**
(`tools/validation/virtual_gamepad.py`), keine Skript-Eingaben ins Spiel. Rohlogs lokal unter `build/evidence/ui-sprint-2-controller.log` und
`build/evidence/ui-sprint-2-baseline-check.log`. Das ist **keine Prüfung auf echter Steam-Deck-Hardware** und kein Test mit physischen Controller-Familien.

## 1. Ergebnis der vierzehn Pfade aus Abschnitt L2

| # | Pfad | Nachweis | Status |
|---|---|---|---|
| 1 | Spiel starten | `menu-gamepad-smoke`: B überspringt das Intro, A auf dem Titel, Hauptmenü | **PASS** |
| 2 | Meisterschaft öffnen | `championship-ui-smoke --device gamepad`: Hub per Pad erreicht (Log: `SHELL_STATE CHAMPIONSHIP_SETUP`, Fokus 3 → 2 → 1) | **PASS** (nach Reparatur der Probe, s. Abschnitt 2) |
| 3 | Fahrer auswählen | gleiche Probe: 4×3-Fahrerwahl per Pad, Wahl und Rückkehr in den Hub (`SHELL_CHAMP_ACTIONS champ_driver:*`) | **PASS** |
| 4 | Schwierigkeit wählen | Quick Race: `menu-gamepad-smoke` bestätigt eine Stufe und startet; Meisterschaft: alle fünf Stufen per Pad durchgeschaltet (`SHELL_CHAMP_TIER` encore, legendary_set, warm_up, opening_act, headliner) | **PASS** |
| 5 | Rennen starten | beide Probes erreichen `RACE_LOADING` → `RACE_INTRO` → `RACE` nur per Pad | **PASS** |
| 6 | Rennen pausieren | `menu-gamepad-smoke`: Start → `PAUSE`, danach Start zweimal (Resume/Pause) | **PASS** |
| 7 | Einstellungen öffnen und schließen | `menu-gamepad-smoke`: Settings aus der Pause, Master-Lautstärke links/rechts, B zurück auf die Pausenzeile; `settings-gamepad-smoke` (native Xbox-Belegung, Achsen, Capture/Konflikt/Swap, Reset, Trennen/Neuverbinden, Mausrad) | **PASS** |
| 8 | Rennen fortsetzen | `menu-gamepad-smoke`: B und Start setzen fort; Retry/Main Menu fragen, B bricht ab, rechts + A bestätigt | **PASS** |
| 9 | Rennergebnis ansehen | `show-input --device gamepad` (Ergebnis-Eingaben: Skip, Details, Wiederöffnen, sofortiges gesperrtes Rennen 4, keine Doppelpunkte); Solo-Ergebnis: `menu-finish-smoke` | **PASS** (Meisterschaft und Solo: `menu-finish-smoke` nach Reparatur) |
| 10 | Meisterschaft fortsetzen | `championship-ui-smoke --device keyboard` besteht inklusive „resume" (Befehl `champ_resume:*`, nach der Umstellung auf Position 1); das Pad-Pendant besteht nach Reparatur der Probe ebenfalls | **PASS** (Tastatur und Pad) |
| 11 | Riff Rewind öffnen und verlassen | `tests/rewind_input.lua` (Controller-/Tastatureingaben als Unit-Test); **seit Paket 14 nativ gemessen** (`tools/validation/rewind_access_probe.py`, echte Rennen, virtuelles uinput-Pad: A startet, A = NEXT, Start pausiert und setzt fort, B beendet, ein sofortiges zweites B beantwortet die Speicherfrage nicht, überlegtes B verwirft; dazu Tastatur und Zeiger, [07](07-menu-improvements.md) Teil J) | **PASS** (Pad virtuell; echte Hardware **NOT TESTED**) |
| 12 | Demo-Abschluss erreichen | `show-input --device gamepad`: Zeremonie, Klassifikation, Replay, Karriere, Trophäe verdient/gesperrt, Zurück; Fixture mit fünf Rennen, 120 Punkte unveränderlich | **PASS** (Fixture, kein Fünf-Rennen-Durchlauf) |
| 13 | Credits öffnen | `menu-gamepad-smoke`: sechs Sektionen mit LB/RB, Liste, Detail, Lizenzleser mit Scroll, B eine Ebene zurück | **PASS** |
| 14 | Spiel regulär beenden | Befehl `quit` → `sys.exit(0)` (ein Befehl, keine Bestätigung); kein Probe-Lauf, weil er die Probe beendet | **NOT TESTED** (Stand Paket 19: **PASS** mit der Rückfrage, Controller und Exit-Code 0, siehe Teil C Zeile 12) |

Zusätzlich bestanden: `input-smoke` (Tastatur: Start, Beschleunigung, geladener Drift, Pause/Resume, Recovery, Restart) und Trennen des Pads während eines gehaltenen Sticks im
Hauptmenü (Fokus hört auf zu wiederholen; Teil von `menu-gamepad-smoke`).

## 2. Vier zunächst fehlgeschlagene Probes — vorbestehend, danach repariert

Im ersten Lauf schlugen vier Probes fehl. Um eine Regression auszuschließen, wurden die Änderungen am Spielcode zurückgestellt und dieselben Probes auf dem **unveränderten Ausgangsstand** (`406a0d0`) gestartet:
**identischer Fehler**. Danach wurden die Ursachen gesucht und **ausschließlich die Probes** korrigiert (keine Spiel-Änderung). Alle vier bestehen nun.

| Probe | Fehler vorher | Ursache (belegt) | Korrektur in der Probe |
|---|---|---|---|
| `championship-ui-smoke --device gamepad` | `Timeout SHELL_STATE PAUSE`; im Log danach `SHELL_DISCONNECTED RACE` | Das Abmelden kam **nach** dem Fehler (Aufräumen der Probe), nicht davor. Tatsächlich schluckt der Router in der Startphase (`countdown`) alle Bestätigungs-Tasten, darunter `pad_start`, damit wiederholtes Überspringen nicht das Pausenmenü öffnet (`input_router.lua`); die Probe drückte Start nach 2 s | wartet auf `SHELL_RACE_PHASE racing` (an drei Stellen) |
| `menu-finish-smoke` | `Timeout SHELL_RESULT_PAGE podium` | Nach dem Zieleinlauf kommt das Riff-Rewind-Angebot (`REWIND_OFFER`) vor den Ergebnissen; die Probe stammt aus der Zeit davor | überspringt das Angebot mit Esc (= „SKIP"), falls es erscheint; sucht es ab `RACE_FINISH`, weil der Zustand vor dem bereits vorgerückten Log-Cursor gedruckt wird |
| `menu-smoke` | `Intro should last about 8 s, took 26 s` | die Probe maß die Introdauer **inklusive ihrer eigenen drei Screenshots** (je ≈ 6 s im verschachtelten Xwayland); das Intro selbst dauert ≈ 8 s | misst `SHELL_STATE TITLE` auf einem eigenen Thread; wiederholt den Versuch bis zu dreimal, wenn ein Fremdereignis das Intro in < 2 s übersprungen hat (Log: `SHELL_INPUT INTRO [right] [key_d]`, eine echte Taste vom Nutzer-Keyboard im Fokus des verschachtelten Fensters) |
| | danach weitere veraltete Annahmen auf dem Weg | (a) `SHELL_STATE RACE` ohne Zeilenende trifft auch `RACE_INTRO`: nach einem Retry läuft wieder die Intro, das „Pause"-Esc der Probe übersprang sie nur; (b) die Gameplay-Einstellungen haben jetzt fünf Zeilen (DRIVING ASSISTS und DRIVER REACTIONS sind dazugekommen), „REPLAY INTRO" ist Zeile 5; (c) pro Taste kann die Menü-Wiederholung (0,32 s Engine-Zeit) zweimal auslösen, wenn die Log-Bestätigung der Probe spät kommt, und die Pause-Fokussuche pendelte dann zwischen zwei Zeilen | (a) Helfer `reach_live_race` überspringt die Intro und wartet auf das laufende Rennen; (b) vier Downs; (c) `engine.max_time_step=0.05` nur für den „journey"-Lauf |
| `settings-gamepad-smoke` | Assertion nach dem Remap | Die Standardbelegung hat sich geändert: `pad_west` (X) gehört von Haus aus zu PIT, die Zuweisung an DRIFT öffnet korrekt den Swap-Dialog („A conflict requires an explicit swap"); außerdem hat die Gamepad-Seite jetzt vier Belegungszeilen vor „RESET BINDINGS" | bestätigt den Swap mit JA und prüft auch die getauschte PIT-Belegung; erreicht die Reset-Zeile über die Zeilenzahl aus dem Log; wartet auf das asynchrone Speichern |

**Wichtig zur Einordnung:** Hinter dem Pad-Fehlalarm steckte also kein Spielfehler. Alle vier Ursachen lagen in veralteten Annahmen der Probes und in der Zeitkopplung an die Log-Ausgabe. Eine Beobachtung bleibt für Spieler relevant und ist in
[11-open-issues.md](11-open-issues.md) vermerkt: Auf diesem Rechner skippen echte Tastendrücke des Nutzers (und das Tastaturmodul-Interface) Intro-Screens im verschachtelten Fenster; die Probes sind jetzt dagegen gehärtet.

## 3. Tastatur / Maus

| Probe | Ergebnis | Anmerkung |
|---|---|---|
| `championship-ui-smoke --device keyboard --size 1280x800` | **PASS**: Hub, Fahrerwahl, fünf Stufen, Ein-Tasten-Start, unabhängiges Quick Race, Resume, Tabelle, Karriere/Trophäen/Filter/Zurück, Neustart-Abbruch | Der erste Lauf endete nach 37 s mit einem **Engine-Startabsturz** (`profiler_basic.cpp:718: Assertion td->m_CurrentSample != 0`, Defold-Profiler, vor dem ersten Menü). Der Wiederholungslauf bestand; einmalig, nicht reproduziert |
| `menu-smoke` | **PASS** nach Reparatur der Probe (Abschnitt 2) | Vorher **FAIL** („Intro should last about 8 s, took 26.3 s"), auf dem Ausgangsstand identisch (25,9 s) |
| `input-smoke` | **PASS** | Tastatur: Start, Beschleunigung, Drift/Boost, Pause/Resume, Recovery, Restart |
| `menu-shots`, `select-shots`, `shell-shots` (Settings), `setup-shots`, `results-shots` | Exit 0, Tastatur/Maus-Navigation innerhalb der Probes | Knotenzahlen unverändert (Hauptmenü 96, Settings 271, Select max. 153/159/169); Ergebnis-Seite 146 statt 147 (entfallene Footer-Warnung) |

## 4. Fokus- und Eingabeverhalten (Unit-Ebene)

`tests/input_devices.lua` (33 Prüfungen: Zuweisung, Analog, gehaltene Eingaben, Hot-Plug, Navigation), `tests/shell.lua` (Analogschwelle, Repeat, Trennen, Proxy-Abbruch),
`tests/championship_navigation.lua`, `tests/championship_setup.lua` (78 Prüfungen), `tests/lobby_router.lua` (45 Prüfungen). Gehaltene Eingaben müssen über Screenwechsel zum Neutralzustand
zurückkehren (`common/navigation.lua`); Bestätigungs-Aliase teilen pro Gerät ein Release-Gate, damit eine Eingabe nicht doppelt bestätigt.

## 5. Offenes in der Ergonomie

* Das Footer-Hinweisband zeigte dauerhaft „UNMAPPED INPUT DEVICE" für ein Gerät, das nur ein Tastaturmodul war (A-04). Jetzt nur noch bei echter Eingabe des ungemappten Geräts.
* Controller-Glyphen: positionsgezeichnete Flächentasten und Wörter für Bumper/Trigger; es gibt **keine** Controller-Familien-Erkennung (kein Xbox-/PlayStation-/Deck-Glyphensatz). Das war bewusst
  und verhindert falsche Beschriftung; ein familienabhängiger Satz wäre ein eigener Auftrag mit Hardware-Test.
* Nicht geprüft: Wechsel Controller ↔ Maus ↔ Tastatur im selben Menü (die Eingabeklassen sind getrennt, das Verhalten ist durch `view.input_kind` und die Footer-Umschaltung implementiert, aber nicht erneut native getestet).

---

# Teil B — Pilotfälle Controller-First-Navigation (Paket 02)

**Stand:** 2026-11-13, Branch `ui-ux-sprint-2-package-02-controller-focus` (Basis `main @ edeedcc`). Befund, Modell und Regeln: [03-navigation-flow.md](03-navigation-flow.md) Teil B.

## B1. Methode und Grenzen

* **Werkzeug:** `./tools/defold focus-gamepad-smoke` (`tools/validation/focus_gamepad_probe.py`). Echter Linux-Joystick-Treiber über ein virtuelles uinput-Xbox-Pad (`virtual_gamepad.py`), einzelne Tastaturtasten über XTest für den Gerätewechsel, private Xvfb-Sitzung, isoliertes Profil, Defold-Debug-Engine.
  Die Probe wertet nur Engine-Logzeilen aus (`SHELL_STATE`, `SHELL_FOCUS`, `SHELL_CONFIRM`, `SHELL_INPUT`); Ausgabe je Fall `PASS`/`FAIL` plus Messwert, Tabelle in `focus-gamepad-results.json`. Mit `RIFF_FOCUS_STRICT=0` läuft sie ohne Fehlercode, damit ein Stand **vor** der Änderung gemessen werden kann.
* **Vorher-Stand:** unveränderter `main @ edeedcc`, gebaut nach `build/focus-baseline` (eingefroren als `build/focus-baseline-frozen`), **dieselbe** Probe, `RIFF_FOCUS_STRICT=0`. Nachher-Stand: der Branch, gebaut nach `build/focus-after`.
* **Schnelle Tipps:** Jeder Druck wird gehalten, bis die Engine ihn meldet (`SHELL_INPUT`), erst danach beginnt die Pause bis zum nächsten Druck. Das ist nötig: ein 40-ms-Druck liegt auf dem Software-Rasterizer unter einem Frame und **geht verloren**. Der erste Messlauf von P7/P9 mit solchen Kurztipps
  hat deshalb den Fehler F4 verfehlt (P9 bestand fälschlich) und mich zu einer falschen Entscheidung verleitet, die ich nach der Korrektur zurückgenommen habe. Die „60 ms“ und „300 ms“ in den Fallnamen sind die **Pausen nach der Engine-Meldung**; der Abstand der Drücke im Spiel ist um die Rückmeldezeit größer.
* **Maus und Folgefälle:** Der Maus-Doppelklick (P10) nutzt XTest in der privaten Sitzung; jeder Klick wird wie die Pad-Tipps gehalten, bis die Engine ihn meldet, und die Freigabe wird abgewartet (der Mauszustand wird ebenfalls pro Frame gelesen). Im Pause-Menü bedient nur das Gerät, das pausiert hat; für P10 wird das Rennen daher komplett per Tastatur gestartet und mit Esc pausiert.
  Die Fälle K1–K3 starten eine zweite Engine mit `racing.boot_mode=ui_kit racing.ui_kit_page=focus` (Entwickler-QA-Blatt). Die Engine gibt unter dem Probe-Schalter `SHELL_SEND <Befehl>` (jeder von einem Bildschirm gesendete Befehl) und `SHELL_CONFIRM_GAP <s> <double>` (Abstand der letzten zwei Bestätigungen) aus.
  Doppeltipp-Fälle (M10, T1–T3) sind „nicht anwendbar“, wenn der **gesehene** Abstand das 0,4-s-Fenster überschreitet (langsame CPU-Rasterisierung bei großen Fenstern).
* **Anzeige:** Xvfb mit CPU-Rasterisierung (`QA DIAGNOSTIC` der Werkzeuge). Das ist **kein** GPU-/Leistungstest. Die Zahlen zu Fenstern, Framezeiten und Draw Calls wurden **nicht** gemessen (`NOT TESTED`); gemessen wurden nur GUI-Knoten aus `SHELL_NODES`.
* **Nicht ausgeführt:** der Fall „QUIT“ (beendet den Prozess, den die Probe überwacht), echte Hardware, Controller anderer Familien, zwei gleichzeitige Pads (siehe B5).

## B2. Pilotfälle, Vorher und Nachher (1280×720, je ein Lauf)

Vorher: `build/evidence/focus-before/`. Nachher (Endstand): `build/evidence/focus-final/focus-1280x720/` (je `run.out`, `focus-gamepad-results.json`, Logs); ein früherer Nachher-Lauf (`focus-after/`, vor der Diagnosezeile `SHELL_CONFIRM_GAP`) hatte dieselben Ergebnisse. Im Repository: `artifacts/focus/`. Alle Läufe 2026-11-13, gültige Anzeige (Sitzung nicht gesperrt, `LockedHint=no`).
`v:` = Vorher-Messwert, `n:` = Nachher-Messwert, wenn er sich unterscheidet.

| Fall | Beschreibung | Vorher | Nachher | Messwert |
|---|---|---|---|---|
| M1 | Hauptmenü allein mit Controller erreichen (B Intro, A Titel) | PASS | PASS | Befehle `[play, championship, career, coop_lobby, settings, credits, quit]` |
| M2 | frischer Besuch fokussiert Zeile 1 | PASS | PASS | 1 |
| M3 | B aus SETTINGS: Fokus zurück auf SETTINGS | **FAIL** | PASS | v: erwartet 5, gemessen 1 / n: erwartet 5, gemessen 5 |
| M4 | Besuch über den Titel: wieder Zeile 1 | PASS | PASS | 1 |
| M5 | Doppeltipp (60 ms) auf CREDITS: genau ein Wechsel | PASS | PASS | `[SHELL_STATE CREDITS]` |
| M5b | B aus CREDITS: Fokus zurück auf CREDITS | **FAIL** | PASS | v: erwartet 6, gemessen 1 / n: 6 |
| M10 | Doppeltipp (300 ms) Titel → Hauptmenü: zweiter Tipp wählt nichts | **FAIL** | PASS | v: Zustände `[MAIN_MENU, TRACK_SELECT]` / n: `[MAIN_MENU]`, gesehener Abstand 0,356 s (Menü 0,35–0,41 s nach dem ersten Tipp) |
| M6 | D-Pad 1,0 s gehalten: Wiederholrate | PASS | PASS | 7 Schritte |
| M6b | kein Schritt nach dem Loslassen | PASS | PASS | 7 vor, 7 nach 0,3 s |
| M7 | D-Pad unten + Stick oben gehalten: nur die neueste Richtung wiederholt | **FAIL** | PASS | v: `[6,1,1,6,1,1,6,1,6,1,6,1,1,6,1]` / n: `[6,6,6,6,6,6,6,6]` (7 Zeilen; 6 = hoch, 1 = runter) |
| M8 | Pad abziehen im Menü: Spiel läuft weiter | PASS | PASS | Prozess lebt |
| M8b | nach Neuverbinden: erster D-Pad-Druck = eine Zeile | PASS | PASS | Fokus 1 → 2 |
| M9 | Tastatur und Pad abwechselnd: vier Einzelschritte | PASS | PASS | n: Fokus 2 → `[3,4,3,2]` |
| P1 | Start öffnet Pause, Fokus auf RESUME | PASS | PASS | 1 |
| P2 | Dialog öffnet auf NO | PASS | PASS | Fokus 1 |
| P2b | Dialogtiefe 1 (neue Diagnose) | N/A | PASS | `depth=1` |
| P3 | B bricht ab, Fokus zurück auf RETRY | PASS | PASS | erwartet 3, gemessen 3 |
| P3b | Dialogtiefe 0 (neue Diagnose) | N/A | PASS | `depth=0` |
| P4 | A auf NO bricht ab, Fokus zurück auf RETRY | PASS | PASS | 3 |
| P5 | drei schnelle Tipps auf RETRY senden nie den Neustart | PASS | PASS | kein `SHELL_STATE` |
| P9 | Doppeltipp (60 ms) JA bei RETRY: Intro wird nicht übersprungen | **FAIL** | PASS | v: `[RACE_INTRO, RACE]` / n: `[RACE_INTRO]` |
| P6 | D-Pad rechts: Fokus auf JA | PASS | PASS | 2 |
| P7 | Doppeltipp (60 ms) JA bei MAIN MENU: Befehl einmal gesendet | PASS | PASS | 1 × `MAIN_MENU`, 1 × `showcase`; Wechsel v: 0,31 s, n: 0,25–0,30 s (zwei Läufe) |
| P8 | zweiter Tipp wirkt nicht auf das Hauptmenü dahinter | **FAIL** | PASS | v: `[MAIN_MENU, TRACK_SELECT]` / n: `[MAIN_MENU]` |

**Nachtrag (Folgeauftrag, 2026-11-13): weitere Ziele und der QA-Fokusfall.** „Vorher“ = Stand nach den ersten vier Commits (`build/evidence/focus-t-head/`, `artifacts/focus/results-before-followup.json`; P10 vorher aus `run-before-p10-guard-on.txt`).

| Fall | Beschreibung | Vorher | Nachher | Messwert |
|---|---|---|---|---|
| T1 | Doppeltipp (≈ 0,3 s) auf QUICK RACE: der zweite Tipp wählt nicht RACE SETUP | **FAIL** | PASS | v: `[TRACK_SELECT, DIFFICULTY]` / n: `[TRACK_SELECT]` |
| T2 | Doppeltipp auf RACE SETUP: der zweite Tipp startet nicht das Rennen | **FAIL** | PASS | v: `[DIFFICULTY, RACE_LOADING, RACE_INTRO]` / n: `[DIFFICULTY]` |
| T3 | Doppeltipp (60 ms) auf JA bei TRACK SELECT: der zweite Tipp wählt nicht RACE SETUP | **FAIL** | PASS | v: `[TRACK_SELECT, DIFFICULTY]` / n: `[TRACK_SELECT]` |
| P10 | Maus-Doppelklick (80 ms) auf JA bei MAIN MENU: der zweite Klick wählt nichts auf dem Hauptmenü dahinter | **FAIL** | PASS | v: `SHELL_SEND [main_menu, coop_lobby]` / n: `[main_menu]` |
| K1 | QA-Fokusseite: erster Fokus auf NORMAL | – | PASS | 1 |
| K2 | D-Pad ×5: besucht `2, 5, 1, 2, 5`, nie die übersprungene (3) oder unsichtbare (4) Zeile | **FAIL** auf dem alten Blatt (alle fünf Zeilen fokussierbar: `[2,3,4,5,1]`) | PASS | n: `[2,5,1,2,5]` |
| K3 | D-Pad ×3 aufwärts: `2, 1, 5` | **FAIL** (`[5,4,3]`) | PASS | n: `[2,1,5]` |

**Nachtrag 2 (Meisterschaft, Karriere, Co-op).** „Vorher“ = Stand `7fd5b32` (isoliert gebaut, `build/focus-before2-frozen`), „Nachher“ = Endstand, 1280×720, `artifacts/focus/results-before-championship-coop.json` / `results-after-championship-coop.json`:

| Fall | Beschreibung | Vorher | Nachher | Messwert |
|---|---|---|---|---|
| C1 | Doppeltipp (≈ 0,3 s) auf WORLD CHAMPIONSHIP: der zweite Tipp wählt nichts auf dem Hub | **FAIL** | PASS | v: `SHELL_SEND [championship, champ_start]`, Zustände `[CHAMPIONSHIP_SETUP, RACE_LOADING]` / n: `[championship]`, `[CHAMPIONSHIP_SETUP]` |
| C2 | Doppeltipp auf MY RACING CAREER | **FAIL** | PASS | v: `[career, career_world:metal]` / n: `[career]` |
| C3 | Doppeltipp auf CO-OP: der zweite Tipp lässt niemanden beitreten | **FAIL** | PASS | v: `p1=joined:CONTROLLER 1` / n: `p1=empty p2=empty` |
| C4 | Doppeltipp auf CONTINUE in der Lobby (Tastatur und Pad bereit): der zweite Tipp wählt keinen Modus | **FAIL** | PASS | v: `[COOP_SELECT, TRACK_SELECT]`, gesendet `coop_single` / n: `[COOP_SELECT]` |

(Der erste Vorher-Lauf von C3 bestand fälschlich: mein Muster für die Lobby-Zeile erkannte `CONTROLLER 1` mit Leerzeichen nicht; korrigiert und neu gemessen. C4 hing im ersten Entwurf vom Ausgang von C3 ab und startet jetzt in einer frischen Lobby.) Gesehene Abstände 0,34–0,37 s. Probe jetzt 35 Fälle, strikt **35 PASS** (1280×720); der Vorher-Lauf endete nach den C-Fällen an einem Engine-Fehler (28 Fälle aufgezeichnet, C1–C4 vollständig); die Größen 1280×800, 1920×1080, 2560×1600 und die echte GPU wurden für C1–C4 **nicht** erneut gemessen (`NOT TESTED`).

**Nachtrag 3 (Einstellungen, Credits, Rewind-Bibliothek, Assists).** „Vorher“ = Stand `1a3ff80` (`artifacts/focus/results-before-settings-credits-rewind.json`, `run-before-c8.txt`), „Nachher“ = Endstand (`results-after-39-cases.json`), 1280×720:

| Fall | Beschreibung | Vorher | Nachher | Messwert |
|---|---|---|---|---|
| C5 | Doppeltipp (≈ 0,3 s) auf SETTINGS: der zweite Tipp ändert nichts | PASS (kein Effekt) | PASS | ein Aufbau, ein Fokusereignis, kein Dialog; Schutz der Einheitlichkeit halber |
| C6 | Doppeltipp auf CREDITS: der zweite Tipp wirkt nicht | **FAIL** | PASS | v: zwei `SHELL_CREDITS_MODE` (erneutes Wählen der ersten Sektion) / n: eins |
| C7 | Doppeltipp auf SAVED HIGHLIGHTS: der zweite Tipp wirkt nicht in der Bibliothek | **FAIL** | PASS | v: `[rewind_library, rewind_back]`, `[REWIND_LIBRARY, TRACK_SELECT]` / n: `[rewind_library]`, `[REWIND_LIBRARY]` |
| C8 | Doppeltipp auf DRIVING ASSISTS: der zweite Tipp schaltet keine Hilfe um | PASS (kein Effekt) | PASS | `[ASSISTS]`, ein Aufbau; Fokus vorher 7; **kein Code geändert** |

(Ein erster Entwurf von C5 meldete fälschlich einen Effekt: `SHELL_SETTINGS_SAVE_STATE` wird beim Aufbau ausgegeben; die Probe zählt jetzt Fokusereignisse. Der erste C8-Entwurf traf nicht die Assists-Schaltfläche und startete stattdessen das Rennen, daher die Navigation über START RACE nach links.) Gesehene Abstände 0,35–0,36 s. Probe jetzt **39 Fälle, strikt 39 PASS** (1280×720). C5–C8 wurden in den anderen Größen und auf der echten GPU **nicht** gemessen (`NOT TESTED`).

**Ergebnis:** Erster Stand: 24 Fälle, vorher **6 FAIL** (M3, M5b, M10, M7, P9, P8) und 2 N/A, nachher 24 PASS. Folgestand: 31 Fälle (24 + T1–T3, P10, K1–K3), vorher 10 FAIL (die sechs plus T1, T2, T3, P10), nachher **31 PASS** (1280×720, strikt, Exit 0).
Die **Sperre nach dem Senden** im Pause-Dialog ist **entfernt**: P7 (Pad) und P10 (Maus) liefen mit und ohne Sperre (`racing.focus_sent_guard=0`) und ergaben dieselben Messwerte (`artifacts/focus/run-before-p10-guard-on.txt` / `-guard-off.txt`: je `[main_menu, coop_lobby]`).
In einem früheren Lauf (vor der Korrektur der Kurztipps) war P8 vorher zufällig PASS: der Fehler ist zeitabhängig (Wechselzeit 0,14–0,31 s).

**GUI-Knoten** (`SHELL_NODES`, aus den Logs): Hauptmenü 95 vorher und nachher, Pause-Liste 76, Pause-Dialog 70, Titel 111, Streckenwahl 143/153, Schwierigkeit 109, Credits 177, Einstellungen 270: alle **unverändert**.

**Bilder** (im Repository: `artifacts/focus/`; Rohläufe Nachher `build/evidence/focus-final/focus-1280x720/`, Vorher `build/evidence/focus-before/`; je 1280×720, Xvfb):
`main-menu-after-settings.png` (vorher Fokus auf Zeile 1, nachher auf SETTINGS), `pause-dialog-open.png` (Dialog auf „KEEP RACE“), `pause-dialog-cancelled.png` (Fokus auf RETRY),
`hints-after-keyboard.png` und `hints-after-controller.png` (Fußzeile folgt dem zuletzt benutzten Gerät: ARROWS / WASD · ENTER · ESC bzw. D-PAD / STICK · A · B). Die Hinweistexte sind vorher und nachher wortgleich.
Übernommen sind nur die Bilder, die einen Unterschied oder die Hinweisleiste belegen (`before-main-menu-after-settings.png`, `after-*.png`), dazu die Ergebnistabellen und Läufe (`results-*.json`, `run-*.txt`) und das Navigationsexperiment (`nav_probe.lua`, `nav_probe-output.txt`).

## B5. Manuelle Testfälle (nicht simulierbar oder nicht ausgeführt)

Alle Fälle: `NOT TESTED`. Vorbereitung: Build des Branches, `./tools/defold run --display real`, Profil ohne Spielstand (`--config=racing.preferences=<name>`). Erwartet ist jeweils das Verhalten der Pilotfälle in B2.

| ID | Fall | Schritte | Erwartet | Warum nicht automatisch |
|---|---|---|---|---|
| MT-1 | Controller-Familien | PlayStation-, Switch-Pro-, Xbox-Pad und Steam Deck (eingebaut) nacheinander: Intro mit unterem/rechtem Flächenknopf, Hauptmenü, Pause öffnen, Dialog öffnen und abbrechen | der **untere** Knopf bestätigt, der **rechte** geht zurück; die Fußzeile nennt `A`/`B` (D-04: auf Nicht-Xbox-Pads sind das Positionen) | keine Hardware |
| MT-2 | Echtes Abziehen im Menü | Hauptmenü, Stick nach unten halten, USB-Stecker ziehen; neu einstecken; weiternavigieren | Fokus hört beim Abziehen auf zu wandern, nach dem Einstecken bewegt der erste Druck eine Zeile; kein Absturz, keine Warnzeile für ein gemapptes Gerät | uinput bildet nur das Entfernen des Geräts ab, keinen elektrischen Kontaktverlust |
| MT-3 | Bluetooth-Standby | Funk-Pad 5 Minuten liegen lassen, aufwecken, im Menü navigieren | wie MT-2 | Hardware, Zeit |
| MT-4 | Zwei Pads | zwei Pads verbinden; im Hauptmenü abwechselnd bewegen und bestätigen | jedes Pad bewegt den Fokus um genau eine Zeile; beide Bestätigungen zusammen öffnen **einen** Bildschirm; die Hinweisleiste folgt dem zuletzt benutzten Gerät | Zwei virtuelle Pads wurden nicht kombiniert |
| MT-5 | Maus im Pilot | Klick auf eine Hauptmenü-Zeile; Doppelklick auf „YES“ im Pause-Dialog (Rennen mit Tastatur gestartet, mit Esc pausiert); Mausbewegung ohne Klick | Klick fokussiert und wählt; der zweite Klick des Doppelklicks wählt auf dem Hauptmenü dahinter **nichts**; es gibt **keinen** Hover (nicht implementiert) | echte Maus am Desktop (P10 lief mit XTest) |
| MT-6 | Gerätewechsel am echten Desktop | Pad, dann echte Tastatur, dann Maus im Hauptmenü und im Pause-Dialog | Fußzeile wechselt je Gerät (ARROWS / WASD · ENTER · ESC ↔ D-PAD / STICK · A · B); Fokus bleibt; keine doppelte Wirkung | XTest ist keine echte Tastatur |
| MT-7 | Schnelle Eingabe von Hand | Hauptmenü: A zweimal schnell (< 0,3 s) auf dem Titel; JA im Pause-Dialog zweimal schnell (RETRY und MAIN MENU); B mehrfach schnell im Dialog | nach dem Titel und nach JA wählt der zweite Tipp nichts; das Intro läuft weiter; B bricht nur den Dialog ab | menschliches Timing |
| MT-8 | Kleine Auflösungen am Gerät | Steam-Deck-Fenster 1280×800 im Spielmodus | Fußzeile und Dialog ohne Überlappung (die Probe prüft die Fokuslogik, nicht das Layout am Gerät) | Hardware; kein Steam-Deck-Preset in diesem Sprint |

## B3. Regression der bestehenden Controller-/Menü-Probes

Router, `navigation.lua`, `view.lua`, Streckenwahl und Schwierigkeit sind gemeinsamer Code; deshalb wurden alle Probes, die durch Hauptmenü, Pause oder die Setup-Bildschirme laufen, auf dem Endstand ausgeführt (Xvfb, Exit 0 = PASS; je ein Lauf, `build/evidence/focus-regress3/`, `focus-regress4/`).
**Das volle `./tools/validate` wurde in diesem Folgeauftrag auf Wunsch des Projektinhabers nicht erneut ausgeführt** (`NOT RUN`). Der letzte volle Lauf (345 s, Exit 0) liegt **vor** dem Folgeauftrag (Router-Fix); danach geändert: `flow.lua`, `view.lua`, Streckenwahl, Schwierigkeit, QA-Blatt, Router (Klicks). Stattdessen liefen die betroffenen Lua-Module einzeln
(`ui_focus` 137, `pause_model`, `controls_model`, `ui_kit`, `ui_motion`, `ui_accessibility`, `ui_contrast`, `lobby_router`, `championship_navigation`, `select_model`, `setup_model`, `settings_model`, `credits_ui`, `rewind_input`, Shell-Vertrag und Geräte-Tests) und `tests/test_validate_suite.py`: alle **PASS**; Semgrep (499 Dateien): **0 Findings**.

| Probe | Ergebnis | Anmerkung |
|---|---|---|
| `./tools/defold build` | **PASS** (36–37 s) | |
| `smoke` | **PASS** (305 s) | `RUNTIME PASS: five drivers, Bullet ground/ramp queries, three valid laps` |
| `input-smoke` | **PASS** (41 s) | |
| `focus-gamepad-smoke` | **PASS** (157 s, 31 Fälle) | |
| `menu-gamepad-smoke` | **PASS** (66 s) | nach einer Wartezeit in der Probe (s. u.) |
| `menu-smoke` | erster Lauf **Engine-Absturz** (`VK_ERROR_DEVICE_LOST`, Software-Vulkan beim Rennladen), Wiederholung **PASS** (127 s) | |
| `assists-smoke`, `settings-smoke`, `settings-gamepad-smoke`, `championship-ui-smoke` (Tastatur und Pad), `menu-finish-smoke` | **PASS** (53 / 74 / 55 / 113 / 109 / 310 s) | |
| `pre-race-smoke`, `settings-hud-smoke`, `hud-shots` (1280×800) | erster Lauf **FAIL** (Probe drückte < 0,4 s nach der Vorigen), nach Anpassung **PASS** (70 / 73 / 219 s) | Eintrittsschutz auf Streckenwahl/Schwierigkeit, nicht Spielfehler |
| `setup-shots`, `select-shots`, `shell-shots`, `results-shots`, `menu-shots`, `title-shots` (1280×800) | **PASS** (86 / 59 / 152 / 158 / 35 / 42 s) | Bilder **nicht** neu durchgesehen |
| `coop-smoke` | **PASS** (Folgeauftrag, vorher **FAIL, vorbestehend**) | Ursache gefunden und in der **Probe** behoben: Nach dem Zieleinlauf kommt das Riff-Rewind-Angebot (`REWIND_OFFER`) vor den Ergebnissen (`Timeout SHELL_RESULT_PAGE standings`, identisch auf dem Ausgangsstand); die Probe überspringt es jetzt mit Esc (wie `menu_finish_probe.py`). Dazu drei Anpassungen an meine Verhaltensänderungen (0,6 s Pause auf der Co-op-Auswahl und im Hauptmenü, `main_focus(…,'play')` statt Zeile 1). Zwei Wiederholungen scheiterten an `VK_ERROR_DEVICE_LOST` (Software-Vulkan). Ausgabe: `CO-OP NATIVE PASS` |
| `intro-lifecycle-smoke` (**neu in `./tools/defold` verdrahtet**, 1280×800) | **PASS** (zuvor nie ausgeführt) | `INTRO LIFECYCLE PASS: focus loss skips without seen, paused countdown, resume, retry replays intro, new skip, one GO per session and abort to menu`; die 0,5-s-Wartezeit nach Retry-JA ist damit bestätigt |
| `rewind_probe.py` (echtes 3-Runden-Rennen, Highlights, Speichern, Laden) und `rewind_library_probe.py` | **PASS** (285 s und 16 s) | nicht in `./tools/defold` verdrahtet, direkt gestartet |
| `settings-smoke`, `settings-gamepad-smoke`, `settings-hud-smoke`, `menu-smoke`, `menu-gamepad-smoke`, `select-shots`, `shell-shots`, `results-shots` (1280×800), `menu-finish-smoke` | **PASS** | `settings-hud-smoke` erst nach einer Wartezeit in der Probe (sie drückte 0,2 s nach dem Betreten der Co-op-Lobby) |
| `coop-shots` (1280×800), `show-input` (Pad und Tastatur), `show-review`, `menu-gamepad-smoke`, `championship-ui-smoke` (Pad und Tastatur) | **PASS** | `coop-shots` erst nach einer Wartezeit in `to_lobby` (die Probe drückte 0,35 s nach dem Betreten der Lobby, das gilt jetzt als Doppeltipp) |

**Probes, die wegen der Verhaltensänderungen angepasst wurden:** `menu_probe.py`, `settings_hud_probe.py` (Fokus kehrt zurück, `main_focus(run,'play',…)`); `menu_probe.py`, `menu_gamepad_probe.py`, `championship_ui_probe.py`, `pit_shots_probe.py`, `assists_probe.py`, `pre_race_probe.py`, `settings_hud_probe.py`, `hud_shots_probe.py` (0,6 s Pause nach einem Bildschirmwechsel, der mit einer Bestätigung begann, bevor die nächste kommt);
`coop_probe.py` (ausgeführt, PASS), `coop_shots_probe.py` (ausgeführt, PASS) und `intro_lifecycle_probe.py` (gleiche Wartezeit; jetzt als `./tools/defold intro-lifecycle-smoke` verdrahtet und ausgeführt, PASS). **Nicht ausgeführt:** `pit-shots`, `ui-kit-shots`, `show-input`, `show-review`, `audio-smoke`, `automation-smoke` u. a. (`NOT TESTED`).

## B4. Pilotprobe in mehreren Fenstergrößen und auf der echten GPU (Endstand, strikt)

`RIFF_FOCUS_SIZE=<WxH>`, Xvfb-Bildschirm gleicher Größe (CPU-Rasterisierung), 31 Fälle, `artifacts/focus/results-after-<größe>.json`. Fußzeile, Dialog und Hauptmenü wurden in 1280×720 durchgesehen (Bilder oben); in den anderen Größen prüft die Probe nur Fokus und Eingabe, **nicht das Layout**.

| Größe | Ergebnis | Besonderheit |
|---|---|---|
| 1280×720 (Xvfb) | 31 PASS | |
| 1280×800 (Steam-Deck-Größe) | 30 PASS, 1 N/A | P10: Pixelposition nur für 1280×720 festgelegt |
| 1920×1080 | 30 PASS, 1 N/A | P10 wie oben; ein Wiederholungslauf stürzte in der Race-Szene mit `VK_ERROR_DEVICE_LOST` ab (Software-Vulkan, kein Spielfehler), der nächste lief durch |
| 2560×1600 (native Auflösung des Entwicklerrechners) | 27 PASS, **4 N/A** | M10, T1, T2: gesehener Abstand 0,43–0,49 s liegt über dem 0,4-s-Fenster (die langsamen Software-Frames strecken den Abstand und den Übergang auf 0,58–0,61 s); der zweite Tipp gilt per Definition als gewollt. Nicht anwendbar, **nicht bestanden**; P10 wie oben; der erste Lauf stürzte ebenfalls mit `VK_ERROR_DEVICE_LOST` ab, der Wiederholungslauf lief durch |
| **echte GPU** (AMD Radeon 890M, RADV; verschachteltes Xwayland, 1280×720, `artifacts/focus/results-after-gpu-1280x720.json`) | **31 PASS** | M10: gesehener Abstand 0,32 s, JA → Hauptmenü **0,15 s** (Xvfb: 0,25–0,33 s) |

**Folgerung für das Fenster.** Mit der GPU liegt der Wechsel bei 0,15 s und das Fenster (0,4 s) hat reichlich Spielraum; bei CPU-Rasterisierung und sehr großen Fenstern kann der Wechsel das Fenster überschreiten.
Die Konstanten stehen an einer Stelle (`focus.DOUBLE_TAP`, `focus.CARRY_AGE`); eine Verlängerung vergrößert zugleich das Fenster, in dem ein bewusster zweiter Tipp verworfen wird.

## B6. Abnahmekriterien (Definition of Done)

| Kriterium | Status | Beleg |
|---|---|---|
| Pilot-Menü ist ausschließlich mit Controller erreichbar und wieder verlassbar | **PASS** | M1 (Intro B, Titel A), M3/M4/M5 (A auf Zeilen, B zurück zum Titel); alle Größen und echte GPU; `QUIT` nicht ausgeführt |
| Kein Fokus auf unsichtbaren/deaktivierten Elementen | **PASS** (Beleg im Entwickler-QA-Blatt) | `UNIT` plus `ENGINE` K1–K3 (überspringbare und unsichtbare Schaltfläche werden nie fokussiert, eine deaktivierte **mit** Erklärung schon); in den Spielbildschirmen gibt es kein solches Element (11 D-03) |
| Modal kehrt zum sinnvollen Ausgangsfokus zurück | **PASS** | P3, P3b, P4 (Engine), `UNIT` für Kennung-Wiederherstellung und Fallback |
| Gehaltene und schnelle Eingaben erzeugen keine unbeabsichtigten Doppelbestätigungen | **PASS** für Hauptmenü, Streckenwahl, Schwierigkeit und Rennintro (M5, M10, P5, P8, P9, T1–T3, P10, M6, M7); Ergebnisse haben einen eigenen Schutz (`NOT TESTED` nativ); **offen** für Meisterschaft, Karriere, Co-op u. a. (11 D-01); M10/T1/T2 bei 2560×1600 N/A | 04 B2, B4 |
| Keine Änderungen an `game.project` oder bestehenden Eingabeaktionen | **PASS** | `git diff main -- game.project game/main/controls.input_binding` ist leer (SHA-256 `game.project` unverändert `ce8129984f02d4da…`) |


# Teil C — Paket 19: Controller-only Ende zu Ende auf dem Endstand (Stand 2026-11-17)

Auftrag des Abschlusspasses: die Wege Start, Meisterschaft, Fahrer, Schwierigkeitsgrad, Strecke, Rennen, Pause / Einstellungen, Ergebnisse, Riff Rewind, Demo-Abschluss, Credits und Beenden **nur mit einem Controller** prüfen, jeweils nur die tatsächlich vorhandenen Wege. Teil A oben (14 Pfade, Sprint 2) und Teil B (Paket 02) bleiben als Verlauf stehen; **dieser Teil ist der Stand des Endcodes** (Spielcode `edb189d`, kein Spielcode in diesem Pass geändert).

## C1. Methode

| Punkt | Angabe |
|---|---|
| Gerät | virtuelles **Linux-Xbox-Pad über uinput** (`tools/validation/virtual_gamepad.py`): der echte Joystick-Treiber des Kernels, die Engine liest es wie ein physisches Pad. Die Pad-Fälle schicken **keine** Tastatur- und Zeigerereignisse; wo eine Zeile Tastatur oder Zeiger nennt, prüft die Probe diese Geräte ausdrücklich |
| Anzeige | verschachteltes Xwayland (privates Display, nichts erreicht den Desktop), Radeon 890M über Vulkan, Debug-Engine, Fenster 1280×720 bzw. 1280×800 (je Probe) |
| Gültigkeit | jeder Schritt lief unter der **Anzeigewache** ([10](10-performance.md) A2, `artifacts/final-qa/chain.py`): ein Versuch zählt nur, wenn der Bildschirm 10 s vorher und während des ganzen Laufs an und entsperrt war. Die Wache hat in diesem Pass **viele Versuche verworfen** (Zahlen in [11](11-open-issues.md) U4); ein Schritt, der erst im zweiten oder dritten Versuch gültig war, steht als „Versuch n“ in der Tabelle |
| Echte Rennen | Riff Rewind, Ergebnisse und Meisterschaft laufen in echten Rennen der Engine (Einrunden-Rennen des vollen Feldes bzw. ein Zwölfer-Zieleinlauf), nicht gegen Attrappen |
| Quelle der Tabelle | **erzeugt** aus `artifacts/final-qa/data/status.jsonl` (`final_matrix.py`); was dort kein gültiger Lauf ist, steht als `NOT TESTED` bzw. `NOT RUN` |

## C2. Die Wege (Controller-only) und ihr Ergebnis

<!-- MATRIX:controller:BEGIN -->

| Weg (nur Controller) | Probe | Ergebnis |
|---|---|---|
| 1 Start: Intro B, Titel A, Hauptmenü | `menu-gamepad-smoke` | **PASS** |
| 2 Meisterschaft: Hub, Fortsetzen, Tabelle, Karriere | `championship-ui-smoke --device gamepad` | **PASS** |
| 3 Fahrer: 4×3-Wahl, Vorschau, Zurück | `championship-ui-smoke`, `driver-select-smoke pad` | **PASS** |
| 4 Schwierigkeitsgrad: fünf Stufen | `championship-ui-smoke`, `track-select-smoke pad` | **PASS** |
| 5 Strecke: Welt, Strecke, gesperrte Strecke | `track-select-smoke pad`, `menu-gamepad-smoke` | **PASS** |
| 6 Rennen: Vorrennansicht, Reifenwahl, Start, Fahren | `pre-race-view-smoke pad-rain`, `menu-gamepad-smoke` | **PASS** |
| 7 Pause und Einstellungen | `menu-gamepad-smoke`, `settings-gamepad-smoke`, `intro-pause-smoke --devices pad` | **PASS (Versuch 2)** |
| 8 Ergebnisse (Rennen, Zwischenwertung) | `show-input --device gamepad`, `results-standings-smoke pad-win` | **PASS** |
| 9 Riff Rewind: Angebot, Wiedergabe, Speichern, Bibliothek | `rewind-access-smoke pad` (echtes Rennen) | **PASS** |
| 10 Demo-Abschluss: Finale, Rückblick, Trophäe | `demo-finale-smoke pad`, `championship-overview-smoke pad` | **PASS** |
| 11 Credits | `menu-gamepad-smoke` (Bumper, Liste, Leser, B) | **PASS** |
| 12 Beenden (QUIT fragt zuerst; NO / B behalten; JA beendet mit Exit 0) | `menu-gamepad-smoke` (neu in Paket 19) | **PASS** |
| 13 Boxenstopp-Bedienung mit dem Pad | `pit-gamepad-probe` | **PASS** |
| 14 Fokusmodell: Wiederholung, Doppeltipp, Dialogrückkehr | `focus-gamepad-smoke` (39 Fälle) | **PASS (Versuch 2)** |

<!-- MATRIX:controller:END -->

## C3. Was sich gegenüber Teil A geändert hat

* **Pfad 14 aus Teil A („Spiel regulär beenden“) war `NOT TESTED`** (der Befehl beendet die Probe selbst). Seit Paket 04 fragt `QUIT` vorher (NO ist vorgewählt); `menu-entry-smoke` prüft das mit Tastatur und Zeiger. **In diesem Pass** endet `menu-gamepad-smoke` mit dem Pad-Weg: Pad wieder anstecken, `QUIT` mit D-Pad anwählen, A öffnet die Frage mit Fokus auf NO, **B lässt das Spiel weiterlaufen**, erneutes A, D-Pad rechts, A auf YES: die Engine endet mit **Exit-Code 0** (Zeile 12 der Tabelle; Commit `b43b99a`).
* **Riff Rewind** (Pfad 11 aus Teil A: nur als Unit-Test belegt) ist seit Paket 14 nativ gemessen und wird hier auf dem Endstand mit **neun Fällen in echten Rennen** wiederholt (Zeile 9 und [11](11-open-issues.md) U4).
* **Credits** (Pfad 13) und **Pause / Einstellungen** (Pfad 6, 7) laufen in derselben durchgehenden Pad-Reise von Intro bis Beenden (`menu-gamepad-smoke`: Intro B, Titel A, Hauptmenü, Streckenwahl mit gesperrter Strecke, Schwierigkeit, Rennintro, Rennen, Pause, Controls, Einstellungen, Retry- und Hauptmenü-Rückfrage, Credits mit Bumpern, Trennen, Wiederanstecken, Beenden).

## C4. Nicht getestet (`NOT TESTED`)

Echte Controller-Hardware (nur das virtuelle Xbox-Pad), PlayStation- und Nintendo-Belegungen (die Beschriftung `A` / `B` hat keine Familienerkennung, D-04), Steam Deck, zwei Pads gleichzeitig im Co-op als **echte** Geräte (`coop-smoke` besteht in diesem Pass mit zwei virtuellen Pads, Tastatur und Pad, Hot-Plug, Reconnect, Pause-Besitz, Fünf-Strecken-Tour und Neustart, aber ohne physische Hardware), der Wechsel Controller ↔ Maus ↔ Tastatur am **echten** Desktop (O-16), Windows und macOS, ein Lauf mit angestecktem **und** laufendem Laptop-Tastaturmodul als „Controller 0“ (es erzeugt auf diesem Rechner die Meldung „unmapped input device“, siehe A6 oben).

## C5. Reproduzieren

```
python3 docs/engineering/ui-ux-sprint-2/artifacts/final-qa/chain.py T1        # Stufe 1 in Prioritätsreihenfolge (kurze Schritte); --only <Schritt> für einzelne
python3 docs/engineering/ui-ux-sprint-2/artifacts/final-qa/final_matrix.py build/evidence/pkg19/status.jsonl controller
./tools/defold menu-gamepad-smoke      # die durchgehende Pad-Reise einschließlich Beenden (Bildschirm an und entsperrt)
```
