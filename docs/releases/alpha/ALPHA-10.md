# ALPHA-10 — Release Candidate & Final GO/NO-GO

Datum: 2026-11-30 · Branch `demo` · Basis `f5c6f05d` (ALPHA-09, gepusht). **Am Spiel nichts geändert; nichts gebaut, hochgeladen oder veröffentlicht.**

**WP-Status: BLOCKED. Go/No-Go-Entscheidung: nicht GO.** Der Pflichteingang fehlt: **WP12–15 sind nicht ausgeführt** (Butler-Pipeline, GitHub Actions, Ingame-Update-Hinweis, Savegame-Migration), und das WP verlangt, den Kandidaten **nach WP14/15** einzufrieren. Ein finaler RC kann deshalb nicht gebildet werden, und die Tests am finalen RC (Windows, Linux, Updatepfad, Save-Migration) sind NOT RUN = BLOCKED. Bearbeitet wurde nur, was davon unabhängig ist: das Gate mit den vorläufigen Belegen, ein RC-Manifest-Werkzeug mit Test, der Abgleich des alten Kandidaten und dieser Bericht. **Auch ohne den Blocker stünde die Entscheidung auf NO-GO** (offene P1, siehe §5).

Artefakte: [release-gate.md](release-gate.md) (alle 20 Zeilen mit Status und Nachweis) · [artifacts/alpha10/rc-manifest-candidate-dcc468cd-STALE.json](artifacts/alpha10/rc-manifest-candidate-dcc468cd-STALE.json) (145 Dateien mit SHA-256, `status: stale`; Bundle-Ordner und ZIP-Inhalt gegeneinander geprüft) · `tools/release/rc_manifest.py` · [defects.md](defects.md) Abschnitt M.

## 1. Abhängigkeitsprüfung

| Eingang | Stand | Beleg |
|---|---|---|
| WP01–09 | abgeschlossen (mit Auflagen, je Bericht) | ALPHA-01…09 |
| WP12 Butler/itch-Pipeline | **fehlt** | `butler` nicht installiert, kein Testprojekt, `publish_itch.py` nur Trockenlauf (schiebt die ZIP statt der Bundle-Verzeichnisse) |
| WP13 GitHub Actions | **fehlt** | `.github/workflows/` existiert nicht (D-13) |
| WP14 Ingame-Update-Hinweis | **fehlt** | in [scope-matrix](scope-matrix.md) „NOT IMPLEMENTED“; kein Lua-Check gegen itch im Spiel |
| WP15 Savegame-Migration | **fehlt** | nur das vorhandene Schema 5 mit Migration; keine Backup-/Korruptions-/Downgrade-Tests |
| Genehmigte optionale Ausnahme für WP12–15 | **liegt nicht vor** | Der Inhaber hat WP12–15 nicht aus dem Umfang genommen |

## 2. Tatsächliche Änderungen

| Änderung | Datei |
|---|---|
| RC-Manifest-Werkzeug: `create` schreibt jede Datei beider Bundles und beide ZIPs mit SHA-256, Commit, Version, Build-ID; `status` ist nur dann `frozen`, wenn das Build-Manifest sauber ist, den ausgecheckten Commit nennt und der Arbeitsbaum unverändert ist, sonst `stale` oder `dirty`; `verify` prüft jede Datei neu und endet mit 1 bei fehlender, zusätzlicher oder geänderter Datei (Gate G14 als Befehl) | `tools/release/rc_manifest.py` |
| Vorläufiges Manifest des alten Kandidaten (`stale`, **kein RC**) | `artifacts/alpha10/rc-manifest-candidate-dcc468cd-STALE.json` |
| Ausgefülltes Release-Gate | `release-gate.md` |
| Test des Werkzeugs und der Gate-Datei | `tests/test_releases.py` |
| Defect-Abschnitt M, Changelog, dieser Bericht | `defects.md`, `CHANGELOG.md`, `ALPHA-10.md` |

## 3. Ausgeführte Befehle und Ergebnisse

| Befehl / Prüfung | Ergebnis |
|---|---|
| `sha256sum -c` über `SHA256SUMS.txt` des Kandidaten | beide ZIPs OK (`49e35056…`, `3196a389…`) |
| `rc_manifest.py create 0.1.0-alpha.1 beta` | `status=stale`, Kandidat `dcc468cd0a37`, ausgecheckt `f5c6f05de426`, Linux 94 und Windows 51 Dateien (**Korrektur 2026-11-30:** die erste Fassung nannte 800 Linux-Dateien, weil meine ALPHA-09-Aufnahmen 706 Laufzeitdateien in den Bundle-Ordner geschrieben hatten, siehe [defects.md](defects.md) A11-01; die ZIPs waren nie betroffen) |
| `rc_manifest.py verify` auf dem Manifest | **PASS**, jede Datei stimmt |
| `rc_manifest.py verify` auf einer Kopie mit einem geänderten Hash | **FAIL** (Exit 1, eine Abweichung) |
| `git diff --stat dcc468cd HEAD` über `game`, `assets`, `game.project` | 20 Dateien: Audio-Austausch, Lizenztexte, Versionszeile in Settings/Credits (A7-04) |
| Abgleich SHA-256 gegen die Dokumente (ALPHA-06/08, Metadaten-Checkliste, `artifacts/alpha06`) | die genannten Hashes und Größen stimmen mit dem Kandidaten überein |
| `tests.test_releases`, `./tools/validate --quick` | siehe §4 |

