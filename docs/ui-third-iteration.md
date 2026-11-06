[EXECUTION CONTRACT]

# Riff Racers — dritte UI-Iteration

## Ziel und freigegebener Umfang

Fortsetzung vom 4. November 2026: Einstellungen, ihre Dialoge und sichtbare Statusmeldungen auf die bestehende
genreunabhängige Core-Darstellung umstellen. Den bereits dokumentierten ungeschützten Reconnect-Abbruch absichern.
Die ersten beiden Iterationen und fremde unversionierte Jax-/Kart-Dateien bleiben erhalten.

## Grenzen

Defold 1.14.0, native GUI, vorhandene Fonts/Assets und `view`-/Setup-/Pause-Verträge weiterverwenden.
Zwölf Fahrer, 3/5/7/9/11 Runden, KI, Wetter-/Rennregeln, Steuerungszuordnung und gespeicherte Werte bleiben erhalten.
Kein neues Preferences-/Speicherschema, keine Runtime-Abhängigkeit, keine Änderungen an `game.project`,
Gameplay-, Track-, Roster- oder 3D-Assets und `assets/source`.
World-Theming, globale Motion-/Audio-Policy, Co-op-Lobby-/Ergebnisgestaltung und neue Fahrer-/Kartwahl bleiben spätere Pakete.

## Geordnete Umsetzung

1. Bestehende UI-/Testquellen und lokalen Arbeitsbaum sichern; Settings-Schema, Inputrouter, Save-Flags und vorhandene Probes prüfen.
2. `common/buttons.lua`, `common/setup/flow.lua` und `common/controls.lua` klein erweitern: ausgewählter Zustand,
   Core-Footer sowie kontrastreiche Toggle-Beschriftung. Bestehende Aufrufer und Legacy-Darstellung erhalten.
   Kleine reine `common/status.lua`-Darstellung vorhandener Save-/Geräteflags; kein neuer Statusbesitzer.
3. `settings/{screen,sections,widgets,detail,controller,model}.lua`: Core-Opt-in, größere Zeilenwerte,
   getrennte Fokus-/Auswahlzustände, wiederverwendete echte Fontmetriken/Wrap, erklärter Wirkungszeitpunkt,
   tatsächlicher Save-/Profilstatus und bevorzugt gemappter Controller in der Live-Anzeige.
4. `settings/dialogs.lua`: konkrete Reset-/Swap-/Restart-Verben, sicherer Standardknopf, gemessener Text,
   kein Click-through, Rückkehr zum Öffner. Capture-/Swap-/Reset-/Save-Verhalten über bestehende Besitzer erhalten.
   Reine Dialogtexte in `settings/dialog_copy.lua`; Fontmessung/Wrap aus Credits wiederverwenden.
5. Reconnect-Darstellung aus `race/screen.lua` in ein kleines UI-Modul auslagern. `app/input_router.lua` nur für
   den Bestätigungsweg und frische Eingaben anpassen; `app/flow.lua` räumt den transienten Dialogzustand beim Verlassen auf.
   Reclaim, Pause-Owner, Rückkehrziel, Session und Rennzeit bleiben beim bisherigen Router/Flow.
6. Bestehende Modell-/Input-/GUI-Probes anpassen; gezielt Save-Failure/Read-only, Modal-Default, lange Texte,
   gemapptes Gerät neben unbekanntem HID und Reconnect-Abbruch prüfen. Native Bilder dokumentieren.
   Mausrad über die bestehende Navigation für die sieben sichtbaren Optionszeilen unterstützen.

## Abnahme

- Alle vorhandenen Settings erreichbar, gespeichert und nach Neustart unverändert; Reset löscht keinen Fortschritt.
- Sofort-/Nächstes-Rennen-/Neustart-Wirkung erkennbar; keine falsche Save-Warnung für Launcher-Hinweise.
- Resets, Binding-Swaps und Display-Neustart verlangen bewusste Auswahl; Cancel/Back stellt den Öffner wieder her.
- Controllerdiagnose bevorzugt den gemappten Controller, nennt unbekannte Geräte weiterhin wahrheitsgemäß.
- Reconnect-Back verlässt das Rennen erst nach ausdrücklicher Bestätigung; KEEP RACE erhält Pause und Fortschritt.
- Native Maus-/Tastatur-/Gamepad-Prüfung und Bilder in 16:9, 4:3, 16:10 und Ultrawide; Limits und Wiederaufbau prüfen.
- `./tools/validate`, `./tools/defold build`, `smoke`, `input-smoke`, Settings-/Gamepad-/HUD-/Co-op-/Menü-Probes und Semgrep.
  Wrapper-/MCP-Builds laufen niemals gleichzeitig. Physische Controllerfamilien/andere Systeme bleiben getrennte Abnahmen.

## Ergebnis

