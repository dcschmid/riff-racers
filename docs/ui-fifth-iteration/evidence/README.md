# Animation und Feedback — Nachweise

Defold 1.14.0, echter Linux-Engineprozess unter Xvfb; XTest sowie Linux uinput für virtuelle Controller.
Die Bilder wurden unverändert aus der Engine-Ausgabe kopiert. `PNG_SHA256SUMS` sichert die zehn ausgewählten PNGs.

## Verhalten und Darstellung

- `visual-*.json`: aktive und ausgelaufene Marker in 1280×720, 2560×1080 und 1024×768; tatsächliche `gui.get_size`-Werte
  bestätigen unveränderte Buttonboxen und angewendete Markerbreite. Leere Klickziele bestätigen nichts; gesperrte Ziele bleiben gesperrt.
- `difficulty-response-*.png` / `difficulty-settled-*.png`: sofortige Auswahl-/Rundeninformation, kurzer Unterlinienimpuls und Ruheposition.
- `cue-profiles.json`: tatsächlich gespielte UI-Stimmen mit Bank, Kategorie, Gain und Pitch für Metal, alternative Debug-Daten und ungültiges Profil.
  Main Menu stellt Default wieder her. Keine zusätzliche Welt wird registriert.
- `results-tail-session.txt`: Perfect-Set-Mehrklang wird nach seinem ersten Teil durch den Rückweg ins Hauptmenü abgebrochen;
  keine späten Reveal-Cues, globale Audioqueue leer. Bereits gestartete Sounds dürfen natürlich ausklingen.
- `theme-contracts.json`: weiterhin identische Aktionen, Rechtecke, Fokus und Core-Komponentenpaletten über vier Themes.
  Die echten Rennen dieser Matrix haben zwölf Fahrer, drei Warm-Up-Runden und 173 Solo-HUD-Nodes.
- `countdown-go.png` / `finish-bright.png`: native Start-/Finish-Vorschau nach Absicherung des optionalen Diagnosefelds.
  Diese Szenarien haben absichtlich synthetische Rennwerte; sie sind keine behaupteten Spielerbestzeiten.

## Native Audioaufnahme

`ui-enabled.wav` und `ui-muted.wav` sind Ausschnitte einer echten Engine-Aufnahme auf einem isolierten PipeWire-Null-Sink.
Der Test bedient den realen Settings-UI-Fader bis null und navigiert anschließend weiter. `audio-contract.json` enthält
Sample-Rate und RMS: hörbare UI-Sequenz etwa 0,0154, danach RMS 0. `audio-session.txt` bestätigt tatsächlich gespielte UI-Stimmen
und den Faderwert. Kein Ton wird für diese Aufnahme an die Lautsprecher geroutet. Dies ist keine formale Klangqualitäts- oder Latenzmessung.

## Prüfung und Integrität

`pure-ui.txt`: vorhandener vollständiger UI-Modellblock plus 51 neue Feedback-Prüfungen.
`feedback-*.txt`, `cue-profiles.txt`, `pre-race.txt`, `theme-matrix.txt`, `menu*.txt`, `settings.txt`, `results.txt`,
`hud.txt`, `coop.txt`, `smoke.txt`, `build.txt` enthalten die bestandenen Einzelprüfungen; Befehle/Exitcodes in `native-checks.json`.
Der bestehende generische Renn-Smoke hat seine Fünf-Fahrer-Testfixture; die Produktionszahl zwölf wird separat verifiziert.
`semgrep.json`: 151 Python-Regeln auf dem neuen Prüfskript, null Funde; keine behauptete Lua-Sicherheitsanalyse.

`production-sources.json` enthält 13 eingefrorene geänderte/neue Produktionsdateien. `protected-systems.json` bestätigt 159
unveränderte Core-/World-/Track-/Audio-/Quell-/Binding-Dateien gegenüber dem Beginn dieser Iteration.
`validate.txt`: vollständiger Repository-Validator bestanden, 342 Lua-Quellen und 244 Python-Tests, Exit 0.
`completion.json` dokumentiert den Abschluss; `SHA256SUMS` sichert alle Dateien dieses Nachweispakets.

## Grenzen und Vorläufe

Keine physische Controllerfamilien-, Windows-/HTML5-, vollständige Lokalisierungs- oder GPU-/FPS-Abnahme.
Ein Testvorlauf erwartete eine UI-Stimme noch während des bestehenden Voice-Limits nach einem Screenwechsel; der Test wartet nun 400 ms,
das Spiel bekommt keine zusätzliche Sperre. Die HUD-Vorschau fand ein optionales, vorher ungesichertes `session.difficulty`-Diagnosefeld;
dies ist behoben und Start/Finish bestehen anschließend. Die finale Abnahme verwendet die korrigierten Läufe.

Wie in den vorigen Iterationen meldet die Engine in den nativen Sessions den optionalen Webserver-Startfehler
`Unable to create engine web-server (-1)` (siehe `engine-diagnostics.json`). Die Prüfungen verwenden native Eingaben, Logs und
Audioaufnahme statt des Webservers. Finale Theme-/Feedback-Sessions enthalten keine Script-/Resource-/Sound-Fehler.
