# RIFF REWIND — Implementierung und Prüfnachweise

Stand: 9. November 2026. Die Funktion ist im bestehenden Defold-1.14.0-Spiel
implementiert. Architektur und Bedienung stehen in [riff-rewind.md](riff-rewind.md).
Die folgenden Angaben unterscheiden reine Vertragstests, analytische Rennen und
native Engine-Prüfungen. Sie sind keine Steam-Deck-Zertifizierung.


## Abgrenzung des Commits

Auf ausdrücklichen Wunsch wird ausschließlich Rewind mit seinen notwendigen
Integrationspunkten eingecheckt. Die parallelen Boxen-/Reifen-/Wetter-, Intro- und
Soundtrack-Änderungen bleiben uncommittet. Der separate Prüfcheckout basiert auf
dem zuvor eingecheckten Spiel. Rewind liest auch dessen Boxenereignisse; der
zusätzliche Taktikadapter bleibt ohne die optionale Strategie-Konfiguration inaktiv.
Die Audiobrücke verwendet das bereits lizenzierte Ergebnis-Musikbett für Rewind.
Neue globale Musikdateien und die umfassende Audio-Konvertierung sind nicht Teil
dieses Commits. Alle ursprünglichen Nachweise weiter unten beziehen sich auf das
integrierte Arbeitsverzeichnis; die erneuten Prüfungen des isolierten Commitstands
sind im folgenden Abschnitt getrennt aufgeführt.

## Erneute Prüfung des isolierten Commitstands

- Defold-1.14.0-Build und Input-Smoke bestanden.
- Python-Gesamtsuite: 282 Tests bestanden; anschließend sechs aktuelle
  Rewind-Verträge einschließlich Musikrouting und Settings/Controls-Pause bestanden.
- Semgrep: 115 Regeln, 18 Dateien, keine Befunde.
- Native Iron Chorus, drei Runden, zwölf Fahrer: fünf echte Clips,
  38,31 s Wiedergabe, Isolation PASS, explizites Speichern und Podium bestanden.
  Replay-Präsentation: 1,023 ms Mittel / 10,785 ms Maximum auf dem Messhost.
- Native Bibliothek: gespeicherten Satz geladen, Gamepad-Pause/Resume/Skip,
  Isolation, keine erneute Fortschrittsvergabe und explizites Löschen bestanden.
- Die umfassende Lua-/Inhalts-Gesamtvalidierung wurde im separaten Checkout
  erneut gestartet. Ein vollständiger erfolgreicher Abschluss dieses zusätzlichen
  langen Laufs wird hier noch nicht behauptet.

## 1. Module und Integrationspunkte

Neue Produktionsmodule unter `game/core/rewind/`: `config`, `snapshot`, `recorder`,
`detect`, `strategy`, `playback`, `director`, `audio`, `storage`. Das parallel im
Arbeitsverzeichnis entwickelte Boxensystem ergänzt `tactics`; Rewind übernimmt
dessen vorhandene Ereignisse, ohne die Strategie oder Fahrzeugführung zu steuern.

`game/main/rewind.lua` präsentiert die Aufzeichnung auf vorhandenen Fahrzeugen;
`rewind_probe.lua` liefert ausschließlich opt-in QA-Nachweise. `game/app/rewind_flow.lua`
verbindet Ergebnis, Wiedergabe, Speicherentscheidung und Bibliothek.
`game/ui/rewind/{screen,pause}.lua` verwendet vorhandene Fonts, Tokens, Chrome und
Navigation. Keine neuen Raster-, Modell- oder Audioassets sind erforderlich.

Angepasst wurden Runtime/Bootstrap, Kamera- und Shell-Brücke, Ergebnis-/App-Flow,
Controller-Routing, Fahreranimationen, Render-Pässe, Wetter-/Reifen-Effekte, HUD,
Track Select und Pause. Die existierenden Fortschritts- und Meisterschafts-Commits
bleiben Eigentümer ihrer Daten. Änderungen anderer gleichzeitig arbeitender Clients
an Audio, Rennintro, Boxen, Reifen und Wetter wurden erhalten.

## 2. Tatsächliche Highlight-Erkennung

Implementiert: bestätigte Überholmanöver und Mehrfachüberholen, letzte-Runde-
Führungswechsel, enge Zieleinläufe, Kontakte/Mehrfachkontakte, bestehende Rivalitäten,
lange Duelle, kontrollierte lange Drifts, abgefangener Kontrollverlust, reale
Beinahekontakte, Rampenflüge, perfekte Landungen, erfolgreiche und riskant
misslungene Routen sowie schnelle/positionswirksame Boxenstopps und Undercuts.
Das neue Boxenmodul liefert zusätzlich Strategieereignisse, beispielsweise
Reifenstrategie-Überholen. Diese erhalten eigene konfigurierbare Labels/Scores.

