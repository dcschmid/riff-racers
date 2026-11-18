# UI/UX-Sprint 2 — Polish, Accessibility, Controller, Vector Fonts, echter Fullscreen

Stand: 2026-11-12. Sprint 2 (Branch `ui-ux-sprint-2`, Ausgangspunkt `main @ 406a0d0`) ist **in `main` gemergt und gepusht** (`65bdcd0`). Der Nachtrag **Sprint 2b** (unten) ist ebenfalls in `main` gemergt (Fast-Forward von `7b67993` auf `76650ae`) und auf Wunsch des Projektinhabers gepusht. Defold 1.14.1, Radeon 890M.
`game.project` ist unverändert (`git diff 406a0d0 -- game.project` ist leer); Gameplay-, KI-, Boxen-, Wetter-, Meisterschafts-, Rewind-, Audio-, Modell- und Streckenpfade ebenfalls
(`git diff 406a0d0 HEAD` über `game/core/{ai,kart,pit,weather,championship,rewind,audio,race,racers,scoring,progression}`, `game/worlds`, `game/content`, `assets` hat 0 Zeilen).

## Kurzfassung

Das UI war nach fünf Iterationen, dem Rework 2.0 und dem 3D-Podium bereits weit. Dieser Sprint hat deshalb **geprüft statt neu gezeichnet**: ein vollständiges Inventar mit frischen Aufnahmen bei drei Auflösungen,
**neun reale Befunde** (A-01…A-09), davon eine unleserliche Überlagerung (S1), behoben bzw. dokumentiert, zwei neue automatische Tests (WCAG-Kontrast, tatsächliche Glyphhöhe), ein **echter Fenstermanager-Fullscreen für Linux**
(auf deinen Wunsch, mit nativer Extension), ein **Vector-Font-Pilot** (in Sprint 2 integriert, aber aus; in Paket 18 neu gemessen und **zurückgebaut**, nicht empfohlen) und eine ehrliche Statusliste dessen, was **nicht** getan oder nicht getestet wurde.

## Dokumente

| Datei | Inhalt |
|---|---|
| [01-ui-audit.md](01-ui-audit.md) | **Paket 00:** Audit des Standes `9c41263` (Screens, HUD, Sonderzustände, Daten, Risikokarte R-01…R-24, Probe-Ergebnisse); Anhang A: Befunde A-01…A-09 aus Sprint 2 |
| [02-design-system.md](02-design-system.md) | **Teil A:** Bestand, Änderungen (Token, Tests, Werkzeug), bewusst Nichtvereinheitlichtes; **Teil B (Paket 01):** neue Tokens, Bausteine, Weltvariante, Pilot (Controls), Tests und Messwerte; **Teil C (Paket 03):** Layout-/Safe-Area-Richtlinien, Befund, Piloten (Driving Assists, Renn-HUD), Messmethode |
| [03-navigation-flow.md](03-navigation-flow.md) | **Teil A (Paket 00):** Zustände, 27×27-Übergangsmatrix mit 116 Kanten, Eingabezahlen der Kernpfade, Prüfpunkte; **Teil B (Paket 02):** Befund, tatsächliche Eingabebelegung, Fokusmodell, Wiederholung, Doppeltipp, Hinweise, Piloten; **Teil E (Paket 11):** Eröffnung, Countdown und Pause: Zustandsfolge, Wirkung jeder Taste je Zustand, Prüfpunkte; **Teil F (Paket 12):** Rennergebnis und Zwischenwertung: Seitenfolge, Wirkung jeder Taste auf dem Finish, Prüfpunkte gegen unbeabsichtigtes Starten; **Teil G (Paket 13):** Foto-Finish und Siegerehrung: Zeitachse des Rennpodiums, Wirkung von Skip, spätem Esc und erneutem Betreten; **Teil H (Paket 14):** Riff Rewind: Wirkung jeder Taste je Rewind-Zustand, Eintrittsschutz gegen gehämmerte Tasten, gemessene Zustandsfolgen; **Teil I (Paket 15):** Meister-Finale: Weg, Wirkung jeder Taste je Zustand (Tab / Y / RB / LB neu), Prüfpunkte |
| [04-controller-validation.md](04-controller-validation.md) | 14 Controller-Pfade; vier zunächst fehlerhafte Probes: Gegenprobe auf dem Ausgangsstand und Reparatur; **Teil B (Paket 02):** 24 Pilotfälle vorher/nachher, Methode, manuelle Testfälle; **Teil C (Paket 19):** Controller-only Ende zu Ende auf dem Endstand, 14 Wege einschließlich Riff Rewind in echten Rennen und Beenden per Controller (erzeugt aus den Rohdaten) |
| [05-accessibility.md](05-accessibility.md) | Lesbarkeit, Bewegung, Bedienung, Orientierung, Speichern; **Abschnitt 6 (Paket 16):** Stand der Einstellungen: Bereiche, alle 29 Optionen mit Wertebereich, Voreinstellung und Wirkzeitpunkt, Speicherregeln; **Abschnitt 7 (Paket 17):** vollständige UI-Matrix (22 Oberflächen × 7 Kriterien mit Beleg je Zelle), Reduktionsvertrag je Option, acht Befunde mit Messwerten, Gameplay-Accessibility nur als UI-Integrationsstatus, Kontrastnachweis (49 Token-Paare, 51 Bildschirmmessungen), Controller-Nachweis, `NOT TESTED`; **Abschnitt 8 (Paket 19):** was auf dem Endstand erneut belegt wurde |
| [06-vector-fonts.md](06-vector-fonts.md) | **Teil A:** Pilot aus Sprint 2 und die drei Korrekturen daran (u. a. vertauschte Glyph-Bank-Größen); **Teil B (Paket 18):** isolierter A/B mit FreeType-Referenz bei drei Auflösungen: Pixelhöhe, Schärfe, Kontrast, Umbruch, Glyphenabdeckung, Streupixel bei Outline, Speicher, Frametime, Draw Calls, OpenGL; Kriterien, Entscheidung **nicht empfohlen**, Rückbau, `NOT TESTED` |
| [07-menu-improvements.md](07-menu-improvements.md) | behobene Defekte, echter Fullscreen, Steam-Deck-Kriterien; **Teil B (Paket 04):** Hauptmenü und Modusauswahl: Befund (vier gemessene Verhaltensfehler), Änderungen, Eingabezahlen, Tests, Bilder, Risiken; **Teil C (Paket 05):** Fahrerwahl und Kart-Vorschau: Befund (sechs gemessene Fehler), Änderungen, Tests, Bilder, Risiken; **Teil D (Paket 06):** Streckenwahl und Schwierigkeitsauswahl: Befund (vier Darstellungsmängel, Daten und Rundenzuordnung korrekt), Änderungen, Eingabewege, Tests, Bilder, Risiken; **Teil E (Paket 07):** Vorrennansicht (Grid-Panels), Wetterprognose und Reifenwahl: Befund (die Wahl ließ sich mit keinem Gerät ändern, das Panel verdeckte das eigene Kart), Änderungen, Tests, Bilder, Risiken; **Teil F (Paket 08):** Meisterschaftsübersicht und Fortsetzen-Flow: Befund (Gesamtstand nur als Randtext, beendete Serie wie eine Startseite, unlesbarer und nicht fortsetzbarer Spielstand unsichtbar), Änderungen, Screen-Flow, Eingabezahlen, Tests, Bilder, Risiken; **F8 (Nachtrag 2026-11-15):** Standings einer nicht fortsetzbaren Serie (zwei Defekte), Wiederholung bei entsperrtem Bildschirm, fünf echte Rennen (`championship-smoke`); **Teil G (Paket 11):** Rennintro, Start-Countdown und Pausenmenü: Befund (vier gemessene Mängel: Esc-Hämmern öffnet Pause, Controller-Start pausiert den Countdown nicht, Skip-Hinweis fest und schlecht lesbar, Klick überspringt nicht), Änderungen, Zustandsübergangs-Matrix, Bilder, Risiken; **Teil H (Paket 12):** Rennergebnisse und Meisterschafts-Zwischenwertung: Befund (sieben gemessene Mängel: gehämmertes Enter startet das nächste Rennen unbesehen, Fokus auf MAIN MENU, abgeschnittene Ergebniszeile, kein Abstand zur Spitze, tote Taste in der Fußzeile, Pfeil auf dem ersten Buchstaben, Esc im Auslaufen verliert das Rennen), Nachtrag (Riff-Rewind-Zugang auf dem Quick-Race-Finish, Rivalen-Zeile aus der Live-Sitzung, Karte mit Platzänderung in der Engine), Änderungen, 21-Fälle-Probe, Bilder, Risiken; **Teil I (Paket 13):** Foto-Finish und Siegerehrung: Befund (sechs Mängel: Foto-Finish unsichtbar, Enthüllung läuft nach `SAVED HIGHLIGHTS` erneut, gehämmertes Esc im Finale bis zum Titelbild, Champion-Platte verdeckt, übersprungenes Podium jubelt noch einmal, Rivalen ohne Wirkung auf die Gesten), Plakette und Lichtblitz aus den vorhandenen Riff-Rewind-Grenzen, Änderungen, 28 Engine-Läufe, Bilder, Risiken; **Teil J (Paket 14):** Riff Rewind: Einstieg, Highlight-Auswahl und Playback-Bedienung: Befund (sieben gemessene Mängel: das Angebot nennt nur die Zahl, Enter / Space / Klick beenden den ganzen Zusammenschnitt, Tastatur ohne Pause, die Speicherfrage wird unbesehen beantwortet, gehämmerte Tasten entscheiden das Angebot, Bibliothek mit DELETE ohne Rückfrage und überdeckter Zeile, keine Hilfezeilen), Liste der echten Highlights, NEXT / PAUSE / END mit Tastatur, Pad und Zeiger, Eintrittsschutz, Änderungen, Engine-Matrix mit echten Rennen, Bilder, Risiken; **Teil K (Paket 15):** Metal-World-1-Demo-Finale: Befund (vier Mängel: kein Rückblick auf die fünf Strecken und keinen Trophäenstatus, die Fußzeile nennt `Y / TAB`, das nichts tat (R-07), `ESC / B SKIP SHOW` in jedem Zustand, `1 WINS`), Rückblick aus echten Daten in der bestehenden optionalen Ebene, Tab / Y, 104 Engine-Prüfungen gegen ein unabhängiges Orakel (Titelgewinner, verlorener Titel, **echte gespeicherte Serie mit Neustart**, Pad, Zeiger, Skip), fünf echte Rennen, Bilder, `BLOCKED`: Wunschliste und Weltenvorschau; **Teil L (Paket 16):** Einstellungen: Befund (vier Mängel, darunter der Tausch-Dialog der Belegungen / F-09), Änderungen, Engine- und Unit-Tests, Bilder, Risiken; **Teil M (Paket 17):** Credits, Nebendialoge und Reduktionsoptionen: Befund (Pflichtblitz im Intro, Credits glitten trotz REDUCED MOTION, 16 Gleitwege an `motion.travel` vorbei, Pulse und Wackeln ohne `calm()`, REDUCED BRIGHT EFFECTS nur in den Credits, fehlende Lizenzdatei löste einen Lua-Fehler aus), Credits-Prüfung, Bestandsaufnahme aller Nebendialoge, Änderungen, Engine-Beweis `calm-smoke`, Risiken |
| [08-hud-improvements.md](08-hud-improvements.md) | HUD-Prüfung D1–D4; **Teil B (Paket 09):** Core-HUD neu gemessen (Zeit ab 10:00, OFF TRACK, Fahrlinie), Karte rechts und kleiner, Frametimes HUD an/aus; **Teil C (Paket 10):** taktisches HUD: Inventar, Zustands-/Prioritätentabelle, Reifen-Anzeige, `OPTIONAL`-Kicker mit der echten Boxen-Taste, angeforderter Stopp (Befund: nie angezeigt), Schaden-Callout, 3/9/11 Runden, Audit und Bilder |
| [09-visual-comparison.md](09-visual-comparison.md) | **Teil A (Paket 00):** visuelle Baseline in drei Größen mit Bildindex und Grenzen; Teil B: Vorher/Nachher Sprint 2; **Teil C (Paket 03):** Layout bei 1280 × 800, 1280 × 720, 1920 × 1080 (und 2560 × 1600), vorher/nachher gemessen; **Teil F (Paket 19):** Endstand gegen die Baseline bei drei Größen: Bildmatrix, Layoutaudit (0 Befunde), Paarbilder |
| [10-performance.md](10-performance.md) | **Teil A (Paket 00):** Messmittel, Gültigkeitsregel, Build/Validate, GUI-Knoten, Draw Calls, Rennen, Menüs, Latenzen, Ladezeiten; Teil B: Sprint 2; **Teil D (Paket 11):** Knoten und Bildzeit der Eröffnung, A/B; **Teil F (Paket 19):** Vorher/Nachher auf der Radeon 890M, interleaved gegen einen frisch gebauten Baseline-Stand (Rennen, Menüs, Knoten, Draw Calls, Reaktionszeiten) |
| [11-open-issues.md](11-open-issues.md) | **Teil A (Paket 00):** Freigaben, `game.project`-Baseline, Risikoregister, Konfliktflächen zur Asset-Pipeline, `NOT TESTED`; Teil B: Sprint 2/2b; Teil C (Paket 01); **Teil D (Paket 02):** offene Punkte D-01…D-09; **Teil E (Paket 03):** E-01…E-10; **Teil F (Paket 04):** F-01…F-08; **Teil G (Paket 05):** G-01…G-12; **Teil H (Paket 06):** H-01…H-09; **Teil I (Paket 07):** I-01…I-08; **Teil J (Paket 08, mit Nachtrag 2026-11-15):** J-01…J-17; **Teil M (Paket 11):** M-01…M-10; **Teil N (Paket 12):** N-01…N-14; **Teil O (Paket 13):** O-01…O-13; **Teil P (Paket 14):** P-01…P-12; **Teil Q (Paket 15):** Q-01…Q-10 (zwei `BLOCKED`); **Teil R (Paket 16):** R-01…R-12 (F-09 / G-12 erledigt); **Teil S (Paket 17):** S-01…S-15 (nach dem Folgeauftrag erledigt bis auf S-09 Menü-Textgröße und die `NOT TESTED`-Punkte); **Teil U (Paket 19):** konsolidiertes Endregister (Schutzregeln, alle P0/P1, jeder offene Punkt mit Herkunft, Entscheidungen, `NOT TESTED`, was der Pass gemessen hat) |
| [12-rollback.md](12-rollback.md) | Rückbau je Paket; Paket 17; Paket 19 |

## Abschlussbericht

