# ALPHA-14 — Ingame Update Notification (Defold/Lua)

Datum: 2026-11-30 · Branch `demo` · Basis `04cc803c` (ALPHA-13, gepusht). **Es wurde nichts veröffentlicht oder hochgeladen.** Die einzigen Netzzugriffe waren anonyme Abfragen der öffentlichen itch.io-Update-API (ohne Schlüssel, ohne Daten von Ihnen) und die Engine-Probe `UPDATE_CHECK` gegen dieselbe API.

**WP-Status: PASS mit Auflagen.** Funktion, Menü, Einstellung, Konfiguration, Datenschutztext und Tests liegen vor; Mock-Tests (672 Prüfungen) und echte Engine-Läufe unter Linux sind bestanden. **Offen (NOT RUN):** Windows, die echte Antwort mit einem `latest`-Wert (erst nach der Veröffentlichung und einem Upload mit Versionsnummer in einem öffentlichen Kanal), das tatsächliche Öffnen des Browsers per `sys.open_url`, der gepackte itch.io-Release-Build, Deutsch (entfällt, das Spiel ist in der Alpha englisch, E-8).

Artefakte: `game/core/update_check.lua` · `game/ui/main_menu/{model,layout,panels,screen}.lua` · `game/core/preferences/{schema,runtime}.lua` · `tools/release/versioning.py` · `tests/update_check.lua` (+ `tests/test_releases.py`) · [update-check.md](update-check.md) (Konfiguration, Datenschutz, Fehlerverhalten) · [artifacts/alpha14/](artifacts/alpha14/) (Bilder, Engine-Logzeilen) · [defects.md](defects.md) Abschnitt Q.

## 1. Abhängigkeit

WP12 erledigt (Kanäle `windows`/`linux`, Projekt `brimframe/riff-racers`). WP13 entfällt auf Ihre Entscheidung (kein GitHub-CI), ohne Einfluss auf dieses WP. Vorhandene Teile genutzt: `build_info` (Version, Distribution), Einstellungsschema und Speicherdienst, Banner-Komponente, Fokusmodell und Hauptmenü. Es gibt **keine Lokalisierung** im Spiel (nur Englisch), deshalb gibt es auch keine Übersetzungen.

## 2. Was die Funktion tut

- **Wann:** einmal pro Start, beim ersten Betreten des Hauptmenüs, nur im itch.io-Desktop-Build (`release.distribution=itch`), Kanal nicht `dev`, Windows oder Linux, Einstellung AN, gültiges Ziel und gültige eigene Version. Standalone-, Steam-, Web- und Entwicklungs-Builds fragen nie. Nie während ein Rennen lädt, läuft oder pausiert ist (`RACE`, `RACE_LOADING`, `RACE_FINISH`, `PAUSE`), kein Polling.
- **Wie:** `http.request` asynchron, `GET https://api.itch.io/wharf/latest?target=brimframe%2Friff-racers&channel_name=<windows|linux>`, nur der Header `Accept`, Timeout 5 s (ohne Timeout würde Defold unbegrenzt warten). Kein Schlüssel, keine ID, keine Telemetrie. Start und Menü warten nie auf das Netz.
- **Antwort:** nur Status 200, Text ≤ 2048 Zeichen, JSON mit `latest` als SemVer; Vergleich nach SemVer 2.0.0 (numerisch, Prerelease vor Release, Build-Metadaten wie `+rc.1` ignoriert). Nur eine **echt neuere** Version zeigt die Meldung. Jeder Fehler bleibt still.
- **Meldung:** Karte im Hauptmenü, nicht modal: „UPDATE AVAILABLE – 0.1.0-alpha.2 is out. You have 0.1.0-alpha.1.“ mit **VISIT DOWNLOAD PAGE** und **LATER**. Der Standardfokus bleibt auf der ersten Zeile; Pfeil unten nach QUIT erreicht die Knöpfe, links/rechts wechselt zwischen ihnen, Maus und Bestätigen funktionieren. LATER blendet für diese Sitzung aus, VISIT öffnet die feste Produktseite `https://brimframe.itch.io/riff-racers` (aus dem Build-Ziel gebaut, **nie** aus der Antwort) und zählt ebenfalls als erledigt. Eine „übersprungene Version“ über Neustarts hinweg gibt es nicht (im WP optional).
- **Einstellung:** Einstellungen → Gameplay → **UPDATE CHECK**, **standardmäßig AN**, nur im itch.io-Build sichtbar; der Beschreibungstext ist der Datenschutzhinweis.
- **Konfiguration:** `tools/release/versioning.py` schreibt `update_target = <konto/slug>` in `[release]` des itch.io-Builds, aus **einer** Quelle: `targets.public.project` in `tools/release/itch-targets.json`.

## 3. Tatsächliche Änderungen

