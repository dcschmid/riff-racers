# Riff Racers — erste UI-Iteration

Stand: 4. November 2026. Umsetzung des nach dem [Audit](ui-ux-audit.md) freigegebenen ersten Pakets:
Difficulty/Start, direkter Solo-Einstieg, frühere Solo-Ergebnisaktionen und zwei isolierte Darstellungsfehler.
Der Audit und seine Bilder dokumentieren weiterhin den vorherigen Zustand. Die übrigen Pakete der
[Roadmap](ui-ux-audit-roadmap.md) sind damit nicht automatisch umgesetzt.

## Bedienung und Ergebnis

- **Difficulty:** Alle fünf Stufen stehen nebeneinander. Links/Rechts wählt unmittelbar; Name, Runden und
  Fahrerzahl folgen derselben aktiven Auswahl. Enter/A startet direkt aus der Stufenreihe. Ein Mausklick auf
  eine Stufe wählt sie; der stets sichtbare Start-Button startet. Ein Klick auf freie Fläche startet nichts.
- **Fokus:** Auswahl bleibt durch Beschriftung und Unterstreichung sichtbar; die Fokusleiste kennzeichnet
  das bediente Element. Einmal Abwärts führt von jeder Stufe zu Start. Die untere Reihe bewegt sich räumlich
  mit Links/Rechts zwischen Back, Driving Assists und Start. Zurück aus Assists stellt dessen Aufruferfokus wieder her.
- **Solo:** Play öffnet unmittelbar die Streckenwahl. Change World bleibt ausdrücklich erreichbar. Die
  Strecke wird je Welt nur innerhalb der laufenden App gemerkt; beim ersten Einstieg gilt die bestehende
  Kampagnenempfehlung. Eine gesperrte/ungültige Erinnerung fällt auf diese Empfehlung zurück.
- **Solo-Results:** Race Again, Difficulty, Track Select und Main Menu stehen auf jeder finalen Ergebnisseite
  bereit. Next Track bzw. World Select folgt weiterhin der vorhandenen Freischaltung. Performance und
  What's Next sind optionale Detailseiten. Eine feste Eintrittssperre von 0,3 Sekunden verhindert durchgereichte
  Bestätigungen; die dekorative Präsentation verlängert diese Sperre nicht.
- **Fehlerkorrekturen:** Der kompakte Co-op-Richtungstext verwendet dieselbe Vorzeichenkonvention wie das
  Solo-HUD. Ein fehlgeschlagener Ergebnisspeichervorgang ist auch im Solo-Rahmen sichtbar. Der vorhandene
  erneute Speicherversuch beim Verlassen bleibt erhalten.

Die Schwierigkeit verwendet die bereits bestehende Preference-Speicherung. Es gibt kein neues Save-Schema,
keine zusätzlichen Eingaben und keine Änderung an Tour-Snapshots oder laufenden Rennoptionen.

## Eingaben vorher und nachher

Ein Schritt entspricht einer gezielten Taste/D-Pad-Bewegung; Intro, Ladezeit und Countdown sind separat.
Ausgangspunkte wie im Audit: fertig sichtbare Menüs, Solo fokussiert, freier empfohlener Track,
Headliner bereits eingestellt; bei Results finale Klassifikation und abgelaufener Eintrittsschutz.

| Aufgabe | Vorher | Jetzt |
|---|---:|---:|
| Main Menu → Startauftrag für denselben Schwierigkeitsgrad | 7 | 3 |
| Difficulty mit Headliner-Fokus → Rennen starten | 4 | 1 |
| Dort Warm-Up wählen und starten | 7 | 3 |
| Erste finale Ergebnisseite → dasselbe Rennen wiederholen, mit/ohne Next Track | 4 / 3 | 1 |
| Erste finale Ergebnisseite → Opening Act statt Headliner starten | 9 | 4 |

Die Werte beschreiben den Fokusgraphen und wurden durch native Journeys abgesichert. Sie sind keine
Messung der Zeitersparnis bei Spielern. Auf Results bleibt die bestehende Feldklassifikation vor der
Freigabe der Aktionen erforderlich.

## Architektur und Grenzen

