# Belege zu AP-24 (Abschluss, Rollback, Integration)

Beschreibung und Ergebnisse: [`../SPRINT-3-ABSCHLUSSBERICHT.md`](../SPRINT-3-ABSCHLUSSBERICHT.md), [`../11-open-issues.md`](../11-open-issues.md), [`../12-rollback.md`](../12-rollback.md).

| Datei | Inhalt | Befehl |
|---|---|---|
| `commits.json` | alle Commits von `main` bis zum Kopf mit Paket, Dateizahl und Dokumentations-Kennzeichen | `python3 tools/vfx_integration_report.py commits --out FILE` |
| `ownership.json` | jede geänderte Datei gegen die Konfliktmatrix von AP-01 (Zeilen 1 bis 16); die Dateien außerhalb der eigenen Bereiche mit ihren Commits | `... ownership --out FILE` |
| `rollback.json` | Rückbau-Probe im Scratch-Klon: Gesamt, Merge, einzelne Commits, Pakete, Stapel-Leiter | `... rollback --out FILE` |
| `freeze-static.json` | die Statikprüfung des Gameplay-Freeze am Endstand (geschützte Bereiche, drei benannte Ausnahmen) | `python3 tools/vfx_freeze.py static --out FILE` |

Stand der Belege: Kopf `b9e0073`, Basis `f4e953f`. Die Probe liest nur Git; sie schreibt nichts außer der Ausgabedatei und legt keinen Branch und keinen Worktree an.