Die dritte Etappe ist umgesetzt und geprüft. Build, vollständiger Projektvalidator und die ausgewählten
nativen Bedien-/Rennprüfungen sind bestanden. [Bild- und Prüfbelege](ui-third-iteration/evidence/README.md)
enthalten 13 unveränderte native Aufnahmen mit Herkunft und SHA-256.

### Spielergebnis

- Settings verwendet dieselben Core-Flächen und Buttons wie Hauptmenü, Auswahl und Pause. Gewählte Kategorie,
  gewählter Tab/Preset und aktueller Eingabefokus bleiben unterscheidbar. Zeilenwerte und Nebentexte sind größer;
  helle Toggles haben dunkle, lesbare ON-Beschriftung und Knöpfe.
- Die Beschreibung verwendet vorhandene echte Fontmetriken/Wrap aus Credits. Der Wirkungszeitpunkt steht separat:
  APPLIES NOW, NEXT RACE, AFTER THIS TOUR oder RESTART TO APPLY. Eine alte Launch-Struktur erzeugt außerhalb eines
  pausierten Rennens keinen falschen Tourkontext.
- Das Mausrad erreicht die achte Audio-/Keyboard-Zeile. Es ändert dabei keine Werte und greift außerhalb des
  Optionspanels nicht in dessen Auswahl ein. Keyboard-/Controllerlogik und sieben sichtbare Zeilen bleiben erhalten.
- NOT SAVED liest den bestehenden Pending-Status und bleibt nach Settings-Rückkehr sichtbar. RETRY SAVE nutzt den
  vorhandenen Save-Befehl. PROFILE PROTECTED erklärt die nur für die Sitzung gültigen Änderungen und schützt das
  Original weiter. Launcher-Hinweise werden nicht mehr fälschlich als Speicherfehler bezeichnet.
  Nach erfolgreicher Wiederholung zeigt der Status SAVED. Ein bereits eingeblendeter Retry-Knopf bleibt bis zum
  nächsten Ansichtsaufbau verfügbar; dadurch bleiben Fokus und Pointerziel bei der Rückmeldung stabil.
- Die Controllerdiagnose bevorzugt tatsächlich gemappte Controller statt eines früher erkannten unbekannten HIDs.
  Unbekannte Geräte bleiben sichtbar; der gemeinsame Footer zeigt einen kurzen Hinweis, die volle Diagnose bleibt
  beim bisherigen Inputrouter. Die gewählte Diagnose ändert keine Spielerslots oder Eingabebelegung.
- Reset-/Swap-/Restartdialoge nennen die konkrete Aktion und verwenden KEEP SETTINGS / KEEP BINDINGS / LATER
  als linken Standardknopf. Capture nennt die zu bindende Aktion. Dialoge blockieren die darunterliegende UI,
  verwenden passende Bedienhinweise und behalten ihre Abdeckung bei einer tatsächlichen Fenstergrößenänderung.
- Reconnect-Back fordert jetzt eine bewusste Abbruchbestätigung. KEEP RACE bewahrt Pause, fehlenden Slot und
  Fortschritt. Der vorhandene Claim-/Owner-/Return-Pfad bleibt zuständig; gehaltene Confirm-/Back-Aliase können
  den neuen Dialog nicht sofort weiter auslösen.

### Vorher / nachher

| Situation | Vorher | Jetzt |
|---|---|---|
| Achte Settings-Zeile mit der Maus | Kein Scrollradpfad im Settings-Router | Über dem Optionspanel scrollen, dann wie jede Zeile anklicken |
| Schreibfehler → Main Menu → Settings | Allgemeiner Fehler wurde gelöscht; dadurch irreführender Auto-Save-Text | Pending-Flag bleibt sichtbar, ein RETRY SAVE über den bestehenden Besitzer |
| Unbekanntes HID vor gemapptem Pad | Diagnose konnte nur das unbekannte Gerät zeigen | Gemapptes Pad wird angezeigt, zusätzliche unbekannte Inputs bleiben benannt |
| Display Mode / Assists | Allgemeiner Hinweis „Changes apply instantly“ | Tatsächlicher Neustart-/Nächstes-Rennen-/Tourhinweis |
| Reconnect → Main Menu | Ein Back verwirft das Rennen | Back → bewusste YES-Auswahl → Confirm; Standard KEEP RACE |
| Main Menu → Start / Difficulty / Retry | Bereits beschleunigter Vertrag der ersten Iteration | Unverändert |

Die zusätzliche Bestätigung betrifft einen destruktiven Abbruch. Der normale Rennstart bekommt keinen weiteren Schritt.

### Tatsächliche Prüfung

