# Task Report: G11, Integrationsplanung, Commits, Rollback

**Worktree/Branch:** `~/dev/github/riff-racers`, `0.3.0-alpha.1`
**Start/End:** 2026-12-08
**Status:** `PASS` mit Einschränkung: nicht jeder Paket-Commit ist einzeln rücknehmbar (Abschnitt 3)
**Baseline commit:** `867fd949387de57951198d2a6bf8d702ee1063e3` (= `origin/0.3.0-alpha.1`, Arbeitsbaum sauber; `main` = `7c4adb63`)
**Final commit:** `11f23fcc1f55d2530b93afbccbef13a638f7396e` (gepusht zu `origin/0.3.0-alpha.1`)

## 1. Ist-Zustand und Beleg
- 16 Commits seit `main`, alle gepusht, kein Pull Request, keiner ändert `game.project`.
- Quellen und erzeugte Dateien sind versioniert; `./tools/validate` erkennt veraltete Erzeugnisse (`tools/validation/validate.py`, Manifest-Prüfsummen).
- Nicht versioniert: `build/`, `captures/`, `bugreports/` sowie **alle Taskberichte und Belegbilder** (dieser Paketordner).
- Zum Rollback stand in den Berichten fast durchweg „nicht ausgeführt“ (Ausnahme G10).

## 2. Genaue Änderungen
- Neu: `docs/engineering/track-engineering-sprint-6/integration.md` (SHA-256 `0caf941affbdbad76c62ceae6925a5bec5dc8a2c5a9161c36323b5211a4f04f1`): Regeln je Paket, Artefaktablage, Konfliktregel für erzeugte Dateien, Rollback-Tabelle, offene Punkte mit Owner und Nachweis.
- Kein Code, keine Daten, keine Assets, kein `game.project`. Kein Blender-Aufruf. Kein Branch, kein Worktree.

## 3. Tests
| Test | Laufbefehl/Szene | Erwartet | Ergebnis | Beleg |
|---|---|---|---|---|
| Rücknahme je Commit, textlich | `git merge-tree` gegen `867fd949` | jeder einzeln rücknehmbar | **7 von 16**; 9 brauchen spätere Commits zuerst | Tabelle in `integration.md` |
| Unveränderter Stand in Wegwerf-Klon | `./tools/validate --quick` | PASS | PASS (1508 Tests) | `G11_evidence/rollback-baseline.log` |
| 7 einzelne Rücknahmen | `git revert -n`, dann `--quick` | PASS | 7/7 PASS | `G11_evidence/rollback-results.txt` |
| `24873b85` + `6c1dfd1f` | wie oben | PASS | PASS | ebenda |
| `febfd025` + `2be66aa0` | wie oben | PASS | **FAIL**: `grip_contract` verlangt das zurückgenommene Verhalten | `G11_evidence/rollback-failed-case.log` |
| Neuerzeugung aller Strecken | `assets layout --write` (5×) und `assets data` im Klon | kein Diff | `data` und 3 Strecken ohne Diff; Frostfire verliert 3 Einträge; Iron Chorus nur andere Einrückung | Konsole |
| Projekt-Validierung | `./tools/validate` mit neuem Dokument | PASS | PASS (1559 Tests) | `G11_evidence/validate.log` |
| Build, Smoke, In-Game, Screenshots | nur ein Dokument geändert | | `NOT_RUN` | |

Rücknahmen sind **nicht** im Spiel gefahren (nur `--quick`, kein Engine-Lauf). Für die übrigen 7 abhängigen Commits ist die Validierung nach der Rücknahme `NOT_RUN`.

## 4. Regressions-/Release-Schutz
- Unveränderte Systeme: alles außer dem neuen Dokument.
- Rollback dieses Pakets: das Dokument löschen bzw. seinen Commit zurücknehmen (nichts hängt davon ab).

## 5. Offene Punkte und Entscheidung
- Liste mit Owner und Nachweis: Abschnitt „Open points“ in `integration.md`. Kein Blocker für weitere Pakete.
- Korrektur zu G10: der Schneewehen-Verlust bliebe nicht unbemerkt, `tests/test_frostfire_snowdrifts.py` schlägt dann an.
- Entscheidung beim Inhaber: Berichte und Belege liegen unversioniert und einmalig im Download-Ordner.
- Nicht gemacht (Nebenarbeit): Schneewehen in den Generator aufnehmen, Einrückung von Iron Chorus angleichen.
- Akzeptanzkriterien: reversibler Paket-Commit **TEILWEISE** (7/16 einzeln, die übrigen in Reihenfolge; ein Fall braucht eine Teständerung) · Test-/Änderungsprotokoll **JA** · keine `game.project`-Änderung **JA**.
- Folgetask: keiner gestartet. Phase 0 (G00 bis G11) ist damit abgearbeitet.
