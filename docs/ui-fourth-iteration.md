[EXECUTION CONTRACT]

# Riff Racers — vierte UI-Iteration: World-Theming

**Abgeschlossen und geprüft am 4. November 2026.** Der World Theme Layer ist implementiert; die Core-Bedienung bleibt konsistent.

## Ziel und Grenzen

Freigegeben am 4. November 2026: konfigurierbarer World Theme Layer über dem bestehenden neutralen Core-UI.
Nur die tatsächlich registrierte Metal-Welt bekommt eine Zuordnung. Neue Genres, Welten, DLC-Berechtigungen,
Assets, GUI-Kopien, externe Frameworks, Audio-/Gameplay-Systeme oder Preferences werden nicht eingeführt.
Defold 1.14.0, zwölf Fahrer, 3/5/7/9/11 Runden, Spielstände, Eingaben und vorhandene Arbeit bleiben erhalten.
Keine Änderung von `game.project`, Dependencies oder `assets/source`.

## Architekturentscheidung nach Prüfung

`worlds.json` hat nur `metal`; der Generator reicht Weltmetadaten weiter, braucht hier jedoch keine Schemaänderung.
Eine kleine reine `game/content/ui_themes.lua` mit Profilen und Welt-ID-Zuordnungen genügt. Die generierte
`registry.lua` und Welt-/Trackkonfiguration bleiben unverändert. `common/theme.lua` löst nur Darstellungsdaten auf:
dekorative Akzent-/Zweitfarbe, dunklen Hintergrund, vorhandenes Motiv und Atmosphäre-Deckkraft.
Optional dürfen bestehende Trackfarben übernommen werden. Unbekannte/ungültige Themes fallen auf Core zurück.

Core-Text, Kontrastflächen, Warnungen, Fokus/Auswahl, CTA-Palette, Geometrie, Reihenfolge und Timing sind keine
Theme-Felder. Ein Theme lädt keine Sammlung oder Ressource und verändert keine Musik-/Audio-Lifetime.
Optionale World-UI-Soundvarianten bleiben beim späteren Motion-/Audio-Paket und dem vorhandenen UI-Mixer.

## Geordnete Umsetzung

1. Arbeitsbaum/Hashbaseline sichern; echte Registry, Generator, Theme-ähnliche Farbnutzung und Showcase-/Audio-Verträge prüfen.
2. Reine Theme-Daten, Resolver/Validierung und einheitliche Farb-/Kontrastableitung ergänzen. Nur erlaubte dekorative Felder;
   mindestens 3:1 für den abgeleiteten primären Akzent und 4,5:1 für Akzenttext gegen die geprüften dunklen UI-Flächen.
3. Setup-Atmosphäre, Track-/World-Vorschaudekoration, Pause-/Controls-Hintergründe, Results-Wellen und Solo-HUD-Dekoration
   verbinden. Globale Main-/Settings-Ansichten bleiben Default. Bestehende Nodes, Fonts und Texturen weiterverwenden.
4. `content/catalog.lua` um einen kleinen Showcase-Lookup erweitern; `app/flow.lua` lädt den tatsächlich ausgewählten
   registrierten Showcase oder einen vorhandenen Fallback. Theme-Resolver und Loader bleiben getrennt.
5. Vorhandene UI-/HUD-Tests um echte Theme-Invarianten erweitern. Eine reine alternative Testdefinition beweist Erweiterbarkeit,
   ohne eine zusätzliche Produktionswelt zu registrieren. Ein opt-in Entwicklungsprobe verbindet dieselbe Definition nativ.
6. Archive neu bauen; gleiche Aktionen/Bounds über Default, Metal, Testpalette und ungültiges Theme prüfen. Native Bilder,
   Node-/Atlasbudget, Gesamtergebnisse und Erweiterungsanleitung dokumentieren.

## Abnahme

- Ein Default und ein Metal-Profil; keine neue Genre-/Weltbehauptung, keine duplizierten Screens.
- Unbekannte/ungültige Theme-ID und verbotene Rollen führen sicher auf Default; Core-Tokens bleiben unverändert.
- Themewechsel ändert weder Buttons/Focusgraph/CTA-Bounds noch Launch-, Save-, AI- oder Rewarddaten.
- Farbableitung und Validierung sind in reinem Lua prüfbar; globales UI bleibt genreunabhängig.
- Auswahl/HUD/Results zeigen dieselbe freigegebene Ableitung; Statusfarben und HUD-Kontrastflächen bleiben Core.
- Registrierte Showcase-Auswahl/Fallback verursacht keine Kopplung an Theme-Daten oder neue Ressourcen.
- `./tools/validate`, `./tools/defold build`, `smoke`, relevante Menü-/Gamepad-/Setup-/HUD-/Results-/Co-op-Prüfungen
  und Semgrep bestehen; native Quellen/Bilder werden tatsächlich geprüft. Builds werden nicht parallel geschrieben.