| Bereich | Vorher | Nachher | Teststatus |
|---|---|---|---|
| Hauptmenü | sauber; „Continue Championship" an Position 2; dauerhafte Footer-Warnung | Continue an Position 1 (1 Eingabe statt 2); Warnung nur bei echter Eingabe des ungemappten Geräts | **PASS** (`menu-shots` 3 Größen, `menu-gamepad-smoke`); Footer: 42/42 Bilder vorher mit Warnung, 0/42 nachher |
| Fahrerwahl | 4×3 mit 3D-Wechsel, nur in der Meisterschaft | unverändert, geprüft | **PASS** (`championship-ui-smoke`, Tastatur **und** Pad); Quick Race: **NOT IMPLEMENTED** |
| Meisterschaft | Hub, Fortschritt, Tabelle vorhanden | unverändert; Fortsetzen = 1 Eingabe | **PASS** (Tastatur und Pad: Hub, fünf Stufen, Start, Resume, Tabelle, Karriere) |
| Renn-HUD | erfüllt die Hierarchie aus D1 | unverändert (der Vector-Pilot für die Ziffer wurde in Paket 18 zurückgebaut) | **PASS** (`hud-shots` 1280×800, HUD-Unit-Tests: 1304 + 180 + 129 + 53 Prüfungen); 1280×720/1920×1080 **NOT TESTED** |
| Boxenstrategie-UI | Assistent „PLAN warnt / NOW fragt", nie Pflicht | unverändert | **PARTIAL** (Code, Unit-Tests; `pit-shots` nicht ausgeführt) |
| Pause | vorhanden, Bestätigung nur bei destruktiven Aktionen | unverändert | **PASS** (`menu-gamepad-smoke`) |
| Ergebnisse | klar, viel leere Fläche | Footer-Korrektur (−1 GUI-Node) | **PASS** (1280×800; zusätzlich echter Solo-Zieleinlauf per `menu-finish-smoke`); Redesign **OPEN** |
| Siegerehrung | 3D-Podium vorhanden | unverändert | **PASS** (`show-input --device gamepad`); visuell **NOT TESTED** |
| Riff Rewind | vorhanden | unverändert | **NOT TESTED** (nativ); Unit-Test vorhanden |
| Einstellungen | Status über Equalizer-Balken; Anzeigemodus nur FULLSCREEN/WINDOWED | Balken ausgeblendet; echter Fullscreen unter Linux, BORDERLESS wählbar | **PASS** (`shell-shots` 3 Größen, 35 + 65 Unit-Prüfungen, echter Desktop-Test); `settings-gamepad-smoke` **PASS** (nach Reparatur der Probe) |
| Accessibility | 6 Optionen vorhanden | Kontrast- (57) und Glyphhöhen-Test (5), `text.disabled` auf 4,66:1 | **PASS** (Tests); Menü-Textgröße **NOT IMPLEMENTED**; visuelle Alternativzustände **NOT TESTED**; **Paket 17:** Reduktionsvertrag in allen Oberflächen (Intro-Blitz, 16 Gleitwege, Pulse, Wackeln, Menülicht), UI-Matrix, `calm-smoke` (Engine: Blitz 0,631 → 0, Credits-Gleiten 11,80 → 0,00 Einheiten), Layoutaudit 51 Läufe ohne Befund, Controller-Proben bestehen |
| Demo-Finale | Champion, Punkte, Siege, Tabelle | **Paket 15:** Rückblick auf die fünf Strecken (Gewinner, eigene Platzierung, Saison, Trophäe) in der optionalen Ebene; Tab / Y wirken; Fußzeile je Zustand | **PASS** (104 Engine-Prüfungen, fünf echte Rennen); Wunschlisten-Hinweis und Weltenvorschau weiter **BLOCKED** (keine verifizierte Adresse, kein freigegebener Inhalt) |
| Controller | vollständige Navigation; vier Probes fehlerhaft (auf dem Ausgangsstand identisch) | Footer-Warnung gehärtet; die vier Probes repariert | **PASS**: 8 Controller-/Eingabe-Probes bestehen; Riff Rewind nativ und Quit **NOT TESTED**; echte Hardware **NOT TESTED** |

| Kennzahl | Wert |
|---|---|
| Inventarisierte Auftragspunkte / Screen-States | 30 / 21 (Matrix in 03) |
| Bildschirme mit frischen Aufnahmen | 14 Gruppen (Intro, Titel, Hauptmenü, Welt-/Streckenwahl, Schwierigkeit, Assists, Pause, Controls, Settings, Credits, 3 Ergebnisseiten, Renn-HUD) |
| Inhaltlich überarbeitet | 3 Screens (Weltauswahl, Hauptmenü bei laufender Serie, Settings) + 1 gemeinsamer Footer + 1 Token + 1 neue Einstellung (Display Mode) |
| Entfernte Bedienschritte | 1 (Meisterschaft fortsetzen: 2 → 1) |
| Controller-/Eingabe-Probes bestanden | `menu-gamepad-smoke`, `show-input --device gamepad` (2 Teilproben), `input-smoke`, `championship-ui-smoke` (Tastatur und Pad), `settings-gamepad-smoke`, `menu-finish-smoke`, `menu-smoke` |
| Vorbestehend fehlgeschlagen, danach repariert (nur Probes, kein Spielcode) | `settings-gamepad-smoke`, `championship-ui-smoke --device gamepad`, `menu-finish-smoke`, `menu-smoke`: auf `406a0d0` identisch rot, jetzt alle grün ([04](04-controller-validation.md) Abschnitt 2) |
| Kritische UI-Probleme | 1 (A-01, unleserliche Überlagerung) behoben; 0 kritische offen |
| Performanceveränderung | **nicht belegbar**: identischer Code streut in dieser Sitzung um ±15 % (96,6–128,5 fps); GUI-Knoten −1 auf vier Screens; CPU ≈ 1,0 Kerne unverändert |
| Noch notwendige Freigaben | **keine** für diesen Sprint. Die Extension ist für Linux (Release, OpenGL), Windows, macOS und Web gebaut und geprüft; offen sind Laufzeit unter Windows/macOS und die Paketierung (`dpkg-deb` fehlt auf dem Rechner, siehe [11-open-issues.md](11-open-issues.md) O-09) |

### Validierung des finalen Stands

| Lauf | Ergebnis |
|---|---|
| `./tools/validate` (alle Lua-Suiten, 380 Python-Tests) | **Exit 0**, `Ran 380 tests … OK` (Ausgangsstand laut Sprint 6: 370; +10 neue Tests dieses Sprints) |
| `./tools/defold build` | Exit 0 (mit der nativen Extension, vom Defold-Extender gebaut) |
| `./tools/defold smoke`, `input-smoke` (finaler Code) | **PASS** (`RUNTIME PASS: five drivers, Bullet ground/ramp queries, three valid laps`; `INPUT PASS: … pause/resume … recovery, restart`) |
| UI-Suiten einzeln | `UI CONTRAST` 57, `DISPLAY MODE` 35, `SETTINGS MODEL` 65, `LOBBY ROUTER` 50, `HUD UI` 1304, `HUD MODEL` 180 Prüfungen: PASS |
| Semgrep | **NOT RUN** in diesem Sprint |

### Commits Sprint 2 (gemergt in `main`)

`4eb1332` Paket 1 (Audit, Tests, Werkzeuge) · `9593e7a` Paket 2 (Menü-Korrekturen) · `54a2eef` Paket 3 (echter Fullscreen, Extension `riff_window`) · `0cebd23` Paket 4 (Vector-Font-Pilot, aus; in Paket 18 zurückgebaut) · `bf094d7` und `f32a847` Dokumentation · Paket 5 (Reparatur der vier Probes) siehe `git log`.

### Nicht erreicht / ehrlich gesagt

Die Pakete 2–5 des Auftrags (Menüs, Meisterschaft, Rennen, Rennabschluss, Einstellungen) sind **nicht in einem kompletten Redesign** umgesetzt: Die Prüfung fand ein bereits geschlossenes, hochwertiges Design und wenige echte Defekte. Ein Redesign
ohne Befund hätte Risiko ohne belegbaren Gewinn bedeutet. Offen bleiben insbesondere: einstellbare Menü-Textgröße, ein HUD-Dichteschalter, Quick-Race-Fahrerwahl, die zwei Oberflächenstile, das Ergebnis-Redesign,
das Demo-Finale (zwei Inhalte `BLOCKED`) und ein Test auf Steam-Deck-Hardware (keine Verified-Freigabe behauptet).

## Nachtrag Sprint 2b — offene Punkte (Branch `ui-ux-sprint-2b-open-items`)

Auftrag: die ohne Freigabe machbaren offenen Punkte aus [11-open-issues.md](11-open-issues.md) abarbeiten. `game.project` unverändert (`git diff 7b67993 -- game.project` ist leer), Gameplay-, KI-, Boxen-, Wetter-, Meisterschafts-, Rewind-, Audio-, Modell- und Streckenpfade unverändert.

| Punkt | Ergebnis | Teststatus |
|---|---|---|
| O-07 HUD-Informationsdichte | **erledigt**: `HUD DETAIL` FULL (Standard) / COMPACT, nur Präsentation ([08-hud-improvements.md](08-hud-improvements.md) 4a) | **PASS**: `tests/hud_detail.lua` (23), `settings-smoke` (Zeile, Persistenz nach Neustart, Reset), echte Engine-Aufnahmen 1280×800; Co-op, 720p/1080p, echter Boxenablauf in COMPACT **NOT TESTED** |
| A-08 Ergebnisseite | **erledigt**: Rangliste füllt die Spalte, Abstands-Spalte, WIN MARGIN / GAP TO 1ST aus den committeten Zeiten | **PASS**: `tests/results_model.lua` (379), `results-shots` 1280×800 (8, 10, 12 Fahrer); 720p/1080p **NOT TESTED** |
| A-10 (neu gefunden) DISPLAY-MODE-Beschreibung abgeschnitten | **behoben** (Text gekürzt); sie hatte `settings-smoke` seit Sprint 2 rot gemacht | **PASS** `settings-smoke` |
| O-17 `settings-smoke` | **erledigt** (siehe A-10) | **PASS** |
| O-11 Riff Rewind nativ | echtes Rennen (3 Runden, Expert-Bot) → Angebot → 5 Highlights abgespielt → Speicherseite → Podium; `isolation=PASS` (5188 Frames, Mittel 1,25 ms, Spitze 17,3 ms, Heap −20,9 MiB). Eingabe: Tastatur-Bestätigung; der Controller-Pfad des Rewind ist nur über `tests/rewind_input.lua` belegt | **PASS** (Tastatur, nativ) |
| O-02 Menü-Textgröße | geprüft, **nicht gebaut** (Begründung in 11) | **NOT IMPLEMENTED** |
| O-03 zwei Oberflächenstile | geprüft, **nicht angefasst** (Designentscheidung nötig) | **OPEN** |
| O-04 Quick-Race-Fahrerwahl, O-01/O-06 Wunschliste und Weltenvorschau | unverändert: frühere Entscheidung bzw. fehlender Inhalt | **NOT IMPLEMENTED / BLOCKED** |
| O-16 Wechsel Controller ↔ Maus ↔ Tastatur | nicht erneut nativ getestet | **NOT TESTED** |

Regression nach den Änderungen (finaler Code): `./tools/validate` — Lua-Suite **PASS** (113 Module, 327 s), Inhalts-/Lizenz-/Hash-Prüfung **PASS**, Python 393 von 394 Tests im ersten Lauf, der eine Fehlschlag war der Guard
`tests/test_validate_suite.py` (pinnt die Zahl der Lua-Module, 104 → 105 durch `hud_detail`); nach der Anpassung besteht diese Datei einzeln (7 Tests), der gesamte Python-Lauf wurde **nicht** wiederholt. `./tools/defold build` **PASS**,
`smoke` **PASS**, `input-smoke` **PASS**, `menu-gamepad-smoke` **PASS**, `settings-gamepad-smoke` **PASS**. Semgrep **NOT RUN**.

Commits (in `main`): `72996c1` Paket 1 (HUD DETAIL, DISPLAY-MODE-Text), `c67f462` Paket 2 (Ergebnisseite), `c17b84d` HUD-Szenarien und Belege, dazu die Dokumentations- und Guard-Änderungen im Abschlusscommit (`git log ui-ux-sprint-2b-open-items`).

## Nachtrag Umsetzungspaket 00 — Repository-Audit und belastbare UI-Baseline (Branch `ui-ux-sprint-2-package-00-baseline`)

Auftrag: den **Ist-Zustand** der UI vor weiteren Änderungen belegen (Audit, Navigation, Bilder, Messwerte, Risikokarte) und danach stoppen. Baseline = `main @ 9c41263` (Sprint 2/2b schon gemergt). Kein Spiel-, UI-, Daten- oder Projektcode geändert;
`game.project` (SHA-256 `ce8129984f02d4da…`), App-Manifeste, `assets/source`: unverändert. Auf ausdrücklichen Zuruf des Benutzers wurden **drei Test-Werkzeuge** repariert (`tools/validation/coop_shots_probe.py`, `show_review.py`, `settings_hud_probe.py`, eigener Commit).

| Bereich | Ergebnis | Teststatus |
|---|---|---|
| Audit | 27 lebende Zustände (+3 reservierte), 116 Kanten, HUD 535 Knoten, 12 Fahrer / 5 Strecken / 5 Schwierigkeiten rückverfolgt ([01](01-ui-audit.md), [03](03-navigation-flow.md)) | CODE; zehn Kernaussagen von Hand nachgeprüft |
| Risikokarte | 24 Einträge, **1× P0**: R-01 `RACE_FINISH` + Esc verliert das Rennergebnis (Gefahrenlauf 0 Fans, Kontrolle 692); 2× P1 (R-02 zeitempfindliche Probes, R-04 HUD ignoriert `reduced_flashing`); 14× P2, 7× P3 ([11](11-open-issues.md)) | R-01 **RAN** (n = 1 je Variante), in Paket 12 behoben und in der Engine bestätigt; Rest CODE |
| Probe-Suite | unter gültiger Anzeige 9 von 12 Probe-Gruppen PASS (`hud-shots` erst im 2. Lauf, Menüweg erst nach Skriptkorrektur), dazu drei reproduzierbare **Probe-Defekte** (Host-Gamepad, Warte-Reihenfolge, veraltete Grenze), repariert und bei allen Größen bestätigt; Bildschirm aus/gesperrt macht Läufe ungültig (13 Versuche verworfen) | **RAN** ([01](01-ui-audit.md) Abschnitt 10) |
| Performance | Rennen 89,8–121,6 fps (iron_chorus 1280×800: 102–106 fps, Hauptthread ≈ 0,96 Kerne), Menüs 165 fps (Monitortakt), Übergänge ≈ 205–240 ms, Rennstart bis fahrbereit 6,3–6,6 s; Draw Calls Menü 5–66, Rennen 195–331 (nur 1280×800) ([10](10-performance.md)) | **RAN**, nur gültige Läufe; Release-Engine, Wetter/Boxen, OpenGL `NOT MEASURED` |
| Bilder | 34 Blätter + 18 Einzelbilder in drei Größen, Bildindex mit Grenzen: 37 Gruppen byte-identischer Bilder, Intro-Zwischenbilder fehlen ([09](09-visual-comparison.md)) | **PARTIAL**: nicht alle Blätter durchgesehen, keine systematische Layoutprüfung bei 720p/1080p |
| Build / Validate | `./tools/defold build` 29 s, `./tools/validate` 342 s (Lua 113 Module, 394 Python-Tests OK); nach den Probe-Fixes `./tools/validate --quick` Exit 0 (343 Tests) | **PASS**; Semgrep **NOT RUN** |
| Freigaben | keine nötig; Diffs, die später freigabepflichtig wären, sind in [11](11-open-issues.md) A1 benannt (nichts vorbereitet) | – |

