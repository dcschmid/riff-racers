# ALPHA-13 — GitHub Actions Release Automation

Datum: 2026-11-30 · Branch `demo` · Basis `d1d68ef4` (ALPHA-12, gepusht). **Gepusht (mit Ihrem Wort): `c54b3694`; das hat den ersten `ci.yml`-Lauf gestartet.** Kein Secret angelegt, kein Upload, die manuellen Workflows nicht gestartet. Sonst habe ich GitHub nur lesend über die API und `gh run view` genutzt.

**WP-Status: Workflows, Toolchain-Pins, Verifizierer, Runbook und Tests PASS; der erste Lauf von `ci.yml` auf GitHub (2026-11-30, Run 46453430645) ist FEHLGESCHLAGEN nach 50 Minuten (ffmpeg/ffprobe fehlten auf dem Runner, ein bitgenauer Vergleich scheiterte); die Korrekturen sind lokal committet, aber auf einem Runner noch NICHT bestätigt; `release-build.yml` und `release-verify.yml` sind NOT RUN; ein CI-Upload ist bewusst nicht gebaut.** Auf diesem Konto lassen sich geschützter Branch und Umgebung mit Prüfern nicht erzwingen (GitHub-API: HTTP 403 „Upgrade to GitHub Pro or make this repository public“; Umgebungsregeln für private Repositories laut Dokumentation erst ab Pro). Nach der Vorgabe des WP gibt es dann **keinen CI-Upload**: der Upload bleibt lokal nach GO (ALPHA-12), `BUTLER_API_KEY` liegt nicht in GitHub.

Artefakte: `.github/workflows/{ci,release-build,release-verify}.yml` · `tools/ci/{toolchain.json,requirements-ci.txt,install_jdk.py,verify_run.py}` · `tests/test_ci_workflows.py` · [ci-runbook.md](ci-runbook.md) (Setup, Secret-Anleitung, Release-Runbook, Pins) · [defects.md](defects.md) Abschnitt P.

## 1. Abhängigkeit

WP12: erfüllt (Skript, Allowlist, ein echter Test-Upload; offen nur die itch-App-Probe). Vorhandene Workflows: **keine** (`.github/workflows/` fehlte, D-13). Übernommen wurden die Build- und Validierungsskripte (`build-release.sh`, `tools/validate`, `rc_manifest.py`, `publish_itch.py`). Kein Skill nötig.

## 2. Tatsächliche Änderungen

| Änderung | Datei |
|---|---|
| **CI** (Push/PR auf `main`, `demo`): Validierung, voll bei Push, `--quick` bei PR; `contents: read`, keine Secrets, kein Artefakt, kein Upload; Konkurrenz je Ref | `ci.yml` |
| **Release-Build** (nur `workflow_dispatch`, nur Inhaber, nur `main`/`demo`): Eingaben geprüft, gepinnter Python/JDK, Linux- und Windows-Bundle in zwei getrennten Schritten aus einem Commit (vorher das volle Gate), RC-Manifest `frozen`, Artefakt mit ZIPs, Manifesten, Prüfsummen, Logs (7 Tage, rund 295 MB; ohne entpackte Bundles, die allein 758 MB brächten) | `release-build.yml` |
| **Release-Verify** (nur von Hand, `actions: read`): Lauf, Artefakt, Digest, Hashes, Commit und jede Datei gegen die Freigabe; `publish_itch.py --mode validate`; lädt nichts hoch | `release-verify.yml` |
| Toolchain: Python 3.14.10 mit **Hash-Liste** aller Pakete, Temurin 25.0.5.1+2 mit SHA-256, Installer, der vor dem Entpacken prüft; Defold/bob weiter über `tools/defold-version.json` | `tools/ci/*` |
| Verifizierer: Lauf (abgeschlossen, Erfolg, `workflow_dispatch`, richtiger Workflow, kein Fork, Branch, Commit), Artefakt (genau eines, nicht abgelaufen, Digest = ZIP-SHA-256), Paket-Hashes, RC-Manifest `frozen`, Datei-für-Datei-Prüfung; Bundle-Ordner werden aus den ZIPs mit den Ausführbar-Bits der ZIP-Attribute neu aufgebaut; Pfade können den Zielordner nicht verlassen | `tools/ci/verify_run.py`, `rc_manifest.verify(manifest, root)` |
| `tests/test_audio_final.py`: sechs Sprint-4-Historien-Audits werden übersprungen, wenn `118b04c`/`18fc682a` nicht im Klon sind (fand die Nachbildung der CI) | `tests/test_audio_final.py` |
| Tests: Richtlinien der Workflows (nur drei Dateien, Aktionen nur aus der Allowlist und auf Commit-SHA, kein `secrets.`, kein `butler`, keine gefährlichen Trigger, keine Schreibrechte, keine Ausdrücke in Shell-Blöcken, Timeouts, `persist-credentials: false`, Aufbewahrung ≤ 14 Tage, Pins konsistent), JDK-Installer, Verifizierer mit 20 Manipulationsfällen | `tests/test_ci_workflows.py` (11 Tests) |

