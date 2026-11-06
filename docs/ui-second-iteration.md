[EXECUTION CONTRACT]

# Riff Racers — zweite UI-Iteration

## Ziel und freigegebener Umfang

Am 4. November 2026 wurde die Fortsetzung mit Hauptmenü und Welt-/Streckenauswahl, danach Pause und HUD freigegeben.
Diese Ansichten übernehmen die neutralen Core-Rollen aus der ersten Iteration. Das bestehende Spiel bleibt spielbar;
zwölf Fahrer und 3/5/7/9/11 Runden, KI, Rennen, Touren, Freischaltungen, Spielstände und Defold 1.14.0 bleiben erhalten.
Keine Änderung an `game.project`, Dependencies, Track-/Roster-/3D-Assets oder `assets/source`.

## Geordnete Umsetzung

1. Vorhandene erste Iteration und fremde unversionierte Jax-/Kart-Arbeit erhalten. Gemeinsame native Button-Darstellung
   in `game/ui/common/buttons.lua` ergänzen; `view.button`, Fokus-/Hit-API und vorhandene Fonts weiterverwenden.
2. `main_menu/{panels,hud,layout}.lua` auf klare Core-Flächen, gleichbleibende Schriftgrößen und sichtbaren Fokus umstellen.
   Logo, Live-Bühne, fünf Aktionen, Controller-/Mausverträge und direkter Solo-Einstieg bleiben erhalten.
3. `common/setup/{tokens,flow,skin}.lua` um explizit gewählte Core-Darstellung erweitern; Track Select verwendet diese.
   `track_select/{world,track,rail,layout}.lua`: Core-Karten/Buttons, unterscheidbare Auswahl/Locks/Trophäen,
   verständlichere Streckenintensität und größere Statusschrift. Andere Setup-Screens behalten ihre Darstellung.
4. `pause/{model,screen,info}.lua`: Reihenfolge Resume, Settings, Retry, Track Select, Controls, Main Menu.
   Öffnerfokus, Pause-Besitz, sichere NO/YES-Dialoge und Resume-Guard erhalten; Core-Buttons wiederverwenden.
5. `hud/{tokens,layout,hud,w_weather,w_times,w_position,w_rivals,w_callouts,w_groove,w_guidance,w_speed,w_start,ui}.lua`: bessere Kontrastflächen,
   größere Nebentexte, tatsächliche Wettergrenzen, begrenzte Callouts und skalierte Layoutprüfung für 90/100/120 %.
   Daten-/Queue-/Audio-/Sessionlogik bleibt erhalten.
6. `coop/hud.lua` mit vorhandenem HUD-UI-Helfer und kleinen reinen Viewport-/Textableitungen angleichen.
   Die zwei Spieler bleiben getrennt, Wetter-/Timerinformationen werden aus derselben Session dargestellt.
   Keine doppelten Solo-Modelle, Listener oder Callout-Queues. Gemeinsames 256-Node-Limit einschließlich verborgenem Solo-HUD prüfen.
7. Betroffene Modelltests und native Probes auf die neue Pause-Reihenfolge migrieren. Native Bilder prüfen,
   Dokumentation und Herkunftsnachweise ergänzen, abschließenden vollständigen Validator ausführen.

## Validierung und Abnahme

- Reine Modell-/Layoutprüfungen: semantische Buttons, Pause-Reihenfolge/Bestätigungen/Fokus, HUD-Contentgrenzen und
  90/100/120 % bei 16:9, 4:3, 16:10 und Ultrawide; Split-Viewportgrenzen und unveränderte Richtungskonvention.
- Native `menu-shots`, `select-shots`, `shell-shots --cases pause`, `hud-shots`, `settings-hud-smoke`,
  `menu-smoke`, `menu-gamepad-smoke`, `pre-race-smoke`, `coop-smoke`; nur voneinander unabhängige Prüfungen parallel.
- Solo-/Co-op-HUD über heller/dunkler Umgebung und tatsächlichem Regen/Schnee prüfen. Kontrastflächen decken reale
  Anzeigen ab, wichtige Daten bleiben lesbar, keine unkontrollierte Vergrößerung der GUI-Node-Kapazität.
- `./tools/defold build`, `./tools/defold smoke`, `./tools/defold input-smoke`, `./tools/validate` und Semgrep-Review.
- Desktop-Linux mit Tastatur, Maus und virtuellem Gamepad. Physische Controllerfamilien, andere Systeme und
  vollständige GPU-Performance-Abnahme werden ausdrücklich getrennt dokumentiert.