Rückbau: Branch verwerfen (`git switch main`, `git branch -D ui-ux-sprint-2-package-00-baseline`) oder die beiden Commits einzeln mit `git revert` (Probe-Fix-Commit getrennt vom Dokumentations-Commit). Es wurde nichts gepusht. Die lokalen Rohbilder und Logs liegen unter `build/ui-baseline-pkg00/` und `build/evidence/` (gitignoriert).

## Nachtrag Umsetzungspaket 01 — Design-Tokens und wiederverwendbare UI-Bausteine (Branch `ui-ux-sprint-2-package-01-design-tokens`, gemergt)

Auftrag: eine kleine, wiederverwendbare Designbasis (Tokens, Bausteine, Weltvariante) schaffen, **einen** unkritischen Screen darüber führen und vorher/nachher messen; danach stoppen. Ausgangspunkt `main @ 24b4d30`.
`game.project` (SHA-256 `ce8129984f02d4da…`), App-Manifeste, `assets/source`, Spiel-/KI-/Audio-/Speicherlogik: unverändert. Per Fast-Forward in `main` gemergt und auf Wunsch des Projektinhabers gepusht (`main` = `origin/main` @ `36a520e`). Ausführlich: [02-design-system.md](02-design-system.md) Teil B.

| Bereich | Ergebnis | Teststatus |
|---|---|---|
| Befund | Das System existiert; Lücken: Interaktionszustände als Literale, keine Statusdarstellung (nur Klartextzeile), wiederholte Panelfüllungen, Controls ohne Core-Rollen | CODE |
| Tokens | neu: `state`, `status` (4 Arten mit Kicker-Wort), `fill`, `line`; alle verschobenen Literale **wertgleich** | **PASS** `tests/ui_kit.lua` (185 Prüfungen) |
| Bausteine | neu: `banner` (Status/Warnung/Toast), `buttons.back`, Dialog-Platzierung, QA-Blatt (nur Dev-Builds); nicht gebaut mangels Verbraucher: Fokusrahmen, Tabs, Slider, Fortschritt | **PASS** (Blatt nativ, drei Größen) |
| Weltfähigkeit | Basis in den Tokens, Variante nur über `ui_themes.lua`; Kit nennt keine Welt; Theme kann keine Core-Rolle setzen | **PASS** (sechs Profile, Theme-Validierung; natives QA-Theme); echte zweite Welt: `NOT TESTED` (es gibt nur Metal) |
| Pilot | Controls: Kit-Zurück-Knopf, Tokenfüllungen, Warn-Banner | **PASS** (`ui-kit-shots` `help`/`warning`, drei Größen) |
| Knoten | Controls 148 → 148; mit Warnung 149 → 153 | **RAN** (Marker, alle Größen gleich) |
| Kosten `update()` | kein belegbarer Unterschied (Mittel 54,5 → 52,2 µs, Streuung größer); Draw Calls/GPU/Bildrate | **RAN** (nur Lua-Zeit) / **NOT MEASURED** |
| Knoten-Leck | 60 Neuaufbauten, Knotenzahl konstant (105), kein Engine-Fehler | **PASS** |
| Animation | Banner-Fade als reine Funktion der Uhr; REDUCED MOTION → 80 ms ohne Versatz | **PASS** (Unit); nativ mit REDUCED MOTION `NOT TESTED` |

Commits: `d469535` (1/4) Messgerüst · `4f4a90f` (2/4) Tokens, Banner, Pilot, Tests · `4a6eab2` (3/4) Warn-Fixture · weiterer Probe-Commit (3b/4) · Dokumentation (4/4), Hashes im Abschlussbericht. Rückbau: [12-rollback.md](12-rollback.md). Offene Punkte C-01…C-08: [11-open-issues.md](11-open-issues.md) Teil C.

## Nachtrag Umsetzungspaket 02 — Controller-First-Navigation und Fokusmanagement (Branch `ui-ux-sprint-2-package-02-controller-focus`, per Fast-Forward in `main` gemergt und gepusht)

Auftrag: eine verlässliche Fokus- und Eingabegrundlage herstellen, in **einem Pilot-Menü und einem Dialog** vollständig integrieren, danach stoppen. Ausgangspunkt `main @ edeedcc`. Auf Wunsch des Projektinhabers per Fast-Forward in `main` gemergt und gepusht (`main` = `origin/main`); der Branch wurde danach lokal und auf `origin` gelöscht.
`game.project` (SHA-256 `ce8129984f02d4da…`), `game/main/controls.input_binding`, App-Manifeste, `assets/source`, Spiel-/KI-/Audio-/Speicherlogik: unverändert. Ausführlich: [03](03-navigation-flow.md) Teil B, [04](04-controller-validation.md) Teil B, [11](11-open-issues.md) Teil D.

| Bereich | Ergebnis | Teststatus |
|---|---|---|
| Befund | auf dem unveränderten Stand **4 Fehler** (6 Fälle) gemessen: Fokus springt nach Settings/Credits auf Zeile 1; zwei gehaltene Richtungen wiederholen im Wechsel; ein Doppeltipp über einen Bildschirmwechsel wählt QUICK RACE; derselbe Doppeltipp überspringt das Rennintro | **RAN** (`focus-gamepad-smoke`, vorher 6 FAIL) |
| Fokusmodell | `common/focus.lua` (reines Lua): Initialfokus, Nachbarn mit Überspringen unsichtbarer/deaktivierter Elemente, Modal-Stapel mit Kennung des Öffners, Sperre nach dem Senden, Doppeltipp-Urteil | **PASS** `tests/ui_focus.lua` (136 Prüfungen) |
| Eingabe | nur die **neueste** gehaltene Richtung wiederholt (Rollover, Diagonale, Richtungswechsel, Loslassen mit frischer Verzögerung); Rollen `confirm`/`back`/Richtung benannt | **PASS** `UNIT` und `ENGINE` M7 |
| Hinweise | Wortlisten aus Rollen erzeugt und gegen `controls.input_binding` und `navigation.lua` geprüft; **wertgleich** zu den bisherigen Texten | **PASS** `UNIT`, Bilder |
| Pilot-Menü | Hauptmenü: Fokus kehrt auf die verlassene Zeile zurück, Doppeltipp-Verwurf; allein mit Controller erreich- und verlassbar | **PASS** (Pilotprobe, 4 Größen) |
| Pilot-Dialog | Pause-Bestätigung: Öffner im Modal-Stapel, NO als Start (eine zunächst eingebaute Sperre nach dem Senden wurde nach Messung **entfernt**, kein Unterschied) | **PASS** (P2–P7) |
| Folgeauftrag | Doppeltipp-Schutz zusätzlich auf Streckenwahl und Schwierigkeit (Entscheidung des Projektinhabers) sowie Meisterschaft, Karriere und Co-op (C1–C4: vorher alle FAIL, bei C1 startete der zweite Tipp die Serie); `coop-smoke` repariert (Rewind-Angebot in der Probe); Folgeauftrag 3: Credits und Rewind-Bibliothek geschützt (C6, C7; vorher beide FAIL), Einstellungen der Einheitlichkeit halber (C5), `intro-lifecycle-smoke` verdrahtet und PASS, Maus-Klicks aufgezeichnet, Entwickler-QA-Fokusseite als nativer Beleg für übersprungene/unsichtbare Elemente, Messung mit echter GPU | **PASS** (T1–T3, P10, K1–K3; 31 Fälle) |
| Pilotprobe | 31 Fälle: vorher 10 FAIL, nachher 31 PASS (1280×720 und echte GPU); 1280×800 und 1920×1080: 30 PASS + 1 N/A (P10 nur 1280×720); 2560×1600: 27 PASS + 4 N/A (Abstand über dem Fenster) | **PASS** / **PARTIAL** |
| Regression | erster Stand: `validate` (115 Lua-Module, 394 Python-Tests) **PASS**. Folgestand: **volles `validate` auf Wunsch nicht ausgeführt** (`NOT RUN`), stattdessen 15 betroffene Lua-Module einzeln **PASS**, `build`, `smoke`, `input-smoke` und 24 weitere Probes **PASS** (elf mussten angepasst werden), darunter `coop-smoke` (vorher vorbestehend rot, Ursache in der Probe); Semgrep 0 Findings | **PASS** / `NOT RUN` / vorbestehend |
| GUI-Knoten | Hauptmenü 95, Pause 76/70, Titel 111, Streckenwahl 143/153, Credits 177, Einstellungen 270: **unverändert** | **RAN** (`SHELL_NODES`) |
| Offen | Doppeltipp-Schutz: keine bekannte Lücke (Assists bewusst nicht, C8 ohne Effekt); Modell nur in zwei Piloten; Controller-Familien-Glyphen (ohne Hardware nicht entscheidbar); echte Hardware, zwei Pads, Maus am Desktop | `OPEN` / `NOT TESTED` ([11](11-open-issues.md) D) |

Commits und Rückbau: [12-rollback.md](12-rollback.md). Lokale Roh-Messläufe: `build/focus-*`, `build/evidence/focus-*` (gitignoriert), Belege im Repository: `artifacts/focus/`.

## Nachtrag Umsetzungspaket 03 — Responsive Layouts, Safe Areas und Basis-Typografie (Branch `ui-ux-sprint-2-package-03-responsive-layout`, per Fast-Forward in `main` gemergt und gepusht: `main` = `origin/main` @ `7070390`; der Branch besteht lokal weiter)

Auftrag: eine robuste Layoutbasis für 16:10, 16:9 und Desktop schaffen, ohne Basisauflösung, Renderoptionen oder `game.project` anzufassen; Richtlinien festlegen, an **zwei** bestehenden Screens anwenden und **messen**; danach stoppen. Ausgangspunkt `main @ 3cf4eaa`.
`game.project` (SHA-256 `ce8129984f02d4da…`), `game/main`, App-Manifeste, Eingabebelegung, Spiel-/KI-/Audio-/Speicherlogik: unverändert. Ausführlich: [02](02-design-system.md) Teil C, [09](09-visual-comparison.md) Teil C, [11](11-open-issues.md) Teil E, [12](12-rollback.md).

| Bereich | Ergebnis | Teststatus |
|---|---|---|
| Befund | **Kein Layoutdefekt** in 31 Fällen × 3 Größen (je Größe 1094 Textknoten, 121 Buttonrechtecke): 0 abgeschnitten, 0 näher als 21,6 Einheiten am Rand, 0 Überlappungen, 0 Glyphen unter 9 px; kleinste Versalhöhe 12,38 px. Echte Befunde: Wort ON der Driving-Assists-Schalter 2,55:1, zwei getrennte Randzahlen im Code, Zeichenzahl-Umbruch mit still verworfenen Zeilen, HUD-Werte auf dem Boden der Skala, drei gekürzte Einstellungs-Beschriftungen | **RAN** |
| Richtlinien | drei Safe-Area-Stufen (`menu`, `setup`, `hud`) und die harte Grenze 3 % der Canvas-Höhe in `frame.lua`; Glyphhöhe an der gerenderten Versalhöhe (9 px hart, 12 px bevorzugt); Einpassen: kürzerer Text → `controls.fit` → „...“, Umbruch nur auf gemessener Breite; Kontrast 4,5:1 / 3:1 | **PASS** (150 Prüfungen `tests/ui_layout.lua`, Quelltext-Tests) |
| Pilot Driving Assists | ON-Wort **2,55 → 6,6:1**; gemessener Umbruch mit `layout.clamp` (nichts mehr still verworfen) und `layout.balanced` (keine Einzelwort-Zeile) | **PASS** (drei Größen + 2560 × 1600, Bilder) |
| Pilot Renn-HUD | Rivalen-Abstand 13,0 → 15,9 px, `KM/H`, Feldgröße, Rundenzahl 14,5 → 15,9 px (1280 × 720 und 1280 × 800); 22-Einheiten-Wertstufe `TEXT`; Ränder aus `frame.MARGIN.hud` | **PASS** (17 HUD-Zustände × 3 Größen); Boxenassistent nicht angehoben, HUD SCALE 90/110/120 nativ `NOT TESTED` |
| Messwerkzeug | `./tools/defold layout-shots` (echte Textrechtecke, Glyphhöhe, Clip/Rand/Überlappung/Kontrast, Screenshots), `layout_report.py`; Gegenprobe an den Screenshot-Pixeln innerhalb 1 px | **PASS**; Kontrast ist eine Schätzung, in drei Einstellungs-Kategorien `NOT MEASURED` (E-05) |
| Regression | `./tools/validate` am Endstand (116 Lua-Module, 399 Python-Tests), `build`, `smoke`, `input-smoke`, `assists-smoke`, `setup-shots`, `hud-shots live`, `menu-gamepad-smoke`; GUI-Knoten Driving Assists 127 → 127, HUD 535 → 535; Semgrep 3 Regeln, 25 Dateien, 0 Funde | **PASS** |
| Offen | Zeichenzahl-Umbruch in vier Dateien, Kontrast der Controls-Hinweise, Einstellungs-Rechtecke ≈ 11 px neben der Engine-Position, Boxenassistent, echte Hardware/TV/Ultrawide, Co-op-HUD | `OPEN` / `NOT TESTED` ([11](11-open-issues.md) E) |

### Folgeauftrag („fix das alles“) zu Umsetzungspaket 03

Die offenen Punkte des Abschlussberichts wurden im selben Branch abgearbeitet (Ausgangspunkt `b900aea`; Commits (1/8) bis (4/8) und Dokumentation, Hashes im [Rückbau](12-rollback.md)); Details und Messwerte in [02](02-design-system.md) C8 und [09](09-visual-comparison.md) Teil D, Status je Punkt in [11](11-open-issues.md) Teil E.

| Punkt | Ergebnis | Teststatus |
|---|---|---|
| E-05 Einstellungen-Versatz | **Messfehler des Audits** (Alter des Aufbaus), kein Spieldefekt; behoben, Kontrast aller sechs Kategorien gemessen | **PASS** |
| Messgrenzen | das Audit misst Flächen, Buttonrechtecke, Text über Fläche und rechnet mit der exakten Textfarbe | **PASS** (47 Fälle × 3 Größen + 2560 × 1600) |
| E-10 gekürzte Texte | Fehler in `controls.fit` (Rundung) behoben, zwei Unterzeilen (bestätigt) und eine Streckenzeile gekürzt; „...“-Texte 4 → 0 | **PASS** |
| E-04 Boxenassistent | Wertstufe 22 Einheiten, schrumpft auf 266, Band/Cluster 280; die längste Meldung war schon vorher breiter als das Band | **PASS** (alle bekannten Zeilen gegen die Schrift gemessen, nativ drei Größen) |
| E-01 Umbruch | vier Dateien auf `layout.paragraph`, `widgets.wrap` gelöscht | **PASS** |
| E-02 Controls | Spalte des anderen Geräts 0,55 → 0,72; Kontrast 3,69 / 9 → 5,39 / 0 | **PASS** |
| neu gefunden | Tastenkappen der Hilfeleiste 17 Einheiten über dem Rand (67 Verletzungen je Größe → 0, `FOOTER` 35); HUD-Namen/Einheit 4,4:1 (Token `soft`) | **PASS** |
| E-06 HUD SCALE | 90 / 110 / 120 % nativ: 0 Befunde | **PASS** (Co-op-HUD `NOT TESTED`) |
| Regression | `./tools/validate` am Endstand (117 Lua-Module, 404 Python-Tests), `build`, `smoke`, `input-smoke`, `assists-smoke`, `setup-shots`, `select-shots`, `results-shots`, `hud-shots live`, `pit-shots`; GUI-Knoten unverändert (Streckenwahl 153 → 152); Semgrep 3 Regeln, 45 Dateien, 0 Funde. **`settings-smoke`, `settings-gamepad-smoke`, `menu-gamepad-smoke` nicht gültig** (Bildschirm um 22:50 gesperrt; `settings-smoke` scheitert so auch auf dem Stand vor dem Folgeauftrag), Wiederholung nach dem Entsperren offen | **PASS** (3 Probes `NOT VALID` / `NOT TESTED`) |
| Weiter offen | E-03 (Gestaltung), Co-op-HUD, echte Hardware / TV / Ultrawide | `INFO` / `NOT TESTED` |