| Änderung | Datei |
|---|---|
| Neues reines Lua-Modul: SemVer, URL-Bau und -Kodierung, Eignung, Antwortprüfung, Zustand, Abfrage, Meldung, festes Seitenziel, Entwicklungs-Attrappe und -Probe | `game/core/update_check.lua` |
| Hauptmenü: Karte und zwei Knöpfe, Aktionen ohne Verlassen des Menüs, einmaliger Neuaufbau bei später Antwort (nur wenn sich die Sichtbarkeit ändert), Start der Abfrage beim Betreten | `game/ui/main_menu/{model,layout,panels,screen}.lua` |
| Einstellung `gameplay.update_check` (Schalter, AN, nur itch.io) und deren Sichtbarkeit | `game/core/preferences/{schema,runtime}.lua` |
| `update_target` im itch.io-Build | `tools/release/versioning.py` |
| Öffentlicher Text zur Abfrage und zum Datenschutz | `install-notes.md`, `itch-store-page.md` |
| Aufnahmewerkzeug: `--engine-arg` und Überschreiben der Vorgaben (für die Engine-Proben) | `tools/release/media_capture.py` |
| Tests | `tests/update_check.lua` (in `tools/validation/lua_modules.py` registriert), `tests/test_releases.py` |

## 4. Ausgeführte Befehle und Ergebnisse

| Prüfung | Ergebnis |
|---|---|
| Quellen gelesen: Defold 1.14.1 `http.request` (Optionen, Antwortfelder), itch.io „Looking for updates“ | `options.timeout` in Sekunden (ohne Angabe 0 = unbegrenzt), Antwort `status`/`response`/`headers`; Endpunkt ohne Schlüssel, `{latest:"…"}`, Feld fehlt ohne User-Version, private Seite = „invalid game“ |
| Echte API anonym (2026-11-30) | `brimframe/riff-racers` Kanal `windows`: **404 `{"errors":["invalid channel"]}`** (öffentliche Seite existiert, noch ohne Upload); `brimframe/riff-racers-upload-test`: **400 `{"errors":["invalid game"]}`**, wie ein nicht existierendes Projekt |
| `tests/update_check.lua` | **PASS, 672 Prüfungen**: SemVer-Ordnung 22×22 inkl. alpha/beta/rc/final, 0.9 vs 0.10, alpha.9 vs alpha.10, Metadaten ignoriert, 21 ungültige Formate; URL und Kodierung, 14 ungültige Ziele, Plattform und Kanal; 24 Antwortarten (404/400/429/500/503/302/Status 0/TLS, ungültiges JSON, fehlendes Feld, falscher Typ, zu langer Text, gleich/älter/neuer); Eignung (Standalone, Steam, Web, Dev, aus, unbekannte Plattform, kein oder ungültiges Ziel); kein Request im Rennen; eine Abfrage pro Start; späte oder doppelte Antwort verworfen; Ausnahme von `http.request` gefangen; LATER und VISIT mit der festen URL, auch wenn die Antwort eine URL enthält; Menümodell; Einstellung (AN, nur itch.io); Quelltext ohne andere Netzzugriffe und ohne Geräte-ID |
| Nachbartests (`ui_main_menu`, `settings_model`, `settings_persistence`, `ui_text_fit`, `ui_focus`, `ui_layout`, `ui_kit`, `ui_accessibility`, `ui_calm`, `ui_contrast`, `ui_motion`) | PASS; zwei Anpassungen nötig und gemacht: Beschreibung der Einstellung auf 201 Zeichen gekürzt (Grenze 243 für sieben Zeilen), Knöpfe ohne Schiebe-Bewegung (der Test erlaubt genau eine `motion.travel` im Menü) |
| `tests/test_releases` | PASS: nur der itch.io-Release-Build trägt `update_target` (Linux/Windows, `beta`/`stable`); nicht `dev`, nicht HTML5, nicht Standalone/Steam/Web |
| Engine (Linux, Entwicklungs-Engine, kopfloses gamescope 1920×1080), Hauptmenü mit nachgebildeter neuer Version | Karte sichtbar; Fokusreihenfolge 1…7, **8 = VISIT, 9 = LATER**, links/rechts wechselt, nach LATER Karte weg und Fokus auf Zeile 1; Beschriftungen vollständig (nach Korrektur der Position und Breite), Bilder in `artifacts/alpha14/` |
| Engine, **echte** Abfrage mit Netz (`UPDATE_CHECK`) | `status=error reason=status 404` (öffentliche Seite ohne Kanal): Defolds `http.request`, TLS, Callback und Auswertung arbeiten; das Menü erschien **vor** der Antwort |
| Engine, **ohne Netz** (leerer Netz-Namespace) | `status=error reason=status 0`, das Menü bleibt voll bedienbar (Fokus 1→2→3), kein Neuaufbau |
| Engine, späte Antwort bei offenem Menü / im Einstellungs-Bildschirm | Karte erscheint durch **einen** Neuaufbau ohne Fokussprung; im anderen Fall ist sie beim Zurückkehren mit dem Fokus auf der vorher gewählten Zeile da |
| Engine, Einstellungen mit Distribution `itch` | GAMEPLAY → UPDATE CHECK, AN, Datenschutztext vollständig im Detailfeld |
| `./tools/validate --quick` | siehe §5 |