Die neuen semantischen Farben liegen in `game/ui/common/tokens.lua`, einem reinen Datenmodul.
`common/view.lua`, `common/setup/tokens.lua` und `title/hud.lua` erhalten ihre bisherigen öffentlichen
Paletten. Difficulty und die neue Results-Aktionsreihe verwenden bereits die neutralen Rollen:
dunkle Flächen, helle Texte, Cyan für die Hauptaktion und Gold für Fokus/Auswahl.
Ein optionales `contrast_label` bewahrt die dunkle CTA-Schrift auch unter Strong UI Focus.

Die vorhandenen Lato-Fonts, Track-Previews, native GUI-Buttons, Setup-Transitions, Input-Router,
Proxies und Save-/Launch-APIs werden weiterverwendet. Difficulty behält `committed` als öffentlichen
Index für Assists; ein unabhängiger Preview-Wert wurde entfernt. Results-Navigation zeigt nur auf
bestehende Auswahlzustände; sie erzeugt keine Rewards. Ein Cue-Ledger je Detailseite verhindert
wiederholte Belohnungssounds beim erneuten Anzeigen derselben Seite.

Unverändert bleiben Core-/Content-/World-Dateien, `game.project`, Assets und Spielstandstruktur.
Insbesondere gelten auf allen fünf Produktionsstrecken und in Solo/Co-op **zwölf Fahrer** sowie:

| Stufe | Runden |
|---|---:|
| Warm-Up | 3 |
| Opening Act | 5 |
| Headliner | 7 |
| Encore | 9 |
| Legendary Set | 11 |

AI, Rewards, Checkpoints, Handling, Wetter, Rennklassifikation und Co-op-Tourablauf wurden nicht geändert.
Main Menu, HUD, Settings und die übrigen Auswahlansichten erhalten später ihre eigenen überprüfbaren
Designpakete. Ein vollständiges Theme-System oder neue Weltgenres gehören nicht zu dieser Iteration.

## Lokale QA-Umgebung

Die zuvor fehlenden Python-Pakete wurden in der ignorierten `.cache/ui-qa`-Umgebung bereitgestellt:
SoundFile, NumPy, SciPy und Pillow. Xvfb/xvfb-run liegen ebenfalls lokal unter
`.cache/ui-qa/xvfb/usr/bin`; es erfolgte keine systemweite Installation. `tools/validate` verwendet diese
Umgebung bei Vorhandensein automatisch, außer bei aktiver eigener Virtualenv bzw. explizitem
`RIFF_QA_PYTHON`. `tools/defold` ergänzt ihre Werkzeuge nur bei vorhandener Cache-Installation.
Auf anderen Rechnern gelten weiterhin die normalen Python-/Xvfb-Voraussetzungen.

`tools/validation/lua.py` erkennt nun auch den Fedora-Bibliotheksnamen `lua-5.4` und verwendet die
vorhandene PUC-Lua-Bibliothek vor dem LuaJIT-Fallback, wenn kein PUC-Executable installiert ist.
Das entspricht der bisherigen Priorität für Lua-5.4-/5.3-Executables. Testausgaben werden zeilenweise
geleert, damit lange Läufe Fortschritte zeigen. Die Defold-Laufzeit und JIT-Einstellungen des Spiels
werden dadurch nicht verändert.

Der bereits konfigurierte Defold-MCP wurde mit seinem fehlenden lokalen Build von **v1.0.2** wieder
lauffähig gemacht. Projektstruktur und API wurden mit `version: "1.14.0"` abgefragt; Builds liefen
serialisiert über den autoritativen Projektwrapper. Projekt-/MCP-Konfiguration und Engine-Abhängigkeiten
wurden nicht geändert.

## Prüfstand

