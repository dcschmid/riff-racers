# ALPHA-11 — Publish, Verify & Hotfix Workflow

Datum: 2026-11-30 · Branch `demo` · Basis `cfd7a417` (ALPHA-10, nach dem Rebase auf `origin/main` gepusht). **Nichts veröffentlicht, nichts hochgeladen, kein `butler`-Aufruf, kein Zugriff auf ein Dashboard.**

**WP-Status: BLOCKED für die Veröffentlichung selbst; vorbereitet sind Ablauf, Protokoll, Hotfix-/Rollback-Plan und ein Werkzeug zur Download-Prüfung.** Die Abhängigkeit des WP ist „WP10 GO plus ausdrückliche Freigabe zur öffentlichen Veröffentlichung“. Beides fehlt: ALPHA-10 steht auf BLOCKED (nicht GO, [release-gate.md](release-gate.md)), der Inhaber hat keine Freigabe zur Veröffentlichung erteilt, und WP12 (Butler, private Testseite) sowie der finale RC fehlen. Ich behaupte deshalb **keine** Veröffentlichung, keine Release-URL und keine geprüften Downloads.

Artefakte: [release-protocol.md](release-protocol.md) (Vorbedingungen, Reihenfolge, Teilfehler, Protokollvorlage, Archivieren) · [hotfix-rollback-plan.md](hotfix-rollback-plan.md) · `tools/release/verify_download.py` · [defects.md](defects.md) Abschnitt N.

## 1. Abhängigkeitsprüfung

| Eingang | Stand |
|---|---|
| WP10 GO | **fehlt** (BLOCKED, offene P1, WP12–15 und finaler Bau fehlen) |
| Ausdrückliche Freigabe zur öffentlichen Veröffentlichung | **fehlt** |
| WP12/13 (Butler, CI) | **fehlen** (`butler` nicht installiert, keine Testseite, kein `.github/workflows/`) |
| Autorisierter Zugang zu itch.io | **keiner** für Claude; der Inhaber führt Dashboard-Schritte selbst aus (A8-06) |
| Unveränderte Artefakte | nur der **veraltete** Kandidat `dcc468cd` (`stale`), nicht freigabefähig |

## 2. Tatsächliche Änderungen

| Änderung | Datei |
|---|---|
| Download-Prüfung: vergleicht ein heruntergeladenes ZIP oder einen installierten Ordner **Datei für Datei** mit dem RC-Manifest (der ZIP-Container selbst zählt nicht, itch.io kann ihn neu bauen); erkennt geänderte, fehlende, zusätzliche Dateien und ein verlorenes Ausführbar-Bit auf Linux; entfernt einen fehlenden Oberordner `RiffRacers/` selbst; Dateien der itch-App mit `--allow-extra`; liest nur Dateien, kontaktiert itch.io nie | `tools/release/verify_download.py` |
| Release-Protokoll: acht Vorbedingungen mit Stand, zehn Schritte (privat beginnen, nacheinander pushen, Versionsabgleich, Teilfehler, Download-Prüfung, Public, Besucher-Prüfung, URL in Entwürfe, externe Posts getrennt freigeben, Triage ohne vorgetäuschtes Monitoring), leere Protokollvorlage, Archivierung | `release-protocol.md` |
| Hotfix- und Rollback-Plan (Wann was, Hotfix in sechs Schritten, Rollback mit Voraussetzungen und Grenzen, Teilupload, was im Testprojekt zu beweisen ist) | `hotfix-rollback-plan.md` |
| **Fehler aus ALPHA-09/10 behoben** (A11-01): `media_capture.py` löst `--out` absolut auf (die Release-Engine hatte 706 Laufzeitdateien in das entpackte Linux-Bundle geschrieben); `rc_manifest.py` prüft Bundle-Ordner und ZIP-Inhalt gegeneinander und lehnt Abweichungen ab; falsche Zahl (800) in ALPHA-10 und Gate korrigiert (94 Linux-, 51 Windows-Dateien), Manifest neu erzeugt | `tools/release/media_capture.py`, `rc_manifest.py`, `ALPHA-10.md`, `release-gate.md`, `artifacts/alpha10/…STALE.json` |
| Tests, Defect-Abschnitt N, Gate G16/G20 ergänzt, Changelog | `tests/test_releases.py` (18 Tests), `defects.md`, `release-gate.md`, `CHANGELOG.md` |

## 3. Ausgeführte Befehle und Ergebnisse

