# Riff Racers — UI/UX Audit und Redesign-Masterplan

Stand: 3. November 2026 · Analysebasis: Arbeitsbaum auf `df681fc` · Defold **1.14.0**.

**Phase 1: Untersuchung und Planung. Dieses Dokument implementiert kein Redesign.**
Die vorgefundenen unversionierten Jax-/Kart-Assets gehören zur bestehenden Arbeit und wurden nicht bearbeitet.

## Entscheidungsvorlage

Riff Racers braucht eine Vereinfachung seiner Interaktionen und die Konsolidierung seiner bereits vorhandenen UI-Bausteine. Die bestehende native GUI-Shell ist eine tragfähige Basis. Ein Frameworkwechsel oder kompletter Rewrite ist nicht begründet.

Die wichtigsten Entscheidungen dieses Vorschlags:

1. **Difficulty und Start bleiben ein gemeinsamer Screen.** Eine aktive Schwierigkeit, unmittelbar aktualisierte Informationen, Enter/A startet diese Schwierigkeit. Kein Durchlaufen der anderen Stufen zum Start.
2. **Solo führt direkt zur Streckenwahl.** Die Weltauswahl wird ein erreichbarer Kontextwechsel innerhalb dieses Ablaufs. Eine einzige registrierte Welt braucht keinen obligatorischen Bestätigungsschritt.
3. **Ergebnisse erhalten eine dauerhaft erreichbare Aktionsleiste**, sobald die bestehende Klassifikation und Ergebnisübernahme abgeschlossen sind. Performance-Details dürfen freiwillig bleiben.
4. **Core-UI bleibt genre-neutral:** Musik, Motorsport, Bühne und Festival. Die bestehende Marke mit Logo, dunklen Flächen und lebhaften Akzenten kann weiterverwendet werden. Metal gehört zu Weltinhalten, nicht zu globalen Komponenten.
5. **Solo und Co-op behalten ihre Spielregeln und Eingabehoheit**, bekommen langfristig aber dieselbe visuelle und sprachliche Grundlage.
6. **Keine Fahrer-/Kartauswahl als vermeintlich vorhandenes System einplanen.** Diese Screens wurden mit der Garage entfernt. Ihre spätere Einführung wäre eine separate Produkterweiterung.

Das vollständige Screen-Inventar steht in [UI Inventory](ui-ux-audit-inventory.md). Dateigenaue Arbeitspakete, Risiken und Tests stehen im [Implementierungsplan](ui-ux-audit-roadmap.md).

