# ALPHA-08 — itch.io Project Page

Datum: 2026-11-30 · Branch `demo` · Basis `778a6245` (ALPHA-07 und Folgearbeiten, gepusht). **Am Spiel nichts geändert, nichts auf itch.io geändert oder hochgeladen, nichts veröffentlicht.**

**WP-Status: PASS mit Auflagen (Entwurf).** Der Seitentext (Englisch), die Installationshinweise (EN öffentlich, DE intern), die Metadaten-Checkliste mit Klickpfad, die Tag-Prüfung, die KI-Offenlegung und die Download-Zuordnung zum Manifest liegen vor. **Auflagen:** (1) **kein autorisierter itch.io-Zugang** — es gibt weder Entwurf noch Entwurfslink, der Klickpfad ist Hand-off an den Inhaber; (2) **reale Bilder** aus ALPHA-09 fehlen (ALPHA-09 existiert noch nicht), es wurde kein Bild ausgewählt; (3) **Zahlung entschieden (2026-11-30): Alpha/Demo kostenlos, Bezahlung kommt später mit der Vollversion;** Kennzeichnungs- und KI-Angaben und die öffentlichen Texte prüft der Inhaber (Checkliste §7); (4) Windows-Download und Kommentar-Funktion: **erledigt 2026-11-30** (Windows 11/Radeon 780M abgenommen; Kommentare vom Inhaber eingeschaltet). **Entschieden 2026-11-30:** Titel bleibt „Riff Racers“; KI-Angaben im Formular vom Inhaber ausgefüllt; den Klickpfad führt der Inhaber selbst aus.

Artefakte: [itch-store-page.md](itch-store-page.md) (Seitentext und Felder, EN) · [install-notes.md](install-notes.md) (EN öffentlich, DE intern) · [itch-metadata-checklist.md](itch-metadata-checklist.md) (Klickpfad, Felder, Upload-Zuordnung, KI-Offenlegung, Tags, Bilder, Veröffentlichungsliste) · [defects.md](defects.md) Abschnitt K.

## 1. Abhängigkeit

ALPHA-06 (Bundles, Manifest, Lizenzen) und ALPHA-07 (Feedback, Known Issues) liegen vor; ihre offenen Punkte bleiben: Windows-Test (E-5), 10 REVIEW-Klänge und zwei Konzept-Ausschnitte (vom Inhaber freigegeben), die ZIPs `dcc468cd` sind **nicht** die finalen Dateien (Neubau nach ALPHA-14/15). **Fehlt:** ALPHA-09 (reale Bilder).

## 2. Tatsächliche Änderungen

| Änderung | Datei |
|---|---|
| Entwurf des Seitentextes (aus dem Entwurf von ALPHA-07 erweitert und umbenannt): Titelvorschlag, Kurzbeschreibung (90 Zeichen), Beschreibung, tatsächliche Features, Steuerung, Download und Installation, „Wenn es nicht startet“, getestete Systeme, Known Issues (Platzhalter), Feedback, „How AI was used“, Bedingungen, Credits | `itch-store-page.md` (vorher `itch-alpha-text.md`) |
| Installationshinweise Linux/Windows, Speicherorte, Prüfsummenprüfung (EN öffentlich, DE intern wegen E-8) | `install-notes.md` |
| Metadaten-Checkliste und Klickpfad | `itch-metadata-checklist.md` |
| Test: Dateinamen, Größen und SHA-256 der Entwürfe entsprechen dem aufgezeichneten Manifest | `tests/test_releases.py` (15 Tests) |
| Defektliste Abschnitt K, Scope-Matrix (itch-Zeile) | `defects.md`, `scope-matrix.md` |

## 3. Ausgeführte Befehle und Ergebnisse

| Befehl / Prüfung | Ergebnis |
|---|---|
| Lesender Abruf `https://brimframe.itch.io/riff-racers` | Seite öffentlich; Titel „Riff Racers by BrimFrame“, Dev-Log, „Currently in development“, Tag Free, **kein Download**; keine Kommentare im Abruf erkennbar |
| Abruf der itch.io-Qualitätsrichtlinien und der Ankündigung zur KI-Offenlegung | Offenlegungsfeld mit Graphics, Sound, Text & Dialog, Code; Tags ergeben sich aus dem Formular; Code von Sprachmodellen zählt als generative KI; klassische Spiel-KI, prozedurale Generierung und dynamische Musik nicht; keine unpassenden Tags; Screenshots empfohlen; Sprachen nur, die das Spiel hat |
| `./scripts/publish-itch.sh 0.1.0-alpha.1 beta` (Trockenlauf) | druckt `butler push <Linux-ZIP> $ITCH_TARGET:linux-beta --userversion 0.1.0-alpha.1` und `… windows-beta …`; **„Nothing uploaded.“** Prüfsumme und Größe der ZIPs gegen das Manifest bestanden |
| Zuordnung Dateien ↔ Manifest | Linux 148 098 489 Bytes `49e35056…`, Windows 141 765 453 Bytes `3196a389…` stehen in der Checkliste und in den Installationshinweisen; Test dafür |
| Prüfung der Windows-EXE auf Signatur | **nicht signiert** (leeres Signaturverzeichnis) → Hinweis auf der Seite |
| `.cache/ui-qa/bin/python -m unittest tests.test_releases` | **PASS** (15 Tests) |

