# ALPHA-13 — GitHub Actions Release Automation

Datum: 2026-11-30 · Branch `demo` · Basis `d1d68ef4` (ALPHA-12, gepusht).

**WP-Status: NICHT UMGESETZT, auf Entscheidung des Inhabers vom 2026-11-30: „würde das sein lassen auf GitHub CI“; gebaut, geprüft, hochgeladen und freigegeben wird von der eigenen Maschine aus (ALPHA-10/11/12).** Ich hatte die Workflows gebaut und gepusht (`c54b3694`); der erste Lauf auf einem GitHub-Runner schlug nach 49,8 Minuten fehl. Auf Ihre Entscheidung habe ich die Workflows und den dazugehörigen Verifizierer wieder entfernt. **Gate G17 (CI-Freigabe) steht damit auf N/A durch Inhaber-Entscheidung**, mit dem lokalen Gegenstück aus §3.

## 1. Was gebaut wurde, gelaufen ist und wieder entfernt wurde

| Teil | Stand |
|---|---|
| `ci.yml`, `release-build.yml`, `release-verify.yml`, `tools/ci/verify_run.py`, `ci-runbook.md`, Workflow-Tests | **entfernt** (Commit dieses Abschlusses). Sie waren auf `origin/demo` (`c54b3694`) und liefen dort einmal |
| Erster `ci.yml`-Lauf (Run 46453430645, `ubuntu-24.04`) | **FAIL nach 49,8 Minuten.** Grün: Checkout, Python, Installation aus der Hash-Liste, Content-/Lua-Prüfung (142 Module, 2675 s auf 2 Kernen; lokal 562 s auf 8). Rot: 12 von 114 Testdateien: **`ffmpeg`/`ffprobe` fehlten** auf dem Runner (11 Dateien) und ein **bitgenauer Vergleich** der Reaktions-Clips mit den eingecheckten Dateien scheiterte an den letzten Float-Bits auf anderer Hardware |
| `release-build.yml`, `release-verify.yml` | **nie gestartet** (NOT RUN) |
| Secrets, Umgebungen, Uploads | **keine**; `BUTLER_API_KEY` lag nie in GitHub |
| Repository-Einstellung „Actions“ | **nicht geändert** (Actions sind weiter eingeschaltet, es gibt aber keinen Workflow mehr); abschalten auf Wunsch mit `gh api -X PUT repos/dcschmid/riff-racers/actions/permissions -F enabled=false` |

## 2. Warum die Entscheidung trägt (belegt, nur lesend geprüft)

- **Kein verlässlicher Schutz des Uploads möglich:** Branch-Schutz HTTP 403 „Upgrade to GitHub Pro or make this repository public“; Umgebungen, Umgebungs-Secrets und Pflicht-Prüfer für private Repositories laut GitHub-Dokumentation erst ab Pro/Team. Nach der Vorgabe des WP gäbe es dann ohnehin keinen CI-Upload.
- **Laufzeit und Kosten:** 49,8 Minuten je volle Validierung auf dem Runner, aus dem Freikontingent eines privaten Repositories; ein Release-Artefakt wäre rund 295 MB groß gegen 500 MB Speicher auf Free.
- **Zusätzlicher Aufwand:** Build-Server-Abhängigkeit aus der CI, ungetestete Workflows, zwei Wartungspfade.

## 3. Das lokale Gegenstück (was die Pflichten des WP heute abdeckt)

| Pflicht des WP | Lokal |
|---|---|
| Tests, getrennt vom Deployment | `./tools/validate` (voll oder `--quick`), `./scripts/build-release.sh …` (läuft das volle Gate selbst) |
| Defold/bob und Java exakt gepinnt, Herkunft und Integrität | bob: `tools/defold-version.json` (`bob_sha256`, geprüft von `tools/defold_build.py`); Java: `tools/toolchain/install_jdk.py` mit Temurin 25.0.5.1+2, Größe und SHA-256 vor dem Entpacken (echter Download geprüft, bob 1.14.1 läuft damit); Python-Umgebung der Validierung aus `tools/toolchain/requirements-validate.txt` mit Hashes; Laufzeitdateien: `tools/release/runtime-lock.json` |
| Beide Bundles, ZIPs, Manifest mit Commit/Version/Hashes | `build-release.sh` (Linux und Windows getrennt), `tools/release/rc_manifest.py create/verify` (ALPHA-10/11) |
| Linux-Ausführungsrechte erhalten | `rc_manifest.py` und `verify_download.py` vergleichen das Ausführbar-Bit je Datei |
| Release nutzt exakt die geprüften Artefakte, kein Rebuild | `publish_itch.py` baut nie; es prüft Manifest, ZIP-Hashes, Ordner = ZIP und die vier Freigabewerte (ALPHA-12) |
| `BUTLER_API_KEY` isoliert | liegt nur in Ihrem eigenen `butler login` (`~/.config/itch`), nie im Repository, nie in einem Log |
| Concurrency, keine parallelen Pushes, kein unkontrolliertes Retry | ein Skript, ein Lauf zugleich, Ledger je Projekt/Version/Kanal, ein Versuch je Kanal (ALPHA-12) |
| Release-Artefakte langfristig sichern | [release-protocol.md](release-protocol.md) §5 (Archiv außerhalb von Repository und `build/`) |

