# World-Theming — native Nachweise

Defold Engine 1.14.0 (a81dbb0), Linux. Die PNGs wurden unverändert aus der echten Engine/Xvfb-Ausgabe kopiert.
Alternative und ungültige Profile sind explizite Debug-Fixtures für die vorhandene Metal-Welt; keine zusätzlichen Produktionswelten.

## Verhalten

`contracts-1280x720.json`, `contracts-2560x1080.json` und `contracts-1024x768.json` enthalten je vier Varianten
(Standard, Metal, alternative Daten, ungültige Daten) und neun Ansichten. Kommandos, logische Buttonrechtecke,
Fokus, Disabled-Zustände und Komponentenpaletten bleiben pro Ansicht gleich. Main Menu und Settings behalten Default.
Jede Journey startet tatsächlich genau ein Warm-Up-Rennen: zwölf Fahrer, drei Runden und 173 Solo-HUD-Nodes.
Die Ergebnis-Fixture ist synthetisch und wird über die vorhandene Results-/Progression-Pipeline aufgebaut;
die Bilder warten bis zum vollständigen Ende der Detailanimation.

`native-checks.json` enthält Exitcodes und Befehle der nativen Prüfungen. Die `themes-*.txt` bestätigen die abschließende Matrix.
`production-sources.json` enthält die eingefrorenen geänderten Produktionsdateien. `protected-systems.json` bestätigt
136 unveränderte Core-/World-/Track-Dateien gegenüber dem Beginn dieser Iteration. Spielregeln, Profile und Eingabebindings wurden nicht erweitert.

`pure-theme-tests.txt`: 438 Theme- und 943 HUD-Prüfungen. `build.txt`, `pre-race.txt`, `input.txt`, `menu*.txt`,
`settings.txt`, `hud-weather.txt`, `results.txt`, `coop.txt`, `smoke.txt` enthalten die separaten Prüfresultate.
Der generische Renn-Smoke verwendet seine bestehende Fünf-Fahrer-Testfixture; die Theme-Journeys prüfen separat die Produktionszahl zwölf.
`semgrep.json`: 151 Python-Regeln, ein neues Python-Prüfskript, null Funde; keine behauptete Lua-Sicherheitsanalyse.

`validate.txt`: vollständiger Repository-Validator bestanden, 340 Lua-Quellen und 244 Python-Tests, Exit 0.
`SHA256SUMS` sichert alle Dateien dieses Nachweispakets; `PNG_SHA256SUMS` zusätzlich die 19 unveränderten Bilder.
`completion.json` enthält den Abschlussstatus.

## Bilder

- `theme-*-difficulty.png`: vier Profile, identische Auswahl-/Startpositionen.
- `metal-track-ultrawide.png`, `alternate-track-4x3.png`: Auswahl in weiteren Seitenverhältnissen.
- `metal-hud.png`, `alternate-hud.png`: Profilfarben im echten Renn-HUD.
- `metal-pause-4x3.png`, `metal-controls-ultrawide.png`: Core-Navigation mit Weltdekoration.
- `metal-results.png`, `alternate-results-4x3.png`: vollständig sichtbare Results mit festen Spieler-/Trophäen-/Aktionsrollen.
- `global-settings-default.png`, `global-main-default.png`: Default trotz alternativer Weltpalette.
- `hud-weather-*.png`: tatsächliche Sessions bei Clear, Heavy Rain, Heavy Snow und dunkler Umgebung.

## Grenzen

XTest und Linux uinput prüfen echte Engine-Eingaben; physische Controllerfamilien und andere Plattformen sind nicht abgenommen.
Keine FPS-/Draw-Call-/Gesamt-GPU-Speichermessung oder gezielte Blitzframe-/Blitzfrequenzanalyse.
`atlas-budget.json` misst den vorhandenen Preview-Atlas; die 50-Bild-Werte sind ausdrücklich Hochrechnungen.
Die Engine meldet wie in den archivierten Iterationen 2/3 beim Start `Unable to create engine web-server (-1)`
(siehe `engine-diagnostics.json`). Die nativen Prüfungen verwenden XTest/uinput und Logs, keinen Engine-Webserver;
in den abschließenden Theme-Sessions gab es keine Script-/Resource-Fehler.
