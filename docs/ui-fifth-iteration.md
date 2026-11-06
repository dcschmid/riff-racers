[EXECUTION CONTRACT]

# Riff Racers — fünfte UI-Iteration: Animationen und Feedback

**Abgeschlossen und geprüft am 4. November 2026.**

## Ziel und Grenzen

Freigegeben: kurze, verständliche Auswahl-/Bestätigungsrückmeldung und wartbare UI-Klänge über den vorhandenen Mixer.
Bestehende Übergänge und Countdown-/Results-Inszenierung werden wiederverwendet. Keine neuen Wartezeiten oder Scrollwege.
Defold 1.14.0, zwölf Produktionsfahrer, 3/5/7/9/11 Runden, Gameplay, Inputownership, Profile, Ressourcen und bisherige Arbeit bleiben erhalten.
Keine Änderung von `game.project`, Dependencies, Assets, World-/Trackdaten oder Audio-Core-Systemen.

## Befund und geordnete Umsetzung

1. Vorhandene Motion-/Setup-/Chrome-/HUD-/Results-Module, Audio-Fassade, Mixer und reale Cue-Definitionen prüfen;
   Hashbaseline und Arbeitsbaum sichern. Es gibt bereits kurze zeitgesteuerte Übergänge; kein neuer Animationsmanager nötig.
2. Das private Button-Styling aus dem fast 200-zeiligen `common/view.lua` in `common/button_style.lua` auslagern.
   Fokus weiterhin über vorhandenes `b.k`, gemeinsame 55-ms-Zeitkonstante; kurzer 120-ms-Impuls nur auf bestehenden Markern.
   Keine Änderung von Buttonbox, Trefferfläche, Textposition, Rolle oder Aktion. `view.target` markiert echte Auswahlversuche;
   `view.command` bleibt eine seiteneffektfreie Abfrage. Keine Timer/Tween-Callbacks oder zusätzliche GUI-Nodes.
3. Difficulty-Commit über `common/feedback.lua` kurz bestätigen: ausgewählte Unterlinie wird vorübergehend stärker.
   Informationen und Auswahl wechseln weiterhin sofort. Nur echte Wechsel lösen den Impuls aus; Rebuilds erhalten dessen Uhr.
4. World-Themes um optionales `ui_cues` erweitern: nur Gain 0–1 und Pitch 0,9–1,1 für vier vorhandene UI-Cues
   (`navigate`, `confirm`, `back`, `disabled`). Keine Dateipfade, Musik-, Bank-, Status-, Layout- oder Timing-Overrides.
   `common/audio.lua` bleibt Fassade über dem vorhandenen UI-Mixer; Shell setzt/entfernt nur den aktuellen Datenkontext.
   Globale Screens verwenden Default, Race/Boot räumen den Kontext ab. Keine neuen Genres oder Klangassets.
5. Solo-Results: bestehende mehrteilige Cue-Definitionen in zeitgestempelte Einträge expandieren und an die vorhandene View-Uhr binden.
   Bei Wechsel/Skip/Rebuild keine späten oder doppelten Dekorationsklänge. Score, Commit, Musik-Hooks und Co-op-Klassifikation bleiben bei ihren Besitzern.
6. Reine Tests für Abbruch, Rebuild, leere/gesperrte Ziele, Konfigurationsgrenzen und Cue-Lifetime; native Frames und Eingaben,
   tatsächliche UI-Bank-/Mixer-Zuordnung und Audioausgabe prüfen. Danach eingefrorener Stand, vollständiger Validator,
   Build/Smoke und passende Menü-/Gamepad-/Setup-/Results-/Settings-/Co-op-Regressionen. Keine parallelen Builds oder Gamepad-Engines.

## Abnahme

- Keine neue Eingabesperre, zusätzliche Bestätigung oder Änderung von Start-/Zurück-Positionen.
- Markerimpuls endet nach 120 ms; ein leerer Pointerklick bestätigt nichts, gesperrte Ziele bleiben gesperrt.
- Fokus/Auswahl bleiben visuell unterscheidbar; Rollen und bestehende Kontrastflächen bleiben Core.
- Theme-Klänge verwenden ausschließlich vorhandene nicht geloopte UI-Cues und respektieren UI-/Master-Lautstärke.
- Globale Ansichten fallen auf Default zurück; ungültige Theme-Felder werden abgewiesen bzw. auf Default zurückgeführt.
- Solo-Results-Dekorationsklänge können den Screen nicht überleben, weder Musik noch Progression bekommen eine zweite Verwaltung.
- Keine neuen Fonts, Texturen, GUI-Nodes, Engines, Frameworks oder Save-Felder.
- `./tools/validate`, `./tools/defold build`, `smoke`, relevante native Prüfungen und Semgrep bestehen; Nachweise und Grenzen dokumentieren.

## Umsetzung

- `common/button_style.lua` enthält das vorher private Styling aus `view.lua` und verwendet dessen vorhandene Nodes.
  Der neue Marker ist maximal zwei Canvas-Einheiten breiter; Box, Label, Palette, Fokus, Disabled-Zustand und Kommandos bleiben bei ihren Besitzern.
  `view.lua` bleibt mit 179 Zeilen unter der Modulgrenze. Die Fokus-Zeitkonstante ist einheitlich `core.motion.focus=.055`.
