# ALPHA-12 — Butler & itch.io Deployment Pipeline

Datum: 2026-11-30 · Branch `demo` · Basis `722c961f` (ALPHA-11, gepusht). **Es wurde nichts auf itch.io hochgeladen, kein Login ausgeführt, kein öffentlicher Push.**

**WP-Status: Skript, Konfiguration, gepinntes butler, Runbook und Tests PASS; der erste echte Upload auf die private Testseite ist ausgeführt und bestätigt (beide Kanäle, `butler status` und `push-preview`). Die Abnahme „zwei Versionen hochladen, mit der itch-App installieren und aktualisieren, manueller Download, Delta-Größe“ ist nur zu einem Teil erfüllt und im Rest BLOCKED:** es gibt erst **eine** Version (der alte Kandidat), und Installation und Update über die itch-App sowie der manuelle Download kann nur der Inhaber ausführen. Die Ablehnungsfälle sind im Test mit simuliertem butler belegt, Offline-Fähigkeiten und der echte Upload mit dem echten butler. Kein öffentlicher Push.

Artefakte: `tools/release/publish_itch.py` (ein gemeinsames Skript, `scripts/publish-itch.sh`) · `tools/release/itch-targets.json` (Allowlist, Konfigurationsbeispiel ohne Secrets) · `tools/release/butler-lock.json` · `tools/release/fetch_butler.py` · [itch-deploy-runbook.md](itch-deploy-runbook.md) (Release-, Teilfehler- und Rollback-Runbook) · [defects.md](defects.md) Abschnitt O.

## 1. Abhängigkeit

WP06 Build-Baseline: erfüllt (Bundles, Release-Manifest, `rc_manifest.py` aus ALPHA-06/10/11). Vorhandene Skripte geprüft: `scripts/publish-itch.sh` und `publish_itch.py` (Trockenlauf, schob die ZIP in `<kanal>-beta`), `build.py`/`packaging.py` (Manifest, `distribution`), `rc_manifest.py`, `verify_download.py`. Kein butler-Skill im Skill-Katalog nötig.

## 2. Tatsächliche Änderungen

| Änderung | Datei |
|---|---|
| Offizielles butler aus `broth.itch.zone` bezogen (dort dauerhafte URL für Automatisierung laut butler-Handbuch), **v15.32.0**, Archiv- und Binary-SHA-256 festgehalten; `fetch_butler.py` holt es in ein neues Verzeichnis und lehnt ein anderes Binary ab | `butler-lock.json`, `fetch_butler.py` |
| **Ein** Release-Skript mit Modi validate (Standard, ohne Netz und butler), dry-run, push; strikte Allowlist für Ziele (`test`, `public`) und Kanäle (`windows`, `linux`, ohne Version im Namen); `ITCH_TARGET` entfällt, der alte Kanal-Suffix `-beta` entfällt | `publish_itch.py`, `itch-targets.json` |
| Pushes: **Bundle-Ordner statt ZIP**, `--userversion` = `version_full` aus dem Release-Manifest; vor jedem Push Release-Manifest, ZIP-Hashes, Ordner = ZIP, RC-Manifest (`verify`) und die vier Freigabewerte (Version, Commit, beide Hashes); Ledger gegen doppelte Versionen mit anderem Inhalt; Reihenfolge Windows, Linux; Abbruch beim ersten Fehler mit INCOMPLETE; Wiederholung nur der fehlenden Kanäle; `butler status` nach jedem Push | `publish_itch.py` |
| Prüfungen leere/fehlende/vertauschte Builds: Ordner leer oder fehlend, `build-info.txt` nennt die falsche Plattform, ELF-/`MZ`-Kennung, Linux-Executable und Launcher ausführbar, Pflichtdateien (für `public` zusätzlich `LICENSE.txt`, `FEEDBACK.txt`) | `publish_itch.py` |
| `public` verlangt zusätzlich `--confirm-public`, GO mit Entwicklerfreigabe im Gate, Manifest `frozen` und eine abgeschlossene Probe desselben Inhalts auf `test` | `publish_itch.py` |
| Runbook (Einrichtung, Modi, Freigaben, Probe, Teilfehler, Rollback, Grenzen der Tests); Release-Protokoll und `docs/distribution.md` angepasst | `itch-deploy-runbook.md`, `release-protocol.md`, `docs/distribution.md` |
| Test mit simulierter butler-Antwort | `tests/test_releases.py` (19 Tests) |

## 3. Ausgeführte Befehle und Ergebnisse

