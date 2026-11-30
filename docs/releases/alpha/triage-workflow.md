# ALPHA-07 — Triage-Workflow für Alpha-Feedback

Gilt ab der ersten Veröffentlichung der Alpha. Der Prozess ist für ein Ein-Personen-Studio (BrimFrame) gedacht: **eine Person entscheidet**, Entwicklungsarbeit läuft auf Anweisung des Inhabers (mit Claude als ausführendem Entwickler). Er erzeugt keine Telemetrie und verlangt von Testern keine personenbezogenen Angaben.

## 1. Rollen und Zuständigkeit

| Rolle | Wer | Aufgabe |
|---|---|---|
| **Eingang** | Inhaber | Meldungen auf itch.io lesen (Kommentare/Community), ins Protokoll eintragen ([triage-log.md](triage-log.md)), Rückfragen stellen |
| **Triage** | Inhaber (Vorschlag: Claude bereitet auf) | Schweregrad P0–P3, Bereich, Reproduzierbarkeit, Dublette? |
| **Fix** | Entwickler (auf Anweisung des Inhabers) | Reproduktion, Test, Korrektur, Validierung |
| **Retest** | Entwickler, bei P0/P1 zusätzlich Inhaber (Hand) | auf dem Kandidaten, mit den Schritten der Meldung |
| **Release-Entscheid** | Inhaber allein | Neubau, Veröffentlichung, Rücknahme eines Downloads, Änderung der Known Issues |

Keine Zusage von Antwortzeiten gegenüber Testern; die internen Ziele unten sind Richtwerte.

## 2. Schweregrade (Master-Prompt) und Richtwerte

| Stufe | Definition | Ziel | Behandlung |
|---|---|---|---|
| **P0** | Start/Absturz, Datenverlust, Sicherheit | sofort | **Download pausieren** bzw. Hinweis auf der itch-Seite, Fix und neuer RC vor jeder weiteren Verteilung. Nie ein Known Issue |
| **P1** | Kernfunktion unbrauchbar, falsche Wertung, Softlock, schwerer Performancefehler | vor dem nächsten RC | Release-Blocker. Nie ein Known Issue |
| **P2** | begrenzte, dokumentierbare Einschränkung | nach Aufwand, sonst Known Issue | mit Auswirkung und Workaround in die Known Issues (nach Reproduktion) |
| **P3** | kosmetisch | Backlog | Known Issue nur, wenn Spieler es wiederholt melden |

Hochstufen bei: mehreren unabhängigen Meldungen, Datenverlust, Auftreten ohne besondere Handlung. Herabstufen nur mit Begründung im Protokoll.

## 3. Ablauf

1. **Eingang** — Meldung ins Protokoll: ID `AF-NNN`, Datum, Link zur Meldung, Version (`+rc.N`), System, Kurzfassung. Fehlen Version/Schritte: einmal nachfragen (Vorlage: [feedback-template.md](feedback-template.md)). Persönliche Daten, die Tester freiwillig posten (Pfade, Namen), nicht übernehmen.
2. **Einordnen** — Dublette? Bereits in Known Issues oder `defects.md`? Gehört zu den Gates (Windows, Controller, Rechte)?
3. **Reproduzieren** — auf der gemeldeten Version, mit den Schritten, Seed und Strecke aus dem Bericht. Entwicklungswerkzeuge: `./tools/dev bugreport` (Paket mit Umgebung, Ereignissen, Prüfsummen) und die Probes aus `docs/releases/alpha/` (Rennfeld-Läufe, Smokes). Ergebnis: `reproduziert` / `nicht reproduziert` / `nur Beobachtung`. **Determinismus wird nicht behauptet** (Seed legt KI und Wetter fest, nicht die Bildzeiten).
4. **Klassifizieren** — P0–P3, Bereich (Rennkern, UI, Eingabe, Audio, FX, Performance, Build, Rechte), Zuständigkeit, Entscheidung: Fix jetzt / Fix später / Known Issue / kein Fehler.
5. **Fix** — erst ein roter Test oder eine rote Probe, die den Fehler zeigt (soweit machbar); kleinste Änderung; `./tools/validate` (voll) und die betroffene Probe; Änderung im `CHANGELOG.md` unter „Fixed“; Eintrag in `defects.md` (neuer Abschnitt) mit Beleg.
6. **Retest** — mit den Schritten der Meldung auf dem **neuen Kandidaten** (nicht auf dem Entwicklungsstand). P0/P1: voller Neubau (`docs/releases.md`, „Alpha builds“), Linux-Rauchtest, Windows sobald Hardware da ist, Handtest des Inhabers. P2/P3: Probe oder Test genügt.
7. **Abschluss** — Protokollzeile: Fix-Commit, behoben in `+rc.N`, Retest-Ergebnis. Known Issues aktualisieren (Zeile entfernen oder anpassen, **beide Fassungen**). Tester auf itch.io kurz antworten, wenn sie nachgefragt haben.
8. **Nicht reproduzierbar** — nach einer Rückfrage ohne Antwort und zwei erfolglosen Versuchen als `nicht reproduzierbar` führen; nicht in die Known Issues, aber im Protokoll behalten (Häufung beobachten).

## 4. Known-Issues-Regeln

- Nur reproduzierte oder gemessene Befunde, mit Auswirkung und Workaround; Beleg in der deutschen Fassung ([known-issues.de.md](known-issues.de.md)).
- **P0/P1 nie** als Known Issue: beheben oder als Release-Gate führen.
- Die Liste muss zu Scope und Tests passen: ein Known Issue, das ein Test als bestanden meldet, ist ein Widerspruch und wird geprüft.
- Beide Fassungen (EN öffentlich, DE intern) gleichzeitig ändern.

## 5. Veröffentlichungsschwelle während der Alpha

Neuer Kandidat nur, wenn: keine offenen P0/P1, `./tools/validate` grün, Neubau und Prüfsummen, Linux-Rauchtest, Lizenzprüfung (`tools/release/license_audit.py`), Known Issues aktualisiert. Windows: solange kein echter Test vorliegt, bleibt es ein offenes Gate (B-02).

## 6. Datenschutz

Keine Pflichtangaben, keine Telemetrie, keine Konten außer itch.io. Meldungen mit freiwillig geposteten persönlichen Daten werden nur für die Fehlersuche genutzt und nicht ins Repository kopiert. Neue Datenerhebung (auch Absturzberichte) braucht eine **eigene Freigabe** des Inhabers.