PHOTO FINISH erfordert reale Finishzeiten mit Abstand **streng unter 50 ms**.
Gewöhnliche Finishes und Positionsflackern sind explizite Negativtests. Normale
Boxenstopps bleiben vorläufig; ein Meisterklasse-Label braucht Geschwindigkeit
oder einen bestätigten Strategiegewinn. Ereignisse nach dem individuellen
Zieleinlauf werden für Kontakte/Routen nicht als neue Rennleistung gewertet.

Native Rennen lieferten nachweislich Kontakte, Mehrfachkontakt, Shortcuts,
Rivalität und Reifenstrategie-Überholen. Ein separater nativer Boxentest zeigte
den tatsächlichen Service einschließlich animierter Crew. Foto-Finish, perfekte
Landung, Drift, Rettung und sämtliche Strategievarianten sind durch gezielte
Vertragstests abgedeckt; nicht jeder Typ wurde zusätzlich in einem natürlichen
nativen Rennen beobachtet. Es werden keine Rennereignisse für Kameras erzeugt.

## 3. Aufzeichnung und Wiedergabe

Ein Ring von etwa drei Sekunden mit 20 Samples/s hält alle zwölf Fahrzeuge.
Ein qualifiziertes Ereignis erhält bis zu vier Sekunden Nachlauf. Snapshots sind
numerische Arrays mit Transform, Lenkung, Geschwindigkeit, Drift/Groove-Zuständen,
Fahrer-Animationsclip/-Cursor, Reifencompound, Boxen-Servicefortschritt sowie Wetter,
Pfützen und lokalen Straßenbedingungen. Keine Renderframes, Texturen oder Videos.

Wiedergabe interpoliert diese Zustände in einer eigenen visuellen Session.
Gameplay-Fixed-Update und Fahrzeugkollisionen sind ausgesetzt. Eigene Wetter-,
Race-, Kart- und Bus-Tabellen verhindern Rückwirkungen auf Simulation/Ergebnisse.
Die Render-Brücke verwendet ausschließlich diese Präsentationssession. Fehlende
Samples beenden einen Clip sicher; fehlende optionale Animationen fallen zurück.

## 4. Kamera, Zeitlupe und Audio

Der Director wählt eine kontrollierte Einstellung pro Clip aus Chase, Trackside,
Low Angle, Side Tracking, Jump, tatsächlicher Finish-Ebene und Pit. Er glättet die
Bewegung, prüft Wände/Boden und verwendet Rückfallperspektiven. Kurze Blenden
verdecken redaktionelle Schnitte. Zeitlupe geht weich auf 0,5-fach am Ereignisgipfel;
sie verändert ausschließlich die Abspielzeit. Fahrzeug- und Crewanimationen folgen
den Snapshots. Wetter-/Reifeneffekte folgen dem Replay-Takt.

Vorhandene streckenbezogene Rewind-Musik, Motor-/Drift-/Landungs-/Boxen-Sounds
werden neu gemischt. Zeitlupe reduziert Fahrzeuglautstärke statt Samples riskant
zu verlangsamen. Kein neuer Sprecher, Encoder oder Audio-Bibliotheksimport.

## 5. Grenzen und Schnitt

Maximal **sechs Clips**, höchstens zwei eines Typs, insgesamt höchstens 36 Sekunden
Quellmaterial. Stärkere überlappende Ereignisse ersetzen/verschieben denselben
Ausschnitt; schwache Kandidaten werden verdrängt. Der Schnitt steigert sich und
endet gegebenenfalls mit einem verifizierten Zieleinlauf. Intro und gezielte
Zeitlupe verlängern die tatsächliche Laufzeit. Das native Schneerennen ergab
35,85 s, das Regenrennen 39,37 s Wiedergabe. Ein unspektakuläres Rennen darf ohne
Highlights weitergehen. Die Limits wachsen nicht mit der Rundenzahl.

## 6. Gemessener Ressourcenbedarf

Messhost: AMD Ryzen AI 9 HX 370, NVIDIA RTX 5070 Laptop, Linux/Vulkan unter Xvfb.
Keine Messung auf physischem Steam Deck. Native QA lief mit stummem Audiogerät.

