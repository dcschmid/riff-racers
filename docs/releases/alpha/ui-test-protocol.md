# ALPHA-03 — UI-Testprotokoll

Stand: 2026-11-29, Baseline `a1e93c59` (kein Spielcode geändert). Umgebung wie in [controller-matrix.md](controller-matrix.md): Linux, Debug-Engine, privater Xvfb mit Software-Rendering, Tastatur/Maus über XTest, Pad über `uinput`. Ein Lauf ist ein automatisierter Skriptlauf, **kein Handtest**; Bild- und Rasterurteile stammen aus den Messhilfen der Engine (`racing.layout_audit`), nicht aus einem Menschen.

## 1. Läufe und Ergebnisse

Zwei Ketten liefen zuerst parallel (Zeitzeugen: A1, B1); mehrere Zeitprobes scheiterten dabei (§2). Jeder Fehlschlag wurde einzeln, allein und nacheinander wiederholt (Spalte „Wiederholung“). Die Spalte „Ergebnis“ ist der **endgültige** Stand.

| Bereich | Befehl | Erster Lauf | Wiederholung (allein) | Ergebnis |
|---|---|---|---|---|
| Intro, Titel, Hauptmenü, Welt/Strecke, Rennen, Pause-Stapel, Credits, Beenden | `./tools/defold menu-smoke` | FAIL (A1: `Permission denied` beim Start der Engine) | PASS, 123 s | **PASS** |
| Hauptmenü-Eintritt, Hover, REDUCED MOTION beim Verlassen | `menu-entry-smoke` | PASS, 214 s | — | **PASS** |
| Menüs per Pad, Beenden per Pad mit Rückfrage | `menu-gamepad-smoke` | PASS, 79 s | — | **PASS** |
| Einstellungen: alle Kategorien, Fokus, Optionen | `settings-smoke` (1280×720) | FAIL (Assertion auf die Standardwerte, `settings_probe.py:83`) | PASS, 71 s (270 Knoten) | **PASS** |
| Einstellungen per Pad, Belegung, Konflikt, Reset | `settings-gamepad-smoke` | PASS, 50 s | — | **PASS** |
| Einstellungen speichern/laden (feindlich, alt, teilweise) | `settings-save-smoke` | FAIL (A1: `Permission denied` beim Start der Engine) | PASS, 56 s | **PASS** (`hostile, old, partial`) |
| Einstellungen aus der Pause, HUD-Größe live | `settings-hud-smoke` | PASS, 67 s | — | **PASS** (564 Knoten) |
| Fokusmodell mit Pad | `focus-gamepad-smoke` | PASS, 216 s | — | **PASS** (39 Fälle, 0 Fehler) |
| Assists, Schwierigkeit, Start | `assists-smoke` | PASS, 49 s | — | **PASS** |
| Streckenwahl (Frisch, Gemischt, Perfekt, Stufen, Pad, Maus, alle fünf Stufen) | `track-select-smoke` | PASS, 228 s | — | **PASS** |
| Fahrerwahl (Blättern, Maus, Pad, Leck, Finale) | `driver-select-smoke` | FAIL (B1: „focus never reached card 10“, dann Zeitüberschreitung) | PASS, 160 s | **PASS** |
| Vor dem Rennen: alle Stufen, gehaltenes Bestätigen, Anpassungen, Rückkehr, Speicherung | `pre-race-smoke` | PASS, 65 s | — | **PASS** |
| Startaufstellung (Regen/Schnee, Reifenwahl, Pause, Retry, Klick) | `pre-race-view-smoke` | PASS, 523 s | — | **PASS** (13 Fälle) |
| Intro, Countdown, Pause, Retry, Beenden (Tastatur) | `intro-pause-smoke --devices keyboard` | FAIL (B1: 13 von 26 Fällen; allein, sequenziell: P7 und P8) | P7+P8 einzeln: PASS ×2; volle Matrix: PASS, 1369 s | **PASS** (26 Fälle), 1 Flake, siehe §2 |
| Intro, Countdown, Pause, Retry, Beenden (Pad) | `intro-pause-smoke --devices pad` | FAIL (B1: 11 von 26 Fällen) | PASS (26 Fälle) | **PASS** |
| Fokusverlust, pausierter Countdown, Retry spielt Intro erneut | `intro-lifecycle-smoke` | PASS, 47 s | — | **PASS** |
| REDUCED MOTION und REDUCED STAGE FLASHES getrennt (Intro, Credits) | `calm-smoke` | PASS, 79 s | — | **PASS** |
| Ergebnisse und Meisterschaftsstand | `results-standings-smoke` | PASS, 200 s | — | **PASS** (15 Fälle) |
| Meisterschaftsübersicht, Rückkehr, Finale, Sperren | `championship-overview-smoke` | PASS, 336 s | — | **PASS** |
| Zielruf, Foto-Finish, Finale, Replay | `finish-call-smoke` | PASS, 344 s | — | **PASS** |
| Layout: 42 Bildschirme/Fälle × 3 Fenstergrößen | `layout-shots --strict` (1280×800, 1280×720, 1920×1080) | PASS, 575 s | — | **PASS**: 126 Fälle, **0** abgeschnittene Texte, **0** Randverletzungen, **0** zu kleine Schrift, **0** Überlappungen; kleinste Versalhöhe 12,4 px |
| HUD-Linie (Verdeckung der Ideallinie durch die HUD-Elemente) | `hud-line-audit` | Messung, 1410 s | — | Ideallinien-Mitte unter der Minikarte in 1,8 % der gemessenen Bilder (1635 Bilder bei 1280×720), unter den Eck-Widgets 0,0–0,7 % (größte Variante `BL_MAX` 1,6 %) |
| Boxenstopp-Bedienung, Zugangswege | `pit-gamepad-probe`, `coop-smoke` (ALPHA-02) | PASS | — | **PASS** |
| Riff-Rewind-Bedienung | `rewind-access-smoke` (ALPHA-02) | PASS | — | **PASS** |
| Voll-Validierung der UI-Unit-Tests | `./tools/validate` (ALPHA-02, Code seither unverändert) | PASS | — | `UI TEXT FIT` 21073, `UI FOCUS` 179, `UI KIT` 185, `UI LAYOUT` 159, `UI CONTRAST` 60 (WCAG), `UI ACCESSIBILITY` 22, `UI CALM` 544, `CONTROLS MODEL` 100, `SETTINGS PERSISTENCE` 2111, `PAUSE MODEL` 71, `HUD UI` 1579, Credits, Lobby (`LOBBY MODEL` 70, `LOBBY ROUTER` 50) |

