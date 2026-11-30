# GitHub-Actions-Runbook (ALPHA-13)

**Stand 2026-11-30: `ci.yml` ist einmal auf GitHub gelaufen und FEHLGESCHLAGEN** (Run 46453430645, 49,8 Minuten: `ffmpeg`/`ffprobe` fehlten, ein bitgenauer Vergleich scheiterte; Korrekturen lokal, auf einem Runner nicht bestätigt). `release-build.yml` und `release-verify.yml` sind noch nie gelaufen (NOT RUN). Jede Aussage „läuft in der CI“ gilt erst nach einem grünen Lauf.

## 1. Die drei Workflows

| Datei | Start | Rechte | Secrets | Ergebnis |
|---|---|---|---|---|
| `.github/workflows/ci.yml` | Push und Pull Request auf `main` und `demo` | `contents: read` | keine | Validierung: voll bei Push, `--quick` bei Pull Request; **kein Upload, kein Artefakt, kein Release** |
| `.github/workflows/release-build.yml` | **nur von Hand** (`workflow_dispatch`), nur Inhaber, nur Ref `main` oder `demo` | `contents: read` | keine | baut Linux- und Windows-Bundle aus einem Commit (zwei getrennte Schritte, davor das volle Validierungs-Gate), RC-Manifest `frozen`, Artefakt (7 Tage) |
| `.github/workflows/release-verify.yml` | **nur von Hand**, nur Inhaber, nur `main`/`demo` | `contents: read`, `actions: read` | keine (nur das schreibgeschützte Job-Token) | prüft Lauf, Artefakt und jede Datei gegen die Freigabe; Trockenprüfung mit `publish_itch.py --mode validate`; **lädt nichts hoch** |

Ein normaler Push, ein Tag oder ein Pull Request startet nur `ci.yml`. Kein Workflow enthält `secrets.`, `butler`, `pull_request_target`, `workflow_run`, `schedule` oder eine Schreibberechtigung; das erzwingt `tests/test_ci_workflows.py` bei jeder Validierung. Eingaben stehen nie direkt in Shell-Zeilen, sondern in Umgebungsvariablen und werden vorher mit einem Regex geprüft.

## 2. Warum es keinen Upload aus der CI gibt

Das WP verlangt: Umgebung mit Prüfern, sonst ein Upload nur mit **geschütztem Ref**; ist die Trennung nicht verlässlich erzwingbar, **kein CI-Upload**. Auf diesem Konto ist sie es nicht (Stand 2026-11-30, nur lesend geprüft):

- Branch-Schutz: `gh api repos/dcschmid/riff-racers/branches/main/protection` antwortet **HTTP 403 „Upgrade to GitHub Pro or make this repository public to enable this feature“**.
- Umgebungen, Umgebungs-Secrets und Pflicht-Prüfer: laut [GitHub-Dokumentation](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments) für **private** Repositories nur mit GitHub Pro, Team oder Enterprise; „on a GitHub Free … plan … required reviewers are only available for public repositories“. Es gibt noch keine Umgebung und kein Secret (`total_count` 0).
- Ein `workflow_dispatch` mit Eingaben allein wäre eine Scheinfreigabe: wer Schreibrechte hat und einen Branch pushen kann, könnte den Workflow ändern.

Darum liegt `BUTLER_API_KEY` **nicht** in GitHub. Die CI baut und belegt, der Upload bleibt der lokale Schritt aus ALPHA-12 (`publish_itch.py`) nach GO. Wer später auf Pro/Team wechselt oder das Repository öffentlich macht, kann einen Deploy-Job ergänzen: Umgebung `itch-release` mit Prüfern und Deployment-Branches `main`, Secret nur dort, Job `needs` den Verify-Job, `concurrency: itch-release` mit `cancel-in-progress: false`, Aufruf von `publish_itch.py … --mode push` mit den Freigabewerten. Das ist **nicht umgesetzt und nicht erprobt**.

## 3. Ablauf eines Releases mit der CI