## 5. Abnahmekriterien

| Kriterium | Stand |
|---|---|
| Mock-Tests: ältere/gleiche/neue Version, alpha/beta/rc/final, 0.9 vs 0.10, alpha.9 vs alpha.10, ungültiges JSON, fehlendes Feld, 404/429/500, Timeout, Offline, deaktivierte Abfrage, Menüwechsel; Kanal pro Plattform | **erfüllt** (Lua-Test, 672 Prüfungen; Menüwechsel zusätzlich in der Engine) |
| DE/EN | **entfällt:** das Spiel ist in der Alpha nur englisch (E-8); die Texte stehen an einer Stelle und sind später übersetzbar |
| Tastatur/Controller, Skalierung | **Tastatur in der Engine belegt** (Pfeiltasten, Bestätigen); Controller: die Karte nutzt dieselben Knöpfe und das Fokusmodell wie die Menüzeilen, ein Lauf mit Pad ist **NOT RUN** (kein physischer Test); Skalierung: Layout gelten die vorhandenen Menü-Regeln, ein Lauf in 1280×720, 1280×800 und mit anderen Skalierungen ist **NOT RUN** (nur 1920×1080) |
| Weder Start noch Rennen warten auf Netzwerk | belegt: asynchron, Timeout 5 s, im Log kommt das Menü vor der Antwort; kein Request in Rennzuständen (Test) |
| Echte API nach Veröffentlichung verifizieren, privaten Endpunkt nicht als live bestanden ausgeben | **NOT RUN, BLOCKED bis zur Veröffentlichung**: die echte Antwort mit `latest` gibt es erst, wenn ein öffentlicher Kanal einen Build mit Versionsnummer hat; die Testseite antwortet „invalid game“ und zählt **nicht** als bestanden |
| Windows | **NOT RUN** (Defold-`http.request` und TLS dort ungetestet) |

## 6. Verbleibende Risiken und Entscheidungen

- **Standard AN** ist meine Wahl und braucht Ihre Bestätigung (Datenschutz: itch.io sieht die IP-Adresse). Umstellen: `default` der Zeile `gameplay.update_check` in `schema.lua`.
- **Build-Metadaten werden ignoriert** (Vorgabe des WP): eine neue RC-Nummer derselben Version (`+rc.2`) löst keine Meldung aus; eine neue Alpha (`0.1.0-alpha.2`) schon. Das Versionsschema des Alpha (D-04, `-rc.N` als Metadaten) bleibt davon unberührt.
- **Kein dauerhaftes Überspringen einer Version** (optional im WP).
- **Browser-Öffnen** (`sys.open_url`) ist nur im Test mit einer Attrappe belegt; in der Engine habe ich es nicht ausgelöst, um keinen Browser zu starten.
- **Karte im Hauptmenü, rechts neben der Liste:** die Engine-Läufe liefen im kopflosen 1920×1080-Fenster; dort füllt die Oberfläche (auch die bestehenden Zeilen) das Fenster nicht, das ist eine Eigenheit dieses Aufnahme-Pfads und betrifft nicht nur die neue Karte. Die Lage relativ zum Rahmen (1280×720) ist geprüft.
- **Das Packen und der echte itch.io-Start** (Release-Engine, `update_target` im Paket, Sichtbarkeit der Einstellung im Release) sind erst mit dem **finalen Bau** prüfbar (NOT RUN).
- Der Entwicklungs-Schalter `racing.update_check_mock(_delay)` und `_probe` ist nur in Entwicklungs-Builds wirksam (`dev_config`); Release-Engines ignorieren ihn.

## 7. Was der Inhaber entscheiden oder tun soll

1. ~~Standard AN oder AUS~~ **entschieden am 2026-12-01: standardmäßig AN.**
2. Nach der Veröffentlichung (WP11): einmal mit einem Build **mit** `latest` (z. B. einem zweiten Alpha-Stand) die echte Meldung ansehen; ich ergänze dann §5.
3. Wenn Sie Windows und Controller prüfen (E-5), dort die Karte kurz ansehen.

## 8. Commit-Referenz

Basis `04cc803c`; Commit dieses WP folgt (`git log --oneline -3`). Rollback mit `git revert <Commit>`. Kein nächstes WP wurde begonnen.