| Prüfung | Ergebnis / Umfang |
|---|---|
| `./tools/defold build` | Bestanden; Defold 1.14.0, aktuelles Archiv. |
| `./tools/defold smoke` | Bestanden; vorhandene Fünf-Fahrer-Entwicklerfixture, Bullet, drei gültige Runden. |
| `./tools/defold input-smoke` | Bestanden; Start, Beschleunigung, Drift/Boost, Pause/Fortsetzen, Recovery und Retry. |
| `pre-race-smoke --cases keyboard,gamepad` | Bestanden; alle Stufen, gehaltene Bestätigung, Mausauswahl/freie Fläche, Assists, Fokus-Rückkehr, Persistenz und zwölf Fahrer. |
| `setup-shots` | Bestanden; Difficulty/Assists/Save-Error-Rebuild bei 1280×720; Difficulty zusätzlich 1024×768, 1920×1080 und 2560×1080. |
| `results-shots --cases gold,fail12,skip,pad,persist,save_failure` | Bestanden; frühe Aktionen, Locks, Detailseiten, Next Track, Gamepad, Neustart und sichtbarer Save-Fehler. Synthetische Ergebnisse. |
| `menu-smoke`, `menu-gamepad-smoke` | Bestanden; kompletter Menüablauf, Pause-/Settings-Stack, wiederholtes Laden, Credits, Quit und Controller-Trennung. |
| `coop-smoke` | Bestanden; Keyboard/Pad, zwei Pads, Pause-Besitz, Hotplug/Reconnect, Resize, Fullscreen-Start, Fünf-Strecken-Tour mit Finish-Fixtures und Solo danach. |
| `settings-hud-smoke` | Bestanden; Solo-/Co-op-HUD mit 100/120 %, 67 % 3D-Renderauflösung, Strong UI Focus und analoger Gas-Eingabe. |
| Reiner UI-Lua-Prüfblock | Bestanden; unter anderem Setup 245, Results 329, Select 51 und HUD-UI 327 Assertions. |
| Python-Unittests | 244 Tests bestanden, separat und im abschließenden Gesamtlauf. |
| `menu-finish-smoke` | Bestanden; tatsächlich gefahrenes Zwölf-Fahrer-Rennen mit drei Runden, optionale Details, direkter Retry, genau ein Commit und gespeicherte Rewards nach Neustart. |
| `./tools/validate` | Abschließende vollständige Wiederholung bestanden, Exit 0: Inhalts-/Lizenz-/Source-Hash-Prüfung, 330 Lua-Dateien, Gameplay, Wetter, UI und 244 Python-Tests; etwa 70 Minuten 37 Sekunden. |

Die [archivierten Screenshots mit Herkunft und SHA-256](ui-first-iteration/evidence/README.md) wurden visuell
geprüft. In den genannten Difficulty-Formaten sind alle fünf Stufen und Start ohne Scrollen sichtbar;
das ist kein vollständiger Auflösungstest aller übrigen Screens.

Bei der Migration wurden veraltete Probe-Annahmen berichtigt: Fokusmarker wird vor Viewmarker gelesen,
der bestehende Title-Übergang dauert 0,28 statt mindestens 0,30 Sekunden, und Co-op-Beschleunigung wird
bis zur tatsächlichen Bewegung beobachtet statt bereits im ersten Inputframe bewertet. Die Mindest-
Geschwindigkeit, Besitz-/Analogprüfungen und Produktlogik wurden dafür nicht abgeschwächt.

Der erste Gesamtvalidator bestand die Gameplay-, KI-, Strecken-, Co-op-, Kampagnen-, Save-, Audio-
und Grafikprüfungen bis zum Wettermodell. Dort erfasste der Test bei gestoppter GC unter LuaJIT rund
240 KB JIT-abhängige Zusatzbelegung. Der unveränderte Test reproduziert den Fehler isoliert; er besteht mit deaktiviertem
JIT und mit der installierten PUC-Lua-5.4-Bibliothek mit jeweils **674.473 Assertions**. Der Prüfhelfer
erkennt letztere jetzt korrekt; der vollständige anschließende Gesamtlauf besteht. Wettercode,
Allokationsgrenze und Test-Assertions wurden nicht geändert.

Semgrep prüfte die geänderten Python-Werkzeuge mit `p/python`: vier Hinweise auf bewusst übergebene
CLI-Argumente an `subprocess` (`tools/defold`: drei; `menu_probe.py`: einer). Alle vier sind identisch im
HEAD-Baselinevergleich vorhanden; die Werkzeuge verwenden Argumentlisten und keinen Shell-Aufruf.
Keine neue Fundstelle, keine pauschale Unterdrückung. Das ist keine Aussage, dass der komplette
Repository-Bestand frei von Sicherheitsbefunden wäre.

Native Tests verwenden isolierte QA-Profile und Linux-Eingabeereignisse; Controllerläufe verwenden
virtuelle Xbox-Geräte über den tatsächlichen Defold-Inputpfad. Physische Controllerfamilien, andere
Desktop-Systeme und GPU-Performance müssen separat abgenommen werden. Xvfb-Aufnahmen belegen
Darstellung und Interaktion, keine Hardware-Framerate.