## Nachtrag Umsetzungspaket 04 — Hauptmenü und vorhandene Spielmodus-Auswahl (Branch `ui-ux-sprint-2-package-04-main-menu`, per Fast-Forward in `main` gemergt und gepusht, Branch gelöscht; `main` = `origin/main` @ `7c62d59`)

Auftrag: den Einstieg schnell, vollständig mit Controller, Tastatur und Maus bedienbar und ohne Attrappen machen; nur dieses Paket, danach stoppen. Ausgangspunkt `main @ 7070390`.
`game.project` (SHA-256 `ce8129984f02d4da…`), `game/main`, App-Manifeste, Eingabebelegung, Spiel-/KI-/Audio-/Speicher-/Meisterschaftslogik: unverändert. Ausführlich: [07](07-menu-improvements.md) Teil B, [03](03-navigation-flow.md) Teil C, [09](09-visual-comparison.md) Teil E, [11](11-open-issues.md) Teil F, [12](12-rollback.md).

| Bereich | Ergebnis | Teststatus |
|---|---|---|
| Befund | Alle sieben Menüzeilen haben einen Handler, keine Attrappe, keine eigene Modusseite (`DRIVER_SELECT`/`KART_SELECT`/`TIME_TRIAL`: `NOT IMPLEMENTED`). **Vier gemessene Verhaltensfehler** auf dem unveränderten Stand: CONTINUE CHAMPIONSHIP wird auch für eine Serie angeboten, die der Ablauf ablehnt; danach bleibt das Menü **leer und ohne Eingabe**; die Maus fokussiert nichts; REDUCED MOTION verkürzt den Austritt nicht (0,230 s) | **RAN** (`menu_entry_probe.py`, 3 Größen) |
| Fortsetzen | nur fortsetzbare Serien (`model.resumable`, gegen die echte `continue()` getestet); fortsetzbar = Zeile 1, vorfokussiert, **1 Eingabe** (unverändert, 0,224 s) | **PASS** (`tests/ui_main_menu.lua` 113 Prüfungen, nativ) |
| Ablehnung | das Menü kommt zurück (0,2 s mit Meldung, 1,5 s ohne), Ablehnungston, Meldung des Ablaufs im Warn-Banner; der Hub erklärt weiter | **PASS** (Speicherfehler-Fixture, vorher tot) |
| Maus | Hover-Fokus im Hauptmenü, im Pausenmenü und in Driving Assists (Folgeauftrag); Wählen bleibt der Klick; Tasten behalten den Fokus bei ruhendem Zeiger; Screens, deren Fokus etwas auslöst, bewusst ohne Hover | **PASS** (XTest-Zeiger, Gegenproben); echte Maus am Desktop `NOT TESTED` |
| QUIT | fragt zuerst (Karte des Pausenmenüs, STAY vorfokussiert); nur YES beendet (Folgeauftrag) | **PASS** (`quit`-Fall, vorher: Enter beendete nach 0,35 s) |
| REDUCED MOTION | Austritt 0,230 → **0,078 s**, keine Verschiebungen mehr im Menü | **PASS** (5 Messungen je Größe) |
| Optik | **unverändert** (kein Befund); Layout-Audit Hauptmenü identisch vorher/nachher, 0 Befunde | **PASS** |
| Eingaben | Serie fortsetzen 1, Quick Race 3, Meisterschaft neu 3 (vorher = nachher); Quick Race mit abgelehnter Serie 4 → 3 | **RAN** |
| Regression | `./tools/validate` (118 Lua-Jobs, 404 Python-Tests), `build`, `smoke`, `input-smoke`, `menu-smoke`, `menu-gamepad-smoke`, `focus-gamepad-smoke` (39 Fälle), `championship-ui-smoke`, `intro-lifecycle-smoke`, `coop-smoke`, `menu-entry-smoke` (3 Größen), Semgrep 0 Funde; **`settings-smoke` FAIL, identisch auf dem unveränderten Stand** | **PASS** / **FAIL** (vorbestehend) |
| Offen | Hover auf den übrigen Screens (bewusst ausgeschlossen, Gründe in `common/hover.lua`), Probe gegen einen echten Zeiger nur teilweise gehärtet, echte Hardware/Gamepads, `settings-smoke` (vorbestehend) | `OPEN` / `NOT TESTED` ([11](11-open-issues.md) F) |

Commits und Rückbau: [12-rollback.md](12-rollback.md). Lokale Roh-Messläufe: `build/evidence/menu-entry-*`, eingefrorene Archive `build/menu-pkg04-*-frozen` (gitignoriert); Belege im Repository: `artifacts/menu-entry/`, `screenshots/package-04/`.

## Nachtrag Umsetzungspaket 05 — Fahrerwahl und vorhandene Kart-Vorschau (Branch `ui-ux-sprint-2-package-05-driver-select`, per Fast-Forward in `main` gemergt und gepusht, Branch gelöscht; `main` = `origin/main` @ `d573c89`)

Auftrag: alle zwölf Fahrer schnell, charakterstark und korrekt mit ihren vorhandenen Karts zeigen; nur dieses Paket, danach stoppen. Ausgangspunkt `main @ 7c62d59`.
`game.project` (SHA-256 `ce8129984f02d4da…`), `game/main`, `game/core`, `game/render`, `game/content`, `assets`, App-Manifeste, Eingabebelegung, Fahrer-/Kart-Werte, Spiel-/KI-/Audio-/Speicher-/Meisterschaftslogik: unverändert. Kein neues Blender-Asset. Ausführlich: [07](07-menu-improvements.md) Teil C, [03](03-navigation-flow.md) Teil D, [11](11-open-issues.md) Teil G, [12](12-rollback.md).

| Bereich | Ergebnis | Teststatus |
|---|---|---|
| Befund | Name, Nummer, Titel, Genre, Stil, eigenes Rig und eigenes festes Kart aller zwölf Fahrer sind **korrekt** (zwölf Karten, je Fahrer Wahl und Serienstart mit genau diesem Fahrer). Eine eigene Kartwahl, Kart-Tuning und Fahrerwahl im Quick Race/Co-op gibt es nicht (`NOT IMPLEMENTED`, nichts erfunden). **Sechs gemessene Fehler** auf dem unveränderten Stand: alle zwölf Karts am rechten Bildrand abgeschnitten (−16 … −73 px); gehaltene Richtungstaste häuft bis zu **zwölf** Rigs an; Kamerasprung bis 35,9 px je Wechsel; das Kart des Hubs bleibt bei Hub → WATCH THE FINALE im Finale stehen; mit der Maus kein Rückweg; Genre-/Kart-Zeilen auf dem Heiligenschein (Kontrast 1,74 / 2,51) | **RAN** (`driver_select_probe.py`, 3 Größen) |
| Kart im Rahmen | jedes Kart wird aus seinen Modellgrenzen eingepasst (`select_view.fit`); Rand rechts 33 … 78 px in allen drei Größen (vorher −12 … −73) | **PASS** (B14, 3 Größen) |
| Schnelles Durchschalten | höchstens zwei Rigs (vorher 12), ein Kart, Kamera folgt weich (erster Frame 2 px statt 36 px, Anteil 0,06), Skriptzeit je Wechsel < 1 ms; Bühne und Bildschirm bleiben einig; auch mit REDUCED MOTION und mit D-Pad | **PASS** (F01–F06, D02) |
| Zurück und Wiedereintritt | B/Esc und die neue **BACK**-Schaltfläche (`BACK / KEEP <Fahrer>`) bringen den vorherigen Fahrer zurück; Wiedereintritt fokussiert dessen Karte; vier Zyklen ohne Fehler | **PASS** (R01–R03, D03/D04, M04) |
| Maus / Controller | erster Klick zeigt, zweiter wählt, SELECT, BACK; D-Pad, gehaltenes D-Pad, B, A | **PASS** (Maus 5/5 je Größe, Pad 6/6) |
| Leck | die Szene räumt ihr Kart selbst weg; Hub → Tabelle → Hub war nie ein Leck (Kontrollfall) | **PASS** (L01/L02) |
| Lesbarkeit | dunkle Platte hinter Titel, Genre, Kart, Stil: schlechtestes Kontrastverhältnis 1,12–1,77 / 1,76–2,51 / 6,4–7,6 → 6,8–7,5 / 12,7–13,8 / 11,4–11,6 | **PASS** (Pixelmessung, 3 Größen) |
| Regression | `./tools/validate` (119 Lua-Jobs, 404 Python-Tests), `build`, `smoke`, `input-smoke`, `focus-gamepad-smoke` (39), `championship-ui-smoke` (Tastatur und Pad; **erster Anlauf wegen gesperrten Bildschirms gescheitert, Wiederholung PASS**), `driver-select-smoke`, `show-input`, Semgrep 0 Funde; `settings-smoke` scheitert weiter auf dem unveränderten Stand | **PASS** / **FAIL** (vorbestehend) |
| Offen | Kartdrehung/Überlappung bei den langen Karts (Gestaltungsfrage), Einpassen hängt an `model.get_aabb` (Release-Build nicht gestartet), echte Gamepads/Touch/Steam Deck, GPU-Zeiten der Rigs, Bestätigungston beim Durchschalten | `INFO` / `NOT TESTED` ([11](11-open-issues.md) G) |

Commits und Rückbau: [12-rollback.md](12-rollback.md). Lokale Roh-Messläufe: `build/evidence/driver-select/`, eingefrorene Archive `build/driver-pkg05-{before,after}-frozen` (gitignoriert); Belege im Repository: `artifacts/driver-select/`, `screenshots/package-05/`.

## Nachtrag Umsetzungspaket 06 — Streckenwahl und Schwierigkeitsauswahl (Branch `ui-ux-sprint-2-package-06-track-difficulty`, Ausgangspunkt `main @ 27ee798`; per Fast-Forward in `main` gemergt und gepusht, Branch gelöscht; `main` = `origin/main`)

Auftrag: die fünf Metal-World-Strecken und die fünf Schwierigkeitsstufen verständlich und ohne Reibung auswählbar machen; nur dieses Paket, danach stoppen.
`game.project` (SHA-256 `ce8129984f02d4da…`), `game/main`, `game/core`, `game/content`, `game/render`, `assets`, App-Manifeste, Eingabebelegung, Schwierigkeits-/Rundenwerte, KI, Meisterschaft, Wetter/Reifen/Boxen, Speicherformat, Musik: unverändert. Kein neues Blender-Asset, keine sechste Strecke, kein Umbau der Schwierigkeit. Ausführlich: [07-menu-improvements.md](07-menu-improvements.md) Teil D.

| Bereich | Ergebnis | Teststatus |
|---|---|---|
| Befund | Daten, Reihenfolge, Freischaltzustand, Vorschaubild und die Zuordnung **3 / 5 / 7 / 9 / 11 Runden** waren **korrekt**: das Rennen läuft für alle fünf Stufen genau diese Rundenzahl mit 12 Fahrern. Gemessen wurden vier Darstellungsmängel (siehe unten). „Into the Cathedral“ ist kein Streckenname, sondern der Musiktitel von **Cathedral Circuit** (nicht umbenannt, H-01) | **PASS** (`commit-<Stufe>` ×5, `levels`, `walk-*`) |
| Strecken sichtbar | fünf Kacheln mit dem eigenen Vorschaubild, Nummer, Zustandssymbol (Pokal / offener Rhombus), Schloss und Dämpfung bei gesperrten (vorher: 1 von 5 Namen und Bildern, nur Nummernchips) | **PASS** (`T…-rail` 15 von 15) |
| Stufe in der Rundenzeile | `HEADLINER  /  7 LAPS` statt `7 LAPS`, auch nach dem Zurück aus der Schwierigkeit | **PASS** (15 von 15; vorher 15 von 15 FAIL) |
| Sperrtexte | hinter einer gesperrten Strecke steht der erste gangbare Schritt („Unlock Razorline Riot first: finish Iron Chorus in the top 3.“); vorher nannten 3 von 4 eine selbst gesperrte Strecke | **PASS** (`T…-hint`, `select_model`, `ui_text_fit`) |
| Schwierigkeitskarten | Name, Runden, Charakterwort (FORGIVING … RELENTLESS; RECOMMENDED bei Headliner): 0 von 5 vorher, 5 von 5 nachher | **PASS** (`D1…D5-feel`) |
| Controller / Maus | Pad-Hin-und-Zurück (15 Eingaben, vorher dieselbe Folge), Maus (Kachel, Chevron, Stufenkarte wählt nur, START, BACK), Quick Race = 3 Bestätigungen | **PASS** (`pad` 10/10, `mouse` 8/8 je Größe) |
| Größen | 1280×720 vollständig vorher/nachher; 1280×800 und 1920×1080 nur nachher (`walk-mixed` 42, `levels` 25, `mouse` 8 je Größe); REDUCED MOTION | **PASS**; Vorher-Stand bei 1280×800/1920×1080 **NOT TESTED** |
| Layout / Lesbarkeit | Layout-Audit in drei Größen: 0 abgeschnitten, 0 am Rand, 0 Überlappungen, kleinste Versalhöhe 13,0 px (1280), Kontrast ≥ 4,68 (Schwierigkeit 8,37) | **PASS** |
| Kosten | GUI-Knoten Streckenstufe 143–166 → 158–181, Schwierigkeit 109 → 114; Draw Calls und GPU-Zeit | Knoten **RAN**, Rest **NOT MEASURED** |
| Regression | siehe D4.5 | **PASS** (`validate` voll 349 s, `build`, `smoke`, `input-smoke`, `focus-gamepad-smoke` 39, `menu-smoke`, `menu-gamepad-smoke`, `select-shots`, `setup-shots`, `assists-smoke`, `track-select-smoke`; Semgrep 0 Funde) |
| Offen | H-01 Streckenname (Entscheidung), Co-op, echte Gamepads/Touch/Steam Deck, Sichtprüfung durch den Auftraggeber (H-02 Namen und H-04 BACK sind im Folgeauftrag erledigt, siehe unten) | `OPEN` / `INFO` / `NOT TESTED` ([11](11-open-issues.md) Teil H) |