| Befehl / Prüfung | Ergebnis |
|---|---|
| Vergleich Bundle-Ordner ↔ ZIP (Linux) | 706 Fremddateien unter `RiffRacers/build/alpha09/` (alle von meinen Aufnahmeläufen), die 94 übrigen Dateien Byte für Byte gleich; Windows 51 = 51 |
| Fremdordner gelöscht, `rc_manifest.py create` / `verify` | Linux 94, Windows 51 Dateien, `status=stale`, **PASS**; eine absichtlich abgelegte Fremddatei wird als Abweichung gemeldet (Exit 1) und nach dem Entfernen wieder PASS |
| `verify_download.py` auf dem Linux-ZIP, dem Windows-ZIP | **PASS** (94 / 51 Dateien, ZIP-Hash gleich) |
| `verify_download.py` auf einem entpackten Ordner ohne `RiffRacers/` | PASS; mit zusätzlicher `.itch.toml` FAIL, mit `--allow-extra` PASS; nach `chmod -x` der Startdatei FAIL („lost the executable bit“) |
| `curl` auf `https://brimframe.itch.io/riff-racers` (nur Statuscode) | HTTP 200; mehr habe ich nicht geprüft: Seiteninhalt, Downloads und Kommentare sind **nicht** neu belegt |
| `tests.test_releases` | **PASS** (18 Tests) |
| `./tools/validate --quick` | siehe §4 |

## 4. Abnahmekriterien

| Kriterium | Stand |
|---|---|
| Öffentliche Seite und reale Downloads geprüft; URL, Version, Zeitpunkt, Manifest dokumentiert | **nicht erfüllbar (BLOCKED):** es gibt keinen Download und keine Veröffentlichung; die Protokollvorlage ist leer |
| Ohne Zugang oder Freigabe: BLOCKED mit konkreten manuellen Schritten, Veröffentlichung nie behaupten | **erfüllt:** BLOCKED, Schritte in §6 und in [release-protocol.md](release-protocol.md) |
| Hotfix-/Rollback-Pfad und Feedback-Triage dokumentiert | **dokumentiert** ([hotfix-rollback-plan.md](hotfix-rollback-plan.md), [triage-workflow.md](triage-workflow.md)); **nicht erprobt** (kein Testprojekt) |

## 5. Manuelle Tests

| Test | Ergebnis |
|---|---|
| Push auf die itch.io-Seite (privat oder öffentlich), `butler status`, Seite als Besucher, Downloads smoke-testen, Hashes der heruntergeladenen Bundles | **NOT RUN** (BLOCKED: kein GO, keine Freigabe, kein `butler`, kein Testprojekt) |
| Teilupload, Hotfix, Rollback im Testprojekt | **NOT RUN** (kein Testprojekt) |
| URL in Devlog/LinkedIn/itch-Texte eintragen, Posts veröffentlichen | **NOT RUN** (Platzhalter `[ITCH_URL]` bleiben; Veröffentlichen ist getrennt freizugeben) |
| Erste Support-Triage | **NOT RUN** (nichts veröffentlicht, also keine Meldungen) |

## 6. Was der Inhaber tun muss (manuell)

1. In [release-gate.md](release-gate.md) GO oder NO-GO entscheiden, nachdem WP12–15 erledigt oder ausdrücklich gestrichen sind und der finale RC steht (ALPHA-10 §7).
2. `butler` aus der offiziellen itch.io-Quelle installieren, `butler login` selbst ausführen (Schlüssel bleibt in Ihrem Profil), Konto und Slug bestätigen, eine **private Testseite** anlegen.
3. Die Veröffentlichung ausdrücklich freigeben; Seite bis nach der Download-Prüfung privat halten und selbst auf Public setzen.
4. Als nicht eingeloggter Besucher Seite, Downloads und Links prüfen, `verify_download.py` mit dem heruntergeladenen Build ausführen und das Ergebnis in die Protokollvorlage eintragen.
5. Die Veröffentlichung der externen Posts getrennt freigeben.

## 7. Verbleibende Risiken

- **Ablauf ungetestet:** Reihenfolge, Teilfehler- und Rollback-Verhalten sind Annahmen, bis WP12 sie im Testprojekt beweist; ob die Dashboard-Oberfläche einzelne Dateien verbirgt oder wie die itch-App einen zurückgepushten Build behandelt, ist nicht geprüft.
- **Rollback und Save-Format:** ohne WP15 (Downgrade-Tests) kann ein Zurückwechseln Spielstände entwerten.
- **Fehler in meiner Vorarbeit:** ALPHA-10 nannte zunächst falsche Dateizahlen, weil ich den Bundle-Ordner nicht gegen die ZIP geprüft habe; jetzt durch das Werkzeug erzwungen. Weitere Annahmen früherer WP, die ich nur aus Ordnern statt aus den ZIPs abgeleitet habe, sind nicht erneut durchsucht.
- **Kanalnamen** (`-beta`-Suffix im Skript, stabile Namen laut WP12) sind offen (A11-03).

## 8. Commit-Referenz

Basis `cfd7a417`; der Commit dieses WP enthält Werkzeug, Dokumente, Korrekturen und Tests (`git log --oneline -3`). Rollback mit `git revert <Commit>`.