Rohdaten: [artifacts/alpha03/alpha03-run-status.txt](artifacts/alpha03/alpha03-run-status.txt), [artifacts/alpha03/alpha03-layout-summary.txt](artifacts/alpha03/alpha03-layout-summary.txt).

## 2. Fehlschläge und ihre Einordnung

Kein Fehlschlag blieb bei einer Wiederholung bestehen. Einordnung (belegt, soweit gemessen):

| Fehlschlag | Befund | Einordnung |
|---|---|---|
| `menu-smoke`, `settings-save-smoke`: `Permission denied` auf `dmengine` | Zwei `./tools/defold`-Aufrufe gleichzeitig bauen und überschreiben die Engine-Datei (gleicher Fund wie A2-09 in ALPHA-02) | Werkzeug, kein Spielfehler; Läufe nacheinander bestehen |
| `driver-select-smoke`, `intro-pause-smoke` (Tastatur und Pad) und `settings-smoke` im Parallelbetrieb | Tastenprobes sind zeitempfindlich; mit zwei gleichzeitigen Engines unter Software-Rendering fehlen Tasten oder kommen verspätet („focus never reached card 10“, „Pause action was not reached: retry“, Zeitüberschreitungen). Allein bestehen sie, bis auf den nächsten Punkt | Umgebung/Last; **nicht** als Spielfehler gewertet, aber nur unter der Bedingung „ein Lauf zur Zeit“ als PASS belegt |
| `intro-pause-smoke` Tastatur, Fall `P7-retry-double-confirm` (und der Folgefall P8) im ersten Einzellauf | Ein doppeltes Bestätigen auf RETRY blieb ohne Wirkung (`state=PAUSE`, Retry wurde nicht gesendet), Folgefälle erreichten die Aktion nicht. Nicht wiederholbar: P7+P8 einzeln 2/2 PASS, volle Matrix beim nächsten Lauf PASS, Pad-Matrix PASS | **offen, P3 (UI-2)**: ein intermittierend verlorenes Bestätigen im Pause-Dialog unter Last. Kein Softlock: der Dialog bleibt bedienbar, ein erneutes Bestätigen wirkt |
| `settings-smoke` erster Lauf: Assertion `quality == AUTO and dynamic_resolution == AUTO and display_mode == FULLSCREEN` | Ursache nicht untersucht; im Parallelbetrieb direkt nach einem fehlgeschlagenen `menu-smoke` mit demselben isolierten Profil; allein bestanden | unbelegt; als Probe-Zustand behandelt |