## Nicht Teil dieser Iteration

Neue Fahrer-/Kartwahl, vollständiger Settings-/Dialog-Redesign, vollständige Co-op-Ergebnisüberarbeitung,
World-Theme-Resolver und globale Motion-/Audio-Migration bleiben spätere Pakete.

## Ergebnis und Prüfstand

Die zweite UI-Etappe ist umgesetzt und geprüft. Der vollständige Projektvalidator, der abschließende Defold-Build
und die gewählten nativen UI-/Renn-/Eingabeprüfungen sind bestanden. Keine produktive Gameplay-, Inhalts- oder Spielstandmigration war nötig.

Die [nativen Bild- und Prüfbelege](ui-second-iteration/evidence/README.md) sind archiviert.

| Prüfung | Tatsächlich geprüfter Umfang / Ergebnis |
|---|---|
| `./tools/defold build` | Bestanden auf dem endgültigen Quellstand, Defold 1.14.0. |
| `smoke`, `input-smoke` | Bestanden; Bullet/gültige Runden und tatsächliche Tastatur-Steuerung einschließlich Drift/Boost, Pause, Recovery, Restart. Der reguläre Smoke verwendet seine vorhandene Fünf-Fahrer-Fixture, keine veränderte Produktionsfahrerzahl. |
| `menu-smoke`, `menu-gamepad-smoke` | Bestanden; Menü-/Pause-/Settings-/Credits-Rückwege, Hold/Release, Wiederaufbau und echter Linux-Controllerpfad. |
| `pre-race-smoke --cases keyboard,gamepad` | Beide bestanden; alle fünf Tiers, Start-/Nebenaktionsverträge und Persistenz. |
| `coop-smoke` | Bestanden; Tastatur+Pad, zwei Pads, umgekehrter Beitritt, Analogwerte/Deadzone, Hotplug, Owner, Reconnect, Resize, Vollbildstart und Fünf-Strecken-Tour. |
| `settings-hud-smoke` | Abschließende Wiederholung bestanden; Solo 100/120 %, Co-op 120 %, 67 % Szenenauflösung bei nativer GUI, Strong UI Focus und partieller Analogtrigger. |
| `menu-shots` | Bestanden bei 1280×720, 1024×768, 1920×1080, 2560×1080; jeweils 86 Nodes, stabil nach Rückkehr. |
| `select-shots` | Fresh/Perfect bei 1024×768, 1920×1080, 2560×1080 bestanden; Fresh/Mixed zusätzlich bei 1280×720. Höchstens 168 Nodes in diesen Views. |
| `shell-shots --cases pause` | Bestanden bei 1280×720, 1024×768, 2560×1080, einschließlich aller drei Abbruchdialoge und verschachtelter Controls/Settings/Assists. Höchster besuchter View: bestehende Settings mit 312 Nodes in der Shell-GUI, getrennt vom 256-Node-Renn-HUD. |
| `hud-shots` | Live bei 1280×720, 1024×768, 2560×1080 bestanden; 13 synthetische Preview-Szenarien bei 1280×720. Zusätzlich fünf echte Wetter-Sessions, Bilder visuell geprüft. |
| `menu-finish-smoke` | Bestanden: echter Zwölf-Fahrer-/Drei-Runden-Abschluss, optionale Details, direkter Retry, ein Commit, erneut geladene Belohnungen. |
| UI-Modelle | Gemeinsamer bestehender UI-Block und finaler Gesamtvalidator bestanden; HUD 943 und HUD-Modell 172 Assertions, Pause 69, Difficulty/Assists 245. |
| Semgrep | 151 Python-Regeln auf 14 geänderten CLI-/QA-Dateien; keine neuen Befunde oder Parserfehler. Vier vorhandene, überprüfte lokale Subprozess-Aufrufe bleiben dokumentiert. |
| `./tools/validate` | **Bestanden, Exit 0**; 333 Lua-Dateien, Gameplay/Wetter/UI, Lizenzen und Source-Hashes, danach alle 244 Python-Tests. Laufzeit etwa 70 Minuten. [Vollständiges Protokoll](ui-second-iteration/evidence/validator-final.txt). |

### Was sich für Spieler ändert

- Hauptmenü, Welt-/Streckenkarten und Pause verwenden dieselben semantischen Farben: Cyan für die primäre
  Aktion, dunkle Flächen für weitere Aktionen, Gold als eigener Fokus-/Auswahlhinweis und Koralle für destruktive Aktionen.
  Das offizielle Logo, Streckenvorschauen und vorhandene Fonts bleiben erhalten. Es entstehen keine neuen Rasterassets.