**Nicht abgedeckt, weil kein CI:** ein Bau auf einer fremden, sauberen Maschine. Ersatz: ein frischer flacher Klon mit der Hash-Umgebung (siehe §4).

## 4. Was von der Arbeit bleibt (und für jede frische Maschine gilt)

| Befund | Stand |
|---|---|
| **Frischer Klon von `origin` ließ sechs Tests in `tests/test_audio_final.py` fehlschlagen** (Sprint-4-Historie `118b04c..18fc682a` existiert nur noch als `refs/pull/2/head`, seit `demo` auf dem Squash-Commit sitzt) | behoben: Tests werden bei fehlender Historie übersprungen, lokal laufen sie weiter |
| **Volle `./tools/validate`-Prüfung in einem frischen flachen Klon mit der Hash-Umgebung** | PASS (581 s, 1457 Tests OK, 142 Lua-Module PASS); es hängt nichts an lokalen, nicht versionierten Dateien |
| **Audio-Tests brauchen `ffmpeg` und `ffprobe`** | auf jeder neuen Maschine installieren (Ihr Rechner hat sie); ohne sie schlagen 11 Testdateien fehl |
| **Reaktions-Clips bitgenau gegen die eingecheckten Dateien** | der Vergleich prüft jetzt Gelenke, Frames und Werte mit Toleranz 1e-5; der Lauf-zu-Lauf-Vergleich bleibt bitgenau |
| Pins für lokale, reproduzierbare Builds | `tools/toolchain/` (JDK-Installer, Toolchain-Pins, Hash-Liste), Test `tests/test_toolchain_pins.py` |

## 5. Abnahmekriterien

| Kriterium | Stand |
|---|---|
| Normaler Commit/PR/Tag löst keinen Push aus; Run/Hash-Manipulation scheitert vor dem Push; CI baut beide Plattformen; Dry-run und Test-Deploy aus CI-Artefakt | **entfallen** (kein GitHub-CI auf Entscheidung des Inhabers). Das Gegenstück ist in ALPHA-12 getestet (Ablehnungsfälle, echter Upload auf die Testseite) |
| Keine Secrets in Logs/Artefakten | erfüllt: es gibt keine Secrets in GitHub und keinen Workflow |
| Native Laufzeittests bleiben verpflichtend | unverändert ([ALPHA-10](ALPHA-10.md)) |

## 6. Manuelle Tests

| Test | Ergebnis |
|---|---|
| `ci.yml` auf GitHub | **FAIL** (Run 46453430645); danach auf Entscheidung des Inhabers nicht wiederholt |
| `release-build.yml`, `release-verify.yml` | **NOT RUN**, entfernt |
| Test-Deploy aus einem CI-Artefakt | **entfällt** |

## 7. Verbleibende Risiken und offene Punkte

- **Die Workflows sind auf `origin/demo` noch vorhanden, bis dieser Abschluss gepusht ist:** jeder Push, der die Dateien noch enthält, startet `ci.yml` (50 Minuten Freikontingent). Der Push des Abschlusses selbst startet keinen Lauf, weil der Stand ohne Workflow-Datei ist.
- Ohne CI gibt es keinen unabhängigen Bau auf einer fremden Maschine; die Reproduzierbarkeit stützt sich auf die Pins und den Klon-Test.
- Wer später auf GitHub Pro/Team wechselt oder das Repository öffentlich macht, kann die Workflows aus dem Verlauf (`c54b3694`, Dateien unter `.github/workflows/` und `tools/ci/verify_run.py`) wiederholen.

## 8. Commit-Referenz

Basis `d1d68ef4`; Workflows `e386203d`/`c54b3694` (gepusht), Korrekturen `88414348`, Rückbau und Abschluss im folgenden Commit (`git log --oneline -4`). Kein nächstes WP wurde begonnen.