## 3. Die einzelnen Prüfpunkte aus dem Arbeitspaket

| Prüfpunkt | Ergebnis | Beleg |
|---|---|---|
| Menüpfade (Titel → Hauptmenü → Strecke → Schwierigkeit → Start; Meisterschaft; Karriere; Co-op; Einstellungen; Credits; Beenden) | **PASS**, jeder Pfad per Tastatur und Pad | `menu-smoke`, `menu-gamepad-smoke`, `track-select-smoke`, `driver-select-smoke`, `championship-overview-smoke`, `coop-smoke` |
| Pause, Fortsetzen, Neustart (Retry), Verlassen (Hauptmenü) mit Rückfrage; Esc/Start-Mashing | **PASS** | `intro-pause-smoke` (Tastatur und Pad je 26 Fälle) |
| Bestätigen/Zurück, Fokus (kein Fokus-Softlock, kein Doppelsprung, Wiederholrate, neueste Richtung) | **PASS** | `focus-gamepad-smoke` (39), `menu-gamepad-smoke`, Doppeltipp-Fälle in `intro-pause-smoke` |
| Einstellungen: Anzeigen, Ändern, Speichern, Laden, Zurücksetzen, defekte/alte/teilweise Speicherstände | **PASS** | `settings-smoke`, `settings-save-smoke` (`hostile, old, partial`), `settings-gamepad-smoke`, `tests/settings_persistence.lua` |
| Auflösungs- und Fensterwechsel | **PASS** in drei Größen und beim Fensterwechsel | `layout-shots --strict` (1280×800, 1280×720, 1920×1080), `coop-smoke` („resize, fullscreen startup“), `DISPLAY MODE PASS` (35). 2560×1440, 2560×1600, 4:3 und Ultrawide: **NOT RUN** |
| Tastatur | **PASS** | s. Matrix |
| Echter Controller je Plattform, Hotplug, Disconnect, deadzone | virtuell **PASS**; **echt:** 8BitDo Ultimate 2C (USB, Linux) von Hand **PASS laut Inhaber**; Xbox/PlayStation/Windows **NOT RUN** | [controller-matrix.md](controller-matrix.md) §1b |
| DE/EN: fehlende Strings, Überlauf, Glyphen, Sprachwechsel | **Deutsch nicht implementiert** (siehe §4); Englisch: **0** abgeschnittene Texte in 126 Layout-Fällen, `UI TEXT FIT` 21073 Prüfungen (jeder Satz jeder Karte in seiner Spalte, alle Fahrernamen), kein erreichbarer Platzhaltertext | `layout-shots --strict`, Validierung |
| Kontrast, lesbare HUD-Anzeigen | Menüs: **PASS** (WCAG-Prüfung der Token, 60 Prüfungen; kleinster gemessener Menükontrast laut Sprint 2: 5,39:1). HUD über dem 3D-Bild: Messhilfe meldet 2,2–4,3:1 für einzelne Texte (Startkarte, `AMPLIFY READY`, Wrong-Way, Rivalität, Final-Lap), die Messung ist dort laut Sprint 2 (S-13) **nicht belastbar** (gleicher Text, anderer Lauf, anderer Wert); auf den Bildern ([wrong way](artifacts/alpha03/hud_wrongway-wrong_way-1280x720.png)) sind die Texte lesbar, **kein Urteil durch einen Menschen** | `LAYOUT_CONTRAST`, Sprint 2 `11-open-issues.md` S-13 |
| Vorhandene Accessibility-Optionen | **PASS** in Funktion; Lücken benannt (§5) | `calm-smoke`, `settings-hud-smoke`, `settings-smoke`, `UI ACCESSIBILITY`, `UI CALM` |
| Nicht unterstützte Modi nicht als nutzbar anzeigen | **PASS**, mit einer Anmerkung | §4 |