| Prüfung | Ergebnis und Umfang |
|---|---|
| `./tools/defold build` | Bestanden; Defold 1.14.0, bestehender Archive-/Enginepfad. |
| `./tools/validate` | **Exit 0**, 336 Lua-Dateien, Gameplay/Wetter/UI, Lizenzen/Source-Hashes sowie alle **244 Python-Tests**. Etwa 85 Minuten. [Gesamtes Protokoll](ui-third-iteration/evidence/validator-final.txt). |
| UI-Modelle | Final Settings 62, Lobby-Router 45, HUD UI 943 und HUD-Modell 172 Assertions; bestehende Difficulty-/Results-/Pause-/Controls-/Credits-Verträge ebenfalls bestanden. |
| `settings-smoke` | Vollständige Tastatur-Journey, Kategorien/Tabs/Scrolling, Binding-Capture/Swap/Cancel, Reset-Kategorie/Device/All, Assists/Credits-Rückkehr, Neustart-/Profilvergleich bestanden. Der alte Testverweis auf `equipped` wurde durch die tatsächlich vorhandenen Fortschrittsfelder ersetzt. |
| `settings-gamepad-smoke` | Echter Linux-Xbox-Eingabepfad, Achsen, gemappte Diagnose neben unbekanntem HID, Capture/Reset/Hotplug, Maus, Click-through-Schutz und Scrollrad bis Zeile acht bestanden. |
| Save-/Schutzfälle | Tatsächlicher Schreibfehler im isolierten Profil, persistenter Hinweis nach Reentry, expliziter Retry, neu geladene Daten sowie geschütztes/unlesbares QA-Profil bestanden. Keine Nutzerspielstände verändert. |
| Displaydialog | LATER als Standard nach tatsächlicher Fensteränderung auf 980×650 bestanden; bestätigtes RESTART GAME erzeugt genau einen echten Engine-Neustart nach Fullscreen, anschließender Profilvergleich identisch. |
| Auflösungen | Settings in 1280×720, 1024×768, 1280×800, 1920×1080 und 2560×1080 nativ bestanden und Bilder geprüft. Beschreibung höchstens sieben gemessene Zeilen; Modaltexte innerhalb der geprüften Fläche. |
| Co-op / Reconnect | Gemischte Geräte, zwei Pads, umgekehrte Beitrittsfolge, Analogwerte, Pause-Owner, Default KEEP RACE, Cancel nach YES-Fokus, Geräteübernahme, fünf Tourstrecken, Save/Resume und Solo-Wechsel bestanden. Auch bewusster Reconnect-Abbruch im Solo-Rennen geprüft. |
| Race / Menüs / HUD | `smoke`, `input-smoke`, `menu-smoke`, `menu-gamepad-smoke`, `settings-hud-smoke` bestanden. Regulärer Renn-Smoke behält seine bestehende Fünf-Fahrer-Fixture; Produktionszahl zwölf bleibt unverändert. |
| Semgrep | 151 Python-Regeln auf 17 geänderten CLI-/QA-Dateien; keine neuen Befunde oder Tool-/Parserfehler. Vier überprüfte lokale Subprozess-Aufrufe entsprechen der bisherigen Baseline. |

### Technischer Umfang und Budget

Drei kleine neue Produktionsmodule: `common/status.lua`, `settings/dialog_copy.lua`, `ui/reconnect.lua`.
Kein Notification-Bus, zweiter Preferences-Store, zusätzlicher GUI-Screen pro Welt oder neues Framework.
`schema`, Bindings, Runtime, Profil-/Backupschutz, Audio-/Renderanwendung und eigentliche Reclaim-/Rennregeln bleiben bestehen.
Der Entwicklungsprobe-JSON enthält zusätzliche tatsächliche Fortschrittsfelder, keine neue Speicherdatenstruktur.

Beobachteter Settings-Peak: **271 Nodes** im vollständigen Tastaturlauf, **282** mit Gamepad-/Mausfällen,
gegenüber 312 im vorigen Design. Die Shell-GUI bleibt bei unverändert 1024 erlaubten Nodes.
Solo-/Co-op-HUD bleiben bei 173 / kombiniert 218 unter ihrem getrennten, unveränderten 256-Node-Limit.
Das sind Nodezahlen, keine Behauptung eines gemessenen FPS-Gewinns.

Die [deterministischen Tempozeilen aller fünf Tracks](ui-third-iteration/evidence/gameplay-baseline-comparison.txt)
stimmen exakt mit der zweiten Iteration überein. [Quellumfang/Hashes](ui-third-iteration/evidence/source-scope.txt)
bestätigen den eingefrorenen UI-Stand und keine getrackten Änderungen an Core, Content, Welten, `game.project`
oder `assets/source`. Vorhandene unversionierte Jax-/Kart-Arbeit ist kein Bestandteil dieser Umsetzung.

### Verbleibende Gesamt-Roadmap

World-Theme-Resolver, gemeinsame globale Motion-/Audio-Regeln und Co-op-Lobby-/Ergebnisgestaltung bleiben offen.
Fahrer-/Kartwahl braucht einen eigenen Produktumfang; keine Garage wird wieder eingeführt.
Physische Controllerfamilien, andere Betriebssysteme, vollständiges GPU-Profiling, reale Lokalisierung mit Glyphenabnahme,
Screenreader und tatsächliche Blitzpeak-Abnahme werden durch diese Linux-/Xvfb-Prüfungen nicht behauptet.
