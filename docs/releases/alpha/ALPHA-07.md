# ALPHA-07 — Feedback, Known Issues & Triage

Datum: 2026-11-30 · Branch `demo` · Basis `042ac13c` (ALPHA-06, gepusht). **Am Spiel selbst nichts geändert**; Änderungen nur an den Bundle-Beilagen (`FEEDBACK.txt`), am Bundle-Schritt (`tools/release/runtime.py`), an Tests und an Dokumenten.

**WP-Status: PASS mit Auflagen.** Feedback-Vorlage, fünf Playtest-Fragen, Known Issues (EN öffentlich, DE intern) und Triage-Workflow liegen vor; `FEEDBACK.txt` wird mit jedem Bundle ausgeliefert. **Auflage:** der Feedbackweg (Kommentare/Community auf itch.io) ist **als „vor Veröffentlichung zu prüfen“ markiert**: die itch-Seite ist öffentlich, ob Kommentare aktiv sind, ließ sich von außen nicht bestätigen (A7-01). Die vorhandenen ZIPs (`dcc468cd`) enthalten `FEEDBACK.txt` noch nicht; sie kommt mit dem Neubau auf dem finalen Commit (nach ALPHA-14/15).

Artefakte: [known-issues.md](known-issues.md) (EN, öffentlich) · [known-issues.de.md](known-issues.de.md) (DE, intern, mit Belegen) · [feedback-template.md](feedback-template.md) (Vorlage, Fragen, itch-Text) · [triage-workflow.md](triage-workflow.md) · [triage-log.md](triage-log.md) (leeres Protokoll) · `FEEDBACK.txt` (Repository-Wurzel, im Bundle) · [defects.md](defects.md) Abschnitt I.

## 1. Abhängigkeit

ALPHA-01 (Scope, Defektliste) und ALPHA-06 (Bundles, Version, Lizenzen) liegen vor. Die Entscheidung E-8 (Spiel, Store und Spielertexte nur Englisch) bleibt maßgeblich: **die deutsche Known-Issues-Fassung ist intern** und wird nicht ausgeliefert, das Paket verlangt „DE/EN“.

## 2. Tatsächliche Änderungen

| Änderung | Datei |
|---|---|
| Neu: Feedback- und Bugreport-Anleitung für Spieler (Ort, Vorlage, fünf Fragen, wo Logs und Speicherstände liegen, „das Spiel sammelt nichts“) | `FEEDBACK.txt` |
| `FEEDBACK.txt` kommt in jedes Bundle; die README der Bundles verweist darauf; die Lizenzprüfung erwartet die Datei | `tools/release/runtime.py`, `tools/release/license_audit.py` |
| Test: Inhalt von `FEEDBACK.txt` (Felder, fünf Fragen, Bundle-Schritt) und Vorhandensein der WP-Dokumente | `tests/test_releases.py` (14 Tests) |
| Neu: Known Issues, Vorlage, Workflow, Protokoll; Scope-Matrix (itch-Zeile) und Defektliste (Abschnitt I) | `docs/releases/alpha/*` |

## 3. Ausgeführte Befehle und Ergebnisse

| Befehl / Prüfung | Ergebnis |
|---|---|
| Lesender Abruf `https://brimframe.itch.io/riff-racers` | Seite **öffentlich**: Titel „Riff Racers by BrimFrame“, Dev-Log (6 Beiträge, jüngster 2026-11-06), „Currently in development“, Tag „Free“, **kein Download**; Kommentar-/Community-Bereich im Abruf nicht erkennbar (A7-01) |
| `runtime.common_files` auf ein Probeverzeichnis | liefert `FEEDBACK.txt`, `LICENSE.txt`, `README.txt` (mit Verweis), `THIRD_PARTY_NOTICES.txt`, `build-info.txt`, `licenses/` |
| `.cache/ui-qa/bin/python -m unittest tests.test_releases` | **PASS** (14 Tests) |
| `./tools/validate --quick` | **PASS** (kein Release-Gate; 278 s, Python-Tests OK, Lua 120 Module) |
| Abgleich jeder Known-Issues-Zeile mit Beleg | 10 öffentliche Zeilen, jede mit Fundstelle (Defektliste, Messbericht oder Quellcode) in der DE-Fassung; ein Eintrag (HUD-Lesbarkeit) wurde **herabgestuft** zu „nicht getestet“, weil der Messwert über dem Rennbild unzuverlässig ist |

## 4. Abnahmekriterien

