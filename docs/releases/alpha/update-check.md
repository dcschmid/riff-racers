# Ingame update notice — configuration and privacy (ALPHA-14)

Modul `game/core/update_check.lua` (rein Lua, testbar), Menü `game/ui/main_menu/`, Einstellung `gameplay.update_check`. Das Spiel ist in der Alpha **englisch** (E-8): es gibt keine Lokalisierung, die Texte stehen auf Englisch im Modell (`ui/main_menu/model.lua`) und in der Einstellung; „DE/EN“ aus dem WP entfällt bis zu einer Scope-Änderung.

## Ablauf

1. Beim Betreten des Hauptmenüs ruft das Spiel `update_check.begin(system_env())` auf. Das tut etwas **nur**, wenn: Distribution `itch` (`release.distribution`), Kanal nicht `dev`, Einstellung **UPDATE CHECK** an, Plattform Windows oder Linux, gültiges Ziel in der Build-Konfiguration, gültige eigene Version. Sonst bleibt es stumm (Standalone-, Steam-, Web- und Entwicklungs-Builds fragen nie).
2. **Eine** asynchrone Abfrage pro Start: `http.request("https://api.itch.io/wharf/latest?target=<konto%2Fslug>&channel_name=<windows|linux|macos-arm64|macos-intel>", "GET", …, {Accept="application/json"}, nil, {timeout=5})`. Kein Schlüssel, kein Cookie, kein Body, keine ID. Kein Warten (Start und Rennen blockieren nie), kein Polling; läuft ein Rennen (`RACE`, `RACE_LOADING`, `RACE_FINISH`, `PAUSE`), wird sie zurückgestellt.
3. Antwort: nur Status 200, Text bis 2048 Zeichen, gültiges JSON mit `latest` als SemVer. Dann **Vergleich nach SemVer 2.0.0** (Zahlen numerisch: `0.10.0` > `0.9.0`, `alpha.10` > `alpha.9`; Prerelease vor Release; Build-Metadaten wie `+rc.1` werden ignoriert). Nur eine **echt neuere** Version zeigt eine Meldung; gleiche, ältere und unbekannte Formate nie.
4. Meldung im Hauptmenü: Karte „UPDATE AVAILABLE – 0.1.0-alpha.2 is out. You have 0.1.0-alpha.1.“ mit **VISIT DOWNLOAD PAGE** und **LATER**. Nicht modal: der Fokus bleibt auf der ersten Zeile, Pfeil/Stick unten erreicht die Knöpfe (nach QUIT), links/rechts wechselt zwischen ihnen, Maus und Bestätigen funktionieren. LATER blendet sie für diese Sitzung aus; VISIT öffnet die Seite (`sys.open_url`) und gilt ebenfalls als erledigt. Nach einem Neustart fragt das Spiel wieder.

## Konfiguration

| Was | Wo |
|---|---|
| Account/Slug | `tools/release/itch-targets.json`, `targets.public.project` (`brimframe/riffcharged-racing`, bis `0.2.0-alpha.1` `brimframe/riff-racers`, siehe [Umbenennung](../../rebranding-riffcharged.md)): **eine** Quelle, auch für `publish_itch.py` |
| Build-Einstellung | `tools/release/versioning.py` schreibt `update_target = <konto/slug>` in `[release]`, nur für Distribution `itch`, Kanal `beta`/`stable`, Windows/Linux (Test `test_releases`) |
| Produktseite | wird im Spiel aus dem Ziel gebaut: `https://<konto>.itch.io/<slug>`. **Nie** eine URL aus der Antwort |
| Einstellung | `gameplay.update_check`, Schalter, **standardmäßig AN**, nur im itch.io-Build sichtbar (Einstellungen → Gameplay) |
| Entwicklungs-Schalter | nur Entwicklungs-Engine (Release-Engines ignorieren sie): `--config=racing.update_check_mock=<Version>` zeigt die Karte ohne Netz, `…_mock_delay=<s>` lässt die Antwort später eintreffen (offenes Menü oder anderer Bildschirm), `--config=racing.update_check_probe=1` fragt den echten Endpunkt (Log `UPDATE_CHECK status=…`). Ablauf der Engine-Proben: `tools/release/media_capture.py --engine dev … --engine-arg=--config=…` |

## Datenschutz (Aussagen für Seite und Spieler stehen in `install-notes.md` und `itch-store-page.md`)

- Gesendet wird nur die Abfrage selbst an `api.itch.io`: URL mit Konto/Slug und Kanalname, `Accept`-Header und die üblichen Verbindungsdaten. **Keine** Konto-, Geräte- oder Installations-ID, **keine** Telemetrie, kein Spielstand. itch.io sieht die **IP-Adresse**, wie bei jedem Download.
- **Standard AN** (Entscheidung des Inhabers, 2026-11-30; Alternative wäre AUS, dann sähe fast niemand eine Meldung). Umstellen: `default` der Zeile `gameplay.update_check` in `game/core/preferences/schema.lua`.
- Offline-Spiel funktioniert immer; eine Abschaltung macht das Spiel netzfrei.

## Fehlerverhalten (alles still)

Offline, TLS-Fehler, Timeout (5 s), Status ≠ 200, 400 „invalid game“ (private/Entwurfsseite), 404 „invalid channel“ (noch kein Upload), 429, 5xx, kein Text, zu langer Text, kein JSON, `latest` fehlt (letzter Build ohne User-Version), `latest` kein SemVer, eigene Version unbekannt, Ausnahme in `http.request`: das Spiel merkt es intern, zeigt nichts und startet normal. Eine späte Antwort nach Zustandswechsel wird verworfen.

## Echte API (anonym abgefragt am 2026-11-30)

- `brimframe/riff-racers`, Kanal `windows`: HTTP 404 `{"errors":["invalid channel"]}`: die öffentliche Seite existiert, hat aber noch keinen Upload.
- `brimframe/riff-racers-upload-test` (private Testseite): HTTP 400 `{"errors":["invalid game"]}`, genau wie ein nicht existierendes Projekt (so dokumentiert, damit private Seiten nichts verraten). Der Endpunkt ist für private Seiten **nicht** als „live bestanden“ zu werten.
- Eine Antwort mit `{"latest":"…"}` gibt es erst, wenn die öffentliche Seite einen Build mit User-Version hat (nach WP11); bis dahin sind die Mock-Tests und die Entwicklungs-Probe der Beleg.

## Nachtrag S5U-11 (2026-12-06): macOS-Kanäle

Seit `0.2.0-alpha.1` gibt es die itch.io-Kanäle `macos-arm64` und `macos-intel`. `update_check.channel_for(system_name, architecture)` bildet `Darwin` mit `release.architecture = arm64` auf `macos-arm64` und mit `x86_64` auf `macos-intel` ab (Defolds `sys_info` kennt die CPU-Architektur nicht; die Release-Einstellungen schreiben sie in jeden Build). `Darwin` ohne bekannte Architektur, Android und HTML5 bleiben ohne Abfrage; Windows und Linux ändern sich nicht. Die `0.2.0-alpha.1`-Mac-Builds enthalten diese Zuordnung **noch nicht** (Befund F-5); sie wirkt ab der nächsten Version. Nicht auf einem Mac erprobt, nur in den Lua-Tests (`tests/update_check.lua`, 682 Prüfungen).