## 3. Ausgeführte Befehle und Ergebnisse

| Befehl / Prüfung | Ergebnis |
|---|---|
| `gh api …` (nur lesend): Repository, Actions-Rechte, Branch-Schutz, Umgebungen, Secrets | privat, Konto `User`; Standard-Token-Rechte `read`, Actions dürfen keine PRs genehmigen, `sha_pinning_required` false; **Branch-Schutz HTTP 403 (Plan)**; 0 Umgebungen, 0 Secrets |
| GitHub-Dokumentation zu Umgebungen und Abrechnung | Umgebungen, Secrets und Prüfer für private Repositories erst mit Pro/Team/Enterprise; Artefakt-Speicher bei Free 500 MB, mit Packages geteilt (Zeile für persönliche Konten nicht eingesehen) |
| Commit-SHAs von `checkout` v7.0.1, `setup-python` v7.1.0, `upload-artifact` v7.0.2 per API geprüft | existieren in den Repositories der Aktionen (Daten Juli bis Oktober 2026) |
| `tools/ci/install_jdk.py` (echter Download, 141 MB) | SHA-256 und Größe stimmen mit dem Pin, `java -version`: Temurin 25.0.5.1+2 |
| `java -jar bob.jar --version` mit diesem JDK | bob 1.14.1 (sha1 `ee283d4d…`), `bob.jar`-SHA-256 gleich dem Pin |
| Artefakt wie im Workflow aus dem alten Kandidaten gepackt, `verify_run.py` mit nachgebildeten GitHub-Antworten (Manifest-Status nur für diese Probe auf `frozen`) | **PASS**: 295 MB, 145 Bundle-Dateien (94 + 51) aus den ZIPs neu aufgebaut, Ausführbar-Bits erhalten |
| `tests.test_ci_workflows` (mit und ohne PyYAML), `tests.test_releases`, `tests.test_audio_final` | PASS (11 + 21 + 35 Tests); mit PyYAML auch die YAML-Struktur aller Workflows |
| Nachbildung des CI-Testjobs: frischer flacher Klon (`--depth 1`), frische Python-Umgebung **nur aus der Hash-Liste**, `./tools/validate` (voll) | **Erster Lauf: 1 Datei rot** (`tests/test_audio_final.py`, 6 Tests), alles andere grün. Ursache: diese Audits lesen die alte Sprint-4-Historie `118b04c..18fc682a`; `demo` sitzt seit dem Rebase auf dem Squash-Commit von `origin/main`, die alten Commits gibt es auf `origin` nur als `refs/pull/2/head`. Lokal liefen sie, weil mein Objektspeicher sie noch hat (A13-08). Behoben: die sechs Tests werden übersprungen, wenn die Commits fehlen (Muster wie im selben File); lokal laufen sie weiter. **Zweiter Lauf, voller Stand `be46cad`: `./tools/validate` PASS in 581 s: 142 Lua-Module PASS, 1457 Tests OK (114 Dateien, 6 übersprungen), Content und Lua Exit 0.** Es hängt also nichts an lokalen, nicht versionierten Dateien; auf einem echten Runner ist es dennoch NOT RUN |
| **Erster Lauf von `ci.yml` auf einem GitHub-Runner** (Run 46453430645, Stand `c54b3694`, `ubuntu-24.04`) | **FAIL, 49,8 Minuten.** Grün: Checkout, Python 3.14.10, Systempakete, **Installation aus der Hash-Liste**, Content- und Lua-Prüfung (142 Module, 2675 s auf 2 Kernen; lokal 562 s auf 8). Rot: 1457 Tests, davon **12 Dateien** (19 + 8 + 7 + 6 + 4 + 4 + 2 + 5 Tests). Ursache 1: **`ffmpeg` und `ffprobe` fehlen** auf dem Runner (11 der 12 Dateien, auch `test_world_mix` über die Lautheitsmessung). Ursache 2: `test_reactions.test_generator_is_deterministic` vergleicht Clips **bitgenau** mit den eingecheckten Dateien; auf anderer Hardware weichen die letzten Bits der Float-Werte ab (zwei Läufe auf demselben Runner waren identisch). Dass die Tests lokal und im lokalen frischen Klon grün waren, lag an `ffmpeg` und CPU der eigenen Maschine |
| Korrekturen (lokal, **nicht auf einem Runner bestätigt**) | `ffmpeg` in die Systempakete beider Workflows und in `toolchain.json` (Test prüft die Übereinstimmung); der Vergleich mit den eingecheckten Clips prüft jetzt Gelenke, Reihenfolge, Frames und Werte mit Toleranz 1e-5, der bitgenaue Lauf-zu-Lauf-Vergleich bleibt. `test_reactions` und `test_ci_workflows` lokal grün. Ob hinter den ffmpeg-Fehlern weitere Ursachen stecken, zeigt erst ein neuer Lauf |
| `actionlint` | **NOT RUN**: Herunterladen und Ausführen der Binärdatei wurde in dieser Sitzung abgelehnt und nicht umgangen |

