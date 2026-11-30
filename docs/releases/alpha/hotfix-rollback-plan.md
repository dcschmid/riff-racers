# Hotfix- und Rollback-Plan (ALPHA-11)

**Stand 2026-11-30: Plan, nicht erprobt.** Es gibt noch kein Testprojekt und keine veröffentlichte Version; Teilupload, Hotfix und Rollback sind **nicht im Testprojekt durchgespielt** (Gate G20 bleibt BLOCKED, WP12 liefert die Probe). Nichts hier ist als garantiert zu lesen.

## 1. Wann was

| Befund (nach [triage-workflow.md](triage-workflow.md)) | Maßnahme |
|---|---|
| **P0** (Datenverlust, Start unmöglich, Rechte-/Sicherheitsproblem) | sofort **Download stoppen** (Seite auf Entwurf/Restricted setzen oder die Datei im Dashboard ausblenden, Inhaber; Klickpfad im Testprojekt prüfen), dann Rollback (§3) oder Hotfix (§2) |
| **P1** (Rennen nicht abschließbar, häufiger Absturz, falsche Rechteangabe) | Download stoppen, wenn der Fehler für alle gilt; sonst Hotfix; Known Issues ergänzen |
| **P2/P3** | Known Issues und nächster Build; kein Hotfix erzwingen |

## 2. Hotfix

1. **Reproduzieren** (Version, Plattform, Schritte, Log nach [feedback-template.md](feedback-template.md)); ohne Reproduktion kein Fix, sondern ein Eintrag in den Known Issues.
2. **Minimal beheben**, nur die Ursache; Fehler vor dem Fix durch einen Test belegen.
3. **Versionieren:** nächste Vorabversion (`0.1.0-alpha.N+1`, nicht dieselbe Version mit anderem Inhalt); Save-Schema **nicht** ändern (Schema 5), sonst ist ein Rollback unsicher.
4. **RC-Prüfung:** neuer RC, betroffene Gate-Zeilen und die kritischen Smoke-Tests auf beiden Plattformen wiederholen; `rc_manifest.py create` (`frozen`) und `verify`; GO und Freigabe des Inhabers erneut (nicht aus dem ersten Release übernommen).
5. **Hochladen:** Ablauf aus [release-protocol.md](release-protocol.md) §2 (nacheinander, Versionsabgleich, Download-Prüfung); itch-App-Nutzer bekommen die neue Version als Update, manuelle Installationen nicht automatisch.
6. **Changelog** und Known Issues aktualisieren; Triage-Eintrag schließen.

## 3. Rollback (nur wenn möglich)

- **Voraussetzung:** ein zuvor getesteter Build im Archiv ([release-protocol.md](release-protocol.md) §5), dessen `rc_manifest.py verify` besteht. Fehlt er, gibt es kein Zurück, nur Download stoppen oder Hotfix.
- **Wie (nach WP12 zu bestätigen):** den archivierten Bundle-Ordner wie ein normales Update pushen (`butler push … --userversion <alte oder neue Versionsnummer>`); der Stand erscheint als **neuer Build**, nicht als rückgängig gemachter. Die Versionsnummer darf nicht für andere Inhalte doppelt vergeben werden; das Versionsschema des Alpha ordnet `rc` falsch (D-04), daher eine eindeutige neue Vorabversion nehmen.
- **Spielstände:** ein Rollback ist nur sicher, wenn der ältere Build das **Save-Format des neueren** liest. Die Downgrade-Prüfung (WP15: neueres Schema, Backup, Wiederherstellung) ist **nicht erfolgt**; bis dahin gilt ein Rollback nach einem Format- oder Schemawechsel als unsicher, und neuer Fortschritt kann verloren gehen. Das ist den Spielern offen zu sagen.
- **Kein Garantieversprechen:** die itch-App und Nutzer mit manuellem Download behalten ihre Version, bis sie aktualisieren; einen bereits geladenen Build kann niemand zurückrufen.

## 4. Teilupload

Ist nur ein Kanal aktualisiert, ist das Release unvollständig: Seite privat lassen oder (wenn schon öffentlich) den Stand im Seitentext benennen, den fehlenden Kanal kontrolliert nachpushen, danach `butler status` und `verify_download.py` für beide Plattformen. Keine Erfolgsmeldung vor dem Versionsabgleich beider Kanäle.

## 5. Was im Testprojekt zu beweisen ist (WP12, Gate G20)

Zwei Versionen hochladen, mit der itch-App installieren und aktualisieren; einen Kanal absichtlich unvollständig lassen; den Download stoppen und wieder freigeben; einen älteren archivierten Build zurückpushen und prüfen, was die itch-App daraus macht; Delta-Größe notieren. Ergebnisse in den Testbericht, nicht in dieses Dokument vorwegnehmen.
