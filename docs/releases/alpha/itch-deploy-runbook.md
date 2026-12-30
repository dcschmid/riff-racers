# itch.io Deploy-Runbook (ALPHA-12)

Ein Skript, `scripts/publish-itch.sh` (`tools/release/publish_itch.py`), drei Modi. **Stand 2026-11-30: ein echter Push wurde nie ausgeführt** (kein Login, keine Testseite). Alles unter „Probe“ und „Release“ ist beschriebenes, aber nicht an itch.io erprobtes Verfahren.

## 1. Einmalige Einrichtung (Inhaber)

1. **Butler holen:** `python3 tools/release/fetch_butler.py` lädt das offizielle butler von `broth.itch.zone` in ein neues Verzeichnis und vergleicht es mit [`tools/release/butler-lock.json`](../../../tools/release/butler-lock.json) (gepinnt: v15.32.0, ref `336f9541…`, Binary-SHA-256 `85ee65c7…`). broth veröffentlicht keine Prüfsumme; die Sperrdatei hält die beim ersten Download berechneten Hashes fest. Ein anderes butler wird abgelehnt, bis `--update-lock` es bewusst übernimmt. Aktuell liegt es unter `.cache/butler/download-2026-11-30/unpacked/butler` (nicht in Git).
2. **Anmelden:** `butler login` führt der Inhaber selbst aus (öffnet den Browser). Der Schlüssel liegt danach unter `~/.config/itch/butler_creds`; Skript und Repository lesen, drucken und speichern ihn nie. Für CI kommt `BUTLER_API_KEY` erst in WP13.
3. **Testseite anlegen:** eine **eigene, private** itch.io-Seite (Entwurf oder Restricted) für Upload-Proben, nicht ein Extra-Kanal auf der öffentlichen Seite. Ihr `konto/slug` in [`itch-targets.json`](../../../tools/release/itch-targets.json) unter `targets.test.project` eintragen (Kleinbuchstaben, `konto/slug`, anders als die öffentliche Seite).
4. **Öffentliches Projekt bestätigen:** eingetragen ist seit dem 2026-12-30 `brimframe/riffcharged-racing` ([Umbenennung](../../rebranding-riffcharged.md)), davor `brimframe/riff-racers` (aus der öffentlichen Seiten-URL). Am 2026-11-30 hat der Inhaber `butler login` ausgeführt; `butler status brimframe/riff-racers` meldete „No channel found“ (Projekt aufgelöst, noch keine Kanäle): **Teilbeleg**. Voll bestätigt ist es, sobald nach dem ersten Push Kanäle erscheinen.

## 2. Die drei Modi

| Modus | Befehl | Was passiert |
|---|---|---|
| validate (Standard) | `./scripts/publish-itch.sh <Version> <Kanal>` | nur lokale Prüfung, **kein Netz, kein butler**: Release-Manifest, ZIP-Hashes, beide Bundle-Ordner vollständig, Ordner = ZIP-Inhalt, Plattform nicht vertauscht (`build-info.txt`, ELF/`MZ`-Kennung), Linux-Startdateien ausführbar, Pflichtdateien, `dirty`-Flag |
| dry-run | `… --mode dry-run --butler PFAD` | zusätzlich `butler push --dry-run` je Bundle (offline, ohne Login); die von butler gemeldete Dateizahl muss der Ordner entsprechen (sonst z. B. unerwartete Ignore-Regeln) |
| push | `… --mode push --target test|public --rc-manifest DATEI --approve-version V --approve-commit C --approve-hash-windows H --approve-hash-linux H` | echter Upload, nur mit allen Freigaben (§3) |

`<Version>` ist die Basisversion (`0.1.0-alpha.1`) oder die volle (`…+rc.1`); an itch.io geht als `--userversion` immer die **volle Version aus dem Release-Manifest**. Gepusht wird der **entpackte Bundle-Ordner** `dist/<Kanal>/<Version>/<windows|linux>/RiffRacers`, nie eine ZIP, in die festen Kanäle `windows` und `linux` (keine Version, kein `-beta` im Namen).

## 3. Freigaben für einen Push

Die vier Werte stehen im Release-Manifest (`dist/<Kanal>/<Version>/manifests/release.json`): `version_full`, `commit`, ZIP-`sha256` je Plattform. Das Skript lehnt ab, wenn einer fehlt oder abweicht. Zusätzlich:

- **Ziel aus der Allowlist** (`test` oder `public`); eine Umgebungsvariable oder ein freier Name wird nicht angenommen.
- **RC-Manifest** (`rc_manifest.py create`, vorher archiviert) muss zum Build passen und `rc_manifest.py verify` bestehen; Status `frozen`. Nur für `test` erlaubt `--allow-stale` ein veraltetes Manifest (Probe mit dem alten Kandidaten).
- **Dieselbe Version nie mit anderem Inhalt:** das Ledger (`artifacts/ledger/deploy-ledger.json`) hält je Projekt/Version/Kanal den Hash des RC-Manifests; ein anderer Hash unter derselben Version wird abgelehnt.
- **public** verlangt außerdem `--confirm-public`, in [release-gate.md](release-gate.md) die Entscheidung `GO` mit eingetragener Entwicklerfreigabe, die Dateien `LICENSE.txt` und `FEEDBACK.txt` im Bundle und eine **abgeschlossene Probe desselben Inhalts auf `test`** (beide Kanäle im Ledger). Ein Push auf eine öffentliche Seite kann sofort live gehen: GO steht vor dem ersten Push.
- `--hidden` lässt butler einen neuen Kanal verborgen anlegen (nach dem butler-Handbuch bei **neuen** Kanälen; bei bestehenden Kanälen ein Fehler). Nicht an itch.io erprobt.

## 4. Probe auf der Testseite (WP12-Abnahme, noch zu tun)

1. Zwei Versionen nacheinander auf `test` pushen (z. B. `0.1.0-alpha.1+rc.1` mit `--allow-stale`, dann eine zweite RC-Nummer).
2. Mit der itch-App installieren, dann auf die zweite Version aktualisieren; Start, Versionszeile und Linux-Ausführbarkeit prüfen.
3. Manuellen Download getrennt prüfen (`tools/release/verify_download.py`).
4. **Delta-Größe** der zweiten Version aus butlers Ausgabe notieren; kein Einsparziel versprechen.
5. Ergebnisse in den Testbericht ([ALPHA-12.md](ALPHA-12.md) §5) eintragen.

## 5. Teilfehler

Schlägt der Push eines Kanals fehl (Netzwerk, Anmeldung, butler-Fehler), meldet das Skript **INCOMPLETE** und beendet sich mit Exit 2, ohne den zweiten Kanal anzufassen; das Ledger notiert `failed`. Ursache beheben, dann **denselben Befehl noch einmal** ausführen: bereits gepushte Kanäle mit demselben Inhalt werden übersprungen, nur der fehlende wird gepusht (ein Versuch je Kanal und Lauf, keine Wiederholungsschleife). Zeigt `butler status` nach einem Push den Kanal oder die Version nicht, endet das Skript mit **UNCONFIRMED**: von Hand prüfen. Ein Release ist erst **COMPLETE**, wenn beide Kanäle dieselbe Version und denselben Inhalt haben.

## 5a. Kein CI (ALPHA-13)

Der Upload nimmt den lokal gebauten `dist/`-Baum und baut nichts neu; das Skript prüft Manifest, Hashes und Ordner vor dem Push. Ein GitHub-CI gibt es nicht (Entscheidung des Inhabers, [ALPHA-13.md](ALPHA-13.md)).

## 6. Rollback und letzter guter Build

Archivierung und Rollback-Grenzen stehen in [release-protocol.md](release-protocol.md) §5 und [hotfix-rollback-plan.md](hotfix-rollback-plan.md). Ein Rollback ist ein neuer Push eines archivierten, geprüften Builds mit eigener Freigabe und eigener Versionsnummer; die Kompatibilität der Spielstände ist ohne WP15 **nicht** belegt.

## 7. Was die Tests belegen und was nicht

Belegt (`tests/test_releases.py`, simulierter butler): kein Push ohne Freigabe; falsches Ziel, falscher Kanal, ungültige oder unbekannte Version, fehlender oder vertauschter Bundle-Ordner, Hash-Abweichung (Freigabe und RC-Manifest), veraltetes Manifest, gleiche Version mit anderem Inhalt, `public` ohne GO, ohne Bestätigung und ohne Probe; Reihenfolge, Kanalnamen und Ordner statt ZIP; Netzwerkfehler → INCOMPLETE → Wiederholung nur des fehlenden Kanals; Statustabelle und begrenztes Warten. Mit dem **echten** butler belegt (2026-11-30): Version, `push --dry-run`, **ein echter Upload beider Bundles auf die private Testseite** `brimframe/riff-racers-upload-test` (Windows #2551294, Linux #2551311, Version `0.1.0-alpha.1+rc.1`), `butler status` als Tabelle, `push-preview` (0 neu, 0 geändert, 0 gelöscht), `--if-changed`. **Nicht belegt:** Installation und Update über die itch-App, `--hidden`, die Tags aus den Kanalnamen, ein Rollback-Push, ein öffentlicher Push.

**Statusformat:** `butler status <konto/projekt>` druckt eine Tabelle `| CHANNEL | UPLOAD | BUILD | VERSION |`; ein Build gilt erst mit Haken (`✓ #…`) als verarbeitet. Direkt nach dem Push kann er noch fehlen oder „No channel found“ melden; das Skript wartet bis zu zwei Minuten und meldet sonst UNCONFIRMED.
