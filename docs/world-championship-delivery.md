# World Championships & Racing Career — Implementierungsbericht

Die Fahrerauswahl und Karriereansicht wurden anschließend visuell überarbeitet. Aktuelle Screenshots und Prüfungen: [visuelle Überarbeitung](career-presentation-redesign.md). Die hier archivierten Nachweise dokumentieren die ursprüngliche Systemimplementierung.

Implementiert im bestehenden Defold-1.14.0-Projekt. Die bestätigte Registrierung bleibt erhalten: Mika Blaze 01, Kira Pulse 02, zwölf stabile Fahrer-IDs. Keine Änderungen an Fahrphysik, KI-Balancing, Streckengeometrie, Wetter, Pitstops oder bestehenden 3D-Assets.

## Punkte und Meisterschaften

Die zentrale Punktetabelle in `foundation/results.json` vergibt 25/20/16/13/11/9/7/5/4/3/2/1 Punkte; DNF und DSQ erhalten null. Nur der bestehende finalisierte Zieleinlauf wird übernommen. Jede Welt besitzt eine eigene fünfteilige Serie mit gesperrtem Fahrer und Schwierigkeitsgrad. Instanz-ID, gespeicherte Sequenz und feste Renn-ID verhindern doppelte Wertungen. Die Tabelle verwendet Punkte, Platzierungsanzahlen 1–12, letztes Rennen und Fahrer-ID als Tie-Breaker.

Die vorhandene Ergebnis-Transaktion speichert Meisterschaft, Fans, bestehende Rekorde und Karriere gemeinsam. Schema 5 migriert ältere Profile mit den bestehenden Sicherungs- und Schutzmechanismen. Die Wiederherstellung berechnet den Fortschritt aus validierten Rennjournalen; beschädigte aktive Daten bleiben für einen ausdrücklich bestätigten Ersatz erhalten.

## Karriere und Trophäen

Karrierepunkte sind die Summe der besten **abgeschlossenen** Punktzahl je Welt/Schwierigkeit. Wiederholungen addieren keine weiteren Karrierepunkte; schlechtere Versuche entfernen keine Rekorde oder Trophäen. Bestpunktzahl, beste Endplatzierung und erste gewonnene Trophäe behalten eigene tatsächliche Versuchs-/Fahrerreferenzen. Die Statistiken zählen abgeschlossene Meisterschaften; aktive Punkte werden separat angezeigt.

Das Hauptmenü enthält Quick Race, World Championship, My Racing Career und bei laufenden Serien Continue Championship. Welt, zwölf Fahrerkarten mit Bio-Detailpanel und fünf Schwierigkeiten stehen jetzt auf einer gemeinsamen Auswahlseite mit dauerhaft sichtbarem Startbutton. Bei nur einer installierten Welt entfällt der zusätzliche Weltwähler. Tab und Controller-Bumper springen zwischen Fahrer, Schwierigkeit und Start; Continue führt direkt zum nächsten offenen Rennen. Zwölfer-Tabelle, Karriereübersicht, Schwierigkeitfilter, Trophäen und animierte Siegerehrung nutzen die vorhandene native GUI und Eingaberoute. Quick Race bleibt unabhängig. Pause → Track Select startet anschließend ein Quick Race und bewahrt die fortsetzbare Meisterschaft.

## Neue Welten

Reale Welt und fünf Strecken über den bestehenden Katalog installieren, dann eine aktivierte Definition mit den vorhandenen Track-IDs und stabiler Trophäenidentität in `foundation/championships.json` registrieren. `./tools/assets data` erzeugt die Lua-Daten. Die zentrale Logik muss dafür nicht geändert werden. Geplante Welten werden nicht als installiert ausgegeben. Die Regeln sind für eine spätere eigenständige Grand-Serie wiederverwendbar; persönliche Bestwerte werden niemals zu einer fiktiven KI-Gesamttabelle verrechnet.