- `common/feedback.lua`: reine, begrenzte Cue-Optionen und kurze numerische Impulsfunktion. Eine einzelne `carry.response`
  enthält Kommando, Art und Zeit. Neue Eingaben ersetzen sie; ein Rebuild erhält die Zeit, ein neuer Screen hat keine alte Antwort.
  Ein leerer Pointerklick erzeugt keinen Impuls auf dem zuletzt fokussierten Button. `view.command` hat weiterhin keine Feedback-Nebenwirkung.
- Difficulty verstärkt bei einer echten Auswahl kurz die vorhandene untere Markierung (3 → maximal 6 Einheiten); Daten wechseln sofort.
  Der Start-Button und die vorhandenen Übergangs-/Eingabegates werden nicht verändert. Es gibt keine zusätzliche Wartezeit.
- `ui_themes.lua` / `theme.lua`: optionales `ui_cues` mit ausschließlich den vorhandenen vier semantischen Cue-IDs.
  Metal nutzt kleine Pitch-/Gain-Variationen; die globale Standardoberfläche behält die nativen Cue-Defaults einschließlich Zufallsvariation.
  Ungültige Cue-Daten machen das Profil ungültig und führen auf Default. Aufgelöste Optionen sind frische Datenkopien.
- `common/audio.lua` reicht nur vorhandene Optionen an `core/audio/service.play_ui` weiter. Die Shell setzt ausschließlich
  den Vordergrund-Datenkontext und räumt ihn bei Race/Boot/Final ab. Master-/UI-Fader, Voice-Limit, Cooldowns, Bank, Ressourcen,
  Musik-Hooks und Audioservice werden nicht ersetzt. Bereits ausgelastete UI-Stimmen bleiben dem bestehenden Voicelimit unterworfen.
- Solo-Results nutzt `cues.expand` / `cues.step` mit dem vorhandenen Page-Clock-/Played-Ledger. Einzelne Mehrklang-Einträge
  werden erst an ihrem Zeitpunkt gespielt. Ein Seitenwechsel verwirft den ungespielten Rest; Skip verbraucht ihn stumm,
  Rebuild/Revisit spielt nichts doppelt. Bereits angespielte Klänge klingen normal aus. Die bisherige API `cues.play` und
  die separate Co-op-Klassifikationsroutine bleiben kompatibel; die Solo-Reveal verwendet keine globale Delay-Queue mehr.

## Prüfung und Nachweise

51 neue reine Feedback-Prüfungen sowie der vorhandene UI-Modellblock bestehen. Der native Erstlauf bestätigt aktive und
abgelaufene Marker anhand tatsächlich angewendeter GUI-Größen, unveränderte Boxmaße, gesperrte/leere Ziele und den UI-Audiokanal.
Ultrawide und 4:3 sowie Metal/alternative/ungültige Cue-Profile bestehen; Main Menu stellt Default wieder her.

Die native PipeWire-Aufnahme läuft über einen isolierten Null-Sink statt die Lautsprecher. Eine normale UI-Sequenz liefert
Audio-RMS etwa 0,0154; nach tatsächlichem Herunterstellen des UI-Faders auf null über Settings ergibt die weitere Navigation RMS 0.
Das bestätigt reale Wiedergabe und Mixer-Stummschaltung; es ist keine formale Klangqualitäts-/Latenz- oder physische Controllerabnahme.
Eine anfängliche Testannahme wartete nach Main Menu nicht auf freie UI-Stimmen; der korrigierte Prüfablauf wartet im Test 400 ms.
Es wurde dafür kein Voicelimit oder Menü-Gate im Spiel verändert.

Der Countdown-Vorschautest fand außerdem eine bereits im vorherigen Diagnosepfad ungesicherte optionale Referenz:
synthetische HUD-Sessions haben kein `session.difficulty`. `hud/hud.lua` prüft dieses Feld nun vor dem Protokollieren;
reale Rennregeln, Countdown und Difficulty-Daten bleiben unverändert. Die drei nativen Start-/Finish-Szenarien bestehen danach.

Der eingefrorene Stand ist vollständig geprüft: **342 Lua-Quellen und 244 Python-Tests, Exit 0**. Auch Build, finaler
Renn-Smoke, Setup mit Tastatur/virtuellem Gamepad, Theme-Matrix, Menü/Gamepad, Settings, Results einschließlich Perfect/Skip,
HUD Start/Finish und Co-op über fünf Tracks bestehen. Semgrep: 151 Python-Regeln auf dem neuen Prüfskript, null Funde.
159 geschützte Dateien sind unverändert; die 13 betroffenen Produktionsdateien stimmen mit der Hashfreeze überein.
`game.project`, Eingabebindings, Profile-/Audio-Core- und Spielregeln bleiben erhalten.

[Nachweispaket mit Bildern, WAVs und Protokollen](ui-fifth-iteration/evidence/README.md),
[vollständiger Validator](ui-fifth-iteration/evidence/validate.txt), [Prüfsummen](ui-fifth-iteration/evidence/SHA256SUMS).

Die native Abnahme verwendet Linux/Xvfb, XTest und uinput. Physische Controllerfamilien, andere Plattformen, vollständige
Lokalisierung, formale Barrierefreiheitskonformität und GPU-/FPS-/End-to-end-Latenzmessung sind damit nicht behauptet.
Die bereits aus früheren Iterationen bekannte optionale Engine-Webserver-Startdiagnose ist im Nachweispaket dokumentiert;
die finale UI-/Audio-Prüfung verwendet diesen Webserver nicht. Kein Script-/Resource-/Sound-Fehler in den finalen Feedback-Sessions.