Commits und Rückbau: [12-rollback.md](12-rollback.md). Lokale Roh-Messläufe: `build/evidence/track-select/`, `build/evidence/layout/pkg06-*`, eingefrorene Archive `build/track-pkg06-{before,after}-frozen` (gitignoriert); Belege im Repository: `artifacts/track-select/`, `screenshots/package-06/`.

**Folgeauftrag „fix das“ (H-02, H-04), Branch derselbe, Commits `473b914` und der Dokumentations-Commit „package 06 follow-up (2/2)“:** (1) alle fünf Streckennamen stehen jetzt unter ihren Kacheln (vorher 1 von 5 lesbar; Layout-Audit **5 von 5** in drei Größen, `T…-names` 15 von 15 PASS); dafür ist die Leiste 748 breit und die Karte von 660 × 371 auf 600 × 337,5 geschrumpft (bei 18 Einheiten ist ein Name 117–179 breit); (2) BACK steht in der Kopfzeile der Streckenstufe und ist der 4. Fokusknoten: **1 Klick statt 2** (vorher gemessen: CHANGE WORLD, dann BACK), D-Pad ×3 + A (`P09`). Proben 1280×720 / 1280×800 / 1920×1080 und REDUCED MOTION PASS, Layout-Audit sauber, `validate` voll, `smoke`, `input-smoke`, `focus-gamepad-smoke` (39), `menu-smoke`, `menu-gamepad-smoke`, `select-shots`, `setup-shots`, `assists-smoke`, `track-select-smoke` PASS, Semgrep 0 Funde. Preis und Details: [07-menu-improvements.md](07-menu-improvements.md) D7. Gemergt und gepusht zusammen mit dem Paket (ein Fast-Forward, Branch gelöscht).

## Nachtrag Umsetzungspaket 07 — Vorrennansicht, Wetterprognose und Reifenwahl (Branch `ui-ux-sprint-2-package-07-pre-race`, Ausgangspunkt `main @ 87e485a`; per Fast-Forward in `main` gemergt und gepusht, Branch gelöscht; `main` = `origin/main`)

Auftrag: die bereits vorhandenen strategischen Vorrennentscheidungen klar vermitteln, ohne Taktikregeln zu verändern; nur dieses Paket, danach stoppen.
`game.project` (SHA-256 `ce8129984f02d4da…`), App-Manifest, `game/main`, `game/render`, `game/content`, `assets`, Prognose, Empfehlung, KI-Wahl, Reifenmodell, Boxen, Wetter, Physik, Schwierigkeit, Meisterschaft, Speicherformat, Musik: unverändert; im `game/core` nur die Ansicht der Wahl in `pit/choice.lua`. Keine neuen Reifenarten, kein Wettermodell, kein Blender-Asset.

| Bereich | Ergebnis | Teststatus |
|---|---|---|
| Befund | Es gibt keine eigene Vorrennseite: die Vorrennansicht ist das Grid-Panel des Renn-HUD (Countdown, 3,00 s Spielzeit). Daten, Empfehlung und Start waren **korrekt** (Rennreifen = angezeigte Auswahl, ein Countdown, ein GO). Gemessen wurden fünf Mängel (siehe [07](07-menu-improvements.md) E1.2). | **RAN** |
| Reifenwahl | **vorher mit keinem Gerät änderbar** (Tastatur, gehaltene Taste, D-Pad, Stick, nach Pause, vor dem Start); Ursache: der Countdown löscht die Lenkung vor dem Lesen. Nachher: ein Druck = ein Schritt, gehaltene Taste = ein Schritt, D-Pad und Stick, nach Pause erhalten, Rennreifen = Auswahl, nach GO gesperrt | **PASS** (`steer`, `hold`, `pad`, `pause`, `commit`; `grid_tyre_input` 14, mit Mutationsprobe) |
| Anzeige | zwei Eck-Panels statt eines Bandes in der Mitte: Himmel, Straße, drei Abschnitte, „~ ESTIMATE / UNSURE“ links; je Mischung Name, Zustand, wofür (DRY / WET / SNOW ROAD) und Griff (`BEST GRIP` / `-N% GRIP`, die Zahl der Empfehlung) rechts; Fahrer und Kart in der Startkarte | **PASS** (G01–G13 in 7 Läufen, 3 Fenstergrößen) |
| Eigenes Kart | Anteil der Kart-Zone, der vom Panel verdeckt war: 39–60 % → 0,1–2,3 % | **RAN** (Näherung per Bilddifferenz) |
| Layout / Kosten | Audit 0 Befunde, kleinste Versalhöhe 13,0 px (vorher bis 11,7); HUD-Knoten 535 → 550 von 1000 | **PASS** / Draw Calls und GPU-Zeit **NOT MEASURED** |
| Wiederholen | die Auswahl springt auf die Empfehlung zurück (I-02) | `OPEN` (Entscheidung) |
| Regression | siehe [07](07-menu-improvements.md) E4.5 | **PASS** (`validate` voll 344 s, `build`, `smoke`, `input-smoke`, `intro-lifecycle-smoke`, `focus-gamepad-smoke`, `hud-shots`, `pre-race-view-smoke` 18 Läufe; `menu-gamepad-smoke` **erster Lauf gescheitert** (Hauptmenü, Fokus sprang um zwei), Wiederholung PASS; Semgrep 0 Funde) |
| Offen | I-01 Vorrennseite/Halten (Entscheidung), I-02 Wiederholen, Co-op, echte Gamepads, Maus, Sichtprüfung durch den Auftraggeber | `OPEN` / `NOT IMPLEMENTED` / `NOT TESTED` ([11](11-open-issues.md) Teil I) |

Commits und Rückbau: [12-rollback.md](12-rollback.md). Lokale Roh-Messläufe: `build/evidence/pre-race-{before,after}/`, eingefrorene Archive `build/prerace-pkg07-{before,after}-frozen` (gitignoriert); Belege im Repository: `artifacts/pre-race/`, `screenshots/package-07/`.

**Folgeauftrag „fix das“ (2026-11-14), derselbe Branch, Commits `61c8372`, `96fbf5a` und der Dokumentations-Commit „follow-up (3/3)“:** die offenen Punkte des Berichts sind behoben, siehe [07](07-menu-improvements.md) E7. `game.project`, App-Manifest, `game/render`, `game/content`, `assets`, Prognose, Empfehlung, KI-Wahl, Reifenmodell, Wetter, Physik, Speicherformat: unverändert; neu angefasst `game/main/shell.lua` (+11 Zeilen) und im `game/core` `race/manager.lua` (optionales Warten) und `pit/choice.lua`.

| Punkt | Ergebnis | Teststatus |
|---|---|---|
| Halten auf dem Grid und Startaktion (I-01, I-03) | Das Grid wartet **höchstens 10 s**, wenn die Prognose eine Entscheidung verlangt (nicht SPEED empfohlen oder ein Abschnitt nicht DRY), und startet dann von selbst; **Enter, A, Start oder ein Klick auf START RACE** beenden das Warten sofort. Bei trockener Prognose und im Co-op unverändert (kein Warten). Pause zählt nicht mit. | **PASS** (`auto` 9,98 s, `enter` 1,59 s, `held`, `pad`, `pause`, `commit`; vorher kein Warten, FAIL) |
| Wiederholen (I-02) | dieselbe Auswahl bei demselben Rennen (gleicher Seed), Empfehlung unverändert | **PASS** (`retry-rain` R02, vorher FAIL) |
| Maus (I-04) | Klick auf eine Karte wählt, Klick auf START RACE startet; die Engine meldet den Zeiger im Projektraum, die Rückrechnung ist in fünf Fensterformen getestet | **PASS** (`click-rain` bei 1280×720, 1280×800, 1920×1080; vorher kein Klickpfad) |
| Co-op (I-04) | schlanker Streifen je Bildschirmhälfte, jedes Gerät lenkt die Wahl seines Platzes | **PASS** (`coop_tyres_probe`, ein Lauf bei 1280×720); Warten und Maus im Co-op gibt es bewusst nicht |
| Neue Reifenarten | **nicht gebaut**: Eingriff in Reifenmodell, Strategie und Balance, nicht in die Oberfläche; eigenes Paket mit Freigabe | `NOT IMPLEMENTED` (Auftrag) |
| Regression | siehe [07](07-menu-improvements.md) E7.7 | **PASS** (`validate` voll 345 s, `build`, `smoke`, `input-smoke`, `menu-smoke`, `coop-smoke`, `hud-shots`, `pre-race-view-smoke` 23 Läufe im ersten Anlauf; drei Navigationsproben (`menu-gamepad-smoke`, `intro-lifecycle-smoke`, `focus-gamepad-smoke`) **im ersten Lauf gescheitert** (Fokus sprang um zwei, dieselbe Probe auf dem Stand davor lief im selben Zeitfenster auch rot), alle drei in der Wiederholung PASS; Semgrep 0 Funde) |
| Gefunden und behoben | der Kommandoname `start_race` gehörte schon dem RACE-SETUP-Knopf (Enter öffnete mitten im Rennen die Schwierigkeitsseite); Klicks trafen bei 1920×1080 nicht (Zeigerraum); der Co-op-Streifen lag unter seinem Band | E7.4 |

## Nachtrag Umsetzungspaket 08 — Meisterschaftsübersicht und Fortsetzen-Flow (Branch `ui-ux-sprint-2-package-08-championship-overview`, Ausgangspunkt `main @ f7c2a7e`; per Fast-Forward in `main` gemergt und gepusht, `main` = `origin/main` = `74628d4`)

Auftrag: Metal World 1 als kohärente fünfteilige Meisterschaft mit eindeutigem nächsten Schritt zeigen, ohne Regeln, Punkte oder Freischaltung zu ändern; nur dieses Paket, danach stoppen.
`game.project` (SHA-256 `ce8129984f02d4da…`), App-Manifest, `game/main`, `game/render`, `game/content`, `assets` und im `game/core` **nichts** (Punkteberechnung, Rangregel, Freischaltung, Lader, Speicherformat, `championship_flow.lua`): unverändert. Kein Blender-Asset, kein Save-Migrationsschritt.

| Bereich | Ergebnis | Teststatus |
|---|---|---|
| Befund | Die Übersicht ist der Hub und war in den Daten **richtig** (fünf Karten in Reihenfolge, echte Plätze und Punkte, richtiges nächstes Rennen mit einem Enter). Gemessen wurden fünf Mängel (siehe [07](07-menu-improvements.md) F1.2): Gesamtstand nur als 18-px-Randtext; eine beendete Serie sah aus wie eine Startseite und **ein Enter ersetzte sie samt ungesehenem Finale**; unlesbarer Spielstand unsichtbar; nicht fortsetzbare Serie als `CONTINUE` angeboten (Enter → Fehlerzeile); Route-Wörter „UP NEXT / IN SEQUENCE“ und ein Text mit Kontrast 2,6. | **RAN** |
| Übersicht | Karte oben rechts: Platz von zwölf, Punkte, Spitzenreiter und Abstand, ein Kästchen je Rennen (keine Karte vor dem ersten beendeten Rennen); Route `DONE` / `NEXT RACE` / `LATER` mit dem echten Platz und den Punkten je Karte | **PASS** (Platz, Punkte, Spitzenreiter, Abstand gegen eine unabhängige Rechnung der Probe, 4 Teilzustände + beendet) |
| Fortsetzen / Zurück | ein Enter vom Hauptmenü (erste Zeile) oder vom Hub lädt Rennen 3; STANDINGS → Esc → Hub → Esc → Hauptmenü; dieselben Wege nur mit Pad und nur mit Zeiger; Profildatei dabei byte-identisch | **PASS** (`resume`, `menu`, `back`, `pad`, `mouse`) |
| Beendet | `WATCH THE FINALE` zuerst, bis es gesehen ist; danach `START NEW CHAMPIONSHIP` zuerst, die Serie bleibt sichtbar | **PASS** (`finale` Tastatur, `pad-done`) |
| Spielstand-Probleme | unlesbar und nicht fortsetzbar werden benannt, die Frage vor dem Ersetzen sagt, was ersetzt wird, Esc ändert nichts, nichts wird migriert | **PASS** (`confirm-*`, `pad-damaged`, `pad-roster`) |
| Layout / Kosten | Layout-Audit 0 Befunde in drei Größen, Kontrast min. 2,61 → **5,18**, GUI-Knoten 94–102 → 99–123 (Grenze 1024) | **PASS** / GPU-Zeit und Draw Calls **NOT MEASURED** |
| Tests | `championship_hub` 70 → 256, `ui_text_fit` 440 → 790 (Mutationsproben A–C gefangen) | **PASS** |
| Regression | siehe [07](07-menu-improvements.md) F4.6 | **PASS** (`validate` voll 343 s, `build`, Semgrep 0 Funde); `smoke`, `championship-ui-smoke` (Tastatur, Pad) und `driver-select-smoke` **PASS, aber unter laufender Bildschirmsperre** (Vorbehalt, F4.6); der Befehl `championship-overview-smoke` selbst **gescheitert bei gesperrtem Bildschirm** (`BLOCKED`); die übrigen Smokes **NOT RUN** |
| Offen | J-05 Ersetzen einer beendeten Serie ohne Frage (Entscheidung), echte Gamepads, Sichtprüfung durch den Auftraggeber | `OPEN` / `NOT TESTED` ([11](11-open-issues.md) Teil J) |

Commits und Rückbau: [12-rollback.md](12-rollback.md). Lokale Roh-Messläufe: `build/evidence/champ-overview-{before,after,final,*-audit}/`, eingefrorene Archive `build/champ-pkg08-{before,after,final}-frozen` (gitignoriert); Belege im Repository: `artifacts/championship-overview/`, `screenshots/package-08/`.

## Nachtrag Umsetzungspaket 09 — Core-HUD: Position, Runden, Zeiten und Orientierung (Branch `ui-ux-sprint-2-package-09-race-hud`, Ausgangspunkt `main @ a6167e8`; per Fast-Forward in `main` gemergt und gepusht, Branch gelöscht; `main` = `origin/main` = `aa2c1f9`)

Auftrag: das Kern-HUD im Rennen in einer Blickbewegung verständlich machen, nur Präsentation; nur dieses Paket, danach stoppen. Auf Wunsch wurden die fünf offenen Punkte der ersten Fassung nachgearbeitet ([08](08-hud-improvements.md) B12).
`game.project` (SHA-256 `ce8129984f02d4da…`), App-Manifest, `game/core`, `game/main`, `game/render`, `game/content`, `assets`: **unverändert**. Keine Änderung an Fahrphysik, KI, Scoring, Boxen-/Wetterlogik, Replay, Speicherformat, Musik; kein Blender-Asset.