| Messung | Ergebnis |
|---|---:|
| Recorder-Sättigung, 20 simulierte Minuten, zwölf vollständige Kartzustände | 6.545 MiB tatsächlich gehaltener Lua-Heap |
| Konservative Recorder-Abrechnung im selben Test | 7.047 MiB Spitze |
| Recorder-CPU im Sättigungstest | 565,9 ms für 1200 simulierte Sekunden |
| Heap-Differenz nach Discard im LuaJIT-Lauf | 62,2 KiB inklusive JIT-/Modulreste |
| Native Replay-Präsentation, Razorline 3 Runden | 1,417 ms Mittel / 11,447 ms Maximum |
| Native Replay-Präsentation, Frostfire 11 Runden | 1,166 ms Mittel / 11,300 ms Maximum |
| Explizit gespeicherter Satz aus diesen Rennen | jeweils etwa 3,4 MiB |

Native Zeiten messen den instrumentierten Präsentationspfad; sie sind weder
GPU-Gesamtframetimes noch garantierte Deck-Frametimes. Heap-Deltas im laufenden
Engine-Prozess hängen vom GC-Zeitpunkt ab; die kontrollierte Sättigungsmessung ist
die aussagekräftigere Speicherprüfung. Das Replaybudget beträgt 16 MiB und nutzt
konservative 8-KiB-Snapshot-Abrechnung. JSON-Serialisierung beim ausdrücklich
angeforderten Speichern verursacht zusätzliche kurzzeitige Allokationen; das
Recorderbudget ist keine Obergrenze für den gesamten Prozessheap.

Keine Hintergrund-Diskwrites, Videoframes oder zweite Physiksimulation. Vorhandene
Meshes/Materialien werden weiterverwendet. Zusätzliche Draw Calls und Audio unter
Last wurden nicht separat mit einem Hardwareprofiler vermessen.

## 7. Rennabschluss und Bedienung

Das Ergebnis wird einmal festgeschrieben. Anschließend bietet der bestehende
Shell-Flow Watch Highlights / Skip an. Watch spielt den Schnitt; Skip verwirft ihn.
Während der Wiedergabe führen Back/Confirm zum Ende, Start pausiert. Das eigene
Replay-Pausemenü enthält Resume, Settings, End Highlights und Controls.
Danach ist Discard die Standardauswahl; Save erfordert eine aktive Entscheidung.
Beide Wege führen in die bestehende Ergebnis-/Siegerehrungs-/Meisterschaftslogik.
Leere Auswahl umgeht diesen Schritt. Fokusverlust, Controller-Reclaim, Szenenende
und Neustart geben Puffer frei beziehungsweise halten den Replay-Takt an.

Native Prüfungen bestätigten regulären Zieleinlauf → Angebot → Wiedergabe → Save
→ Podium sowie Laden → Gamepad-Pause/Resume → Skip → Bibliothekslöschung.
Wiedergabe und gespeicherte Wiederholungen vergeben keine zusätzlichen Punkte.
Die bestehende Meisterschaft wurde über die erhaltenen Vertrags-/Flowtests geprüft;
eine komplette native Fünf-Rennen-Meisterschaft wurde hierfür nicht wiederholt.

## 8. Freiwillige Speicherung

Ausschließlich Save Highlights schreibt einen lokalen, versionierten JSON-Satz:
`rewind-v1-1.json` bis `rewind-v1-8.json` im Defold-Speicherordner. Acht Slots,
maximal 6 MiB je Satz, somit höchstens 48 MiB reguläre Replaydateien. Kein
Überschreiben belegter Slots. Staging plus Rename; Daten enthalten Strecke, Welt,
Roster, Seed, Schwierigkeit, Datum, Spiel-/Formatversion und Geometriefingerprint.
Eine Adler-32-Hülle erkennt versehentliche Beschädigung. Unbekannte/inkompatible
Daten werden abgewiesen und können über die Bibliothek gelöscht werden.

Track Select bietet SAVED HIGHLIGHTS. Native Lade-/Löschtests verwendeten eigene
QA-Präfixe und entfernten ihre Dateien anschließend über die UI. Nicht gespeicherte
Highlights werden nie auf Platte geschrieben. Kein MP4-Export, Upload oder
Telemetriepfad. HTML5-Speichern ist bis zu einer getesteten Persistenzintegration
explizit nicht verfügbar.

## 9. Tests und Nachweise