| Kriterium | Stand |
|---|---|
| Feedbackweg konkret und erreichbar bzw. vor Veröffentlichung als zu prüfen markiert | **konkret** (itch.io-Kommentare/Community, URL, Text für die Seite), **Erreichbarkeit nicht bestätigt → als „vor Veröffentlichung prüfen“ markiert** (A7-01) |
| Known Issues stimmen mit Scope und Tests überein; keine P0/P1 als bloße Known Issues | **erfüllt:** öffentlich nur P2/P3; P0/P1-Gates (Windows B-02, Controller B-04, Leistung B-05, Hören) stehen als **Tatsachen** unter „Platform status“ / „Not tested“ und in der DE-Fassung als Gates, nicht als Known Issues; offene P0/P1 im Spielumfang: keine bekannt |
| Bugreport enthält reproduzierbare Schritte und Versionsbezug | **erfüllt:** Pflichtfelder Version, System, Hardware, Eingabe, Strecke/Modus, Schritte, Erwartet/Tatsächlich, Häufigkeit; Version steht auf dem Titelbild und in `build-info.txt` (Hinweis A7-04: nur dort sichtbar) |

## 5. Manuelle Tests

| Test | Ergebnis |
|---|---|
| Trockenlauf der Vorlage mit einem erfundenen Fall durch einen Menschen | **NOT RUN** (kein Tester; die Felder sind gegen die vorhandene Bugreport-Pakete von Sprint 6 abgeglichen) |
| Kommentare/Community auf itch.io mit zweitem Konto prüfen | **NOT RUN** (Inhaber, Dashboard) |
| Lesbarkeit von `FEEDBACK.txt` auf Windows (Editor) und Linux | **NOT RUN** (reiner Text, Zeilenenden LF; Windows-Notepad zeigt LF seit Windows 10 1809 korrekt) |
| Logpfade unter Windows | Wine: keine Logdatei, Speicherstand unter `%APPDATA%\riff_racers\`; **echtes Windows NOT RUN** |

## 6. Verbleibende Risiken

- **Feedbackkanal unbestätigt** (A7-01). Ohne aktive Kommentare gäbe es keinen Rückkanal.
- **Windows-Berichte ohne Log** (A7-03) und **Version nur auf dem Titelbild** (A7-04) erschweren die Reproduktion.
- **Die Known Issues sind nur so vollständig wie der Teststand**: viele Bereiche sind „Not tested“ (Windows, Controller, andere Hardware, Hören).
- **Zwei Fassungen** der Known Issues müssen synchron bleiben; ein Test prüft nur, dass beide Dateien existieren, nicht ihren Inhalt.
- **Bundles ohne `FEEDBACK.txt`:** die aktuellen ZIPs enthalten sie nicht (Neubau nötig).

## 7. Folgeaufgaben

1. **Inhaber:** itch-Dashboard prüfen (Kommentare/Community), Seitentext aus [feedback-template.md](feedback-template.md) übernehmen, „Powered by Stability AI“ ergänzen; Entscheidung zu A7-03 (lokale Logdatei unter Windows) und A7-04 (Version in Einstellungen/Credits).
2. **Mit dem Neubau auf dem finalen Commit:** `FEEDBACK.txt` und `LICENSE.txt` kommen ins Bundle (Prüfung: `license_audit.py`).
3. Beim ersten echten Tester-Feedback: Triage nach [triage-workflow.md](triage-workflow.md), Known Issues nachziehen.
4. ALPHA-08 beginne ich erst auf Anweisung.

## 8. Commit-Referenz

Basis `042ac13c`; der Commit dieses WP enthält die oben genannten Dateien (`git log --oneline -3`). Rollback mit `git revert <Commit>`.

## 9. Nachtrag 2026-11-30: A7-03 und A7-04 auf Freigabe des Inhabers umgesetzt

| Punkt | Umsetzung | Prüfung |
|---|---|---|
| **A7-03 Logdatei unter Windows** | Desktop-Release-Builds (Linux, Windows; nicht HTML5, nicht `dev`) bekommen `write_log_file = 2` über die generierte Bob-Einstellung (`tools/release/versioning.py`); `game.project` bleibt unverändert. `FEEDBACK.txt` nennt den Pfad (`log.txt` neben `RiffRacers.exe`, bei jedem Start neu geschrieben) und warnt vor privaten Angaben | Unter Wine mit dem Windows-Bundle: `write_log_file=2` ohne Pfad schreibt `./log.txt` neben die EXE (14 Zeilen: Grafikgerät, Tonfehler, Controllername, `RIFF_BUILD`-Zeile), zweiter Start überschreibt, keine Benutzernamen oder Pfade; `write_log_file=1` schrieb keine Datei. Test `tests/test_releases.py` (Einstellung nur für Desktop-Release). **Echtes Windows NOT RUN** |
| **A7-04 Version in Settings und Credits** | Die Überschrift beider Bildschirme trägt die Versionszeile (`game/ui/settings/screen.lua`, `game/ui/credits/screen.lua`, Quelle `build_info.label()`) | `./tools/defold layout-shots --cases settings_all,credits --strict`: **PASS** bei 1280×800, 1280×720, 1920×1080; Bildprüfung; `luajit tests/credits_ui.lua` PASS; Schnellvalidierung siehe Commit |

Beides gelangt erst mit dem Neubau auf dem finalen Commit in die ZIPs.

