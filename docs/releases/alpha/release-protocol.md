# Release-Protokoll und Ablauf (ALPHA-11)

**Stand 2026-11-30: NICHT AUSGEFÜHRT.** Nichts wurde hochgeladen oder veröffentlicht. Dieses Dokument ist der Ablauf und die Protokollvorlage; es wird erst beim echten Release ausgefüllt. Wer unten ein Feld leer sieht, hat es nicht erledigt.

## 1. Vorbedingungen (alle vor dem ersten `butler push`)

| # | Bedingung | Stand heute |
|---|---|---|
| 1 | **GO des Inhabers** in [release-gate.md](release-gate.md) mit Name, Datum, Version, Commit (ALPHA-10) | **fehlt** (Entscheidung BLOCKED) |
| 2 | **Ausdrückliche Freigabe zur öffentlichen Veröffentlichung**, getrennt vom GO | **fehlt** |
| 3 | Finaler RC: `rc_manifest.py create` meldet `status=frozen`, `rc_manifest.py verify` PASS, Ordner = ZIP-Inhalt | **fehlt** (nur der veraltete Kandidat `dcc468cd`, `stale`) |
| 4 | WP12: `butler` aus vertrauenswürdiger Quelle, Version festgehalten; Konto und Slug aus der autorisierten Seite bestätigt (`brimframe/riff-racers`); **private Testseite** für Proben | **fehlt** (`butler` nicht installiert) |
| 5 | Kanäle `windows` und `linux` ohne Version im Namen, Push des Bundle-Ordners, Allowlist in `tools/release/itch-targets.json` (ALPHA-12 umgesetzt: [itch-deploy-runbook.md](itch-deploy-runbook.md)); `test`-Projekt dort noch leer | **Skript fertig, Testseite fehlt** |
| 6 | Pre-Publication-Liste der [Metadaten-Checkliste](itch-metadata-checklist.md) §7 vollständig abgehakt | offen |
| 7 | Rechte: Lizenz-Audit am **finalen** Bundle (`license_audit.py`), keine Stability-Pflichten | offen |
| 8 | Letzter geprüfter Build archiviert (§5) | offen |

Keine Zugangsdaten in Repository, Build oder Logs: `butler login` macht der Inhaber einmalig lokal; der Schlüssel bleibt in seinem Benutzerprofil.

## 2. Reihenfolge

1. **Erstveröffentlichung: Seite bleibt privat** (Entwurf oder Restricted; der Klickpfad steht in der Checkliste §1, ob einzelne Dateien versteckt werden können, ist ohne Zugang **nicht geprüft**). Ein Push auf eine öffentliche Seite kann sofort live gehen, deshalb steht das GO **vor** dem ersten Push.
2. Trockenlauf: `./scripts/publish-itch.sh <Version> <Kanal> --mode dry-run --butler <gepinntes butler>` (offline, ohne Login) prüft den Ordner, vergleicht Butlers Dateizahl mit dem Ordner und schiebt nichts; Namen, Größen und Hashes gegen das RC-Manifest lesen.
3. **Nacheinander** pushen (keine atomare Veröffentlichung unterstellen): das Skript schiebt zuerst `windows`, dann `linux` mit `--mode push --target test|public` und den vier Freigabewerten (Version, Commit, beide ZIP-Hashes), liest nach jedem Push `butler status` und bricht beim ersten Fehler mit INCOMPLETE ab. Der Versionsabgleich der Kanäle ist Teil des Skripts; sein Lauf ist unten zu protokollieren.
4. **Teilfehler:** Schlägt ein Push fehl oder steht ein Kanal auf einer anderen Version, ist das Release **unvollständig**: sofort dem Inhaber melden, keine Erfolgsmeldung, nur den fehlenden Kanal kontrolliert wiederholen (kein automatisches Wiederholen in Schleifen), Seite privat lassen.
5. **Heruntergeladene Builds prüfen** (Testkonto, itch-App und manueller Download): pro Plattform
   `python3 tools/release/verify_download.py <rc-manifest.json> --platform linux-x86_64 <ZIP oder installierter Ordner> [--allow-extra '<Dateien der itch-App>']`
   (itch.io kann den ZIP-Container neu erstellen, deshalb zählt jede Datei im Inneren, nicht der ZIP-Hash). Dazu Smoke-Test: Start, Versionszeile (`Alpha v0.1.0-alpha.N`), ein Rennen, Beenden; auf Windows und Linux.