1. **Bauen** (Inhaber, Ref `demo` oder `main`, sauberer Stand): `gh workflow run release-build.yml --ref demo -f version=0.1.0-alpha.2 -f channel=beta -f rc=1` oder in der Oberfläche. Die Version muss `game/core/version.lua` entsprechen. Der Lauf schreibt Commit, Build-ID, beide ZIP-Hashes und den Artefaktnamen in die Zusammenfassung. Er ist **nicht freigegeben**.
2. **Testen:** Die ZIPs aus dem Artefakt laden, auf Windows und Linux wie in ALPHA-10 testen. Die Freigabewerte (Version `…+rc.N`, Commit, beide ZIP-Hashes) stammen aus dem **getesteten** Artefakt, nicht nur aus der Zusammenfassung desselben Laufs.
3. **Verifizieren:** `gh workflow run release-verify.yml --ref demo -f run_id=<id> -f channel=beta -f version=0.1.0-alpha.2+rc.1 -f commit=<12+ Hex> -f hash_windows=<sha256> -f hash_linux=<sha256>`; oder lokal ohne GitHub-Runner:
   `gh api repos/dcschmid/riff-racers/actions/runs/<id> > run.json`, `gh api repos/dcschmid/riff-racers/actions/runs/<id>/artifacts > artifacts.json`, `gh api repos/dcschmid/riff-racers/actions/artifacts/<artifact-id>/zip > artifact.zip`, dann `python3 tools/ci/verify_run.py --run-json run.json --artifacts-json artifacts.json --zip artifact.zip --dest . --repository dcschmid/riff-racers --workflow .github/workflows/release-build.yml --branch demo --branch main --channel beta --version … --commit … --hash-windows … --hash-linux …`. Er prüft: Lauf abgeschlossen mit Erfolg, von Hand gestartet, richtiger Workflow, kein Fork, erlaubter Branch, freigegebener Commit; genau ein Artefakt des erwarteten Namens, nicht abgelaufen, ZIP-SHA-256 gleich dem von GitHub notierten Digest; danach Paket-Hashes, RC-Manifest `frozen` und `rc_manifest.py verify` Datei für Datei (die Bundle-Ordner werden aus den ZIPs mit den Ausführbar-Bits der ZIP-Attribute neu aufgebaut). Eine Abweichung endet mit Exit 1 **vor** jedem Push.
4. **Hochladen** (lokal, WP12, **kein Rebuild**): `./scripts/publish-itch.sh <Version> beta --mode push --target test|public --rc-manifest rc-manifest.json --approve-…` aus dem entpackten, verifizierten `dist/`. Das Skript prüft Manifest, Hashes und Bundle-Ordner erneut.
5. **Sichern:** Artefakt und Manifest nach `~/dev/backups/riff-racers-alpha/…` ([release-protocol.md](release-protocol.md) §5); das GitHub-Artefakt läuft nach 7 Tagen ab.

## 4. Was gepinnt ist und was nicht

| Teil | Pin | Prüfung |
|---|---|---|
| Actions | `actions/checkout` v7.0.1, `actions/setup-python` v7.1.0, `actions/upload-artifact` v7.0.2, je als voller Commit-SHA mit Versionskommentar (Existenz und Datum der Commits am 2026-11-30 per API geprüft) | Policy-Test verbietet jede Aktion ohne SHA oder außerhalb der Allowlist |
| Defold / bob | 1.14.1, `tools/defold-version.json` (sha1, `bob_sha256`); `tools/defold_build.py` lädt von `d.defold.com` und lehnt eine abweichende Prüfsumme ab | `bob.jar` hier gleich dem Pin; `bob --version` mit dem gepinnten JDK: 1.14.1 |
| Java | Eclipse Temurin `jdk-25.0.5.1+2`, URL, Größe und SHA-256 in `tools/ci/toolchain.json`; `tools/ci/install_jdk.py` prüft vor dem Entpacken | echter Download hier: Hash stimmt, `java -version` meldet 25.0.5.1 |
| Python | 3.14.10 (`setup-python`), Pakete mit Hash in `tools/ci/requirements-ci.txt` (`--require-hashes --only-binary`) | frische Umgebung aus der Liste (siehe ALPHA-13.md) |
| Mitgelieferte Laufzeitdateien | `tools/release/runtime-lock.json` (Debs mit SHA-256) | schon im Bau |
| **Nicht gepinnt** | Runner-Image `ubuntu-24.04` (Bezeichnung, nicht die Image-Version), `lua5.4` aus dem Ubuntu-Archiv (nur Testinterpreter, nichts davon wird ausgeliefert), Defold-Build-Server | dokumentiert |