- Die fünf Hauptmenüaktionen behalten ihre Position beim Fokussieren. Der Fokus verändert weder Schriftgröße
  noch Klickziel. Die erste Iteration mit direktem Solo-Einstieg und sofortigem Difficulty-Start bleibt erhalten.
- Track Select unterscheidet Streckenintensität von der Rennschwierigkeit. Lock-Gründe, Trophäen, Freischaltungen
  und NEW bleiben sichtbar; die gewählte Strecke in der Leiste ist vom aktuell fokussierten Aktionsbutton unterscheidbar.
- Settings steht im Pausemenü unmittelbar unter Resume. Abbruchaktionen behalten die Bestätigung mit sicherem
  Standardfokus auf KEEP RACE; dieser Knopf kehrt in das pausierte Menü zurück. Verschachtelte Controls/Settings
  stellen den Öffnerfokus wieder her.
- Wetter-/Straßentext, Timerlabels und mehrere HUD-Nebentexte sind größer. Die vier Kontrastflächen sind kompakt;
  Wetter- und Groove-Flächen schrumpfen bei fehlenden Zusatzzeilen. Callouts haben begrenzte Text-/Dekorationsbreiten.
- Solo und Co-op verwenden dieselben Farbrollen, Zeichenhelfer und Wetterbegriffe. Jeder Co-op-Spieler hat eigene
  Anker innerhalb seines Viewports. Es entstehen keine zusätzlichen Solo-Modelle oder Ereignisabonnements.

### Bedienaufwand

Gezählt werden diskrete Bestätigungen und Richtungseingaben bei bereits fokussiertem Standardknopf;
Ladezeit und Animation sind keine Eingaben. Mauswege und die Entfernung zu einer anderen Strecke variieren.

| Aktion / Startzustand | Vor dieser Iteration | Jetzt |
|---|---:|---:|
| Main Menu → Rennen, gültige aktuelle Strecke/Difficulty | 3 Confirm | 3 Confirm |
| Difficulty ändern und starten, Auswahl fokussiert | 1 Richtung + 1 Confirm | 1 Richtung + 1 Confirm |
| Pause → Settings, Resume fokussiert | 4× Down + Confirm = 5 | Down + Confirm = 2 |
| Laufendes Rennen → Settings | Pause + 4× Down + Confirm = 6 | Pause + Down + Confirm = 3 |
| Pause → Resume | 1 Back oder Confirm | 1 Back oder Confirm |
| Solo Results → Race Again, Aktionen verfügbar | 1 Confirm | 1 Confirm |

Der große Start-/Retry-Gewinn stammt aus der ersten Iteration. Diese Etappe verkürzt vor allem den Settings-Weg
und vereinheitlicht Darstellung/Lesbarkeit. Aus den Eingabezahlen wird keine gemessene Zeitersparnis abgeleitet.

### Technischer Umfang und Grenzen

`common/buttons.lua` erweitert die vorhandene native Buttondarstellung. `common/setup/skin.lua` schaltet die
Core-Darstellung ausdrücklich pro Screen ein; bestehende Settings-/Lobbyansichten werden dadurch nicht global
umgebaut. `hud/weather.lua` und `coop/hud_layout.lua` sind kleine reine Ableitungen, keine neuen Runtime-Systeme.
Bestehende Command-, Input-, Session-, Pause- und Speicherbesitzer bleiben zuständig.

Gemessen im nativen Settings-/HUD-Test: Solo-HUD **173 Nodes**, beide HUDs einschließlich ihrer Roots
**218 Nodes** innerhalb unverändert **256** erlaubter GUI-Nodes. Die erste HUD-Darstellung im Audit hatte
181 Solo-Nodes. Der Rückgang entsteht durch kompaktere Kontrastflächen; dies ist kein FPS- oder GPU-Benchmark.
Die reine HUD-Prüfung besteht mit **943** Token-, Geometrie-, Callout- und Ableitungsassertionen.
Der neue Co-op-Timer verwendet wie Solo die Zeit des jeweiligen Fahrers und bleibt nach dessen Zieleinlauf stehen,
auch wenn andere Fahrer noch unterwegs sind. Dafür gibt es eine gemeinsame reine Ableitung mit Regressionstest.
Die fünf deterministischen Tempozeilen des Gesamtvalidators stimmen exakt mit dem bestandenen Lauf der ersten
Iteration überein. Das ist ein [belegter Vergleich dieser Rennwerte](ui-second-iteration/evidence/gameplay-baseline-comparison.txt),
keine Behauptung eines vollständigen Hashvergleichs aller möglichen Gameplayzustände.