- Vorhandene Preview-Atlasgröße messen; 50-Track-Projektion als Schätzung kennzeichnen, keine neue Streamingarchitektur vorwegnehmen.

## Umsetzung

- `game/content/ui_themes.lua`: reine Profile `default` / `metal` und Zuordnung `metal → metal`.
- `game/ui/common/theme.lua`: erlaubte Felder prüfen, Welt-ID auflösen, Default-Fallback und frische Farbtabellen liefern.
- `game/ui/common/theme_color.lua`: RGB-/Endlichkeitsprüfung, dunkle Hintergründe, Akzent- und Textkontrast.
  Lineares sRGB statt einer bloßen RGB-Helligkeitsschätzung; neben Core-Flächen wird auch der vorhandene
  80-%-HUD-Scrim über reinem Weiß geprüft. Transparente Konzert-Overlays benötigen weiterhin visuelle QA.
- Bestehende `setup/flow`, `scene`, `skin` und `main_menu/ambience` verwenden das aufgelöste Theme.
  Track-Auswahl, Difficulty und setup-/pausenbezogene Assists reichen Welt und vorhandene Track-Akzente weiter.
  Main Menu, Settings, Credits und Lobby lösen weiterhin Default auf. Globale 3D-Showcase-Art bleibt die vorhandene Metal-Szene;
  diese Iteration ersetzt keine 3D-Bühne oder Intro-Grafik und behauptet dafür keine Genre-Neutralität.
- `chrome`, Pause und Controls trennen dekorativen Hintergrund/EQ von unveränderten Core-Aktionsrollen.
  Tour-Abschlussmarker bleiben Core, während die Welt-Vorschaudekoration thematisierbar ist.
- Results verwendet dieselbe Welt-/Track-Auflösung für Hintergrund und Wellen; Status, Spielerzeilen, Trophäen und Aktionen bleiben Core.
- HUD löst Farben einmal bei Session-Neustart auf. Keine Theme-Auflösung pro Frame, keine weiteren Session-Listener.
  `hud/tokens.lua` erhält seine öffentliche Accent-API, delegiert die gemeinsame Farbmathematik und nutzt Core-Cyan als Fallback.
- `catalog.showcase(index)` liefert einen tatsächlich registrierten Showcase oder vorhandenen Fallback. `flow.showcase`
  verwendet den ausgewählten Index. World-Confirm aktualisiert den Showcase über den vorhandenen Controller-/Loader-Pfad;
  Browsing allein lädt keine neuen Collections. Ohne verfügbaren Showcase bleibt die GUI auf ihrem Hintergrund bedienbar.
- `game/ui/theme_probe.lua` ist eine explizite Debug-Fixture (`racing.ui_theme_probe`). Sie liefert alternative/ungültige
  Daten und native Aktions-/Geometrie-/Core-Farbdiagnostik; `build_info.dev_config` deaktiviert sie in Release-Builds.
  Sie registriert keine Welt und schreibt keine Preferences. `tools/validation/theme_probe.py` vergleicht dieselben Aktionen
  in vier Varianten und prüft den echten Rennstart mit zwölf Fahrern und drei Runden.

## Weitere registrierte Welt ergänzen

1. Die Welt samt Track-/Preview-/Showcase-Ressourcen über die vorhandene Content-Pipeline registrieren; generierte Registry nicht editieren.
2. Ein Profil in `ui_themes.lua.themes` anlegen und die echte Welt-ID in `worlds` zuordnen. Ohne Zuordnung erscheint Default.
3. Erlaubte Felder: `accent`, `secondary`, `background` (RGB 0–1, optional Alpha exakt 1), `motif` (`waveform` oder `stage`),
   `ambience` (0–1), `track_accents` (Boolean). Keine Fokus-, Warn-, Font-, Layout- oder Input-Felder.
   Fehlende Werte erben Default. Nur die zentrale Welt-ID-Zuordnung entscheidet: Katalogwelt und Session-Welt haben
   unterschiedliche Datenformen und müssen trotzdem dasselbe Profil erhalten.
4. `track_accents=true` erlaubt vorhandene `track.overlay.environment.accent`-Farben; HUD liest die bereits aufgelöste Session-Umgebung.
   Sonst bleibt das Profil unabhängig von Track-/3D-Farben. Kein Theme-Code verändert diese Umgebungsdaten.
5. `./tools/validate` validiert Profile und Zuordnungen gegen die echte Registry. Neue Welt nativ in Auswahl, Start, HUD,
   Pause und Results prüfen. Assets-/Atlasbudget separat prüfen. UI-Soundvarianten bleiben Arbeitspaket 9.

