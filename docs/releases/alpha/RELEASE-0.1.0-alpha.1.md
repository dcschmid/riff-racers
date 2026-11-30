# Release 0.1.0-alpha.1 — Protokoll

Ausgefüllte Vorlage aus [release-protocol.md](release-protocol.md) §3. Stand 2026-11-30 20:50 UTC. **Die beiden Uploads auf itch.io sind verborgen (`--hidden`) und werden erst vom Inhaber im Dashboard sichtbar geschaltet.**

| Feld | Wert |
|---|---|
| Release-URL | https://brimframe.itch.io/riff-racers (Seite öffentlich, „In development“; die Downloads sind noch **nicht sichtbar**) |
| Version, Commit, `build_id` | `0.1.0-alpha.1` (ohne `+rc`), `1db484effe47ae739737a267a20660cf085b8dba`, `0.1.0-alpha.1-beta-1db484e-4ad859e8a893` |
| GO / Freigabe | Daniel Schmid, 2026-11-30, im Chat („GO für 0.1.0-alpha.1“); siehe [release-gate.md](release-gate.md); die Probe auf der Testseite hat der Inhaber erlassen, das Ledger vermerkt es |
| RC-Manifest | [artifacts/final/rc-manifest.json](artifacts/final/rc-manifest.json), SHA-256 der Datei `df032464f5f86913549046b5ad5c266387c783c252bb16d330ec507d6d5b5f84`, Status `frozen` |
| Push Windows / Linux (UTC) | 2026-11-30 20:47:07 / 20:47:58 (`publish_itch.py … --mode push --target public --hidden`, [Protokoll](artifacts/final/push-public.log.txt)) |
| `butler status` | `windows` Upload #20973427, Build **#2554699** ✓, `linux` Upload #20973459, Build **#2554711** ✓, beide Version `0.1.0-alpha.1` |
| Vergleich mit dem lokalen Ordner (`butler push-preview`) | 0 neu, 0 geändert, 0 gelöscht in beiden Kanälen (63 und 112 unveränderte Einträge inkl. Ordner) |
| Download-Prüfung Windows | `butler fetch` der hochgeladenen Version, `verify_download.py`: **PASS**, 57 von 57 Dateien gleich dem Manifest. Smoke-Test: Abnahme des Inhabers für die ZIP (2026-11-30) |
| Download-Prüfung Linux | `butler fetch`, `verify_download.py`: **PASS**, 100 von 100 Dateien; der geladene Build startet mit „Alpha v0.1.0-alpha.1“ ([Bild](artifacts/final/itch-fetched-linux-build-starts.png)) |
| Abweichungen | `butler fetch` setzt alle Dateirechte auf `rwx`; das Ausführbar-Bit ist da (der Test prüft nur ein verlorenes Bit). Kein Dateiunterschied |
| Besucher-Prüfung (anonym) | Seite HTTP 200, **kein Download-Knopf, kein ZIP-Name** auf der Seite (Uploads verborgen); die Update-API antwortet anonym `{"latest":"0.1.0-alpha.1"}` für `windows` und `linux` |
| Zeitpunkt „Public“ (Uploads sichtbar) | **offen, Inhaber** |
| Externe Posts freigegeben | **offen** (Devlog, LinkedIn, Community: Entwürfe in `media/drafts/`, URL ist jetzt bekannt) |
| Erste Triage-Sichtung | offen (nach dem Sichtbarschalten) |
| Archivpfad | `~/dev/backups/riff-racers-alpha/0.1.0-alpha.1-final-1db484ef/` (ZIPs, Manifeste, Prüfsummen, Berichte, RC-Manifest, Audit) |
| Changelog | [CHANGELOG.md](../../../CHANGELOG.md), Release Notes: [release-notes-0.1.0-alpha.1.md](release-notes-0.1.0-alpha.1.md) |

## Neu belegt durch den echten Upload

- **Die Update-Abfrage aus ALPHA-14 bekommt jetzt eine echte Antwort mit `latest`** (`{"latest":"0.1.0-alpha.1"}`, auch bei verborgenen Kanälen). Die Version ist gleich der eigenen, das Spiel zeigt dann **keine** Meldung (Test: gleiche Version nie neu). Dass eine **neuere** Version die Karte zeigt, ist weiter nur mit Attrappe und über die Entwicklungs-Engine belegt, bis es ein `0.1.0-alpha.2` gibt.

## Was der Inhaber jetzt tut (Dashboard, https://itch.io/dashboard)

1. **Riff Racers → Edit game → Uploads:** beide Dateien (windows, linux) sind als verborgen angelegt; sichtbar schalten und speichern. Vorher prüfen (Checkliste §7 in [itch-metadata-checklist.md](itch-metadata-checklist.md)): Bezahlung „No payments“, Seitentext aus [itch-store-page.md](itch-store-page.md), Bilder und Cover (`media/`), KI-Angaben, Tags, „Kind of project“ downloadbar, Windows und Linux angehakt.
2. Danach als nicht eingeloggter Besucher die Seite öffnen, beide Downloads laden und mit `sha256sum` oder `verify_download.py` prüfen (itch.io kann die ZIPs neu verpacken; maßgeblich sind die Dateien darin, siehe unten).
3. Erst dann die externen Posts freigeben.

**Rückzug:** zeigt sich ein P0/P1, die Uploads im Dashboard wieder verbergen und nichts ankündigen; Plan in [hotfix-rollback-plan.md](hotfix-rollback-plan.md) (ein Hotfix hat die Version `0.1.0-alpha.2`, nie dieselbe Nummer mit anderem Inhalt).

## Offene Zeilen des Gates (vom Inhaber im GO übernommen)

G01, G13, G15 FAIL; G02 bis G06, G16, G18, G19, G20 BLOCKED. Wortlaut und Gründe: [release-gate.md](release-gate.md).