Die vollständige Settings-/Status-/Dialogmigration, ein sicherer Bestätigungsweg beim Verlassen des Reconnect-Screens,
Co-op-Ergebnisgestaltung, Theme-Resolver und eine gemeinsame Motion-/Audio-Policy bleiben offen. Vorhandene
Mappinghinweise im Footer werden nicht ausgeblendet. Keine Garage, Fahrer- oder Kartwahl wird wieder eingeführt.
Neue musikalische Welten und ihre Genres werden hier nicht festgelegt.

Die automatisierte Abnahme ersetzt keine physischen Controllerfamilien, andere Betriebssysteme,
GPU-Profilierung oder Nutzertests. Lange lokalisierte Texte und tatsächliche Blitzpeak-Frames benötigen
weiterhin eine gesonderte Abnahme; normale Regen-/Schnee-/dunkle Rennaufnahmen beweisen diese Fälle nicht.

### Einordnung in den gesamten Masterplan

Die Kriterien beziehen sich auf [AC01–19 des Audits](ui-ux-audit.md#14-acceptance-criteria).
Eine erfolgreiche Etappe ist keine vollständige plattformübergreifende Release-Abnahme.

| Kriterium | Stand nach erster und zweiter Iteration |
|---|---|
| AC01–03 · schneller Start und unmittelbare Auswahl | Umgesetzt; native Tastatur-/Gamepad-Journeys und Difficulty-/Launch-Modelle prüfen den Vertrag. |
| AC04 · zwölf Fahrer und verbindliche Runden | Geschützt durch unveränderte Core-/Contentdaten und bestehende Kombinationsprüfungen. |
| AC05 · keine unbeabsichtigte Bestätigung | Paket-Probes prüfen Hover, Nebenaktionen und gehaltenes Confirm über Übergänge. |
| AC06 · direkte Solo-Ergebnisaktionen | Erste Iteration; echter Rennabschluss, Commit-once, Retry und Persistenz wurden erneut geprüft. |
| AC07 · vollständige Gerätepfade | Native Linux- und virtuelle Controllerpfade geprüft; physische Familien und andere Systeme offen. |
| AC08 · Fokus / Auswahl / Rückkehr | Migrierte Ansichten und verschachtelte Pause-Rückwege geprüft; globaler Style-Rollout noch offen. |
| AC09 · vollständige Formate / Safe Area | Vier native Menüformate und ausgewählte HUD-/Pauseformate; sieben reine Layoutformate. Vollständige globale Matrix offen. |
| AC10 · Kontrast | Core-Tokenprüfungen plus visuelle Wetterbelege; Messung transparenter Pixel bei tatsächlichem Blitzpeak offen. |
| AC11 · HUD-Skalierung / Co-op | Reine Geometrie bei 90/100/120 %; native Live-Anwendung bei 100/120 % einschließlich Co-op und tatsächlicher Nodezahl. |
| AC12 · gemeinsame Ruhe-/Feedbackregeln | Globale Motion-/Audio-Migration offen; bestehende Präferenzen bleiben erhalten. |
| AC13 · Pause-Stack und Besitzer | Native Menü-, Eingabe-, Co-op- und Settings-/HUD-Prüfungen decken Freeze, Owner und Rückkehr ab. |
| AC14 · Gameplay unverändert | Keine Core-/Content-/Weltänderungen; Gameplay-Smoke und vollständiger Validator sind Teil der Paketprüfung. |
| AC15 · Save-Fehler / Status | Solo-Notice aus erster Iteration; vollständige gemeinsame Status-/Dialogdarstellung und alle Fehlerpfade bleiben eigene Abnahme. |
| AC16 · Theme-Fallback / Testtheme | Resolver noch offen; Core-Rollen sind dafür vorbereitet. Kein fertiges Themesystem behauptet. |
| AC17 · Defold und autoritative Checks | Defold 1.14.0, keine neue Runtime-Abhängigkeit; vollständiger Abschlussstand ist oben protokolliert. |
| AC18 · Node-/Textur-/Profilingbudget | Main-Reentry und kombiniertes HUD gemessen; umfassendes GPU-/Texturprofiling offen. |
| AC19 · lange / lokalisierte Texte | Vorhandenes Fit/Wrap wiederverwendet; reale deutsche UI und Glyphenabnahme offen. |