## 4. Abnahmekriterien

| Kriterium | Stand |
|---|---|
| Vollständige, ehrlich gekennzeichnete Store-Page als Entwurf; Downloadzuordnung und Angaben stimmen mit dem Manifest überein | **erfüllt als Textentwurf** (Alpha-Kennzeichnung in der ersten Zeile, „unfinished“, Windows-Vorbehalt, Known Issues, KI-Offenlegung); Zuordnung zum Manifest geprüft und per Test gesichert; **Bilder fehlen** (ALPHA-09); **kein Entwurf auf itch.io** (kein Zugang) |
| Keine öffentliche Veröffentlichung; keine nicht belegten Features oder Leistungsversprechen | **erfüllt:** nichts veröffentlicht oder hochgeladen; Features aus dem Scope (Co-op als „tested with virtual controllers only“), Leistung nur mit Messbedingungen, kein Mindestsystem behauptet, Controller nur „tested with an 8BitDo Ultimate 2C on Linux“ |
| Entwickler prüft Zahlungseinstellung, Kennzeichnungen und öffentliche Texte | **vorbereitet:** Checkliste §7 mit Zahlungseinstellung (kostenlos, keine freiwilligen Zahlungen ohne Entscheidung), Kennzeichnungen (In development, Alpha, KI), Texten; **durch den Inhaber auszuführen** |

## 5. Manuelle Tests

| Test | Ergebnis |
|---|---|
| Entwurf oder Restricted-Seite im itch.io-Dashboard anlegen und lesen | **NOT RUN** (kein Zugang) |
| Prüfen, ob Kommentare/Community aktiv sind; zweites Konto | **NOT RUN** |
| Seite als Besucher lesen, Dateiflags (Linux/Windows) nach dem Upload prüfen | **NOT RUN** |
| KI-Offenlegungsformular ausfüllen | **NOT RUN** (Inhaber; Antworten und Belege in der Checkliste §4) |
| Bilder einsetzen | **NOT RUN** (ALPHA-09) |

## 6. Verbleibende Risiken

- **Öffentliche Seite existiert schon:** jeder Upload dort ist sofort sichtbar; das Staging im Dashboard (Entwurf, Restricted, versteckte Datei) ist ungeprüft. Ohne Entscheidung des Inhabers wird nichts hochgeladen.
- **KI-Offenlegung unvollständig:** Text & Dialog und die Herkunft des Logos kennt nur der Inhaber; eine falsche Angabe widerspricht den itch.io-Richtlinien (Entfernung aus Suche und Browse möglich).
- **Zahlen und Dateien veralten:** nach dem Neubau stimmen Größen, Prüfsummen und Dateinamen nicht mehr; der Test schlägt dann an und erzwingt die gemeinsame Erneuerung.
- **Titel:** „Riff Racers – Public Alpha“ ändert die bestehende Seitenüberschrift; „Demo“ im Titel passt nicht mehr zu E-3.
- **Windows-Download:** ohne echten Test nur mit Vorbehalt; unsigniert, SmartScreen kann warnen.
- **Bilder** müssen echte Alpha-Aufnahmen sein; die Key-Art ist eine KI-Illustration und darf nicht als Gameplay erscheinen.

## 7. Folgeaufgaben

1. **Inhaber:** Zugang oder Klickpfad nutzen ([itch-metadata-checklist.md](itch-metadata-checklist.md) §1); Entscheidungen: Titel, Zahlungseinstellung, Windows-Download, Kommentare/Diskussion, KI-Angaben (Text & Dialog, Logo), Staging-Weg.
2. **ALPHA-09 (auf Anweisung):** reale Bilder; danach Cover und Screenshots in die Seite.
3. **Nach dem finalen Neubau:** Dateinamen, Größen, Prüfsummen in Checkliste, Installationshinweisen und `artifacts/alpha06/release.json` gemeinsam erneuern; Known Issues einfügen.
4. **Erst nach GO des Inhabers:** Upload (`butler push --publish`) und Sichtbarkeit.

## 8. Commit-Referenz

Basis `778a6245`; der Commit dieses WP enthält die genannten Dateien (`git log --oneline -3`). Rollback mit `git revert <Commit>`.