## Tatsächlich ausgeführte Prüfungen

| Prüfung | Ergebnis |
| --- | --- |
| Neue Fachtests | 159 Regeln-/Karriere-/Persistenz-Prüfungen und 111 Auswahl-/Navigationsprüfungen sowie Abschluss-Transaktion und Quick-Race-Navigation bestanden |
| Bestehende gezielte Lua-Prüfungen | Foundation 115, Campaign 117, Co-op 117, Results 329, Pause 69 sowie Release-/Migrations- und Shell-/Input-/UI-Suite bestanden |
| Python | 246 Tests bestanden |
| `./tools/validate` | Bestanden: 357 Lua-Dateien und 246 Python-Tests; Exit 0 |
| Letzte Auswahlfassung | Syntax aller 360 Lua-Quelldateien und gesamte aktuelle Shell-/Input-/UI-Suite bestanden; separat nach Start des langen Repository-Laufs geprüft |
| `./tools/defold build` | Defold 1.14.0 erfolgreich |
| `./tools/defold smoke` | Drei gültige Runden mit Bullet, Boosts, Sprüngen und Landungen bestanden |
| `./tools/defold input-smoke` | Tastatur, Beschleunigung, Drift/Boost, Pause, Recovery und Neustart bestanden |
| Native Metal-Meisterschaften | Zwei vollständige Fünfer-Serien auf Warm-Up, jeweils zwölf echte Rennergebnisse, Prozessneustart nach Rennen zwei, Tabellen, Siegerehrung und Karriere bestanden |
| Abschluss erneut geladen | Imanis 83 Punkte und gewonnene Trophäe sowie Mikas verlorene Meisterschaft nach Prozessneustart korrekt erhalten |
| Native Startformate | Alle fünf Schwierigkeiten mit 3/5/7/9/11 Runden, zwölf Fahrern, ausgewählter Kira und übernommenen Fahrhilfen bestanden |
| Save-Kapazität | Synthetischer, niemals gespeicherter Zehn-Welten-/Fünfzig-Strecken-Fall: 302.528 von 524.288 Bytes |
| Native Bedienung | Tastatur/Maus 1280×720, 1024×768 und 2560×1080; Linux-Controller über temporäres uinput-Gerät; Start, Continue, Quick Race, Filter, Zurück und Neustartabbruch bestanden |
| Bestehende Menüs | Vollständiger Hauptmenü-/Pause-/Reload-Lauf, Settings inklusive Speicherung und Reset, Credits mit allen Rechtstexten sowie nativer Co-op mit Fünf-Strecken-Tour und Neuverbindung bestanden |
| Quick-Race-Regression | Bestehender nativer Pre-Race-Test mit allen fünf Schwierigkeiten, gehaltenem Confirm, Fahrhilfen, Rücknavigation und Speicherung bestanden |
| Semgrep | 151 Python-Regeln: ursprüngliche fünf Dateien ohne Fund; erweiterte 18 Dateien mit einem geprüften bestehenden CLI-Engine-Aufruf (Argumentliste, keine Shell); keine Lua-Sicherheitsanalyse |

Im KI-Durchlauf erreichten Valen Koa und Mika Blaze je 74 Punkte und einen Sieg. Valens zusätzlicher zweiter Platz entschied korrekt die Meisterschaft. Mika erhielt keinen Weltmeistertitel. Im anderen Lauf gewann Imani Reed mit 83 Punkten. Die nativen Fixtures fahren gewöhnliche KI-Eingaben durch die Rennengine, mit vollständigen Runden und beschleunigter Collection-Zeit; sie setzen weder Zieleinläufe noch GUI-Beispieldaten ein.

Die archivierten Bilder und kompakten echten Ergebnisdaten liegen unter [world-championships/evidence](world-championships/evidence/). Die Architektur, Statistikdefinitionen und ausführbaren Prüfkommandos stehen in [world-championships.md](world-championships.md).