## 4. Abnahmekriterien

| Kriterium | Stand |
|---|---|
| Normaler Commit/PR/Tag löst keinen Push aus | **durch Konstruktion und Test belegt:** `ci.yml` hat weder Secrets noch Upload; die Release-Workflows laufen nur von Hand; kein Workflow enthält `butler`, `secrets.`, `tags:`. Ein echter Lauf steht aus |
| Unfreigegebener oder manipuliert referenzierter Run/Hash scheitert vor dem Push | **belegt im Test** (Verifizierer, 20 Fälle: fehlgeschlagener Lauf, falscher Event/Workflow/Branch/Fork/Commit, kein oder doppeltes oder abgelaufenes Artefakt, falscher Digest, falscher Hash, falsche Version, falsches Repository, veraltetes oder abweichendes Manifest, vertauschtes Paket) |
| Keine Secrets in Logs/Artefakten | **belegt:** es gibt keine Secrets im Repository und in den Workflows (Test); ob die Logs eines echten Laufs sauber sind, ist NOT RUN |
| CI baut beide Plattformen oder meldet BLOCKED | **vorbereitet, NOT RUN:** `release-build.yml` baut beide; der erste Lauf ist offen (Abhängigkeit vom Defold-Build-Server, Laufzeit, Speicher) |
| Native Laufzeittests bleiben verpflichtend | **bleiben:** die CI führt keine Spiel-Läufe auf Windows aus; Headless ersetzt sie nicht ([ALPHA-10](ALPHA-10.md)) |
| Dry-run und privater Testdeploy mit Freigabe; Nachweis kein Rebuild | **teilweise:** der Test-Upload aus ALPHA-12 (lokal) ist belegt; ein Dry-run und Test-Deploy **mit CI-Artefakt** sind NOT RUN (kein Artefakt). Kein Rebuild beim Deploy: `publish_itch.py` baut nie, `verify_run.py` entpackt nur |
| Teilfehler simulieren | Upload-Teilfehler in ALPHA-12 getestet; in der CI **nicht anwendbar**, weil kein CI-Upload existiert |
| Produktionsworkflow erst WP11 aktiv ausführen | **eingehalten:** kein Workflow wurde ausgeführt, kein Upload-Workflow existiert |

## 5. Manuelle Tests