| Deliverable | Fundstelle |
|---|---|
| A · Complete UI Inventory | [Inventar mit echten Pfaden und Zuständigkeiten](ui-ux-audit-inventory.md) |
| B · Current UX Problems | [Priorisierte Befunde](#4-current-ux-problems-nach-schweregrad) |
| C · Navigation Flow | [Ist-Fluss](#5-aktueller-menüfluss), [Ziel-Fluss und Aktionszahlen](#6-vorgeschlagener-menüfluss) |
| D · Visual Design Direction | [Designsystem](#7-visual-design-direction--music-in-motion) |
| E · Difficulty Selection Redesign | [Detailentwurf](#8-difficulty-selection--verbindlicher-entwurf) |
| F/G · Refactoring und Roadmap | [Ausführbare, getrennt abnehmbare Pakete](ui-ux-audit-roadmap.md) |
| H · Acceptance Criteria | [AC01–19](#14-acceptance-criteria) |
| Evidenz und Grenzen | [Prüfbericht](ui-ux-audit-roadmap.md#nachweise-dieser-analyse), [archivierte Bilder](ui-ux-audit/evidence/README.md) |

## 1. Methode, Umfang und Beleggrenzen

Untersucht wurden die tatsächlichen Ressourcen unter `game/ui`, die persistente Anwendung unter `game/app`, Input-Bindings und Geräteverwaltung, Preferences, Content-Katalog, Start-/Ergebnisübergaben, GUI-/Font-/Atlasdefinitionen sowie die vorhandenen UI-Tests und Prüfwerkzeuge. Die UI enthält 118 Lua-Module, zwei `.gui`, zwei `.gui_script`, zwei Fontdefinitionen, drei Atlanten und eine Showcase-Collection. Eine Lua-Datei ist dabei kein eigener Screen: Die meisten Ansichten entstehen zur Laufzeit aus GUI-Nodes.

Die Analyse unterscheidet:

| Beleg | Bedeutung |
|---|---|
| **S — statisch** | Tatsächlicher Code-/Ressourcenpfad oder Konfiguration untersucht. Aussagen über erreichbare Befehle und berechnete Fokuswege lassen sich damit begründen. |
| **V — visuell** | Gespeicherter oder neu aufgenommener Engine-Screenshot angesehen. Belegt die gezeigte Darstellung, keine vollständige Bedien- oder Kontrastprüfung. |
| **L — Laufzeit** | Aktueller Build, Engine-Log, aufgezeichnete Eingabe oder gezielter Modelltest. Ein Modelltest ist kein Hardware-Controller-Test. |
| **P — Vorschlag** | Geplantes Verhalten, neue Datei oder Gestaltungsentscheidung; derzeit nicht implementiert. |

Die dokumentierte MCP-Installation `Fulviuus/defold-mcp` v1.0.2 war in dieser Sitzung nicht startbar: `tools/defold-mcp/start.sh` meldete die fehlende Datei `~/.local/share/defold-mcp/dist/index.js`. Deshalb werden keine erfolgreichen MCP-Introspektions- oder 1.14.0-API-Aufrufe behauptet. Es wurden weder MCP-Konfigurationen noch Abhängigkeiten geändert. Die Untersuchung nutzt Quelldateien, den autoritativen Build-Wrapper und für zusätzliche Laufzeitaufnahmen die bereits eingerichtete offizielle Automation Bridge im separaten Debug-Build. Der Bridge-Client und die Engine laufen dafür gemeinsam in einem privaten Netzwerk-Namespace.

Offizielle Defold-Dokumentation wurde ergänzend zu GUI, Layouts und Gamepads geprüft. Die öffentlich verlinkten Handbücher sind keine eingefrorene 1.14.0-Referenz. Der Vorschlag setzt überwiegend auf APIs, die das Projekt bereits benutzt; neue versionsabhängige APIs müssen vor ihrer Umsetzung über die wieder verfügbare 1.14.0-Referenz geprüft werden.

Es handelt sich um einen Game-UX- und Code-Audit mit visuellen Stichproben, **keine formale WCAG-Konformitätsprüfung**. WCAG-Kontrast- und Fokusregeln dienen als Gestaltungsmaßstab. DOM-/ARIA-Empfehlungen werden nicht auf native Defold-Nodes übertragen. Die Accessibility-Wissensbasis wurde für Tastatur, Fokusreihenfolge, sichtbaren Fokus, Farbe und konsistente Navigation konsultiert; die lokal fehlenden Kontrast-/Blitz-Kapitel wurden durch die offiziellen W3C-Erläuterungen ergänzt.

Prüfergebnisse und Aufnahmegrenzen sind in [Nachweise](ui-ux-audit-roadmap.md#nachweise-dieser-analyse) zusammengefasst. Offene visuelle/hardwareabhängige Prüfungen werden dort ausdrücklich aufgeführt.

## 2. Tatsächliche Architektur

```mermaid
flowchart TD
    App["game/app/app.collection"] --> Controller["controller.script + flow.lua"]
    Controller --> State["state.lua: Screen, Auswahl, Launch, Pause, Results"]
    Controller --> Router["input_router.lua"]
    Router --> Nav["common/navigation.lua"]
    Router --> Devices["core/input/devices.lua"]
    State --> Shell["shell.gui + shell.gui_script"]
    Shell --> Views["Screen-Module + common/view.lua"]
    Views --> Setup["common/setup: Skin, Flow, Scene, Tokens"]
    Views --> Chrome["common/chrome + transition + dialog"]
    Controller --> Loader["loader.lua: ein Szenenproxy"]
    Loader --> Showcase["ui/showcase/metal.collection"]
    Loader --> Race["Registrierte Race-Collection"]
    Race --> Session["core/session.lua"]
    Session --> HUD["hud.gui_script: Solo-HUD oder Co-op-HUD"]
    Session --> ResultFlow["results_flow.lua: Klassifikation, Commit, Save"]
    ResultFlow --> State
```

Die zwei GUI-Ressourcen haben unterschiedliche Aufgaben:

- [shell.gui](../game/ui/shell.gui) und [shell.gui_script](../game/ui/shell.gui_script): persistente Menüs und Overlays; Render-Order 10; maximal 1024 Nodes.
- [hud.gui](../game/ui/hud.gui) und [hud.gui_script](../game/ui/hud.gui_script): HUD innerhalb der Race-Collection; maximal 256 Nodes. Solo-HUD und Co-op-HUD sind getrennte Implementierungen innerhalb dieser Ressource.

Die Shell verwendet eine zentrierte **1280×720-FIT-Fläche**. [common/frame.lua](../game/ui/common/frame.lua) berechnet den tatsächlich sichtbaren Bereich. Intro, Titel, Hauptmenü und HUD nutzen diese Grenzen bereits gezielt. Setup-/Settings-Inhalte bleiben überwiegend auf dem zentralen Canvas; ihre Hintergründe und Hilfeleisten berücksichtigen teilweise die zusätzlichen Fensterflächen.

Es gibt bereits brauchbare Grenzen zwischen Darstellung und Spiel:

- `difficulty/model.lua`, `track_select/model.lua`, `results/model.lua`, `settings/model.lua` und `hud/model.lua` enthalten testbare Präsentationsregeln.
- `flow.launch` erstellt den Launch-Datensatz; `race_options.refresh` übernimmt Schwierigkeit und Assists; `core/race/difficulty.lua` liefert Grid und Rennlänge.
- `results_flow.lua` klassifiziert und übernimmt Resultate vor der eigentlichen Ergebnispräsentation. Screens dürfen diese Übernahme nicht selbst auslösen.
- `pause_flow.lua` und `input_router.lua` halten Rennen, Audio, HUD und den Besitzer des Pausemenüs zusammen.
- Der Renderer zeichnet UI unabhängig von der dynamischen 3D-Auflösung. Ein HUD-Redesign benötigt keinen neuen Renderpfad.

Diese Grenzen bleiben erhalten. Neue Screenwechsel gehören in die existierenden Flow-/Navigationseinheiten, nicht in Widgets oder Gameplay-Module.

## 3. Umfang des vorhandenen Produkts

| Vorhanden und erreichbar | Kein derzeit erreichbarer eigener Screen |
|---|---|
| Intro, Title, Main Menu | Solo-Spielmodusauswahl |
| World Select und Track Select als zwei Stufen desselben Zustands | Fahrerwahl, Kartwahl, Garage |
| Race Difficulty mit Start-Aktion; Driving Assists | Solo-Championship-/Time-Trial-Menü |
| Co-op-Lobby, Co-op-Moduswahl, Tour-/Resume-Abläufe | Eigenständige Minimap |
| Loading, kurzer Track-Reveal, Countdown, Solo-/Co-op-HUD | Pitstop-Service-/Reparaturmenü |
| Wetter-/Straßenzustand im Solo-HUD | Separate Audio-/Grafik-/Controls-Szenen; dies sind Settings-Kategorien |
| Pause, Controls, Reconnect | Universelles Notification-Center oder globaler Dialog-Manager |
| Live-Standings, Solo-Ergebnisse, Performance, What's Next; Co-op-Ergebnisfolge | Welt 2–5 oder DLC-Welten als registrierter Content |
| Settings mit sechs Kategorien, mehreren Dialogzuständen; Credits mit Lizenzleser | Vollständige Lokalisierungs-/Sprachauswahl |
| Entwickler-Diagnoseoverlay und Software-GPU-Hinweis | — |

`flow.future` nennt `DRIVER_SELECT`, `KART_SELECT`, `CHAMPIONSHIP`, `TIME_TRIAL`. Diese Tabelle macht daraus keine implementierten Screens. Der generische „COMING SOON / GARAGE“-Fallback in `race/screen.lua` ist ebenfalls kein normal erreichbares Garage-Menü.

Die registrierte Welt heißt im Code `metal`, in der Anzeige „Heavy Metal“. Die fünf Tracks heißen **Iron Chorus, Razorline Riot, Cathedral Circuit, Thunderforge, Frostfire Run**; `cathedral_of_ash` und `machine_reign` sind weiterhin ihre technischen IDs. Bei UI-/Testplanung diese IDs erhalten.

## 4. Current UX Problems nach Schweregrad

Die Bewertung folgt den verlangten Stufen Critical/High/Medium/Low. „High“ bedeutet eine erhebliche Bedienhürde oder einen irreführenden Zustand, nicht automatisch einen Absturz. Ungetestete Risiken werden nicht als reproduzierte Fehler ausgegeben.

### Critical

**Kein universeller Critical-Befund belegt.** Die Hauptwege besitzen eine Tastatur-/Controller-Abstraktion, Start ist vorhanden und Rennregeln sind korrekt. Ein vollständiger Ausfall einzelner Hardwaregeräte oder Auflösungen ist damit nicht ausgeschlossen; er wurde aber nicht als Critical nachgewiesen.

### High

| ID | Befund und Auswirkung | Beleg / Ursache | Konkrete Korrektur |
|---|---|---|---|
| H01 | Difficulty verlangt einen separaten Commit und danach den Weg zum Start. Angezeigte Vorschau kann von der gestarteten Schwierigkeit abweichen. | S/V: `difficulty/screen.lua`, `model.preview`, `cards.lua`, `common/view.lua`; Fokus 1–5, Start 6. Beim Verlassen einer nur fokussierten Stufe springt das Detail zum bestätigten Wert zurück. | Genau eine aktive Auswahl; Links/Rechts oder Klick wählt sie. Enter/A im Auswahlbereich startet. Keine zusätzliche Auswahlbestätigung. |
| H02 | Co-op-Richtungshinweise zeigen die Gegenseite. | S: `coop/hud.lua`: positiver Winkel ergibt `RIGHT >`; Solo rotiert bei positivem Winkel nach links (`hud/w_guidance.lua`); die bekannte Abweichung ist auch in `docs/hud.md` beschrieben. | Gemeinsame Ableitung aus `hud/derive.lua`/`present.lua` verwenden, gezielte Links-/Rechts-Fixtures pro Spieler. Physik und Lenkvorzeichen unverändert lassen. |
| H03 | Ergebnisaktionen liegen hinter Pflichtseiten. Retry und Main Menu sind vom ersten finalen Solo-Ergebnis aus erst nach RESULTS → PERFORMANCE → WHAT'S NEXT erreichbar. | S/V: `flow.lua` `PAGES`, `results/model.lua` `buttons`, `reveal.lua`; zusätzliche Reveal-/Guard-Zeiten. | Nach finalem Commit permanente Aktionsleiste; Performance freiwillig aufrufbar. Klassifikation und Speichern bleiben vorgelagert. |
| H04 | Solo-Ergebnisse verlieren die sichtbare Save-Pending-Meldung. | S: `results/screen.lua` gibt für die drei Solo-Seiten früh an `staged.enter` ab. Die spätere `r.save_pending`-Anzeige wird dadurch nicht gebaut; `reveal.lua` und seine Seiten enthalten keinen Ersatz. | Bestehenden `save_pending`-/Pending-Zustand auch im neuen Ergebnisrahmen anzeigen; Save-Retry beim Verlassen erhalten. Fehlersimulation separat ausführen. |
| H05 | Wetter-/Straßenzustand ist für schnelle Rennerkennung zu klein. | S/V: `w_weather.lua` skaliert den 22er-Label-Font auf 0,5 bzw. 0,4: nominal 11 und 8,8 Canvas-Einheiten bei 720p. Native Regen-/Schneeaufnahmen zeigen die winzige Nebenzeile. | Relevante Zustände mindestens im gemeinsamen lesbaren HUD-Nebentextstil darstellen, mit klarer Kontrastfläche; kein vollständiges Wettermenü nötig. |

### Medium

| ID | Befund und Auswirkung | Beleg / Ursache | Konkrete Korrektur |
|---|---|---|---|
| M01 | Eine einzige registrierte Welt verlangt dennoch „Select World“. Wiedereinstieg über Main Menu setzt außerdem den Trackindex zurück. | S: `flow.command(play/track_select)`, `track_select/screen.lua`; Auswahl erfolgt anschließend über `suggested`. | Solo direkt in Track-Stufe; Auswahlkontext im aktuellen Besuch behalten; Weltwechsel als sekundäre Aktion. Campaign-Locks nicht umgehen. |
| M02 | Kein direkter „Change Difficulty“-Weg nach einem Rennen. | S: Ergebnisbefehle bieten Next Track, Retry, Track Select, Main Menu. | Same-track-Setup über neuen Flow-Zweig; keine unnötige Welt-/Streckenbestätigung. |
| M03 | Back ist kontextabhängig überraschend. Solo-Results-Back verlässt zur Trackwahl; im alten Co-op-Ergebnisweg aktiviert Back nach Reveal die fokussierte Aktion. | S: `results/reveal.lua` gegen `results/screen.lua`. | Einheitlicher, beschrifteter Rückweg zur Trackwahl; Back nie als generisches Confirm verwenden. Tour- und Save-Regeln erhalten. |
| M04 | Bildschirmübergreifender Fokus bleibt nur punktuell erhalten. | S: `shell.gui_script.refresh` übernimmt Fokus/Carry nur bei gleichem Screen. Pause hat eine Sonderlösung, Settings speichert eigenen UI-Zustand. Assists → Difficulty setzt auf die bestätigte Stufe zurück. | Fokus per semantischem Schlüssel beim Vor-/Zurückwechsel sichern; vorhandene Pause-/Settings-Verträge zuerst beibehalten. |
| M05 | Drei verschiedene Farbsysteme interpretieren Weltakzente unterschiedlich. | S: `setup/tokens.lua` importiert Title-HUD; `chrome.world_accent` und `results/reveal` clampen RGB-Kanäle, `hud/tokens.accent` normalisiert anders. | Gemeinsame semantische Core-Tokens; expliziter Theme-Resolver für dekorative Akzente; keine Weltfarbe für Warnungsbedeutung. |
| M06 | Solo und Co-op wirken wie unterschiedliche Produktgenerationen. | S: `coop/hud.lua` Textzeilen/Anker gegen Solo-Widgets; ältere Ergebnisfolge und Co-op-Moduswahl verwenden andere Chromes. | Gemeinsame Tokens, Copy und Datenableitungen; eigene Layouts pro Viewport erhalten. Kein Solo-Layout einfach halbieren. |
| M07 | Accessiblity-Optionen gelten nicht durchgängig für die GUI-Atmosphäre. | S: Credits berücksichtigt reduzierte Blitze/Helligkeit direkt; Intro/Title/Main-Menu-/Setup-Animationen fragen diese Preferences nicht gleichartig ab. `view`-Fokusfarben können durch eigene `panels.update`-Farben überschrieben werden. | Gemeinsame Motion-/Kontrast-Policy durch vorhandene Preferences speisen; alle UI-Atmosphären anschließen. Keine pauschale Aussage über gemessene Blitzfrequenzen. |
| M08 | Wetter wurde unter die Timer ergänzt, aber Layoutvertrag/Scrim umfassen es nicht. | S: `w_weather`: y −134/−153; `layout.extent.TR` endet bei −116, `scrim_box.TR` bei −114. | Wetter in echte Gruppenmaße und Kontrasthinterlegung aufnehmen; Tests müssen tatsächliche Widgetgrenzen bei HUD 90–120 % abdecken. |
| M09 | Localization ist noch keine belastbare Fähigkeit. | S: harte englische Copy, Zeichenumbruch in vielen Widgets, begrenzte `.font`-Glyphen; ä/ö/ü/ß stehen nicht in den definierten Zeichenlisten. | Texte zunächst an Screen-/Model-Copygrenzen bündeln; vor echter Übersetzung Glyphen, Messung, Umbruch und Fallback festlegen. Keine ungefragte Übersetzungsplattform. |
| M10 | Der Testrechner wird mit einem Tastatur-Systemgerät als unbekanntem Gamepad gemeldet. Das erzeugt lange technische Fußzeilentexte. | V/L: Engine meldet „Framework Laptop 16 Keyboard Module - ISO System Control“; `input_router` setzt `controller_error`; `widgets.help` zeigt den vollständigen Namen. | Für Spieler knapper Hinweis mit Detailansicht; Klassifikation/Filter nur nach Prüfung in der vorhandenen Geräteverwaltung. Echte unbekannte Controller weiterhin verständlich melden. |
| M11 | Settings suggeriert, alle Änderungen wirkten sofort. Display-Modus braucht Neustart, Assists gelten ab nächstem Rennen. | S/V: `settings/screen` globale Zeile „Changes apply instantly“, abweichende Erklärung in Schema/Detailpanel. | Je Zeile `Sofort`, `Nächstes Rennen`, `Neustart` anzeigen; globale Copy entsprechend abschwächen. Bestehenden Neustartdialog erhalten. |
| M12 | Kleine Texte und weiche Hintergründe haben noch keinen belegten Kontrast über alle Wetterlagen. | S/V: Nebenlabels oft 13–16 Canvas-Einheiten, Wetter noch kleiner (H05); HUD-Scrim mit etwa 17 % Abdunklung im Kernbereich. Regen-/Schneebilder geprüft, vollständige Skalen-/Blitzmatrix offen. | Lokale, kontraststabile Hinterlegung und Mindestgrößen; Aufnahmen in hell/dunkel/Regen/Schnee/Gewitter bei 90/100/120 %. Kein pauschaler Kontrast-Fail ohne Messung. |
| M13 | Reconnect-Back verwirft den Rennkontext unmittelbar, während Pause dieselbe Main-Menu-Aktion absichert. | S: `input_router.lua` RECONNECT-Zweig sendet bei Back direkt `main_menu`. | Vorhandenen sicheren Rennabbruch-/Dialogvertrag wiederverwenden; Gerätewiederherstellung weiter unmittelbar ermöglichen. |

### Low

| ID | Befund | Empfehlung |
|---|---|---|
| L01 | HUD-Timer zeigen Hundertstel, Results Millisekunden; Wortwahl `BOOST READY` versus `AMPLIFY READY` variiert. | Präzision pro Kontext erklären; gemeinsame Begriffsliste aus vorhandener Weltkonfiguration. Kein neuer Messwert. |
| L02 | Gleiche Difficulty-Information wird in Liste, Detailkarte, Kontext und separater „Selected“-Zusammenfassung wiederholt. | Ein zentraler Wertblock, kleine Tierübersicht, ein CTA; Fans/Skill als sekundäre Erklärung. |
| L03 | Primary/Back/Assists stehen je Screen an verschiedenen Stellen; Help-Copy wechselt zwischen „Select“, „Confirm“, „Move“. | Gemeinsame Aktionszone mit konkreten Verben; Hilfen folgen der tatsächlichen Aktion. |
| L04 | Maus-Hover ist nicht als einheitliche Interaktion implementiert; Navigation reagiert vorwiegend auf Klick/Key. Settings-Slider werden schrittweise per Zeile/Pfeil geändert. | Hover optisch und ohne Auswahländerung ergänzen; Slider-Drag nur als optionale spätere Verbesserung mit gleichwertiger Tastaturbedienung. |
| L05 | Hauptmenü-Beenden schließt direkt, während destruktive Pausenaktionen absichern. | Direkten Menü-Exit beibehalten, solange keine ungesicherten Nutzerdaten vorliegen. Diese Unterschiede sind sinnvoll; keine zusätzliche Pflichtbestätigung einführen. |

## 5. Aktueller Menüfluss

```mermaid
flowchart TD
    Boot[BOOT] --> Intro["INTRO: einmalig / Replay"]
    Boot --> Title[TITLE]
    Intro --> Title
    Title --> Main[MAIN MENU]
    Main -->|SOLO| World["TRACK_SELECT: WORLD"]
    World -->|SELECT WORLD| Track["TRACK_SELECT: TRACK"]
    Track -->|RACE SETUP| Difficulty["DIFFICULTY + START"]
    Difficulty --> Assists[DRIVING ASSISTS]
    Assists --> Difficulty
    Difficulty -->|START RACE| Load[RACE LOADING]
    Load --> Reveal["RACE INTRO: auto nach 1,2 s / Skip"]
    Reveal --> Countdown[COUNTDOWN]
    Countdown --> Race[RACE]
    Race --> Pause[PAUSE]
    Pause --> Help[CONTROLS]
    Help --> Pause
    Pause --> Settings[SETTINGS]
    Settings -->|aus Pause| Pause
    Settings --> Assists
    Pause -->|RESUME| Race
    Pause -->|Dialog| Track
    Pause -->|Dialog| Main
    Pause -->|RETRY + Dialog| Race
    Race --> Finish["RACE FINISH: 1,9 s"]
    Finish --> Live["RESULTS: LIVE STANDINGS"]
    Live -->|klassifiziert und committed| Results["SOLO: RESULTS"]
    Results --> Perf[PERFORMANCE]
    Perf --> Next["WHAT'S NEXT"]
    Next -->|NEXT TRACK| Difficulty
    Next -->|RETRY| Race
    Next -->|TRACK SELECT| Track
    Next -->|MAIN MENU| Main
    Main --> Lobby[COOP LOBBY]
    Lobby --> Modes[COOP SELECT]
    Modes -->|SINGLE RACE| World
    Modes -->|NEW TOUR| Difficulty
    Modes -->|RESUME TOUR| Load
    Live -->|Co-op| CoopPages["STANDINGS / PERFORMANCE / REWARDS / ACTIONS"]
    CoopPages -->|NEXT TOUR LEG| Load
    CoopPages --> Track
    CoopPages --> Main
    Main --> Settings
    Main --> Credits[CREDITS + LICENSE READER]
    Main --> Quit[QUIT]
    Race --> Reconnect[RECONNECT]
    Reconnect -->|Gerät ersetzt und bestätigt| Race
```

Das Diagramm fasst Rückwege zusammen. Details, etwa Reconnect zurück in den vorigen Pausen-Unterbildschirm und Credits zurück zum Aufrufer, stehen im Inventar. Co-op-Tour ist vorhanden; ein allgemeines Solo-Championship-Menü ist es nicht.

## 6. Vorgeschlagener Menüfluss

```mermaid
flowchart TD
    Title[TITLE] --> Main[MAIN MENU]
    Main -->|SOLO| Tracks["TRACK SELECT: aktueller Weltkontext"]
    Tracks -->|CHANGE WORLD| Worlds[WORLD SELECT]
    Worlds --> Tracks
    Tracks --> Setup["CHOOSE YOUR SET: DIFFICULTY + START"]
    Setup -->|Links/Rechts oder Klick| Setup
    Setup --> Assists[DRIVING ASSISTS]
    Assists --> Setup
    Setup -->|Enter / A / Start-Button| Load["LOADING → REVEAL → COUNTDOWN"]
    Load --> Race[RACE]
    Race --> Pause[PAUSE]
    Pause --> Settings[SETTINGS]
    Settings --> Pause
    Pause --> Controls[CONTROLS]
    Controls --> Pause
    Pause --> Race
    Race --> Final["FINISH → KLASSIFIKATION → COMMIT"]
    Final --> Hub["RESULTS + permanente Aktionen"]
    Hub -->|RACE AGAIN| Race
    Hub -->|CHANGE DIFFICULTY| Setup
    Hub -->|CHANGE TRACK| Tracks
    Hub -->|NEXT TRACK| Setup
    Hub -->|DETAILS| Details[PERFORMANCE / STANDINGS]
    Details --> Hub
    Hub -->|MAIN MENU| Main
    Main --> Lobby[COOP LOBBY]
    Lobby --> Modes[COOP SELECT]
    Modes -->|SINGLE RACE| Tracks
    Modes -->|NEW TOUR| Setup
    Modes -->|RESUME TOUR| Load
    Final -->|Co-op| Team["TEAM RESULTS: gleicher Rahmen, Tourregeln"]
    Team -->|NEXT TOUR LEG| Load
    Main --> Settings
    Main --> Credits[CREDITS]
    Main --> Quit[QUIT]
```

**Begründung:** Häufige Aktionen werden direkt, seltene Details bleiben erreichbar. Keine neue Solo-Modus-, Fahrer- oder Kartpflichtseite verlängert den vorhandenen Rennstart. Bei späteren Welten bleibt die Weltauswahl verfügbar; eine dynamisch aus dem Katalog befüllte Weltleiste skaliert weiter, ohne zehn leere Karten oder festgelegte DLC-Genres zu erfinden.

### 6.1 Eingabezählung vorher/nachher

Zähleinheit: ein gezielter Tastendruck/D-Pad-Schritt oder ein Klick. Gedrückthalten, Mausbewegung, Ladezeit und automatisch ablaufender Countdown zählen nicht als Aktion. Ausgangspunkt ist jeweils der angegebene, fertig eingeblendete Screen ohne gehaltene Eingaben. Die Ist-Zahlen sind aus Fokus- und Flow-Code berechnet; sie sind keine gemessenen Nutzerzeiten. Results-Zahlen gelten **nach** Klassifikation und abgeschlossener Reveal-Phase. Werden Reveals übersprungen, kommt je übersprungener Seite eine zusätzliche Bestätigung plus bestehende Guard-Zeit hinzu.

| Aufgabe / Ausgangslage | Heute Tastatur / Controller | Ziel Tastatur / Controller | Heute Maus → Ziel |
|---|---:|---:|---|
| Main Menu, SOLO fokussiert, empfohlener Track, Headliner bereits gespeichert → Startauftrag | **7**: Solo, World, Track, 3×Down, Confirm | **3**: Solo, Track, Enter/A | 4 Klicks → 3 Klicks |
| Vom Difficulty-Screen mit Headliner-Fokus unverändert starten | **4**: 3×Down, Confirm | **1**: Enter/A | 1 → 1 Klick |
| Dort nur Opening Act auswählen, ohne Rennstart | **2**: Up, Confirm | **1**: Left | 1 → 1 Klick |
| Dort Opening Act wählen und starten | **7**: Up, Confirm, 4×Down, Confirm | **2**: Left, Enter/A | 2 → 2 Klicks |
| Dort Warm-Up wählen und starten | **7**: 2×Up, Confirm, 3×Up über Wrap, Confirm | **3**: 2×Left, Enter/A | 2 → 2 Klicks |
| Dort Legendary Set wählen und starten | **5**: 2×Down, Confirm, Down, Confirm | **3**: 2×Right, Enter/A | 2 → 2 Klicks |
| Track-Stufe, Nachbartrack verfügbar → dessen Rennen mit gespeicherter Schwierigkeit starten | **6** ab Headliner: Right, Confirm, 3×Down, Confirm | **3**: Right, Confirm, Enter/A | 3 → 3 Klicks |
| Finale RESULTS-Seite 1 → Retry; NEXT TRACK vorhanden / nicht vorhanden | **4 / 3**: 2×Continue, ggf. Down, Confirm | **1**: Default RACE AGAIN, Enter/A | 3 → 1 Klick |
| Finale RESULTS-Seite 1 → andere Schwierigkeit auf derselben Strecke; Opening Act statt Headliner | **9**: Back → Track-Stufe, Confirm → Setup, dann 7 Difficulty-Aktionen | **4**: Results-Right → Change Difficulty, Confirm, Left, Confirm | 6 → 3 Klicks, ausschließlich Maus |
| Finale RESULTS-Seite 1 → Main Menu | **4** über Left-Wrap auf letzter Seite; linear Down wären 5/6 | **2**: Left-Wrap auf Main Menu, Confirm | 3 → 1 Klick |
| Rennen → Pause → Main Menu mit sicherem No-Default | **5**: Pause, Up-Wrap, Confirm, Down, Confirm | **5**, bewusst gleich | Pause-Taste + 2 Klicks → gleich |
| Rennen → Settings aus frischem Pausemenü | **4**: Pause, 2×Up-Wrap, Confirm; nur Down wären 6 | **3**: Pause, Down, Confirm | Pause + 1 Klick → gleich |

Die vorgeschlagene Ergebnis-Aktionsreihenfolge ist `RACE AGAIN, CHANGE DIFFICULTY, CHANGE TRACK, NEXT TRACK (falls verfügbar), DETAILS, MAIN MENU`; der Fokus beginnt auf Race Again, die äußere Aktionsnavigation darf wrappen. Die Schwierigkeit selbst stoppt dagegen an den Enden. Für Pause wird `RESUME, SETTINGS, RETRY, TRACK SELECT, CONTROLS, MAIN MENU` vorgeschlagen. Die Tabelle berücksichtigt bewusst schon heute vorhandene Wrap-Abkürzungen und vergleicht nicht nur die langsamste Bedienung. Diese Ausgangszustände werden später als feste Automations-Fixtures verwendet.

Für reine „andere Strecke auswählen“-Aufgaben ist ab Track-Stufe heute wie künftig ein Left/Right-Schritt ausreichend. Der Gewinn entsteht beim Erreichen dieser Stufe und beim anschließenden Start. Locked-Tracks bleiben auswählbar zur Erklärung, aber nicht startbar.

Co-op wird getrennt gemessen: zwei Gerätebeitritte, zwei Ready-Aktionen und ein anschließendes Continue sind beabsichtigte Besitz-/Bereitschaftsschritte. Ein frischer Co-op-Single-Race-Pfad enthält heute zusätzlich World/Track/Setup. Nur der obligatorische World-Schritt und die Difficulty-Fokuswege entfallen; Beitritt und Ready werden nicht wegoptimiert. Tours behalten beim Start fixierte Schwierigkeit und Assists.

## 7. Visual Design Direction — „Music in Motion“

### 7.1 Gestaltungsprinzip

Die globale Marke verbindet eine klare Rennsport-Hierarchie mit Konzertenergie: große Zahlen, kurze Aktionsverben, wenige gerichtete Linien, ausgewählte Equalizer-/Wellenmotive und viel ruhige Fläche. Die vorhandenen Lato-Fonts, das Riff-Racers-Logo und die cyan-/magenta-/orangefarbene Markenwelt passen dazu. Keine globale Stahlplatte, Niete, Totenkopf-, Fraktur- oder Flammendekoration.

Der derzeitige Core ist bereits deutlich genre-neutraler als die Metal-Spielwelt. Das Redesign sollte ihn disziplinieren: ein dominanter Akzent pro Fläche, weniger konkurrierende Rahmen und geringere Informationsdichte. Die fünf zukünftigen Hauptwelten und späteren DLC-Welten erhalten dieselben interaktiven Komponenten. Country/Pop sind hier keine beschlossenen Weltdefinitionen.

**Bildhierarchie:** Spieleraktion zuerst; Track-/Fahreridentität zweitens; Fans und Progress drittens; Dekoration zuletzt. Metal-Vorschauen bleiben als Metal-Inhalte sichtbar, ohne die globale Navigation zu färben.

### 7.2 Vorgeschlagene semantische Farben

Diese Werte sind **P**, keine Änderung am aktuellen Build. Tokens werden nach Funktion benannt, nicht nach Weltgenre.

| Token | Vorschlag | Verwendung |
|---|---|---|
| `surface.base` | `#0C1222` | Globaler dunkler Hintergrund |
| `surface.panel` | `#18243A` | Leseflächen, Dialoge, HUD-Kontrastfläche |
| `surface.raised` | `#24344D` | Hover-/Fokusnahe Fläche |
| `text.primary` | `#F5F7FF` | Haupttext und Zahlen |
| `text.secondary` | `#B8C6DD` | Beschreibungen und Metaangaben |
| `text.disabled` | `#7D8AA3` | Inaktive Beschriftung mit zusätzlichem Disabled-Zeichen |
| `action.primary` | `#5DE4FF` | Hauptaktion; dunkle Schrift `#0C1222` auf gefülltem Button |
| `accent.secondary` | `#FF70CB` | Seltene Markendetails, keine Warnungsbedeutung |
| `focus.ring` | `#FFD166` | Sichtbare Kontur plus geometrischer Fokusmarker |
| `state.success` | `#7DE2A7` | Positive Zustände mit Icon/Text |
| `state.warning` | `#FFD166` | Warnung plus Symbol/Bezeichnung |
| `state.danger` | `#FF8B91` | Fehler/destruktiv plus Text |
| `theme.accent` | Resolver/Fallback auf Core-Cyan | Nur Dekoration, Weltchip, Vorschaukante |

Normaler Text soll mindestens **4,5:1**, große Display-Schrift mindestens **3:1**, relevante Fokus-/Kontrollkanten mindestens **3:1** gegen angrenzende Flächen erreichen. Das sind aus den [W3C-Textkontrastregeln](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) und [Nicht-Text-Kontrastregeln](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html) übernommene Produktziele. Die Palette wird im technischen Plan rechnerisch auf opaken Flächen geprüft; transparente Flächen brauchen zusätzlich Messungen ihrer tatsächlich zusammengesetzten Darstellung.

Weiße Schrift auf hellem Cyan vermeiden. Farbe allein erklärt weder gewählte Schwierigkeit noch Locked-/Error-/Ready-Zustand. Ausgewählt = gefüllter Marker + `SELECTED`; Fokus = Kontur + Cursor; Hover = leichte Flächenänderung.

Rechnerische Stichprobe der vorgeschlagenen **opaken** sRGB-Paare: Primary-Text auf Base **17,45:1**, auf Panel **14,52:1**, Secondary-Text auf Panel **8,99:1**, dunkler Text auf Primary-Cyan **12,45:1**, Focus-Gold gegen Raised **8,70:1**. Das ist ein Palettencheck, kein Nachweis für halbtransparente Laufzeitflächen.

### 7.3 Typografie

| Rolle | Vorhandene Basis | Zielgröße auf 1280×720 | Regel |
|---|---|---:|---|
| Hero / Titel | `Lato-BlackItalic`, Font `display` | 56–64 | Maximal eine dominierende Überschrift pro Screen |
| Screen-Titel / ausgewählte Difficulty | `display` | 40–48 | Längste Namen messen, höchstens zwei sinnvolle Zeilen |
| Primary Button | Lato Bold oder vorhandenes Display für große CTAs | 24–28 | Kurzes Verb; keine vollständigen Erklärungssätze |
| Card-Titel | Lato Bold | 22–26 | Nicht jede Zeile kursiv und in Versalien |
| Hauptinformationen | `Lato-Bold`, Font `label` | 22–24 | Racer/Laps, Settings-Wert, Trackname |
| Beschreibung | `label` | 20–22 | Satzschreibung, gut lesbare Zeilenlänge |
| Sekundäre Metadaten | `label` | 18 | Kein erforderlicher Schritt nur in 13/14-Punkt-Text |
| HUD Position / Speed | vorhandenes `display` | je Cluster ca. 56–80 | Numerische Hierarchie, Outlines/Scrim |
| Timer | vorhandenes `display`, feste Spalten | 28–36 Hauptwert | Dezimalpunkt bleibt stehen; vorhandene Timerlogik wiederverwenden |

Keine neue Schrift ist für die erste Umsetzung notwendig. Fontdateien sind lizenzregistriert; Glyphenliste erst bei tatsächlichem Bedarf erweitern und Cache-/Texturkosten messen. Echte tabellarische Ziffern nicht ungeprüft versprechen: Das aktuelle HUD fixiert den Dezimalpunkt bereits durch getrennte Nodes.

### 7.4 Abstände und Flächen

8er-Abstandsraster mit 4er-Feinkorrekturen; Basis-Safe-Area 48–56 Canvas-Einheiten; 48–56 hohe Hauptaktionen; mindestens 12 Abstand zwischen gleichrangigen Aktionen. Diese Werte werden als Vorschläge in Tokens zentralisiert, während bestehende Layouts schrittweise migrieren.

Ein Hauptbereich, ein sekundärer Kontextbereich und eine feste Aktionszone genügen für Setup. Weltbilder erhalten eine feste Bildfläche; dekorative Hintergründe dürfen volle Fensterbreite nutzen. Vier unterschiedliche Neonrahmen sollen nicht gleichzeitig um dieselbe Handlung konkurrieren.

### 7.5 Komponenten und vorhandene Wiederverwendung

| Komponente | Vorhandene Grundlage | Geplante Ausprägung |
|---|---|---|
| Primary Button | `view.button`, `setup/skin.button`, `chrome.primary` | Ein semantischer Primary-Stil, sichtbarer Fokus, Disabled erklärt |
| Secondary / Navigation Button | dieselben APIs | Stabile Back-/Secondary-Platzierung, gleicher Hit-/Command-Vertrag |
| Icon Button | `common/icons`, `glyphs`, Button-/Hit-Helfer | Nur für klare Nebenaktionen; sichtbare Beschriftung/Hilfe; keine Icon-only-Pflichtaktion |
| Selection Card | `setup/skin.card`, `widgets.card`, Button-Extras | Fokus und Auswahl unabhängig erkennbar; gemeinsamer Rahmen |
| Difficulty Card | `difficulty/cards` + `model` | Kompakte fünfteilige Auswahl; kein zweiter committed/preview-Zustand |
| Track Card | `track_select/track`, `rail`, `model` | Vorschau, Name, Lock/Best-Finish, kurze Intensitätserklärung |
| Driver Card | Co-op-Identitätskarte und Portrait-Atlas | Vorhandenes Muster für feste Spieler; interaktive Solo-Auswahl wäre neu und separat |
| Dialog | `common/dialog`, `settings/dialogs` | Gleiche Darstellung, safe Default und Fokus-Rückgabe; bestehende Reducer weiterverwenden |
| Tooltip / Kontexthilfe | `settings/detail`, Beschreibungen im Setup | Erst sichtbare Kontextzeile bei Fokus/Selektion; kein Hover-only-Informationssystem |
| Settings Row | `settings/widgets` | Gemeinsame Label-/Wertspalten und Gültigkeitszeitpunkt |
| Slider | Settings-Balken und `common/slider` | Zunächst ein Erscheinungsbild bei vorhandenen diskreten Schritten; Drag optional |
| Toggle | `common/controls.toggle` | Text ON/OFF und Form statt reiner Farbe |
| Tabs | `settings/sections` | Deutlicher aktiver Tab, Left/Right/Shoulder-Kontrakt im jeweiligen Kontext |
| HUD Panel | `hud/ui`, Ankergruppen, Scrims | Gemeinsame Kontrast-/Typoregeln mit getrennten Solo-/Co-op-Geometrien |
| Result Panel | `results/hero`, `panels`, `field`, `performance` | Detailmodule behalten, Aktionsrahmen vereinheitlichen |
| Notification | vorhandene lokale Error-/Statuszeilen und HUD-Callout-Queue | Zunächst gemeinsame Darstellung; lokale Zuständigkeiten erhalten. Kein globaler Eventbus nur für Toasts |

## 8. Difficulty Selection — verbindlicher Entwurf

### 8.1 Vertrag und Datenautorität

| ID | Anzeige | Fahrer gesamt | Runden |
|---|---|---:|---:|
| `warm_up` | Warm-Up | **12** | **3** |
| `opening_act` | Opening Act | **12** | **5** |
| `headliner` | Headliner | **12** | **7** |
| `encore` | Encore | **12** | **9** |
| `legendary_set` | Legendary Set | **12** | **11** |

Autorität bleibt [difficulties.json](../game/content/foundation/difficulties.json), generierte Laufzeitdaten bleiben `game/content/foundation/difficulties.lua`. `core/race/difficulty.lua` berechnet Gesamtfeld und Race-Track-View. Alle fünf registrierten Tracks haben aktuell zwölf Spawns und Kapazität zwölf. Die Auswertung aller 25 Track-/Tier-Kombinationen ergibt die obige Tabelle; Co-op verwendet zwei Menschen plus zehn KI, Solo einen Menschen plus elf KI.

AI-Skill, Konsistenz, Aggression, Fehler, Pace/Rubber-Band, Rewards und Assists werden vom Screen weder neu berechnet noch überschrieben. „12 RACERS“ meint Gesamtfeld, nicht zwölf KI. Der vorhandene generische Kapazitätsschutz bleibt erhalten; ein später registrierter Track mit weniger als zwölf Plätzen muss bei der Content-Abnahme scheitern und darf nicht durch eine UI-Anzeige kaschiert werden.

### 8.2 Aufbau

```text
  RACE SETUP                           [Track / World context]
  CHOOSE YOUR SET

  [ WARM-UP ] [ OPENING ACT ] [ HEADLINER ✓ ] [ ENCORE ] [ LEGENDARY SET ]

                  HEADLINER
               12 RACERS  •  7 LAPS
          The intended Riff Racers experience.
                 FANS ×1.25

  [Driving Assists: Recovery ON · Guidance ON]       [Track preview]

  [BACK]                                 [       START RACE       ]
  ← → Change difficulty       Enter / A Start       Esc / B Back
```

Die fünf Tiers sind gleichzeitig sichtbar. Geometrie auf 1280×720: ca. 52–56 Rand; fünf etwa 224 Einheiten breite Auswahlflächen mit 12 Abstand; Auswahlband oberhalb des zentralen Werteblocks; CTA in einer unveränderlichen unteren Aktionszone um y 112; Hilfe unterhalb. Finale Maße müssen anhand echter Textmetriken geprüft werden, besonders `LEGENDARY SET`.

Der Startbutton bleibt sichtbar, wenn Difficulty, Assists oder Back fokussiert sind. Im 4:3-Fenster kann die zusätzliche vertikale FIT-Fläche für Abstand genutzt werden; die Auswahl/CTA-Logik bleibt identisch. Kein horizontales Abschneiden der Tiernamen, kein Scrollcontainer. Bei kompakten Fenstern zuerst Beschreibung/Preview verkleinern oder umstellen, niemals den Start wegschieben oder die erforderlichen Angaben unter die Lesbarkeitsgrenze schrumpfen.

### 8.3 Eingabe- und Fokusvertrag

| Eingabe / Kontext | Wirkung |
|---|---|
| Screen öffnen | Gespeicherte gültige Difficulty aktiv; sonst vorhandener Fallback Headliner. Fokus auf dem Auswahlbereich der aktiven Stufe. |
| Left/Right, A/D, D-Pad oder Stick horizontal im Auswahlbereich | Aktive Difficulty sofort wechseln; Name, Runden, Fahrerzahl, Fans und Beschreibung atomar aktualisieren. An Enden stoppen; kein unerwarteter Wrap in dieser Auswahl. |
| Enter / südlicher Face-Button im Auswahlbereich | Aktive Difficulty über bestehenden `launch_race`-Pfad starten. **Kein vorheriges SELECT-Confirm.** |
| Maus klickt Tier | Diese Difficulty sofort aktiv. Kein Rennstart durch den Tierklick. |
| Maus hovert Tier | Nur Hover; keine Änderung von Difficulty oder Save. |
| Maus klickt START RACE | Aktive Difficulty starten; leere Fläche löst nichts aus. |
| Down aus Auswahlbereich | Direkt zum Startbutton; nicht erst durch andere Tiers. Up bringt zur aktiven Difficulty zurück. |
| Secondary-Zone | Assists und Back über eine kurze, explizite Fokusverbindung erreichbar; Enter aktiviert die fokussierte Nebenaktion. Kein globales Enter startet versehentlich von Assists/Back. |
| Esc / östlicher Face-Button | Zur vorhandenen Track-Stufe bzw. zur Co-op-Tourwahl zurück. Kein Bestätigungsdialog. |
| Assists → Back | Gewählte Difficulty und sinnvoller Fokus bleiben erhalten. |
| Gehaltene Richtung über Screenwechsel | Neutralstellung vor Folgeaktion verlangen; vorhandenes `navigation.clear`-/Release-Gate erhalten. |

Die Hilfen wechseln passend zum Fokus: `Enter/A Start` im Auswahl-/Startbereich; `Enter/A Open Assists` im Assists-Bereich. Controller-Prompts werden bis zu einer echten Familienerkennung positionsbasiert erklärt; „A/B“ bezeichnet die bestehende südliche/östliche Zuordnung und darf keine fälschlich erkannte Gerätefamilie behaupten.

Visueller Ist-Beleg zur Doppelzuständigkeit: [Opening Act im Detail, Headliner weiterhin ausgewählt](ui-ux-audit/evidence/difficulty-preview.png). Weitere echte Aufnahmegrößen: [1024×768](ui-ux-audit/evidence/difficulty-1024x768.png) und [2560×1080](ui-ux-audit/evidence/difficulty-2560x1080.png). Diese Bilder zeigen den aktuellen Stand, keine implementierte neue Difficulty-Auswahl.

### 8.4 Auswahl und Speicherung

Das Projekt speichert Difficulty bereits heute bei expliziter Auswahl mit `save_settings`. Dies ist keine neu einzuführende Präferenz. Empfohlen wird, diese Nutzererwartung zu erhalten: **bewusster Left/Right-Wechsel oder Tierklick ist die Auswahl**, reine Fokuswiederherstellung und Hover sind es nicht. `state.settings.difficulty` ist danach der einzige aktive Wert; kein zweiter dauerhaft gespeicherter Preview-/Draft-Wert.

Zum Start wird weiterhin über `race_options.refresh` ein Launch-Snapshot erzeugt. Save-Fehler lassen die Auswahl für diese Sitzung wirksam und erzeugen eine verständliche Meldung; sie verändern weder Fahrerzahl noch AI. Dauerhaftes Speichern bleibt Aufgabe des bestehenden Preferences-/Profile-Adapters. Während der Auswahl keine direkte `sys.save`-Kopie einführen. Falls Key-Repeat messbar unnötige Schreiblast verursacht, kann der vorhandene Save-Auftrag nach Freigabe/kurzer Ruhephase zusammengefasst werden; das braucht einen Flush beim Start/Back und einen eigenen Test.

Eine laufende Co-op-Tour hat ihren eigenen eingefrorenen Snapshot. „Change Difficulty“ darf dort die Tour nicht heimlich ändern. Neuer Tourstart übernimmt die Auswahl; Resume/Next Leg behält die bereits gespeicherten Regeln. Ein laufendes Solo-Rennen erhält ebenfalls keine nachträgliche Änderung seines Launch-Snapshots.

### 8.5 Warum kein weiterer Startscreen?

Difficulty und Start sind heute bereits zusammengelegt. Ein zusätzliches „Ready?“ würde die Hauptbaustelle verschlimmern. Die vorgesehene Arbeit ist eine Änderung des Auswahl-/Fokusmodells und eine Entlastung des Layouts innerhalb des bestehenden `DIFFICULTY`-Zustands. Ein sofortiger Start direkt aus Track Select bleibt vorerst optionaler späterer Shortcut, weil er Difficulty/Assists weniger sichtbar machen würde.

## 9. In-Race HUD

### 9.1 Bestand und Priorität

| Information | Tatsächliche Quelle / Darstellung | Zielpriorität |
|---|---|---|
| Position / Feldgröße | `race.drivers`, `w_position`; oben links | Permanent, höchste Priorität |
| Runde / Gesamtzahl / Final Lap | Race-Track-View, `w_position` | Permanent; Final zusätzlich als kurzer Callout |
| Gesamtrennzeit | `race.elapsed` bzw. Finishzeit, `w_times` | Permanent, kompakt oben rechts |
| Aktuelle/Beste Runde | `w_times`, gespeicherter Bestwert mit Session-Snapshot | Sekundär permanent im normalen HUD; visuell zurückhaltend |
| Speed / Off Track | Kartdaten, `w_speed` | Permanent; Off Track situationsabhängig |
| Groove / Amplify / Boost / Drift / Riff / Style | Session-/Kart-/Scoring-Daten, `w_groove` | Meter permanent, Aktiv-/Ready-Hinweise temporär; existierende Ability unverändert |
| Nachbarfahrer / geschätzte Lücke | `w_rivals`, abgeleitete Distanz/Zeit | Sekundär; bei engem Duell betonen. `~` behalten, keine exakten Splits erfinden |
| Countdown / Startlights / GO | `w_start`, Race-Phase | Nur Rennstart; Countdown verdeckt keine nötige Aktion |
| Wetter | `w_weather`, `present.weather` | Kleines Statussymbol + Text, bei Wechsel kurz hervorheben |
| Straßenzustand | Wet/Snow/Packed/Slush-Schwellen in `present` | Nur wenn relevant; unterhalb Wetter, kontraststabil |
| Falsche Richtung / Recovery / Stuck | `triggers` + `callouts` | Situationsabhängig, hoher Rang; keine Werbe-/Scoreanimation darüber |
| Track-Sektion / Checkpoint | Info-Lane | Kurz, nachgeordnet; Checkpoint nur mit Guidance-Assist |
| Richtung/Entfernung | `w_guidance`, nächstes Gate/Route | Nur wenn Assist aktiv; näher an obere/untere Randzone prüfen, damit Apex/Kart frei bleiben |
| Finish/Trophäe/Bestwert | `w_finish`, vorhandener Campaign-Verdict | Exklusiv am Finish; kein doppelter großer Slam beim Ergebniswechsel |
| Minimap | Nicht implementiert | Kein Pflichtteil dieses Redesigns; gesonderter Umfang bei tatsächlichem Navigationsbedarf |
| Pitstop | Fahrbare Pitlane-Infrastruktur, keine Service-/Stopp-Mechanik | Kein Service-UI erfinden; spätere Mechanik separat definieren |
| Debugdaten | F1, `w_debug`, `graphics_panel` | Nur Development-Diagnostik; nicht Teil der Spielerhierarchie |

### 9.2 Verbesserungsstrategie

Die vorhandenen sieben Ankergruppen `TL/TR/BL/BR/TC/BC/C`, der Pure-Model-Ansatz und die priorisierte Callout-Queue bleiben erhalten. Position/Lap und Tempo/Groove bilden die primären Eckcluster. Timer werden sekundär gewichtet. Die zentrale Sichtachse soll während regulärer Fahrt möglichst frei bleiben; die aktuelle Guidance sitzt rund 282 Einheiten über dem unteren Safe-Anker und damit nahe der Bildmitte. Eine Verschiebung muss gegen echte Kurven-/Sprungsituationen getestet werden.

Das HUD besitzt Outlines, teilweise Schatten und drei geschichtete Scrim-Rechtecke. Diese sind sinnvoll, liefern bei geringer Opazität aber keinen automatisch garantierten Textkontrast über Schnee oder Blitzen. Zuerst kleine, stabile Panel-/Scrim-Flächen hinter Informationsgruppen verbessern; kein großer opaker Balken über dem Horizont. Critical-Copy wird nicht mit Weltakzent eingefärbt.

Die neuere Wetteranzeige ist in der tatsächlichen Widgetgeometrie größer als ihr Layoutvertrag. Vor einer visuellen Migration müssen `extent.TR`, `scrim_box.TR`, Skalierung und die Kollisionsprüfungen zur Darstellung passen. Vorhandene Geometrietests allein beweisen hier keine korrekte Darstellung.

Für Co-op: pro obere/untere Hälfte ein kompakter Ankerraum mit Position/Lap, Speed und Groove; separate Spielerfarben für Identität; Wetter optional gemeinsam am Split-Rand, wenn beide Spieler dieselben Bedingungen teilen. Keine unnötige doppelte lange Wettercopy. Zeiten/Callouts pro Spieler nach Datenlage, nicht durch halbiertes Solo-HUD erzwingen. Der spiegelverkehrte Guidance-Text wird vor dieser Migration isoliert korrigiert.

### 9.3 Wetter- und Lesbarkeitsmatrix

Für jeden visuellen HUD-Abnahmelauf mindestens: Tageslicht/Iron Chorus, dunkle Cathedral-Umgebung, roter Razorline-Akzent, Schnee/Frostfire und Gewitter/Thunderforge. Zusätzlich jedes vorhandene Wetterpreset `clear`, `light_rain`, `heavy_rain`, `snow`, `heavy_snow`, `wet_road`, `snow_road`, `slush_road`, `packed_road` in geeigneten registrierten Tracks testen. Kein nicht unterstützter Zustand muss einer Welt künstlich zugewiesen werden.

Kombinieren mit HUD 90/100/120 %, Fensterformaten, aktivem Groove/Boost, Warnung und langen Fahrernamen. Screenshot-Frames müssen den hellen Gewitterblitz und hellen Schnee tatsächlich enthalten. Die vorhandenen QA-Probes schalten Wetter teils bewusst aus; deshalb Wetter für diese Fälle ausdrücklich aktivieren. Farbpaarmessung, zusammengesetzter Pixelkontrast und Blicktest in Bewegung ergänzen einander. Aktuell liegt dafür keine vollständige Abnahme vor.

Visuell geprüfte aktuelle Stichproben: [Tageslicht](ui-ux-audit/evidence/weather-clear.png), [starker Regen](ui-ux-audit/evidence/weather-rain.png), [starker Schnee](ui-ux-audit/evidence/weather-snow.png), [dunkle Cathedral-Umgebung](ui-ux-audit/evidence/weather-dark.png), [regnerische Thunderforge-Umgebung](ui-ux-audit/evidence/weather-thunderforge.png). Position/Lap/Speed bleiben durch große Schrift und Outlines erkennbar; Wetter und besonders Straßenzustand fallen gegenüber diesen Werten stark ab. Schnee-/Regenpartikel und helle Strecke zeigen zudem, weshalb kleine Texte nicht allein auf schwachen Scrims beruhen sollten. Die Thunderforge-Aufnahme belegt keinen maximal hellen Blitzframe.

## 10. Responsive Layout und Input

### 10.1 Tatsächlicher Ausgangspunkt

`game.project`: 1280×720, Fullscreen, V-Sync, feste Physics-Rate 60 Hz. Keine benutzerdefinierte Display-Profiles-Ressource oder explizite responsive `.gui`-Layouts im untersuchten UI. Größenanpassung geschieht überwiegend in Lua über `ADJUST_FIT` und `window.get_size`. Desktop-Fenstermodus ist als Preference implementiert; der Wechsel benutzt einen Engine-Neustart, nicht ein neues UI-Framework. Laut bestehendem Runtime-Vertrag bleiben Menüs/HUD scharf, wenn die 3D-Renderauflösung sinkt.

Eingaben: Tastaturpfeile/WASD; Enter/Space als Confirm-Aliase in Menüs; Esc Back; Maus-Klick; Gamepad D-Pad/Stick, südlicher Confirm und östlicher Back, Start für Pause/Resume. Die Bindings enthalten Touch-Multi auf Click, aber das beweist keine abgenommene Mobile-/Touch-Oberfläche. Kein Mobile-Scope wird daraus abgeleitet.

`common/navigation.lua` hat bereits gerätebezogenen Repeat, Schwelle 0,55, Initialverzögerung 0,32 s, Repeat 0,10 s und Neutral-/Release-Gates. `core/input/devices.lua` und der Router regeln Slots, Pause-Owner und Reconnect. Gameplay-Remapping ändert bewusst nicht die reservierten Menü-/Pause-/Restart-Bindings.

### 10.2 Zielvertrag

- Ein sichtbarer Fokusindikator; Auswahlmarker bleibt getrennt davon erkennbar. Keine Auswahl nur per Hover.
- Vertikal zwischen Bereichen, horizontal innerhalb einer Reihe/Option; Settings darf im Wertebereich Left/Right ändern. Die Help-Zeile benennt die jeweilige Wirkung.
- Alle normalen Klickaktionen besitzen einen Tastatur-/Controllerpfad. Ein rein informativer Tracküberblick braucht keinen künstlichen Fokus, wenn dieselbe Navigation bereits existiert.
- Back geht eine verständliche Ebene zurück. Wiederholtes Back aus Setup erreicht Track → Main Menu; aus Pause-Unterseiten Pause → Resume. Results-Back ist explizit „Track Select“.
- Fokuswiederherstellung nach semantischem Schlüssel, z. B. `difficulty:headliner`, `track:iron_chorus`, `settings:audio.master`. Ungültiger Schlüssel fällt auf den sinnvollen Primary zurück.
- Mausbewegung allein wechselt nicht hektisch das Prompt-Gerät. Erst eine relevante Maus-/Tastatur-/Controlleraktion aktualisiert die Anzeige. Gerätefamilien nicht raten.
- Pause-Owner und Co-op-Join bleiben bestehen. Fremde Controller dürfen eine laufende Sitzung nicht übernehmen.
- Reconnect informiert über verlorenen Spieler und sichere Wiederaufnahme; Back zum Main Menu braucht Schutz, wenn dadurch ein Rennen verworfen würde. Heute kann Reconnect-Back direkt abbrechen; vor Umsetzung mit dem normalen Pause-Dialogpfad vereinheitlichen.

### 10.3 Auflösungsmatrix und Text

Produktziel zunächst Desktop-Landscape: **1280×720, 1920×1080, 2560×1440** als 16:9-Basis; **1920×1200** (16:10), **1024×768** (4:3), **2560×1080 und 3440×1440** als zusätzliche Formate. Das ist ein vorgeschlagener Abnahmeumfang, keine nachträgliche Behauptung bisheriger Unterstützung. 960×540/kleinere Fenster explorativ testen und eine lesbare Minimalgröße definieren; keine ungeprüfte Garantie.

Jede Konstellation mit langen Tier-/Track-/Controllerbezeichnungen, HUD 120 %, 30–50 % künstlich verlängerten Texten und unveränderlichem CTA prüfen. Für Lokalisierung zuerst nichtkritische Beschreibung umfließen, danach Kontextfläche vergrößern. Keine automatische Verkleinerung bis zur Unlesbarkeit; kritische Zahlen/Buttons bleiben in der Mindestgröße. Credits besitzt bereits einen fontmetrischen Wrapper; allgemeine Zeichenanzahl-Wrappers nicht als sprachsichere Lösung behandeln.

Safe Areas werden aus dem tatsächlichen Fenster abgeleitet. Fokus-/Buttonflächen müssen innerhalb dieses Bereichs liegen, auch bei Seitenverhältniswechsel während einer Pause, eines Dialogs oder Reconnects. Der HUD-Skalierungsfaktor braucht eigene Extent-Berechnung; bloßes Skalieren der Gruppen aktualisiert die heutigen Layout-Testrechtecke nicht automatisch.

## 11. World Theme Architecture

### 11.1 Vorhandene Daten nutzen

[worlds.json](../game/content/worlds.json) enthält registrierte Weltmetadaten, Preview, Showcase, Motif und Soundtrack. [catalog.lua](../game/content/catalog.lua) und die generierte Registry liefern Welt-/Trackzugriff. Welt-/Track-Environment liefert bereits Farben; `common/audio.lua` delegiert an einen registrierten Audioservice. `flow.showcase` verwendet jedoch aktuell fest `content.worlds[1]`, obwohl Weltwahl und Menü-Musikhook bereits einen Weltindex kennen. Das ist vor echter Mehrweltenunterstützung gezielt zu lösen.

Empfehlung: **ein kleiner reiner Lua-Resolver plus validierte Weltpräsentationsdaten**, keine Kopien vollständiger GUI-Screens und keine neue Plugin-/Theme-Engine. Der Resolver führt Core-Defaults mit einer begrenzten Liste erlaubter dekorativer Überschreibungen zusammen. Die genaue Registry-Weitergabe muss mit dem vorhandenen Generator erfolgen; generierte Registry nicht von Hand editieren.

```text
Core tokens (neu, rein) ──────────────┐
                                    ├─ resolved presentation → bestehende Screens
World registry + presentation data ─┘

unveränderlich durch Theme:
  Fokusgraph · Back/Confirm · CTA-Position · Mindestgröße · Statusbedeutung

überschreibbar:
  dekorativer Akzent · Preview/Hintergrund · Motiv · ruhige Atmosphäre · optionale UI-Cues
```

### 11.2 Datenvertrag als Vorschlag

Neue optionale `ui_theme`-ID in der Weltquelle oder eine zentrale Tabelle nach Welt-ID. Vor Einführung klären, welchen minimalen Weg der vorhandene Content-Generator unterstützt. Vorschlag für eine Datenform, **nicht vorhandener Code**:

```lua
-- Proposed data only; theme IDs for unregistered worlds are deliberately absent.
return {
    default = { accent = "core_cyan", motif = "waveform", ambience = "calm" },
    metal = { accent = "world_environment", motif = "stage", ambience = "calm" },
}
```

Ressourcen werden nur über bereits registrierte IDs referenziert. Unbekannte Theme-ID fällt auf `default` zurück. Keine Theme-Palette darf `warning`, `danger`, `selected` oder `focus` neu definieren. Der Resolver liefert Farbwerte mit freigegebenen Kontrastpaaren; das heutige bloße Anheben einzelner RGB-Kanäle ist kein Kontrastnachweis.

Weltunabhängige Screens wie Main Menu und globale Settings verwenden standardmäßig Core. Trackwahl und Race-HUD dürfen Weltkontext zeigen. Ein Main-Menu-Showcase darf später wechseln, solange sich Layout und Eingaben nicht ändern. Zunächst den existierenden Metal-Showcase unter neutralem Core-Chrome weiterverwenden; keine neuen 3D-Stages sind Voraussetzung für den UX-Fix.

### 11.3 Skalierung auf 5+5 Welten

Die Anzahl der Welten stammt aus dem Katalog, nicht aus fünf fest angelegten GUI-Buttons. Keine Dummy-Genres und keine erfundenen DLC-Locks. Vorhandene Campaign-/Content-Verfügbarkeitsregeln bleiben autoritativ; kommerzielle DLC-Berechtigungen sind hier kein vorhandenes System.

Alle Trackbilder liegen heute im gemeinsamen `previews.atlas`, das die persistente Shell referenziert. Für 50 spätere Tracks ist deshalb eine Textur-/Speicherprüfung erforderlich. Erst tatsächliche Atlasdimensionen, Kompression, Resident-Speicher und Lastwechsel messen; bei Bedarf pro Welt laden, ohne Preview-IDs oder Lifecycle-Verträge zu brechen. Nicht vorsorglich ein Streaming-Framework hinzufügen.

## 12. Animation und Feedback

Vorhanden sind zeitbasierte Motion-Helfer, gecachte prozedurale Oberflächen/Glows, Setup-Eintritt 0,28 s, Leave 0,20 s, Hauptmenü-Leave 0,23 s, Pause-Leave 0,15 s und Ergebnis-Reveals mit Skip-/Guard-Regeln. Diese Basis weiterverwenden.

| Aktion | Ziel | Regel |
|---|---|---|
| Fokuswechsel | 60–100 ms visuelles Einrasten | Eingabe wird sofort wirksam; kein Warten auf Animation |
| Difficulty-Wechsel | Wert sofort, 100–160 ms dezentes Nachführen | Runden-/Racerwert niemals zeitversetzt aus verschiedenen Stufen |
| Button bestätigen | 60–100 ms kurzer Press-/Lichtimpuls | Nur ein Command, gehaltene Taste startet nicht erneut |
| Screenwechsel | 120–200 ms | Möglichst ohne neue Input-Sperre beim Eintritt; bestehende Leave-Gates gezielt prüfen |
| Dialog | ca. 120 ms | Fokus ist sofort im Dialog, safe Default sichtbar |
| Countdown | bestehender rhythmischer Punch, reduzierte Variante | Race-Zeitbasis/Startzeitpunkt nicht verändern |
| Ergebnisse | kurzer einmaliger Finish-Moment, dann Aktionen | Details dürfen parallel zählen; keine Pflichtkette zum Retry |
| Notification | kurze Ein-/Ausblendung, Text ausreichend lange sichtbar | Wichtiger Speicher-/Gerätefehler bleibt bis zur Klärung erreichbar |

`reduced_flashing` und `reduced_brightness` müssen auch GUI-Atmosphären erreichen. Erst prüfen, ob die existierenden Optionen für eine ruhigere UI ausreichen; eine zusätzliche „Reduced Motion“-Preference wäre eine explizite spätere Erweiterung mit Schema-/Save-Abnahme. Keine versteckte neue Einstellung einführen.

UI-Audio bleibt im bestehenden `ui`-Mixbus getrennt von Musik, SFX und Ambience. `navigate`, Confirm, Back, Disabled und Reward-Cues bereits aus der Registry nutzen. Weltbezogene Cues optional, mit Fallback, kurzer Länge und gleichem semantischem Zweck. Keine Streckenmusik als Bestätigungssound starten. Visuelles Feedback muss auch mit UI-Lautstärke null verständlich sein.

Blitze nicht allein nach subjektiver Wirkung bewerten: Das [W3C-Blitzkriterium](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html) berücksichtigt Frequenz und Schwellen. Dieses Audit enthält keine gemessene Sequenzanalyse und erklärt bestehende Animationen daher nicht pauschal für sicher oder unsicher.

## 13. Technical Architecture Review

| Bereich | Behalten | Gezielte Verbesserung / Risiko |
|---|---|---|
| State/Flow | `state`, `flow`, `loader`, `results_nav`, `pause_flow` | Bestehende Befehle erweitern; keine zweite Router-/State-Machine. `flow.lua` nähert sich der Projektgrenze für kleine Module: neue Ergebnisnavigation bevorzugt in `results_nav`. |
| View-Basis | `view.button/hit/target`, Gruppen, FIT, Fontmetriken | Reinen Token-Import statt Stylingautorität im Title-HUD. Neue Fokusgraph-Hilfe klein und opt-in; alte Screens nicht gleichzeitig umstellen. |
| Präsentations-Scaffolds | `setup/flow/skin`, `chrome`, `transition` | Zunächst Tokens und Actionbar-Vertrag gemeinsam; keine riskante Sofortzusammenlegung aller Lifecycle-Funktionen. |
| Difficulty | Datenmodell, `difficulty.get/grid/track`, Launch-Snapshot | Preview/Commit-Doppelzustand in Präsentation entfernen; öffentliche Core-APIs behalten. Probes mit bisheriger Fokusnummer 6 müssen geändert werden. |
| HUD | Pure Model, Widgets, gecachte Setter, Callout-Queue | Co-op-Ableitungen wiederverwenden; Wettergeometrie korrigieren; HUD-Skalierung in Bounds-Tests einbeziehen. |
| Results | Commit einmal pro race_id, immutable Zeiten, Reveal-Module | Aktionen früher zeigen und Save-Pending in gemeinsamen Rahmen. Niemals durch UI-Klick doppelt committen. |
| Input | Navigation-Repeat, Slotbesitz, Reconnect | Gleiches Back-Verhalten, Fokusrestoration; keine Änderung der Lenk-/Triggernormalisierung als Nebenwirkung. |
| Resources | Zwei bestehende DF-Fonts, Preview-/Logo-/Co-op-Atlanten | Keine neuen Fonts/Texturen im ersten Schritt. GPU-Batching nach Material/Font/Clipping/Additiv messen; verschiedene Fontwechsel sind nicht ohne Profiling ein belegter Engpass. |
| Node-Lifetime | Shell max 1024, HUD max 256 | Temporäre Spitze beim Löschen/Neubauen beachten; keine ganze View pro Hover neu bauen. Zusätzliche Aktionsleisten in Peak-Budget messen. |
| Daten/Assets | Quellen, Generatoren, Checksums, Lizenzregister | Keine Änderungen an `assets/source`. Neue Icons möglichst code-native innerhalb des bestehenden Stils. Rasterassets nur bei echtem Bedarf mit bestehendem Legal-/Provenance-Prozess. |

Ein weiteres Risiko ist unbeschränkter Textaufbau: `widgets.wrap` und `view.text` sind keine vollständige Lokalisierungsengine. Der vorhandene metrische Credits-Wrapper zeigt einen passenden Ansatz, muss aber vor Wiederverwendung auf Seiteneffekte geprüft werden.

Das Audit findet keine belegte Notwendigkeit für ein externes UI-Framework, eine neue Gameplay-API oder einen Rendering-Rewrite. CPU-/Draw-Call-/Speicherkosten müssen am tatsächlichen Szenenwechsel und bei 50 Trackbildern gemessen werden, bevor Optimierungsarbeit geplant wird.

## 14. Acceptance Criteria

Diese Kriterien gelten für die **spätere Implementierung**, nicht als bereits bestandene Abnahme.

| ID | Überprüfbares Kriterium |
|---|---|
| AC01 | Main Menu → empfohlener freier Solo-Track → Startauftrag benötigt bei unveränderter Difficulty höchstens drei Confirm-Aktionen. Intro/Loading/Countdown separat messen. |
| AC02 | Difficulty öffnen und unverändert starten: ein Enter/A. Eine benachbarte Stufe wählen und starten: zwei Aktionen. Alle fünf Stufen und START bleiben gleichzeitig sichtbar. |
| AC03 | Keine Preview-/Commit-Differenz: Name, Runden, Fahrerzahl und tatsächlich gestartete Difficulty stimmen bei Maus, Tastatur, D-Pad und Stick überein. |
| AC04 | Alle 25 Track-/Difficulty-Kombinationen und beide Modi ergeben zwölf Fahrer und 3/5/7/9/11 Runden; AI- und Rewarddaten bleiben bytegleich. |
| AC05 | Enter/A aus einer Nebenaktion startet nicht versehentlich. Klick auf freie Fläche/Hover startet nichts. Gehaltene Eingaben über Übergänge werden neutralisiert. |
| AC06 | Results → Race Again nach finalem Commit benötigt ein Confirm; Change Difficulty ist direkt erreichbar. Navigation und Reveal-Skip vergeben keinerlei zusätzliche Fans/Trophäen. |
| AC07 | Vollständiger Pfad ohne Maus: Solo, Co-op-Join/Ready, Setup, Race/Pause, Settings/Dialoge, Results, Credits, Back. Physischer Controller und Hotplug zusätzlich zu synthetischen Inputs prüfen. |
| AC08 | Fokus ist auf jedem aktiven Element sichtbar; Auswahl bleibt unabhängig erkennbar. Zurück aus Assists/Controls/Settings/Dialog stellt einen sinnvollen Ausgangsfokus wieder her. |
| AC09 | Keine abgeschnittenen Pflichttexte/Buttons auf der Auflösungsmatrix aus §10; CTAs und Help innerhalb Safe Area. Window-Resize funktioniert auch während Dialog/Pause. |
| AC10 | Opake Tokenpaare erreichen 4,5:1 für normalen Text, 3:1 für große Schrift/Fokuskanten; transparentes HUD wird zusätzlich bei hellstem Schnee und Gewitter gemessen. |
| AC11 | HUD 90/100/120 % zeigt Position/Lap/Speed/Groove und Wetter ohne unbeabsichtigte Überlappung; Co-op-Elemente bleiben im eigenen Viewport. |
| AC12 | UI-Ruhe-/Helligkeitsoptionen wirken konsistent auf Intro, Title, Main Menu, Setup, Credits und HUD; kein Sound ist die einzige Rückmeldung. |
| AC13 | Pause-Stack hält Simulation und Race-Audio an; HUD bleibt in Settings/Assists aus Pause verborgen. Fremde Geräte können den Pause-Owner nicht umgehen. |
| AC14 | Gleiche Seed-/Launch-Konfiguration liefert vor/nach UI-Migration dieselben Gameplayzustände; Checkpoints, Recovery, R-Restart, Wetter und Tour-Snapshots bleiben unverändert. |
| AC15 | Save-Fehler zeigt sichtbaren Status in Settings und Solo-/Co-op-Results. Sitzung bleibt benutzbar; vorhandene Retry-/Read-only-/Migrationsregeln bleiben wirksam. |
| AC16 | Unbekanntes Theme fällt auf Default zurück; ein Testtheme kann Dekoration ändern, aber weder Navigation noch CTA-Geometrie, Statusfarben oder Rennregeln. Kein Screen-Duplikat pro Welt. |
| AC17 | Produktionsbuild bleibt Defold 1.14.0 ohne zusätzliche Runtime-Abhängigkeit. Autoritative Validate-/Build-/Smoke-/Input-Checks und paketbezogene UI-Probes bestehen. |
| AC18 | Node-Peak unterschreitet die vorhandenen GUI-Limits; kein Node-/Texturwachstum nach wiederholtem Menü-/Pause-/Resultswechsel. Profilingvergleich dokumentiert UI-Kosten, ohne einen unbelegten festen FPS-Gewinn zu versprechen. |
| AC19 | Lange Texte werden gemessen und sinnvoll umgebrochen. Vor realer deutscher UI sind Umlaut-/ß-Glyphen und passende Formatierung explizit abgenommen. |

## 15. Quellen und weiterführende Projektdokumente

Primär sind die im Bericht verlinkten Quelldateien und die ausführlichen Dateizuordnungen im [Inventar](ui-ux-audit-inventory.md). Relevante vorhandene Architektur-/Produktverträge: [UI Architecture](ui-architecture.md), [Game Flow](game-flow.md), [Pre-Race UI](pre-race-ui.md), [HUD](hud.md), [Results](results.md), [Settings](settings.md), [Local Co-op](local-coop-ui.md), [Art Style](art-style.md), [Defold MCP](defold-mcp.md), [Automation Bridge](automation-bridge.md).

Offizielle externe Ergänzungen: [Defold GUI](https://defold.com/manuals/gui/), [GUI Layouts](https://defold.com/manuals/gui-layouts/), [Gamepad Input](https://defold.com/manuals/input-gamepads/). Sie stützen die grundsätzliche native GUI-/Input-Richtung; die konkreten 1.14.0-Verträge stammen aus dem untersuchten Projekt und müssen bei neuen API-Verwendungen versionsgebunden nachgeschlagen werden.