6. Erst nach bestandener Prüfung: **Seite auf Public** (Inhaber, im Dashboard).
7. **Als nicht eingeloggter Besucher** (privates Fenster oder zweites Konto): Seite, Downloadknöpfe, Dateinamen und Größen, Links aus dem Seitentext, Bilder, Teaser. Mit dem so geladenen Download Schritt 5 wiederholen.
8. Erreichbare URL in die Entwürfe eintragen ([drafts/devlog-first-public-alpha.md](media/drafts/devlog-first-public-alpha.md), [drafts/social-drafts.md](media/drafts/social-drafts.md), Teaser-Endkarte mit `make_teaser.py --url`). **Das Veröffentlichen der externen Posts (LinkedIn, Community) gibt der Inhaber getrennt frei.**
9. Support-Triage nach [triage-workflow.md](triage-workflow.md) starten. Es gibt **kein** laufendes Monitoring: Kommentare und Meldungen prüft der Inhaber zu Zeiten, die er festlegt; die erste Sichtung wird im Protokoll mit Datum notiert.
10. Ein kritisch fehlerhafter Build wird sofort zurückgezogen ([hotfix-rollback-plan.md](hotfix-rollback-plan.md)).

> **Seit ALPHA-13:** Der Build kann über `release-build.yml` in GitHub Actions laufen; das Artefakt wird mit `release-verify.yml` oder `tools/ci/verify_run.py` geprüft, der Upload bleibt lokal ([ci-runbook.md](ci-runbook.md)). Das Protokoll hält zusätzlich Run-ID und Artefakt-Digest fest.

## 3. Protokollvorlage (beim Release auszufüllen)

| Feld | Wert |
|---|---|
| Release-URL (öffentlich erreichbar bestätigt von / am) | |
| Version, Commit, `build_id` | |
| GO / Freigabe Veröffentlichung (Name, Datum) | |
| RC-Manifest (Datei, SHA-256 der Manifest-Datei, `status`) | |
| Zeitpunkt Push Windows / Linux (UTC) | |
| `butler status` Windows / Linux (Version, Build) | |
| Download-Prüfung Windows (Quelle, Ergebnis `verify_download`, Smoke-Test) | |
| Download-Prüfung Linux (Quelle, Ergebnis `verify_download`, Smoke-Test) | |
| Abweichungen (Container, Dateien) | |
| Besucher-Prüfung (Seite, Links, Bilder, Teaser) | |
| Zeitpunkt Public | |
| Externe Posts freigegeben (welche, wann) | |
| Erste Triage-Sichtung | |
| Archivpfad des Builds | |
| Changelog-Eintrag | |

## 4. Changelog beim Release

Eintrag in `CHANGELOG.md` und in den Devlog (englisch, nur Tatsachen aus Manifest und Known Issues); für einen Hotfix zusätzlich Ursache, Wirkung und die geänderte Version.

## 5. Archivieren des letzten geprüften Builds

Vor dem ersten Push und vor jedem Update: `dist/<Kanal>/<Version>/` vollständig (Bundle-Ordner, `packages/`, `manifests/`, `checksums/`, `reports/`) plus `rc-manifest.json` und `docs/releases/alpha/release-gate.md` kopieren nach `~/dev/backups/riff-racers-alpha/<Version>-rc<N>/` (außerhalb des Repositorys und von `build/`, die beim Aufräumen verloren gehen können) und dort mit `rc_manifest.py verify` prüfen. Ein Archiv ist nur so gut wie sein Test: ein zuvor **auf beiden Plattformen getesteter** Stand ist der einzige, auf den ein Zurückwechseln zielen darf.