## Grenzen

- Installiert ist aktuell nur Metal. Weitere reale Welten und der eigenständige Grand-Modus sind zukünftiger Inhalt.
- Vollständige native Serien wurden auf Warm-Up gefahren. Die anderen Schwierigkeiten wurden nativ gestartet und durch automatisierte Logik-/Formatprüfungen ergänzt.
- Controller wurden über den tatsächlichen Linux-Defold-Treiber mit einem virtuellen Xbox-Gerät geprüft; eine Zertifizierung physischer Controller war nicht Teil dieser Prüfung.

## Neue Dateien

- `docs/world-championship-delivery.md`
- `docs/world-championships.md`
- `game/app/championship_flow.lua`
- `game/app/championship_format_probe.lua`
- `game/app/championship_probe.lua`
- `game/app/championship_save_probe.lua`
- `game/content/driver_bios.lua`
- `game/core/championship/manager.lua`
- `game/core/championship/rules.lua`
- `game/core/championship/save.lua`
- `game/core/championship/worlds.lua`
- `game/core/progression/career.lua`
- `game/ui/career/screen.lua`
- `game/ui/championship/ceremony.lua`
- `game/ui/championship/common.lua`
- `game/ui/championship/setup.lua`
- `game/ui/championship/setup_cards.lua`
- `game/ui/championship/setup_hero.lua`
- `game/ui/championship/setup_model.lua`
- `game/ui/championship/standings.lua`
- `tests/championship.lua`
- `tests/championship_commit.lua`
- `tests/championship_navigation.lua`
- `tests/championship_setup.lua`
- `tests/test_championship_config.py`
- `tools/validation/championship_formats_probe.py`
- `tools/validation/championship_probe.py`
- `tools/validation/championship_ui_probe.py`

## Geänderte bestehende Dateien

- `docs/architecture.md`
- `docs/game-flow.md`
- `docs/main-menu.md`
- `docs/results.md`
- `docs/save-migrations.md`
- `docs/ui-architecture.md`
- `game/app/controller.script`
- `game/app/flow.lua`
- `game/app/input_router.lua`
- `game/app/race_options.lua`
- `game/app/results_flow.lua`
- `game/content/foundation/championships.json`
- `game/content/foundation/championships.lua`
- `game/content/foundation/results.json`
- `game/content/foundation/results.lua`
- `game/core/progression/migrations.lua`
- `game/core/progression/profile.lua`
- `game/core/race/championship.lua`
- `game/core/results/complete.lua`
- `game/core/version.lua`
- `game/ui/common/navigation.lua`
- `game/ui/main_menu/layout.lua`
- `game/ui/main_menu/panels.lua`
- `game/ui/pause/model.lua`
- `game/ui/results/model.lua`
- `game/ui/results/reveal.lua`
- `game/ui/shell.gui_script`
- `tests/campaign.lua`
- `tests/coop.lua`
- `tests/foundation.lua`
- `tests/releases.lua`
- `tools/defold`
- `tools/validation/assists_probe.py`
- `tools/validation/coop_probe.py`
- `tools/validation/coop_shots_probe.py`
- `tools/validation/credits_probe.py`
- `tools/validation/feedback_probe.py`
- `tools/validation/foundation.py`
- `tools/validation/menu_gamepad_probe.py`
- `tools/validation/menu_probe.py`
- `tools/validation/pre_race_probe.py`
- `tools/validation/settings_failures_probe.py`
- `tools/validation/settings_hud_probe.py`
- `tools/validation/settings_probe.py`
- `tools/validation/setup_shots_probe.py`
- `tools/validation/validate.py`

Zusätzliche Nachweisdateien liegen in `docs/world-championships/evidence/`; ihre vollständige Liste steht in `SHA256SUMS`.

Die vorher vorhandenen unversionierten Jax-Monroe-/Punk-Rock-Produktionsdateien gehören nicht zu dieser Änderung.