| Befehl / Prüfung | Ergebnis |
|---|---|
| Handbuch `installing.html` und `pushing.html` gelesen | Quelle, `butler version`, `push`-Syntax, `--dry-run`, `push-preview`, `--hidden`, Kanalnamen (Kleinbuchstaben, Bindestriche) belegt |
| `curl` auf die broth-URL, `sha256sum`, Entpacken in ein neues Verzeichnis, `butler version` | `v15.32.0, built on Oct 6 2026, ref 336f9541…`; Archiv `23359713…`, Binary `85ee65c7…` (eine unabhängige Herstellerprüfsumme gibt es nicht) |
| `butler push --dry-run` für beide Bundle-Ordner (echtes butler, ohne Login) | **Linux: 94 Dateien, 203,28 MiB; Windows: 51 Dateien, 194,98 MiB**, wie im RC-Manifest; Ausführbar-Bits sichtbar |
| `butler status brimframe/riff-racers` ohne Schlüssel | endet mit „Please set BUTLER_API_KEY … No credentials and stdin is not a terminal“: kein Zugriff, nichts übertragen; `~/.config/itch/butler_creds` existiert nicht |
| `publish-itch.sh 0.1.0-alpha.1 beta` (validate) | PASS (alter Kandidat, beide Bundles, Hashes) |
| `… --mode dry-run --butler <gepinnt>` | PASS: Skript und butler melden 51 und 94 Dateien; mit `/bin/true` als butler: **abgelehnt** (nicht das gepinnte Binary) |
| `… --target public` mit dem alten Kandidaten | **abgelehnt**: `LICENSE.txt` und `FEEDBACK.txt` fehlen im Bundle |
| `… --mode push --target test` | **abgelehnt**: kein Projekt für `test` in der Allowlist (Testseite fehlt) |
| `tests.test_releases` (19 Tests) | **PASS**, darunter alle Ablehnungsfälle aus §4 |
| `./tools/validate --quick` | siehe §6 |

## 4. Abnahmekriterien (Ablehnung ohne öffentlichen Push)

| Fall | Ergebnis (Test mit simulierter butler-Antwort, keine echte Übertragung) |
|---|---|
| Ohne Freigabe / ohne Ziel | **abgelehnt**, butler nie aufgerufen |
| Falsche Version, falscher Commit, falscher Hash (Windows oder Linux) | **abgelehnt** |
| Falsches Ziel (nicht in der Allowlist), falscher Kanal (`dev`, unbekannt), ungültige Version, unbekannter Build | **abgelehnt** |
| Fehlendes Bundle, vertauschtes Bundle (`MZ` im Linux-Executable) | **abgelehnt** |
| Hash-Abweichung nach dem Aufzeichnen des RC-Manifests | **abgelehnt** |
| Veraltetes RC-Manifest für einen Push | **abgelehnt** (nur `test` mit `--allow-stale`) |
| Gleiche Version mit anderem Inhalt | **abgelehnt** (Ledger) |
| `public` ohne `--confirm-public`, ohne GO im Gate, ohne Probe | **abgelehnt** |
| Simulierter Netzwerkfehler beim zweiten Kanal | **INCOMPLETE**, Exit 2, Windows im Ledger, ein zweiter Lauf schiebt nur Linux |

## 5. Manuelle Tests