| Bereich | Ergebnis | Teststatus |
|---|---|---|
| Befund | Das HUD erfüllte die Rangfolge schon (Platz 81,6 px, Geschwindigkeit 61,2 px, Rennzeit 40,0 px, Runde 32,6 px, Beschriftungen auf dem Minimum 13,0 px). Gemessen wurden drei Mängel ([08](08-hud-improvements.md) Teil B): die **Zeit überdeckt ab 10:00 ihr Label** („TIM“; auf `Headliner` bei drei von vier Strecken mit dokumentierten Rundenzeiten, auf `Encore` und `Legendary Set` überall), der **OFF-TRACK-Hinweis** steht bei dreistelliger Geschwindigkeit 5,5 Einheiten außerhalb seines Clusters, die **Minimap** liegt in 8–10 % der Bilder unter der Mittellinie der nächsten 70 m (Kurven 14–17 %) | **RAN** (Engine, drei Größen; Fahrlinie: 5 Strecken × 2 Größen + 2 Fahrstile) |
| Zeit | die Label-Spalte (TIME / LAP / BEST) rückt ab 10:00 29 Einheiten nach links, die Ziffern bleiben 40 px hoch (die erste Fassung schrumpfte sie auf 34 px) | **PASS**: 0 Überlappungen in allen Fällen und Größen (vorher 245/206/551/463/352/793 px²), Label 10,3 Einheiten vor den Ziffern, im Rahmen (−257 gegen −262) |
| OFF TRACK | Hinweis 8 statt 18 Einheiten vom Tacho | **PASS**: 285,5 → 275,5 Einheiten vom Anker (Rahmen 280) |
| Minimap | rechter Sicherheitsrand, 105 statt 140 Einheiten; auf der Startaufstellung über dem Reifenpanel, wo kein Platz ist bis GO verborgen | **PASS**: Mittellinie darunter 2,0 % (Kurven 3,6 %) bei 1280×800, 1,4 % (2,4 %) bei 1280×720 gegen 7,6 % / 13,6 % und 9,6 % / 16,9 % am alten Ort auf denselben Bildern; `novice` 0,7 %, `expert` 2,4 % (alt 8,6 % / 7,2 %); nicht auf jeder Strecke besser, höchster Einzelwert 5,2 % |
| Kern-Cluster, Groove/Riff | Position, Runde, Rivalen, Zeit, Geschwindigkeit; Groove-/Riff-Block mit tatsächlicher Box | **PASS**: 0,0–0,3 % bzw. 0,9–2,6 % auf der Mittellinie (Kriterium ≤ 3 %); Groove/Riff bewusst nicht geändert |
| 12 Fahrer / 11 Runden | „12TH / 12“, Runde 10/11, FINAL, Zeit über 10 Minuten, 137 km/h, OFF TRACK | **PASS** in der Engine über Szenarien `core_*` (echtes Modell und Widgets, synthetische Sitzung); echtes zehnminütiges Rennen **NOT TESTED** |
| Kosten | HUD-Lua-Zeit 414 / 410 / 405 µs pro Bild (vorher / erste Korrektur / Nachbesserung); das ganze HUD 2,4 ms gegen „HUD aus“; Bildzeit-Spitzen kein HUD-Effekt (nicht in Ruhe, bei allen Ständen nach dem Entsperren) | **PASS** (kein Nachteil sichtbar; Bildzeiten nur ± 2 ms genau); 1280×800 / 1920×1080 für Bildzeiten, Draw Calls, Release-Engine **NOT MEASURED** |
| Tests | `ui_text_fit` 1293 Prüfungen, `hud_ui` 1579, `hud_model` 192, `hud_map` 129 | **PASS** |
| Regression | `./tools/validate` voll 374 s (Lua 121 Module, 404 Python-Tests), `build`, `smoke`, `input-smoke`, `menu-smoke`, `menu-finish-smoke` (echter Zwölfer-Zieleinlauf), `coop-smoke`, `hud-shots` (live + 8 Szenario-Läufe, 1280×800 und 1280×720, HUD-Knoten 554) auf dem Endstand | **PASS** ([08](08-hud-improvements.md) B13); Semgrep `p/python` auf den geänderten Python-Dateien identisch zum Ausgangsstand (0 neue Funde), Lua hat kein Regelwerk: **NOT RUN** |
| Offen | Fahrlinie mit einem menschlichen Fahrer; Gamepad/Steam Deck/TV/2560×1600/Release-Engine/Co-op **NOT TESTED** | `OPEN` / `NOT TESTED` ([11](11-open-issues.md) Teil K) |

Neue Messmittel (nur Entwicklung): `./tools/defold hud-line-audit` (mit `RIFF_LINE_DRIVER`), Szenarien `core_long|core_final|core_first`, `racing.hud_off=1`, `racing.hud_cost=1`, Frametime-Skript `artifacts/hud-core/hud_ab.py` ([docs/hud.md](../../hud.md)). Commits und Rückbau: [12-rollback.md](12-rollback.md). Belege im Repository: `artifacts/hud-core/`, `screenshots/package-09/`; lokale Roh-Messläufe `build/evidence/{layout/pkg09-*,hud-line,hud-ab}` und `build/pkg09-*` (gitignoriert).

## Nachtrag Umsetzungspaket 10 — Taktisches HUD: Reifen, Wetter, Boxenstopp und Warnungen (Branch `ui-ux-sprint-2-package-10-tactical-hud`, Ausgangspunkt `main @ 1651d62`; **per Fast-Forward in `main` gemergt und gepusht, `main` = `origin/main` = `ab4267f`**)

Auftrag: taktische Informationen zeigen, ohne das Renn-HUD zu überfrachten und ohne eine Stopppflicht vorzutäuschen; nur Präsentation; nur dieses Paket, danach stoppen. Auf Anweisung wurde **keine vollständige Validierung** ausgeführt (`./tools/validate`, Smokes).
`game.project` (SHA-256 `ce8129984f02d4da…`), App-Manifest, `game/core`, `game/main`, `game/render`, `game/content`, `assets`: **unverändert**. Keine neue Wetter-, Reifen-, Boxen- oder KI-Regel; kein Blender-Asset.

| Bereich | Ergebnis | Teststatus |
|---|---|---|
| Befund | vier belegte Mängel ([08](08-hud-improvements.md) Teil C): der Zustand „Stopp angefordert“ erreichte den Berater nie (`PIT ENTRY APPROACHING`, Entfernung und Schätzung waren unsichtbar), der Reifenverschleiß war bei einer Empfehlung unsichtbar, Empfehlungen nannten weder die Taste noch dass sie freiwillig sind (Platzhalter `(PIT KEY)`), ein Reifenschaden war als Ereignis unsichtbar | Lua + Engine |
| Empfehlung ≠ Pflicht | Kicker-Zeile `OPTIONAL` (jede Meldung über einen Stopp) oder `ADVICE` (`STAY OUT - FINAL LAP`) und das Wort der eigenen Taste für das Gerät (`T: PIT`, `LEFT FACE: PIT`, `T: CANCEL`, `T: CHANGE SET`) | **PASS** (Lua 162 Prüfungen; Engine-Bilder bei drei Größen) |
| Verschleiß | Sechs-Segment-Anzeige und Prozentzahl, im Ruhezustand und neben der Rejoin-Schätzung | **PASS** (Engine; 30 Layoutfälle ohne Überlappung, abgeschnittenen Text oder Randverletzung) |
| Reifenschaden | Callout (Hauptspur, Priorität 58, 2 s) beim Überschreiten von DAMAGED / SERIOUS: `TYRES` / Ursache / Stufe, höchstens zwei je Satz; die Empfehlung bleibt in der Ecke | **PASS** (Lua: Stufen, Pause, Ziel, fremde Fahrer, Flut; Engine-Bild) |
| Wetter, Linie | Wetterwechsel-Banner, Wetterzeile und `LINE DRY/SIDE DAMP` bestanden bereits; nichts doppelt gebaut | geprüft |
| 3 / 9 / 11 Runden | Warm-Up: keine Meldung, keine Kicker-Zeile; Encore/Legendary: die vorhandenen Meldungen, alle `OPTIONAL` | **PASS** (Lua, echte Abnutzung auf **synthetischen** Runden; kein gefahrenes Rennen) |
| Stoppfenster, Seitenwarnung | das Spiel hat keine | `NOT IMPLEMENTED` |
| Kosten | HUD-Knoten 554 → 564; HUD-Lua-Zeit 340–450 µs je Bild vorher wie nachher (ein unerklärt niedriger Wert 164 µs) | kein Unterschied über der Streuung (±16 %); Bildzeiten `NOT TESTED` |
| Tests | `hud_tactics` 162 (neu), `ui_text_fit` 1430, `hud_ui` 1579, `hud_detail` 23, `hud_model` 192, `hud_map` 129, `hud_shapes` 53, `ui_layout` 159, `ui_contrast` 58, `ui_accessibility` 22, `ui_motion` 51 | **PASS** |
| Regression | `./tools/validate`, `smoke`, `input-smoke`, `menu-smoke`, `coop-smoke` | **NOT TESTED** (auf Anweisung) |
| Entscheidungen | C9-2 (Hinterlegung der Ruhezeile) und C9-4 (Boxenecke 20 Einheiten höher) vom Auftraggeber bejaht; C9-2 umgesetzt (Teil C10, Audit: 0 markierte Texte) | **PASS** (Engine, Lua 1432 `ui_text_fit`) |
| Offen | echtes Rennen mit echtem Boxenstopp, echtes Gamepad, Steam Deck/TV/2560×1600, Co-op, Bildzeiten; Entscheidungen C9-1 und C9-3 | `OPEN` / `NOT TESTED` ([11](11-open-issues.md) Teil L) |

Neue Messmittel (nur Entwicklung): `./tools/defold hud-shots --cases tactical` (acht Zustände je Größe, `HUD_TACTIC_SCENARIOS` begrenzt), `layout-shots` mit den Fällen `hud_pit_*`, Vorschau-Szenarien `assist_{requested,pick,damage,final,steady,steady_wide}`, `racing.hud_input=gamepad|keyboard`, Marker `HUD_PIT_ROW`. Commits und Rückbau: [12-rollback.md](12-rollback.md).

## Nachtrag Umsetzungspaket 11 — Rennintro, Start-Countdown und Pausenmenü (Branch `ui-ux-sprint-2-package-11-intro-pause`, Ausgangspunkt `main @ 57e6eff`; **per Fast-Forward in `main` gemergt und gepusht, `main` = `origin/main` = `7476dd5`; der Branch ist gelöscht**)

Auftrag: einen unterbrechbaren Rennstart und ein sofort bedienbares Pausenmenü; nur Präsentation und Eingabe-Urteil; nur dieses Paket, danach stoppen. Auf Anweisung wurde **keine vollständige Validierung** ausgeführt (`./tools/validate` **NOT RUN**); gezielt geprüft wurde stattdessen (siehe unten).
`game.project` (SHA-256 `ce8129984f02d4da…`), App-Manifest, `game/core`, `game/main`, `game/render`, `game/content`, `assets`: **unverändert**. Kein Blender-Asset, keine neue Abhängigkeit.

| Bereich | Ergebnis | Teststatus |
|---|---|---|
| Befund | vier belegte Mängel ([07](07-menu-improvements.md) Teil G): acht Esc-Tipps zum Überspringen öffneten **3 Pausen**, das GO kam nicht (S-01); der Controller konnte im Countdown **nicht pausieren** (0 von 6 Start-Tipps, S-02); der Skip-Hinweis war ein fester Text `ENTER / A` ohne Hinterlegung (Kontrast unter 4,5 : 1 in 3 von 9 Bildern, S-03); ein Mausklick überspringt nicht (S-04, R-06) | **RAN** (Engine, vorher) |
| Skip | Taste und Wort des benutzten Geräts auf dunkler Platte (14 : 1 und besser) mit Fortschrittslinie; ein Klick überspringt; Esc/B/Start im 0,4-s-Fenster nach einem Skip öffnen keine Pause; Dauer und Phasen der Eröffnung (7,8 s) und des Countdowns (3,0 s) unverändert | **PASS** (26 Fälle je Gerät, Matrix [07](07-menu-improvements.md) G4.1) |
| Pause | Start pausiert den Countdown (nicht das wartende Grid); `RESUME RACE` als Primäraktion; fortsetzen mit **einer** Eingabe in 0,23–0,25 s; Dialoge und Bestätigungen unverändert | **PASS** (Engine, Tastatur und uinput-Controller, 1280×720) |
| Zustandsfehler | zehn Tipps im Wechsel, 16 Tipps in der letzten Sekunde vor GO, Abbruch von RETRY/Exit, Doppelbestätigung nach YES, Controller gezogen im Countdown: kein Soft-Lock, immer genau ein Countdown und ein GO | **PASS** |
| Kosten | GUI-Knoten der Eröffnung 8 → 12, Pause unverändert; Bildzeit im A/B (6 Läufe je Variante) nicht unterscheidbar (±0,2 ms bei 7,4–9,3 ms Streuung) | gemessen, nur nested/Debug |
| Tests | `ui_focus` 139 → 169 (Gegenprobe gegen den alten Router fällt durch), `pause_model` 69 → 71, `race_intro` 9531, `ui_layout` 159, `ui_text_fit` 1432, `hud_ui` 1579 u. a. | **PASS** |
| Regression (gezielt) | `./tools/defold build` Exit 0, `intro-lifecycle-smoke`, `focus-gamepad-smoke` (39 Fälle), `menu-gamepad-smoke`, `input-smoke` | **PASS**; `./tools/validate`, `smoke`, `menu-smoke`, `coop-smoke`, Semgrep **NOT RUN** (auf Anweisung) |
| Nebenfund | `tests/test_validate_suite.py` pinnte seit Paket 10 113 statt 114 Lua-Module (schlug auf `main` fehl) | behoben |
| Offen | Co-op, echter Controller / PlayStation-Layout / Steam Deck / 2560×1600, Controller-Bilder nur bei 1280×720; Entscheidungen B als Pause-Taste, Reconnect-Doppelbestätigung, Rennstand in der Pausenkarte | `NOT TESTED` / `OPEN` ([11](11-open-issues.md) Teil M) |

Neue Messmittel (nur Entwicklung): `./tools/defold intro-pause-smoke` (Zustandsübergangs-Matrix, beide Geräte) und `intro-pause-shots`.


## Nachtrag Umsetzungspaket 14 — Riff Rewind: Einstieg, Highlight-Auswahl und Playback-Bedienung (Branch `ui-ux-sprint-2-package-14-riff-rewind-access`, Ausgangspunkt `main @ e253d1d`; **per Fast-Forward in `main` gemergt und gepusht, Branch gelöscht; `main` = `origin/main`**)

Auftrag: das vorhandene optionale Highlight-System intuitiv steuern, ohne das Replay-Speicherprinzip zu ändern; nur dieses Paket, danach stoppen. Auf Anweisung wurde **keine vollständige Validierung** ausgeführt (`./tools/validate`, `smoke`, `input-smoke`, `coop-smoke`, Semgrep **NOT RUN**); gefundene Mängel wurden im Paket behoben.
`game.project` (SHA-256 `ce8129984f02d4da…`), App-Manifest, `assets`, `game/content`, `game/worlds` und **jede Datei unter `game/core`** (Rewind-Aufnahme, -Erkennung, -Auswahl, -Wiedergabe, -Speicherformat, Fahrphysik, KI, Wetter, Boxen, Wertung): **unverändert**. Kein Blender-Asset, keine neue Abhängigkeit.