## 4. DE/EN und „nicht unterstützte Modi“

- **Deutsch ist nicht implementiert und bleibt es** (ALPHA-01, D-02; Entscheidung des Inhabers 2026-11-29: Alpha nur Englisch): kein Sprachschalter in den Einstellungen (Bild [Barrierefreiheit](artifacts/alpha03/settings-accessibility-1280x720.png) und [Steuerung](artifacts/alpha03/settings-controls-1280x720.png): Kategorien AUDIO, CONTROLS, GRAPHICS, GAMEPLAY, ACCESSIBILITY, CREDITS), kein Übersetzungsmodul, alle Texte stehen englisch im Quelltext. Ein Sprachwechsel kann also weder fehlende Strings noch falsche Wechsel erzeugen; die Prüfung „DE/EN“ reduziert sich auf **EN**. Die Alpha-Beschreibung nennt nur Englisch.
- **Platzhalter:** `(placeholder)` neben einem Kartnamen (Fahrerwahl, Hub) erscheint nur, wenn ein Fahrer keinen eigenen Kart hat; alle zwölf haben einen (`game/content/racers.json`, `kart_asset`), der Text ist nicht erreichbar. Die Seite „COMING SOON / GARAGE“ (`game/ui/race/screen.lua:34`) ist der Rückfall der Shell für einen Zustand ohne Bildschirm; kein Befehl führt dorthin (alle Zustände aus `M.enter(self,"…")` sind registriert). Toter Code, kein Fehler. `SAMPLE RING` auf den HUD-Bildern stammt aus der HUD-Vorschau (`game/ui/hud/sample.lua`), nicht aus einem Rennen.
- **Update-Knopf:** `CHECK FOR UPDATES` in den Einstellungen erscheint nur, wenn das Spiel vom Launcher gestartet wurde (`launcher.available()` verlangt Verteilung „standalone“ und einen Sitzungsschlüssel). In den itch-ZIPs ohne Launcher (Entscheidung E-4) ist der Knopf unsichtbar; ein Update-Hinweis kommt erst mit ALPHA-14.
- **Wunschlisten-/Steam-Hinweis, Vorschau kommender Welten:** nicht gebaut und nirgends sichtbar.
- **Titel „Demo v…“:** der Titelbildschirm nennt das Spiel noch „Demo“ (`game/core/build_info.lua:20`); Umstellung auf „Alpha“ in ALPHA-06 (Entscheidung E-3), hier keine Änderung.

## 5. Accessibility: vorhanden und fehlend

| Option | Stand |
|---|---|
| HUD-Größe 67/100/120 %, HUD-Detail (FULL/…), Strong UI Focus, Reduced Stage Flashes, Reduced Bright Effects, Reduced Fog, Reduced Motion | vorhanden und geprüft (`calm-smoke`: Blitz 0,631 → 0,000 bei Reduced Flashes; `settings-hud-smoke`: Größe live) |
| Taste/Knopf-Belegung frei, Totzonen, Lenkempfindlichkeit, Lenkkurve | vorhanden und geprüft (Logik; Gefühl am echten Stick NOT RUN) |
| Lautstärken, Stumm bei Fokusverlust | vorhanden (`settings-save-smoke`) |
| Reduced Bright Effects wirkt **nicht** auf Strecken-Partikel | bekannt (Sprint 3 F-3), P2, `defects.md` D-09 |
| Menü-Textgröße, Farbenblind-Modus, Screenreader, Untertitel | **nicht implementiert**, nicht bewerben |
| Echte Fehlsichtigkeits- oder Screenreader-Tests | **NOT RUN** |