| Test | Ergebnis |
|---|---|
| `butler login` | **vom Inhaber ausgeführt (2026-11-30)**; ich sehe den Schlüssel nicht und habe ihn nicht gelesen |
| `butler status brimframe/riff-racers` (Inhaber, eigenes Terminal, butler v15.32.0 über `~/.local/bin/butler`) | Ausgabe laut Inhaber: `No channel  found for brimframe/riff-racers`. **Teilbeleg:** butler war angemeldet und hat das Projekt aufgelöst (kein „not found“/„permission denied“), es hat noch keine Kanäle. Ein Beweis für Besitz von Konto und Slug ist das nicht, nur ein Hinweis; die Ausgabe habe ich nicht selbst gesehen |
| Testseite `https://brimframe.itch.io/riff-racers-upload-test` (vom Inhaber genannt, 2026-11-30), in `itch-targets.json` eingetragen; anonymer Aufruf: **HTTP 404** (die öffentliche Seite 200) | passt zu einer nicht öffentlichen Seite, **beweist sie nicht** (eine falsche URL gäbe ebenfalls 404); Draft/Restricted bestätigt der Inhaber im Dashboard |
| `publish-itch.sh 0.1.0-alpha.1 beta --mode dry-run --target test` | **PASS**: Skript und echtes butler melden 51 und 94 Dateien, nichts gepusht |
| **Echter Push auf die private Testseite (2026-11-30, mit ausdrücklicher Freigabe des Inhabers):** Windows dann Linux, `0.1.0-alpha.1+rc.1`, alter Kandidat `dcc468cd` mit `--allow-stale` | **PASS für eine Version.** `butler status`: `windows #20964171 ✓ Build #2551294`, `linux #20964225 ✓ Build #2551311`, beide Version `0.1.0-alpha.1+rc.1` (**itch.io nimmt `+rc.N` an**). `butler push-preview` je Kanal gegen den lokalen Ordner: **0 neu, 0 geändert, 0 gelöscht** (Windows 57, Linux 106 unveränderte Einträge inkl. Ordner). Ledger mit beiden Einträgen `pushed`. Anonymer Aufruf der Testseite danach weiter 404. Zweite Version: **NOT RUN** (kein inhaltlich anderer Build) |
| **Befund des ersten Pushs (A12-05):** das Skript meldete nach dem Windows-Push UNCONFIRMED und hielt vor Linux an, weil `butler status` direkt nach dem Push (Build noch in Verarbeitung) „No channel found“ ausgab und mein Skript das Tabellenformat nicht kannte; der Windows-Upload war da, wie ein Wiederholungs-Push mit `--if-changed` („No changes“) und eine spätere Statusabfrage zeigten | **behoben:** das Skript liest die echte Tabelle (`CHANNEL | UPLOAD | BUILD | VERSION`, Haken = verarbeitet), wartet begrenzt (12 × 10 s, kein Wiederholen des Pushs), zeigt die letzten drei butler-Zeilen und hat dafür einen Test |
| `butler status` pro Kanal, Versionsabgleich nach einem Push | **PASS** (Tabelle mit beiden Kanälen, Haken, Version); das Format ist jetzt belegt |
| Installieren und Aktualisieren mit der itch-App, Start, Versionsanzeige, Linux-Ausführbarkeit | **NOT RUN, BLOCKED** (nur der Inhaber; Update braucht eine zweite, andere Version) |
| Manueller Download der Testseite, `verify_download.py` | **NOT RUN, BLOCKED** (Werkzeug bereit) |
| Delta-Größe der zweiten Version | **NOT RUN, BLOCKED** (erst eine Version hochgeladen) |
| Öffentlicher Push | **bewusst nicht ausgeführt** (in diesem WP verboten) |

## 6. Verbleibende Risiken

- **Noch unerprobt gegen itch.io:** `--hidden`, Tags aus den Kanalnamen, Installieren und Aktualisieren über die itch-App, das Verhalten eines Rollback-Pushs. Belegt seit dem ersten Upload: Login, Kanalerstellung, `+rc.N` in `--userversion`, Status-Tabelle, Verarbeitungsdauer von Sekunden bis Minuten.
- **butler ohne Herstellerprüfsumme:** gepinnt wird, was beim ersten Download ankam; eine Kompromittierung vor dem Download wäre nicht bemerkt worden.
- **Das öffentliche Projekt `brimframe/riff-racers` ist nur aus der Seiten-URL abgeleitet**; Konto und Slug sind erst nach dem Login mit `butler status` bestätigt.
- **Der alte Kandidat `dcc468cd` besteht die Prüfung für `public` nicht** (es fehlen `LICENSE.txt`, `FEEDBACK.txt`); das ist gewollt.
- **Ledger und Probe-Pflicht** sind eine zusätzliche Sicherung, die ich eingeführt habe, nicht vom WP gefordert; sie verlangt vor dem ersten öffentlichen Push einen vollständigen Probelauf auf der Testseite.
- Rollback bleibt ohne WP15 (Spielstände) unbewiesen.

## 7. Was der Inhaber tun muss (manuell)

1. ~~Private Testseite anlegen und eintragen~~ erledigt am 2026-11-30 (`brimframe/riff-racers-upload-test`); Draft/Restricted im Dashboard bestätigen.
2. ~~`butler login` und `butler status`~~ erledigt am 2026-11-30 (siehe §5).
3. Die Testseite mit der **itch-App** installieren (Seite als Besitzer öffnen, Download-Link), Start und Versionszeile prüfen, den Download auch manuell laden und mit `verify_download.py` prüfen; für das Update eine zweite, inhaltlich andere Version hochladen (der finale Bau) und sie über die App aktualisieren. Ergebnisse mir geben, dann ergänze ich §5.

## 8. Commit-Referenz

Basis `722c961f`; der Commit dieses WP enthält Skript, Allowlist, Sperrdatei, Holwerkzeug, Runbook, Tests und Berichte (`git log --oneline -3`). Rollback mit `git revert <Commit>`. Kein nächstes WP wurde begonnen.