| Prüfung | Ergebnis / Aussagegrenze |
|---|---|
| Fünf `test_rewind.py`-Tests, 191 Detailprüfungen | bestanden; Detection, Ring, Interpolation, Isolation, Flow, Input, Speichern |
| 25 Strecke/Schwierigkeit-Kombinationen | bestanden; synthetische Lifecycle-Formate mit zwölf Fahrern |
| `rewind_matrix.lua`: alle fünf Strecken je 3 und 11 Runden | zehn vollständige analytische Rennen bestanden; Regen/Schnee, keine native Bullet-Abnahme aller zehn Läufe |
| `rewind_isolation.lua` | alle fünf Strecken: 40 s gepaarte Simulation mit/ohne Recorder bitidentisch |
| Native Iron Chorus, 3 Runden | bestanden; vollständiger realer Rennabschluss und Highlight-Flow |
| Native Razorline Riot, 3 Runden, starker Regen, großer 32-Bit-Seed | bestanden; fünf Clips, Speichern, späteres Laden/Löschen |
| Native Frostfire Run, 11 Runden, starker Schnee | bestanden; zwölf Fahrer, fünf Clips, Speichern, späteres Laden/Löschen |
| Native Boxen-Crew-Wiedergabe | bestanden; deklarierter Teilrennen-Servicefixture mit echter Boxensimulation, kein künstlicher Zieleinlauf |
| Defold Build | bestanden mit 1.14.0 |
| Python-Gesamtsuite im Repository-QA-Venv | 287 Tests bestanden |
| Defold Runtime Smoke | bestanden; natives Drei-Runden-Rennen mit Bullet |
| Defold Input Smoke | bestanden; Tastatur, Drift/Boost, Pause, Recovery, Neustart |
| Semgrep security-audit + secrets | 115 Regeln, 18 Dateien, keine Befunde |

Engine-Logs, Resultate und Screenshots liegen unter `build/evidence/rewind/`.
Die nativen Langrennen verwenden eingefrorene Archive; spätere kleine Änderungen
an Score-Tuning, Finish-Kamera, Post-Finish-Filter und Replay-Pause wurden durch
aktuelle Vertragstests beziehungsweise einen separaten nativen Bibliothekstest
geprüft. Es wird kein vollständiger Langrennen-Rerun jeder solchen Änderung behauptet.

Die verpflichtende Gesamtvalidierung wurde ausgeführt. Ein Lauf bestand die
Inhalts-/Lizenz- und 436 Lua-Prüfungen; sein damaliger Rewind-Negativtestfehler
wurde behoben und die Rewind-Suite erneut erfolgreich ausgeführt. Der jüngste
Gesamtlauf scheitert im vorhandenen `tests/tracks.lua` an Thunderforge:
11/12 KI-Fahrer innerhalb des Zeitlimits. Der direkte Vergleich mit gleicher Konfiguration und Seed ergab sowohl bei
geschlossenem als auch aktivem Recorder exakt 11/12 Finisher nach 1426,983 s.
Der Fehler tritt damit unabhängig von der Aufzeichnung auf. Die Gesamtvalidierung ist deshalb derzeit **nicht vollständig grün**. Die separat
ausgeführte Python-Gesamtsuite besteht im Repository-QA-Venv mit 287 Tests; ein
zusätzlicher Lauf mit dem unvollständigen System-Python scheiterte an fehlenden
Audio-Abhängigkeiten und ist kein erfolgreicher Referenzlauf.

## 10. Verbleibende Grenzen

- Physisches Steam Deck, Windows und menschliches Abhören der Audiomischung sind
  noch nicht geprüft. Für eine Performancefreigabe fehlen gerätespezifische
  Frametime-/GPU-/Draw-Call-Messungen.
- Dekorative Umgebungsanimationen und neu erzeugte Partikel sind nicht individuelle
  framegenaue Aufzeichnungen jedes ursprünglichen Effekts. Fahrbewegung, Wetter,
  Fahrer- und Boxen-Servicezustände stammen aus den Snapshots.
- Seltene natürliche Foto-Finishes und alle Kameravarianten wurden nicht in allen
  Strecken-/Wetterkombinationen nativ visuell abgenommen.
- Die kurze Clip-Aufzeichnung zeigt keine vollständige strategische Vorgeschichte
  eines Minuten zuvor begonnenen Undercuts; sie zeigt das bestätigte Ereignis im
  begrenzten Fenster. Es wird bewusst kein komplettes Rennen konserviert.
- HTML5-Persistenz und Videoexport sind nicht implementiert. Format-/Geometrie-
  Inkompatibilität führt sicher zur Ablehnung statt zur falschen Wiedergabe.