| Test | Ergebnis |
|---|---|
| Erster Lauf von `ci.yml` auf GitHub | **FAIL** (Run 46453430645, siehe §3); Wiederholung mit den Korrekturen steht aus und kostet wieder rund 50 Minuten Freikontingent, deshalb erst nach Ihrer Entscheidung über den Umfang der CI |
| `release-build.yml` auf GitHub, beide Plattformen | **NOT RUN, BLOCKED** (braucht Ihre Auslösung von Hand; Build-Server unbewiesen) |
| `release-verify.yml` auf GitHub, `gh api …/zip` | **NOT RUN** (braucht ein Artefakt) |
| Test-Deploy aus einem CI-Artefakt auf die private Testseite | **NOT RUN** |
| Einstellung „SHA-Pinning erzwingen“ | **nicht geändert** (Repository-Einstellung, nur auf Ihr Wort) |

## 6. Verbleibende Risiken

- **Alles auf GitHub ist ungetestet.** Die Workflows können an einer Kleinigkeit scheitern (Syntax, Runner-Image, `gh api …/zip`, `tar`, Pfade); `actionlint` lief nicht. Der erste Lauf sollte ein Probelauf mit Ihnen sein.
- **Laufzeit und Kosten gemessen:** die volle Validierung brauchte auf dem Runner **49,8 Minuten** (lokal 10 Minuten im frischen Klon, 2 statt 8 Kerne und langsamere Kerne); der Release-Build läuft dasselbe Gate und baut danach beide Plattformen. Jeder Push auf `main`/`demo` startet `ci.yml` und verbraucht diese Minuten aus dem Freikontingent des privaten Repositories (Umfang laut GitHub-Seite zur Abrechnung; Ihren Kontostand kann ich nicht lesen).
- **Speicher:** das Artefakt belegt rund 295 MB von (laut Dokumentation) 500 MB; ein zweites Artefakt muss das erste verdrängen (Aufbewahrung 7 Tage, Löschen von Hand).
- **Defold-Build-Server:** die native Erweiterung wird dort gebaut; Ausfall = kein Build; die Quellen der Erweiterung verlassen den Rechner (wie bei lokalen Builds).
- **Nicht gepinnt:** Runner-Image (nur die Bezeichnung `ubuntu-24.04`), `lua5.4` aus dem Ubuntu-Archiv.
- **Übersprungene Audits in jedem frischen Klon:** die sechs Sprint-4-Historien-Tests laufen nur dort, wo `118b04c..18fc682a` vorhanden ist (hier und überall, wo `git fetch origin refs/pull/2/head` gemacht wurde). In der CI sind sie übersprungen; sie prüfen die abgeschlossene Sprint-4-Historie, nicht den Release-Kandidaten.
- **Eigene Prüfsummen:** Temurin-Hash und Hash-Liste stammen aus Herstellerquellen (Adoptium-API, PyPI) und wurden nicht unabhängig gegengeprüft.
- **Freigabewerte aus demselben Lauf:** wer sie nur aus der Build-Zusammenfassung kopiert, prüft nichts unabhängig; das Runbook verlangt die Werte aus dem getesteten Artefakt.

## 7. Was der Inhaber tun muss

1. Über den **Umfang der CI** entscheiden (50 Minuten je Push für das volle Gate): zum Beispiel Push nur `--quick`, das volle Gate nur im Release-Build und von Hand, Pull Requests quick.
2. Danach die Korrekturen pushen und den Lauf ansehen; mit Ihrem Wort `release-build.yml` einmal als Probe starten.
3. Optional: in den Repository-Einstellungen „Require actions to be pinned to a full-length commit SHA“ aktivieren.
4. Ob Sie auf Pro/Team wechseln oder das Repository öffentlich machen wollen, um später einen geschützten CI-Upload zu bauen, ist Ihre Entscheidung; ohne das bleibt der Upload lokal.

## 8. Commit-Referenz

Basis `d1d68ef4`; Commit der Workflows und Werkzeuge `e386203d`, der Bericht folgt in einem weiteren Commit (`git log --oneline -3`). Rollback mit `git revert <Commit>`. Kein nächstes WP wurde begonnen.