## Ressourcenbudget

Fünf vorhandene Preview-PNGs mit jeweils 1280×720 liegen unverändert in einem kompilierten 4096×2048-Atlas.
Die gemessene `.texturec` hat 33.554.432 Byte Pixelpayload (32 MiB), plus 49 Byte Header; dies ist keine Messung des gesamten GPU-Speichers.
Ein einfaches Hochrechnen auf zehn solche Atlanten ergibt 320 MiB; 50 RGBA-Bilder ohne Packverlust ergeben bereits rund 175,8 MiB.
Beides sind Schätzungen, keine tatsächlich implementierte 50-Track-Residenz. Vor Vollspiel/DLC-Ausbau Preview-Auflösung,
Atlas-Seitengrenzen und Ressourcen-Lifetime separat profilieren. Diese Iteration fügt keine Textur, keinen Font und keine Theme-Screenkopie hinzu.

## Grenzen der Abnahme

Die Fenster-/Controller-Prüfungen laufen im echten Linux-Engineprozess unter Xvfb/XTest bzw. über Linux uinput mit virtueller Xbox-Zuordnung.
Das ist kein physischer Controller-Familientest und keine GPU-/Draw-Call-/FPS-Messung. Die Wetterbilder zeigen Clear, Heavy Rain,
Heavy Snow, dunkle Cathedral-Umgebung und Machine Reign mit Heavy Rain; ein gezielt erfasster Blitzframe oder eine Blitzfrequenzanalyse
gehört nicht zu diesem Nachweis. Zusätzliche Worlds/DLCs sind nicht registriert, daher beweisen alternative Debug-Daten die Datenanbindung,
keine fertige neue Musikwelt. Die bisherige 3D-Showcase-Art, Audio und Core-Spielmechanik bleiben bestehen.

## Prüfung und Nachweise

Die native Abnahme ist bestanden. [Bildnachweise und Protokolle](ui-fourth-iteration/evidence/README.md) enthalten die finale Matrix
mit neun Ansichten × vier Profilen × drei Formaten, die separaten Menü-/Input-/Co-op-/Wetter-/Results-Läufe, den abschließenden
Renn-Smoke, Build, Semgrep sowie die eingefrorenen Produktionsquellen. Relevante native View-Maxima: Main 86, World/Track 152,
Difficulty 110, Pause 77, Controls 149, Results 166, Settings 271; Solo-HUD 173. Das sind Messwerte dieser Fälle,
keine Behauptung über alle Kombinationen oder den gesamten Engine-/GPU-Speicher.

Bestanden: 438 reine Theme-Prüfungen und 943 HUD-Prüfungen; beide greifen auf die tatsächlichen Module zu.
136 Core-/World-/Track-Dateien stimmen mit der Hashbaseline überein. `game.project` und Eingabebindings bleiben unverändert.
Der vollständige `./tools/validate` ist bestanden: **340 Lua-Quellen und 244 Python-Tests, Exit 0**.
[Vollständiges Protokoll](ui-fourth-iteration/evidence/validate.txt) und [Prüfsummen](ui-fourth-iteration/evidence/SHA256SUMS).

Vorläufe haben zwei Grenzen des neuen Prüfwerkzeugs und einen Integrationsfehler aufgedeckt: frische Menüprofile starten
auf Headliner; Defold kürzt lange Logzeilen (darum werden Buttonpaletten kompakt als RGBA-Hex protokolliert); und im
Main Menu war `theme` bereits der Name einer GUI-Gruppe. Aufgelöste Darstellungsdaten heißen deshalb auf Views `ui_theme`.
Der korrigierte native Test umfasst nun auch Controls sowie den Rückweg Results → Main Menu und prüft dort Default.
Die Theme-Zuordnung bleibt zentral nach Welt-ID, damit Katalog- und Session-Weltdaten dasselbe Profil erhalten.
Nur die abschließenden Läufe werden als Abnahmen gewertet.

Der Theme-Test vergleicht neun Ansichten: World, Track, Difficulty, HUD, Pause, Controls, Settings, Results und Main Menu.
Er protokolliert echte Button-Kommandos, Rechtecke, Fokus und Komponentenpaletten (RGBA-Hex). Zusätzlich werden zwölf
Racer, drei Warm-Up-Runden, genau ein Launch und 173 Solo-HUD-Nodes aus der echten Session/Laufzeit geprüft.
Drei Fenstergrößen decken 16:9, Ultrawide und 4:3 ab; Standard, Metal, alternative Debug-Daten und ein ungültiges Profil
werden je Format durchfahren. Ein Bild allein gilt dabei nicht als Verhaltensnachweis.