## 4. Abgleich gegen die Artefakte (vorläufig, alter Kandidat)

| Prüfpunkt | Ergebnis |
|---|---|
| SHA-256 und Größen in den Dokumenten | stimmen mit den ZIPs überein |
| Dateinamen im Store-Entwurf | stimmen mit den ZIP-Namen überein |
| Versionsanzeige | `release.json` nennt `0.1.0-alpha.1+rc.1`; **die Versionszeile in Settings/Credits (A7-04) fehlt im alten Kandidaten** |
| Rechteinventar | **passt nicht zum alten Kandidaten**: er enthält noch die fünf Stable-Audio-Schleifen (Quellen im Kandidaten-Commit ≠ HEAD) und weder `LICENSE.txt` noch `FEEDBACK.txt`; das Inventar beschreibt den Stand HEAD |
| Folge | **Die vorhandenen ZIPs dürfen nicht veröffentlicht werden.** Alle Hashes, Dateigrößen und Aufnahmen aus ihnen sind nach dem finalen Bau zu erneuern |

## 5. Offene P0/P1/P2

**P0:** keine bekannt. **P1 (= NO-GO bis zur Entscheidung des Inhabers):** A5-01 / B-05 (keine Leistungsmessung auf Windows und zweiter Hardware, keine vereinbarten Ziele) und B-04 (Controller nur an einem Gerät; bewerben nur als „8BitDo Ultimate 2C unter Linux getestet“); dazu die Pflicht-Zeile G01 (Sprint 04 `PARTIAL`). **P2 ohne Genehmigung** (der Inhaber muss jeden benennen und mit Auswirkung und Workaround freigeben): D-01, D-02 (Deutsch, durch E-8 entschieden), D-03, D-04, D-05, D-07, D-08, D-09, D-10, A4-06, A5-02, A5-03, A5-07, A7-01, A8-06, A8-07 (erledigt durch ALPHA-09, Eintrag nachzuziehen), A8-08, A9-01. Die Auswirkung je Punkt steht in [defects.md](defects.md); dort nachträglich zu markieren, was erledigt ist.

## 6. Manuelle Tests

| Test | Ergebnis |
|---|---|
| Finale ZIPs frisch entpacken, Start, Eingabe, vollständige Rennen aller Strecken, Pause, Einstellungen, Ergebnis, Neustart, Linux und Windows | **NOT RUN** (kein finaler RC) |
| Update über die itch-App im Testprojekt, manuelle Installation, Update-Check, Save-Migration beider Plattformen | **NOT RUN** (WP12–15 fehlen, kein Testprojekt) |
| Externe Testperson | **NOT RUN** (keine benannt) |
| Abgleich SHA-256 / Versionsanzeige / Rechteinventar / Store-Entwurf gegen **endgültige** Artefakte | **NOT RUN** (vorläufiger Abgleich in §4) |

## 7. Weg zum GO (nicht eigenmächtig begonnen)

1. WP11–15 ausführen oder vom Inhaber ausdrücklich aus dem Alpha-Umfang nehmen (Scope-Änderung, Store-Seite und Gate neu).
2. Commit einfrieren (Arbeitsbaum sauber), `rm -rf dist/beta/<Version>`, Linux dann Windows bauen, `license_audit.py`, Geheimnis-Suchlauf; `rc_manifest.py create` muss `status=frozen` melden.
3. Alle Tests am finalen RC (§6); Windows und Linux, Bilder mit geänderter Oberfläche neu aufnehmen (A9-01, A9-05).
4. Nach jeder Änderung neuer RC, betroffene und kritische Smoke-Tests wiederholen; vor der Freigabe `rc_manifest.py verify` (G14).
5. P1 benennen und entscheiden (Windows-Messung nachholen oder die Performance-Aussage auf „gemessen auf Radeon 890M“ beschränken, E-9), P2 einzeln freigeben.
6. Der Inhaber entscheidet ausdrücklich über GO und trägt Name, Datum, Version und Commit in [release-gate.md](release-gate.md) ein. Ohne diese Freigabe keine Veröffentlichung.

## 8. Verbleibende Risiken

- Der alte Kandidat ist weder aktuell noch rechtlich passend; wer ihn hochlädt, veröffentlicht Stand und Rechte, die das Inventar nicht beschreibt.
- Die Gate-Statuswerte sind Stand heute; jede spätere Änderung entwertet die betroffenen Zeilen (Regel „neuer RC nach jeder Änderung“).
- Das RC-Manifest belegt Unverändertheit der Dateien, nicht deren Qualität. `rc_manifest.py` prüft die ZIPs, wie `publish_itch.py` sie schiebt; WP12 will Bundle-Verzeichnisse. Das ist dort zu klären.

## 9. Commit-Referenz

Basis `f5c6f05d`; der Commit dieses WP enthält Werkzeug, Manifest, Gate, Bericht, Test und Defect-Abschnitt (`git log --oneline -3`). Rollback mit `git revert <Commit>`.