| Bereich | Ergebnis | Teststatus |
|---|---|---|
| Befund | sieben belegte Mängel ([07](07-menu-improvements.md) Teil J): das Angebot nennt nur eine Zahl (P14-01); Enter / A / Space und **jeder Klick** beenden in der Wiedergabe den ganzen Zusammenschnitt, es gibt kein „nächstes Highlight“ (P14-02); die Tastatur kann nicht pausieren, die Maus hat keine Bedienelemente (P14-03, R-20); zwei Esc im Abstand von 0,15 s beantworten die Speicherfrage unbesehen (P14-04); gehämmerte Tasten ab dem ersten Bild des Angebots starten und beenden das Replay oder verwerfen die Highlights (P14-05); Bibliothek: DELETE ohne Rückfrage, einspaltiger Fokus, erste Zeile über der Unterzeile (P14-06, R-09); keine Hilfezeilen, kein Bibliotheksstand (P14-07) | **RAN** (echte Rennen, Vorher-Stand `build/rewind-pkg14-before2-frozen`) |
| Angebot und Speicherfrage | die **Liste der echten Highlights** (Beschriftung aus `config.lua`, Fahrer, Runde, Länge, `ABOUT 36 SECONDS`), der Hinweis „SKIP DISCARDS THE HIGHLIGHTS FOR GOOD. NOTHING IS SAVED UNLESS YOU CHOOSE IT.“, Hilfezeile je Gerät, `SAVED SETS n OF 8` | **PASS** (Layout-Audit `0 / 0 / 0` bei 1280×720, 1280×800, 1920×1080; Schätzung 36,1 s, gemessen 36,2 s) |
| Playback-Bedienung | untere Leiste **NEXT HIGHLIGHT / PAUSE / END HIGHLIGHTS** (Tastatur, Pad, Zeiger), Space pausiert, Segmentband; NEXT ist `playback.advance` über einen Ein-Funktions-Adapter in `game/main`; ein Klick neben die Knöpfe tut nichts | **PASS** (`keys`, `pad`, `mouse`, `pause`, `saved-play`) |
| Schutz | Angebot, Bestätigen in der Wiedergabe und Speicherfrage schlucken gehämmerte Tasten (0,5 s, Kette 0,4 s); acht Enter / Esc ab dem ersten Bild lassen das Angebot stehen | **PASS** (`mash-enter`, `mash-esc`, `library` L-01, `pad` PD-06) |
| Bibliothek | Gitterfokus, DELETE braucht einen zweiten Tipp (4 s), erste Zeile unter der Unterzeile, leere Liste mit Erklärung | **PASS** (`library`, `library-empty`) |
| Speicherprinzip | kein Vollrennen-Replay, nichts ohne ausdrückliches Save geschrieben (0 Dateien bis zur Wahl in jedem Fall), nach Wiedergabe / Skip / Discard / Save nichts offen, zweites Rennen ohne Reste | **PASS** (`empty`, `offer`, `natural`, `followup`, `pause`, `saved-play`) |
| Engine-Matrix | 21 Läufe (echte Einrunden-Rennen des vollen Feldes, 18 Fälle), **244 Prüfungen, 0 Fehlschläge**; `REWIND_NATIVE isolation=PASS` in jedem Lauf mit zu Ende gespieltem Zusammenschnitt | **PASS** |
| Tests | `tests/rewind_ui.lua` (neu, 62), `rewind_flow`, `rewind_input`, `ui_text_fit` 20982 → 21013, `ui_main_menu` 114, `test_rewind.py` 7 | **PASS** |
| Kosten | GUI-Knoten: Angebot 19 → 50, Speicherfrage 18 → 48, Wiedergabe 14 → 33; Wiedergabe-Code (`game/core/rewind`) unverändert | gemessen (nested, Debug); kein A/B-Leistungsbefund |
| Offen | **Ein Knopf auf der Ergebnisseite selbst** (`NOT IMPLEMENTED`: die Wiedergabe braucht die Rennszene, das Podium tauscht sie; Entscheidung nötig), Co-op und Meisterschaft ohne Bibliothekszugang vom Finish (unverändert), Co-op-Angebot, echte Controller-Hardware, Steam Deck, 2560 × 1600, REDUCED MOTION in der Engine, natürlich entstandene Foto-Finish-/Boxen-/Drift-Highlights | `NOT TESTED` / `OPEN` ([11](11-open-issues.md) Teil P) |

Neue Messmittel (nur Entwicklung): `./tools/defold rewind-access-smoke`, `racing.rewind_fixture` (benennt echt aufgezeichnete Momente / `none`: ein Rennen ohne Highlight), der Zustandsverlauf `SHELL_REWIND_STATE` und die Zeilen `SHELL_REWIND_VIEW`, `SHELL_REWIND_ARM`, `REWIND_NATIVE next`. Commits und Rückbau: [12-rollback.md](12-rollback.md).

## Nachtrag Umsetzungspaket 15 — Metal-World-1-Demo-Finale (Branch `ui-ux-sprint-2-package-15-demo-finale`, Ausgangspunkt `main @ 309d2fe`; **per Fast-Forward in `main` gemergt und gepusht (`main` = `origin/main` @ `82ad1ea`), der Branch ist gelöscht**)

Auftrag: den Abschluss der fünften Demo-Strecke als hochwertigen, optionalen Höhepunkt inszenieren, nur mit echten Daten und freigegebenem Material; nur dieses Paket, danach stoppen. Auf Anweisung wurde **keine vollständige Validierung** ausgeführt (`./tools/validate`, `smoke`, `input-smoke`, `coop-smoke`, Semgrep **NOT RUN**); gefundene Mängel wurden im Paket behoben.
`game.project` (SHA-256 `ce8129984f02d4da…`), App-Manifest, `assets`, `game/content`, `game/worlds` und **jede Datei unter `game/core`**: **unverändert**. Kein Blender-Asset, keine neue Abhängigkeit.

| Bereich | Ergebnis | Teststatus |
|---|---|---|
| Befund | vier belegte Mängel ([07](07-menu-improvements.md) Teil K): das Finale sagt nichts über die fünf Rennen und nichts über die Trophäe der Serie (P15-01); die Fußzeile nennt `Y / TAB`, beide Tasten taten nichts, auf dem Finale **und** dem Rennziel (R-07 aus Paket 03; Mittelfeld des Bildes vor / nach Tab 67,35 / 67,13 und 64,23 / 65,16, nach dem Knopf 15,18 / 46,41) (P15-02); `ESC / B  SKIP SHOW` stand in jedem Zustand (P15-03); `1 WINS` (P15-04) | **RAN** (Vorher-Archiv `main @ 309d2fe`) |
| Rückblick | in der **bestehenden** optionalen Ebene (kein neuer Bildschirm, kein Pflichtklick): die fünf Strecken in Reihenfolge mit echtem Streckenbild, **Gewinner** jedes Rennens, eigene Platzierung und Punkte, Saison (Etappensiege, Podien, Punkte), Trophäenzeile (`EARNED` / `ALREADY IN YOUR TROPHY ROOM` / was sie verdient, **nie** ein Anspruch ohne Karriere-Eintrag); alles aus dem gespeicherten Lauf und dem Karriere-Eintrag | **PASS** (Engine gegen ein unabhängiges Orakel: Titelgewinner, verlorener Titel, echte gespeicherte Serie; fünf echte Rennen) |
| Überspringen, nicht aufdringlich | der Rückblick öffnet sich nie von selbst; Esc + Enter sind die einzigen zwei Eingaben bis zum Hub; die Show überspringt mit einem Esc, gehämmerte Tasten verlassen nichts (Paket 13, erneut gemessen); `Esc / B` heißt je Zustand `SKIP SHOW` / `CLOSE RECAP` / `CONTINUE` | **PASS** |
| Tab / Y (R-07) | `nav.tabs` für Finale und Rennziel mit 3D-Podium; im Finale zusätzlich RB / LB / Bild-Tasten; andere Bildschirme unverändert | **PASS** (Finale: Tastatur, Pad, Zeiger; Rennziel: Meisterschaft und Quick Race) |
| Controller, Speichern / Fortsetzen, Hauptmenü | nur Pad: A, Y, B, RB, LB; **echte gespeicherte Serie** vom Hauptmenü bis zurück, erneut ansehen, **Neustart der Engine auf demselben Profil** (Laden vom Datenträger), kein `CONTINUE` für die beendete Serie | **PASS** (`pad` 7, `series` 22 Prüfungen; `championship-smoke`: fünf echte Rennen mit Neustart nach Rennen 2) |
| `BLOCKED` | **Steam-Wunschlistenhinweis** (keine Store-Adresse im Projekt, das Spiel öffnet nirgends einen externen Browser) und **Vorschau auf kommende Musikwelten** (nur eine Welt installiert, keine freigegebene Liste, keine Bilder, keine Texte): nichts gebaut, kein Platzhalter. Als „freigegebene Vorschau“ dienen die fünf echten Streckenbilder | `BLOCKED` ([11](11-open-issues.md) Q-01, Q-02) |
| `NOT IMPLEMENTED` | Rundenzeiten über die fünf Strecken (die Serie speichert nur Platz und Punkte; ein Format-Eingriff liegt außerhalb) | Q-06 |
| Kosten | GUI-Knoten der Zeremonie 429 → 485 (+56; mit REDUCED MOTION 323; Richtwert < 500, Grenze 1024); Bildzeit `NOT MEASURED` | gemessen |
| Tests | `championship_finish` 1597 → 1634, `ui_text_fit` 21013 → 21055, `championship_setup` 79 → 84; 18 weitere Suiten unverändert grün | **PASS** |
| Regression (gezielt) | `results-standings-smoke` (`tables`, `tables-quick`, `back-keys`, `quick-mash`), `finish-call-smoke` (5 Finale-/Foto-Finish-Fälle), `championship-overview-smoke` (`finale`, `pad-done`), `championship-smoke` (fünf echte Rennen) | **PASS** |
| Offen | Co-op-Finale, echter Controller / PlayStation-Layout / Steam Deck / 2560×1600 / Release-Engine, Trophäe `held` in der Engine, Entscheidung, ob der Rückblick nach der Show von selbst erscheinen soll | `NOT TESTED` / `OPEN` ([11](11-open-issues.md) Teil Q) |

Neue Messmittel (nur Entwicklung): `./tools/defold demo-finale-smoke` (`tools/validation/demo_finale_probe.py`, sieben Fälle), Fälle `tables` / `tables-quick` in `results-standings-smoke`, Probe-Zeilen `SHOW_RECAP`, `SHOW_RECAP_VIEW`, `SHOW_FOOTER`, `SHELL_FINISH_TABLES` (nur mit `racing.menu_probe=1`). Commits und Rückbau: [12-rollback.md](12-rollback.md). Belege im Repository: `artifacts/demo-finale/`, `screenshots/package-15/`; lokale Roh-Messläufe `build/evidence/{demo-finale-final2,pkg15-*,championship}` und das Vorher-Archiv `build/pkg15-before-frozen` (gitignoriert).

## Nachtrag Umsetzungspaket 16 — Einstellungen, Bedienungsoptionen und sichere Persistenz (Branch `ui-ux-sprint-2-package-16-settings`, Ausgangspunkt `main @ e9e9c43`; **per Fast-Forward in `main` gemergt und gepusht (`main` = `origin/main` @ `6680786`), der Branch ist gelöscht**)

Auftrag: vorhandene Optionen sinnvoll gruppieren, korrekt anwenden und verlässlich speichern, ohne Save-Kompatibilität zu gefährden; nur dieses Paket, danach stoppen. Auf Anweisung wurde **keine vollständige Validierung** ausgeführt (`./tools/validate`, `smoke`, `input-smoke`, `coop-smoke`, Semgrep **NOT RUN**); gefundene Mängel wurden im Paket behoben.
`game.project` (SHA-256 `ce8129984f02d4da…`), App-Manifest, `assets`, `game/content`, `game/worlds` und **jede Datei unter `game/core`** (Speicherformat, Schema, Migrationen): **unverändert**. Keine neue Option, kein neuer Schlüssel, keine Migration, kein Blender-Asset, keine neue Abhängigkeit.

| Bereich | Ergebnis | Teststatus |
|---|---|---|
| Befund | **29 Optionen** + 12 Belegungen + Aktionen geprüft: keine toten Controls (jede Option hat einen Verbraucher, jede Wählerstufe ist erreichbar), Voreinstellungen und Bereinigung stimmen; vier Mängel ([07](07-menu-improvements.md) Teil L): der **Tausch-Dialog der Belegungen öffnete mit dem Fokus auf `SWAP BINDINGS`** statt `KEEP BINDINGS`, wenn die Aufnahme mit einer gehaltenen Richtungstaste (W / A / S / D, Pfeile) endete, und hielt damit `settings-smoke` seit Sprint 2 rot (P16-01 = F-09 = G-12); REDUCED MOTION galt auf dem Einstellungsbildschirm selbst nicht (P16-02); Kamera und HUD waren unter den Kategorienamen nicht zu finden (P16-03); RACE INTRO sagte `APPLIES NOW` (P16-04) | **RAN** (Engine-Log vorher / nachher), **UNIT**, **CODE** |
| Fixes | Router: gehaltene Richtungstaste bleibt nach der Aufnahme bis zum Loslassen gesperrt (drei Zeilen); `motion.travel` und Sprung statt Gleiten in den Einstellungen; GAMEPLAY „Race, camera and drivers“, ACCESSIBILITY „HUD, motion and clarity“; RACE INTRO `APPLIES FROM YOUR NEXT RACE` | **PASS** (`ui_focus` 9: ohne Fix rot; Engine siehe unten) |
| Sichere Persistenz | beschädigte Werte (17 je Option), beschädigte Behälter und Belegungen, alte und teilweise Stände, Sicherungskopie, Stand einer neueren Version geschützt, Zurücksetzen ohne Fortschritt, Neustart über das echte `profile.save` / `load`; in der **echten Engine** ein beschädigter, ein alter und ein teilweiser Spielstand über die echte Migration plus Neustart | **PASS** (`settings_persistence` 1930 Prüfungen; `settings-save-smoke` 3 Fälle) |
| Engine | `settings-smoke` 1280×720 / 1280×800 / 1920×1080 (vorher FAIL), `settings-gamepad-smoke`, `settings-hud-smoke` (Einstellungen aus der Pause), Fehler-Probe (Speichern schlägt fehl, geschütztes Profil, Neustart) | **PASS**; 270 GUI-Knoten, unverändert |
| Kein Dummy | Kamerawackeln gibt es nicht und wird nicht vorgetäuscht; Menü-Textgröße weiter nicht gebaut (O-02) | `NOT IMPLEMENTED` |
| Entscheidungen | keine Umgruppierung in eigene Kategorien KAMERA / HUD (feste Schiene, positionsbasierte Probes); keine Umbenennung; Controller-Test-Anzeige eines nicht gemappten HID (A-04) | `OPEN` ([11](11-open-issues.md) R-07, R-08) |
| Offen | REDUCED MOTION auf dem Einstellungsbildschirm in der Engine, echter Controller / PlayStation-Layout / Steam Deck / 2560×1600 / Windows / macOS, Hörprobe, Release-Engine | `NOT TESTED` (R-11) |