**Native Erweiterung und Build-Server:** `native/riff_window` ist eine native Erweiterung; bob baut sie auf Defolds öffentlichem Build-Server (`build.defold.com`). Der Bau in der CI braucht diesen Dienst und schickt die Quellen der Erweiterung dorthin; ist er nicht erreichbar, scheitert der Bau (dann gilt BLOCKED, nicht „grün“). Bisherige lokale Builds laufen genauso.

## 5. Speicher, Aufbewahrung, Kosten

Das Repository ist privat: Standard-Runner verbrauchen Ihr Freikontingent an Minuten, Artefakte Ihren Speicher (laut [GitHub-Dokumentation](https://docs.github.com/en/billing/concepts/product-billing/github-actions) 500 MB für Free, geteilt mit Packages; die Zeile für persönliche Free-Konten habe ich nicht eingesehen, Ihr Kontostand ist über die API nicht lesbar). Das Artefakt eines Release-Builds ist etwa **295 MB** (ZIPs, Manifeste, Logs ohne HTML-Berichte; mit den entpackten Bundles wären es 758 MB). Darum: **Aufbewahrung 7 Tage**, nur ein Release-Artefakt gleichzeitig, ältere mit `gh api -X DELETE repos/dcschmid/riff-racers/actions/artifacts/<id>` löschen. `ci.yml` erzeugt keine Artefakte. Ein Lauf der vollen CI-Validierung brauchte auf dem Runner **49,8 Minuten** (auf dem eigenen Rechner rund 10 Minuten im frischen Klon). **Jeder Push auf `main` oder `demo` startet `ci.yml` und verbraucht Minuten.**

## 6. Empfohlene Einstellung (nicht von mir geändert)

`gh api repos/dcschmid/riff-racers/actions/permissions` zeigt `sha_pinning_required: false`; die Standard-Rechte des Tokens stehen schon auf `read`, und Actions dürfen keine Pull Requests genehmigen. Die Einstellung „SHA-Pinning erzwingen“ im Repository (Settings → Actions) wäre eine zusätzliche Sicherung: sie ändert eine Repository-Einstellung, deshalb nur auf Ihr Wort.

## 7. Was belegt ist und was nicht

Belegt: Richtlinien der Workflows (Test), JDK-Installation mit echtem Download, bob mit dem gepinnten JDK, Verifizierer mit nachgebildeten GitHub-Antworten und mit den echten Daten des alten Kandidaten (295 MB Artefakt, 145 Bundle-Dateien, Ausführbar-Bits), alle Manipulationsfälle als Test, YAML-Struktur mit PyYAML. Zusätzlich belegt: die **volle** `./tools/validate`-Prüfung in einem frischen flachen Klon mit einer Python-Umgebung nur aus der Hash-Liste (581 s, 1457 Tests OK, 142 Lua-Module PASS). Dabei fiel auf, dass sechs Sprint-4-Historien-Tests in jedem frischen Klon fehlschlugen; sie werden jetzt übersprungen, wenn `118b04c..18fc682a` fehlt (A13-08), und laufen lokal weiter. **Nicht belegt:** jeder Lauf auf GitHub (CI, Build, Verify), die Laufzeit und der Speicher auf den Runnern, `actionlint` (Download und Ausführung wurde in dieser Sitzung abgelehnt), das Verhalten von `gh api …/zip`, ob der Defold-Build-Server aus der CI erreichbar ist, ein Dry-run und ein Test-Deploy mit CI-Artefakt (nach dem ersten Build möglich), simulierte Teilfehler **im Workflow** (die Teilfehler des Uploads sind in ALPHA-12 getestet, ein CI-Upload existiert nicht).