Neue Messmittel (nur Entwicklung): `./tools/defold settings-save-smoke` (`tools/validation/settings_save_probe.py`), Fixture `racing.settings_save=hostile|old|partial` (nur mit `racing.settings_probe=1`), `settings_probe.shot()` ohne Doppelgänger. Belege: `artifacts/settings/` (`before-swap-dialog-focus.txt`, `after-swap-dialog-focus.txt`, `runs.txt`, `unit-tests.txt`), `screenshots/package-16/`. Engine-Läufe nur bei entsperrtem Bildschirm (ein gesperrter erzeugte zuerst einen **ungültigen** Lauf, siehe 07 Teil L4.1). Commits und Rückbau: [12-rollback.md](12-rollback.md).



## Nachtrag Umsetzungspaket 19 — Abschließender UI-QA-Pass und Integrationsbericht (Branch `ui-ux-sprint-2-package-19-final-qa`, Ausgangspunkt `main @ edb189d`; **per Fast-Forward in `main` gemergt und gepusht (Paket-Commits bis `be0c618`)**; Nachlauf 2026-11-18: Stufe 2, Bilder, R-24)

Auftrag: den UI/UX-Sprint mit reproduzierbaren visuellen, funktionalen und Performance-Nachweisen abschließen, ohne den späteren Voll-Demo-QA-Sprint vorwegzunehmen; nur dieses Paket, danach stoppen. **Kein Spiel-, UI-, Daten- oder Projektcode geändert** (`git diff edb189d -- game game.project native assets` ist leer); geändert wurden nur ein Probe-Werkzeug (`tools/validation/menu_gamepad_probe.py`: Beenden per Controller), die Messwerkzeuge dieses Passes (`artifacts/final-qa/`) und die Dokumentation. `game.project` (SHA-256 `ce8129984f02d4da…`), App-Manifeste, `assets/source`, Blender-/MCP-/Asset-Pipeline: **unverändert und unberührt**.

### Kurzfassung

* **Stufe 2 der Kette lief vollständig:** Tastatur- und Zeigerwege, Co-op (`coop-smoke`), `championship-smoke` (fünf echte Rennen mit Neustart), Foto-Finish, Rennintro / Pause mit Tastatur, Boxen-Probes, dazu Bildläufe für HUD, Co-op, Designsystem-Blatt und Zeremonie bei drei Größen. **R-24 aufgeräumt** (251 Probe-Spielstände dieses Passes gelöscht; Altlast bleibt).
* **Funktion und Regression** (`artifacts/final-qa/data/status.jsonl`, erzeugt in [11](11-open-issues.md) U4.2): `./tools/validate` auf dem Endstand **Exit 0** (124 Lua-Module, 409 Python-Tests); in der Engine bestehen alle Controller-Wege (Start, Meisterschaft, Fahrer, Schwierigkeit, Strecke, Rennen, Pause / Einstellungen, Ergebnisse, **Riff Rewind in echten Rennen**, Demo-Finale, Credits, **Beenden per Controller**), alle **12 Fahrer**, alle **5 Schwierigkeitsstufen** (3 / 5 / 7 / 9 / 11 Runden in echten Rennen) und das Layoutaudit bei drei Größen (**0 Befunde**).
* **Performance vorher / nachher** ([10](10-performance.md) Teil F, interleaved gegen einen frisch gebauten Baseline-Stand `9c41263`): Rennen gepoolt **−0,1 %** Bildrate (nicht trennbar von der Streuung), Menüs 165 fps in beiden Varianten, GUI-Knoten HUD 535 → 564 und Streckenwahl 143 → 167 (Budget 1024), Draw Calls Streckenwahl 66 → 80, Zeit bis zum Fahren **+≈ 10 s** durch das dokumentierte Warten auf dem Grid (Entscheidung offen).
* **Befunde dieses Passes** ([11](11-open-issues.md) U4.3): **kein neuer P0 oder P1**; ein Werkzeug-Artefakt (die Standard-Debug-Engine enthielt zeitweise zusätzliche Erweiterungen, deren Fehlerausgabe Probe-Marker zerstörte und einen Fehlalarm erzeugte; umgangen mit der sauberen Engine, Ursache nicht gefunden) und die Wartezeit auf dem Grid.
* **Wie lange es gedauert hat:** der Pass lief über 15 Stunden, vor allem weil sich der Bildschirm 41-mal sperrte und jeder Lauf, der in diese Zeit fiel, ungültig war (40 verworfene Versuche, ≈ 6,5 Stunden Rechenzeit; [11](11-open-issues.md) U4.5). Die Lehren stehen dort.

### Screen-Matrix (erzeugt aus den Rohdaten; `–` = für diesen Bildschirm gibt es dieses Maß nicht, z. B. keine Layoutmessung für 3D-Bühnen)

<!-- MATRIX:screens:BEGIN -->

| Bildschirm | Pakete | Funktion / Controller | Layoutaudit (3 Größen) | Bilder (3 Größen) | Gesamt |
|---|---|---|---|---|---|
| Intro (Eröffnung) | 17 | PASS | – | PASS | **PASS** |
| Titel | 02, 17 | PASS | – | PASS | **PASS** |
| Hauptmenü, QUIT-Frage | 04 | PASS | PASS | PASS | **PASS** |
| Fahrerwahl, Kart-Vorschau (12 Fahrer) | 05 | PASS (Versuch 2) | – | – | **PASS** |
| Streckenwahl (5 Strecken) | 06 | PASS | PASS | PASS (Versuch 2) | **PASS** |
| Schwierigkeit (5 Stufen) | 06 | PASS | PASS | PASS | **PASS** |
| Driving Assists | 03 | PASS | PASS | PASS | **PASS** |
| Vorrennansicht, Wetter, Reifenwahl | 07 | PASS | PASS (Versuch 3) | PASS (Versuch 2) | **PASS** |
| Meisterschaft (Hub, Fortsetzen, Tabelle, Karriere, Zeremonie) | 08 | PASS (Versuch 2) | – | PASS | **PASS** |
| Renn-HUD (Kern) | 09 | – | PASS (Versuch 3) | PASS (Versuch 2) | **PASS** |
| Taktisches HUD (Boxen, Reifen, Warnungen) | 10 | PASS | PASS (Versuch 3) | PASS (Versuch 2) | **PASS** |
| Rennintro, Countdown, Pause | 11 | PASS (Versuch 2) | PASS | PASS | **PASS** |
| Ergebnisse, Zwischenwertung | 12 | PASS | PASS | PASS (Versuch 3) | **PASS** |
| Foto-Finish, Siegerehrung | 13 | PASS (Versuch 2) | – | PASS | **PASS** |
| Riff Rewind (Angebot, Wiedergabe, Bibliothek) | 14 | PASS (Versuch 2) | – | – | **PASS** |
| Demo-Finale (Rückblick, Trophäe, gespeicherte Serie) | 15 | PASS (Versuch 2) | – | – | **PASS** |
| Einstellungen, Speichern | 16 | PASS | PASS | PASS | **PASS** |
| Credits, Lizenzleser | 17 | PASS | PASS | PASS | **PASS** |
| Dialoge (Bestätigungen, Tausch, Reset) | 16, 17 | PASS | PASS | PASS | **PASS** |
| Hilfeseite (Controls) | 01, 03 | – | PASS | PASS | **PASS** |
| Co-op (Lobby, Auswahl, HUD) | – | PASS | – | PASS | **PASS** |
| Menü-Reise Tastatur und Zeiger (Menüs, Fokus, QUIT) | 04 | PASS | – | – | **PASS** |
| Echter Zwölfer-Zieleinlauf bis zu den Ergebnissen | 12 | PASS (Versuch 3) | – | – | **PASS** |

<!-- MATRIX:screens:END -->

`PASS` = alle Läufe der Zeile gültig bestanden (bei Wiederholung „Versuch n“); `PARTIAL` = ein Teil lief nicht oder noch nicht; `NOT RUN` = in diesem Pass nicht erreicht (keine Aussage, nicht „bestanden“); `FAIL` = bei gültiger Anzeige gescheitert. Controller-Wege einzeln: [04](04-controller-validation.md) Teil C; Bilder und Layoutaudit: [09](09-visual-comparison.md) Teil F.

### Commit-Liste des ganzen Sprints (aus `git log` erzeugt, `artifacts/final-qa/commit_list.py`)

<!-- COMMITS:BEGIN -->

Stand der Liste: bis einschließlich `b045062` (Paket 19, 7/n); der Commit, der diese Liste einfügt, steht nicht in ihr. `Sprint 2` = die Pakete 1–5 des ersten Sprints, `Package 00…19` = die Umsetzungspakete; `Other` = zwei Commits außerhalb der UI-Arbeit (Validierungsbeschleunigung, Fix).

| Part | Commits | Files (sum over commits) | + / - lines | Areas touched |
|---|---|---:|---:|---|
| Sprint 2 | 10: `4eb1332` `9593e7a` `54a2eef` `0cebd23` `bf094d7` `f32a847` `634f6a2` `65bdcd0` `72996c1` `c67f462` | 89 | +3911 / -99 | docs, evidence, game UI/app, game/core, other, tests, tools |
| Sprint 2b | 3: `c17b84d` `76650ae` `9c41263` | 17 | +105 / -19 | docs, evidence, tests, tools |
| Package 00 | 4: `d152231` `fab646c` `ff99ef5` `24b4d30` | 125 | +6395 / -240 | docs, evidence, tools |
| Package 01 | 7: `d469535` `4f4a90f` `4a6eab2` `25fbba1` `906a926` `36a520e` `edeedcc` | 48 | +881 / -57 | docs, evidence, game UI/app, tests, tools |
| Package 02 | 13: `efcae12` `e08ac43` `a51b7c1` `cb33c3a` `398f3e8` `6b9bb65` `931a7b3` `ae191e3` `7fd5b32` `8791a7f` `1a3ff80` `282bc59` `3cf4eaa` | 129 | +5401 / -275 | docs, evidence, game UI/app, tests, tools |
| Package 03 | 15: `575a925` `f72c9a3` `3f55086` `9d32517` `344f478` `f29cd35` `662f988` `0c19f99` `49eae66` `b900aea` `b56509b` `cabe390` `4dccd37` `5303cc2` `7070390` | 144 | +12481 / -379 | docs, evidence, game UI/app, game/core, tests, tools |
| Package 04 | 4: `d3cbf1c` `99ada19` `2a77e45` `7c62d59` | 184 | +3594 / -210 | docs, evidence, game UI/app, tests, tools |
| Package 05 | 3: `ce81ab1` `8805838` `d573c89` | 62 | +9412 / -29 | docs, evidence, game UI/app, tests, tools |
| Package 06 | 6: `5d0d327` `4c8ca71` `3fa771d` `473b914` `a0865e6` `87e485a` | 103 | +20142 / -151 | docs, evidence, game UI/app, tests, tools |
| Package 07 | 7: `552322e` `8605c17` `71ae130` `61c8372` `96fbf5a` `386e5c1` `f7c2a7e` | 158 | +16155 / -206 | docs, evidence, game UI/app, game/core, tests, tools |
| Package 08 | 14: `e4a061a` `2620457` `0170e72` `1e680e0` `8d88331` `24f46db` `c43a27f` `d31050c` `97dbcbd` `bfaff58` `3ecbfbe` `74628d4` `d3110fb` `a6167e8` | 196 | +27316 / -141 | docs, evidence, game UI/app, tests, tools |
| Package 09 | 6: `6fc2daf` `6de4e66` `406de15` `a2b7e22` `aa2c1f9` `1651d62` | 108 | +4600 / -289 | docs, evidence, game UI/app, tests, tools |
| Package 10 | 8: `32a0585` `9641bf2` `0a1f6ef` `e6b7681` `ab4267f` `82e42bb` `57e6eff` `687b86e` | 47 | +1033 / -76 | docs, evidence, game UI/app, tests, tools |
| Package 11 | 5: `aeed684` `98165d2` `3b41977` `7476dd5` `4298507` | 46 | +2516 / -19 | docs, evidence, game UI/app, tests, tools |
| Package 12 | 7: `c1ab879` `e82d55c` `fff616e` `ce3e57c` `792d40a` `9a14fcf` `7ae4741` | 168 | +6906 / -83 | docs, evidence, game UI/app, tests, tools |
| Package 13 | 7: `5beaac1` `fd61072` `7c6860b` `3dedbea` `f23607a` `bc21e59` `e253d1d` | 146 | +4022 / -198 | docs, evidence, game UI/app, game/core, other, tests, tools |
| Package 14 | 7: `0cc1e95` `e7ed721` `5be6358` `954c04b` `70899a7` `31c4561` `309d2fe` | 116 | +7042 / -86 | docs, evidence, game UI/app, tests, tools |
| Package 15 | 5: `0bc87ba` `f5fbc35` `e473b58` `82ad1ea` `e9e9c43` | 50 | +2495 / -34 | docs, evidence, game UI/app, tests, tools |
| Package 16 | 4: `56140bc` `2f3af66` `6680786` `d2478fe` | 39 | +769 / -32 | docs, evidence, game UI/app, tests, tools |
| Package 17 | 6: `afb7e07` `6584cd5` `ffe5f93` `baba52e` `878e78e` `5c89043` | 110 | +3092 / -242 | docs, evidence, game UI/app, game/core, tests, tools |
| Package 18 | 3: `624c663` `b3eb7f5` `edb189d` | 113 | +20706 / -124 | docs, evidence, game UI/app, other, tools |
| Package 19 | 7: `4dc0e9e` `b43b99a` `15be1d9` `1c3c175` `9209da4` `99bdd6a` `b045062` | 139 | +6960 / -167 | docs, evidence, tools |
| Other (not a UI package) | 2: `7b67993` `27ee798` | 19 | +692 / -44 | docs, tests, tools |

Total: 153 commits in 406a0d0..HEAD.
<!-- COMMITS:END -->

### Offene Punkte, Freigaben, Rollback

* **Freigaben:** keine offen, **kein** `game.project`- oder App-Manifest-Diff. Entscheidungen des Projektinhabers (keine Freigaben): [11](11-open-issues.md) U3.
* **Nicht erledigt / nicht belegt:** Release-Engine, echte Hardware, Steam Deck (keine Verified-Aussage), 2560×1600, Windows, macOS: [11](11-open-issues.md) U4.6. Die Bilder sind nicht vom Projektinhaber gesichtet. `pit-shots` (U-05): der Zufallslauf ohne Stopp war kein Spielbefund (dieselbe Ziehung gegen die Baseline gefahren), die Probe ist korrigiert und besteht mit festgelegter Ziehung.
* **Rollback:** [12-rollback.md](12-rollback.md) (Paket 19): der Pass hat nur Dokumentation und Werkzeuge hinzugefügt, ein Rückbau ist `git revert` der Commits in `main` (der Pass ist gemergt und gepusht).
* **Abgrenzung:** dieser Pass validiert **Sprint 2 (UI)**. Sprint 6 (Entwicklerwerkzeuge: Debugger, Aufnahmen; `docs/engineering/sprint-6/`) und Sprint 7 (vollständige Demo-Qualitätsprüfung) bleiben eigenständig, wurden **nicht** vorgezogen, gestrichen oder umnummeriert; die Entwicklerwerkzeuge aus Sprint 6 (`./tools/dev`, `dev_lib`) wurden hier nur als Messmittel benutzt.
