# ALPHA-02 — Race Core QA & Blocker Fixes

Datum: 2026-11-29 · Branch `demo` · Basis `18fc682a07bdef6d9d1607eae2e2c8bde5d4600d` (Baseline aus ALPHA-01) plus die uncommitteten Änderungen dieses WP.

**WP-Status: PASS mit Auflagen.** Alle fünf Strecken sind in jeweils drei bis fünf vollen Rennen mit dem ganzen Zwölferfeld abgeschlossen, Wertung, Kollision, Abkürzungen und Boxengasse sind in der echten Engine geprüft, und die Voll-Validierung ist grün. Ein **P1** wurde gefunden und behoben (endlose KI-Rücksetzschleife in der Thunderforge-Boxengasse). Auflagen: keine Handtests, keine echten Controller, kein Windows, keine Release-Engine (alles `NOT RUN`, siehe §6); die Belege sind automatisierte Läufe mit Software-Rendering unter Xvfb. Optionale Modi (Meisterschaft, Pitstop, Co-op) sind im Scope und wurden vollständig mit den vorhandenen Proben geprüft: bestanden.

Artefakte: [race-matrix.md](race-matrix.md) (Renn-Testmatrix) · [defects.md](defects.md) Abschnitt D (Defektliste) · Regressionstest `tests/pit_bay_route.lua` · [artifacts/](artifacts/) (Rennzusammenfassung, Probenstatus, Validierungslog).

## 1. Abhängigkeit

ALPHA-01: `PASS mit Auflagen` (Entscheidungen E-1…E-7 vom Inhaber an Claude delegiert und übernommen, E-5 offen). Der Eingangsnachweis ist damit vorhanden. Die Auflagen aus ALPHA-01 (Windows, Controller, Lizenzen, Release-Engine) betreffen die Rennlogik nicht und bleiben für ALPHA-03 bis -06 offen.

## 2. Tatsächliche Änderungen (alle uncommittet)

| Datei | Änderung |
|---|---|
| `game/core/pit/bay_path.lua` | **Fix des P1.** Die Route in eine Box nimmt die seitliche Verschiebung an jeder Stelle so weit zurück, dass der Abstand zur nächsten Boxenmauer ≥ `WALL_CLEAR` = 2,5 m bleibt (+26/−2 Zeilen). Spielverhalten sonst unverändert: gleiche Boxen, gleiche Geschwindigkeiten, gleiche Dienstzeiten |
| `tests/pit_bay_route.lua` (neu) | Regressionstest: alle Boxen aller fünf Strecken, Route in der schmalen Gasse ≥ 2,35 m von jeder Mauer, Route endet ≤ 1,5 m neben dem Boxenmittelpunkt; 7763 Prüfungen |
| `tools/validation/lua_modules.py`, `tests/test_validate_suite.py` | Modul `pit_bay_route` registriert (134 Module; die Zählung der Suite angepasst) |
| `game/main/foundation_probe.lua` | Entwickler-Fixture des Feldrennens: KI-Karts nach einem abgeschlossenen Stopp auf dem Ausfahrtsbogen (Thunderforge/Frostfire) werden getrennt als `exit_run` gezählt; Intrusion-Prüfung sonst unverändert |
| `tests/test_audio_final.py` | (aus ALPHA-01, E-7) Paket-Test überspringt den Squash-Commit |
| `CHANGELOG.md`, `docs/releases/alpha/*` | Eintrag und Berichte |

Nicht angefasst: `game.project`, App-Manifeste, Abhängigkeiten, `assets/source`, Strecken-/Kart-/Fahrer-Assets, Strecken-Geometrie, Punkte/Wertung/Ergebnis, Speicherformat. Keine Track-Neugestaltung.

## 3. Der gefundene P1

Kurzfassung (Details, Messwerte und Beweisführung in [race-matrix.md §2](race-matrix.md)):

- **Befund:** Thunderforge, headliner (7 Runden), Saat 303 und 304: zwei KI-Karts bleiben nach ihrer Boxenanforderung 4 Runden lang an der Boxenmauer hängen (v ≈ 1 m/s, x = −46,4…−46,5), werden alle ≈ 20 s als „AI stuck“ zurückgesetzt und bleiben am selben Punkt stehen. Das Rennen endet nie (`FOUNDATION_FAIL timeout`). Deterministisch bei Wiederholung.
- **Ursache:** Boxenroute verschiebt 2,5 m aus der Gassenmitte, die Gasse ist dort 4,0 m breit, ein Kart ruht ab 2,05 m an der Mauermittellinie; gemessener Routenabstand 0,89 m (Thunderforge) bzw. 0,79 m (Frostfire Run), 1,95–1,98 m (Iron Chorus, Razorline, Cathedral, streifend), 1,45 m auf dem Rückweg der letzten Box jeder Strecke.
- **Fix und Nachweis:** Abstand nach dem Fix ≥ 2,50 m überall; Test rot→grün; die vorher hängenden Läufe bestehen (Thunderforge Saat 303, 304, 306 mit zwei, zwei bzw. einem KI-Stopp); `pit-probe` PASS auf allen fünf Strecken; Voll-Validierung grün.
- **Schwere:** P1 (KI-Schleife, Kart ohne Wertung bis zum Ziel, wiederholtes Blockieren der Boxengasse). Der Mensch ist nicht blockiert: die Ergebnisse erscheinen, sobald alle menschlichen Fahrer im Ziel sind (`game/app/results_flow.lua`).

Berichtigung zu ALPHA-01: die dortige Aussage „die KI fährt in natürlichen Rennen nicht zum Boxenstopp“ (aus dem Sprint-4-Bericht) trifft nicht zu — die KI stoppt in Rennen über drei Runden (Scope-Matrix und `defects.md` D-01 sind korrigiert).

## 4. Ausgeführte Befehle und Ergebnisse

Alle Läufe Linux, Debug-Engine, Xvfb (Software-Rendering). Einzelheiten, Zahlen je Lauf und Rohlogs: [race-matrix.md](race-matrix.md), [artifacts/](artifacts/).

| Befehl / Werkzeug | Ergebnis |
|---|---|
| `./tools/defold build` (zweimal, nach Fix und nach Fixture-Anpassung) | PASS |
| `tools/validation/foundation_probe.py` über 22 volle Feldrennen (5 Strecken × 3 Stufen/Saaten, 3/5/7 Runden, zwölf Fahrer) | **22 PASS**, 0 Skript-/Ressourcenfehler; davor 2 FAIL (Thunderforge 303, 304) und 1 Umgebungsabbruch (Xvfb) |
| `lap_probe.py` ×5 Strecken (normal, expert, 2 Runden) | PASS (Cathedral und Frostfire expert nach Xvfb-Ausfall wiederholt: PASS) |
| `collision_probe.py` ×5 (327–449 Versuche je Strecke) | PASS (Cathedral, Frostfire mit `--timeout 2700` wiederholt) |
| `cut_probe.py` ×4 Strecken (je 17 Szenarien) | PASS |
| `./tools/defold pit-probe` ×5 Strecken (je 11 Szenarien), `pit-gamepad-probe` | PASS |
| `./tools/defold smoke`, `input-smoke`, `menu-finish-smoke` | PASS |
| `./tools/defold coop-smoke` | PASS (inkl. Fünf-Strecken-Tour, Neustart, Ergebnisse) |
| `./tools/defold championship-smoke` | PASS (fünf Rennen, Neustart nach Rennen zwei) |
| `./tools/defold demo-finale-smoke` | PASS, Fall `series` 22 PASS (S4 O-31 nicht wieder aufgetreten) |
| `luajit tests/pit_bay_route.lua` | PASS 7763 Prüfungen; **rot** mit dem Original von `bay_path.lua` (Cathedral Box 1: 2,18 m < 2,35 m) |
| `.cache/ui-qa/bin/python -m unittest tests.test_validate_suite tests.test_audio_final` | OK |
| `./tools/validate` (voll) | **PASS**: 142 Lua-Module, `VALIDATION PASS … 514 Lua files`, 1438 Python-Tests OK, Exit 0, 646 s ([artifacts/alpha02-validate.log](artifacts/alpha02-validate.log)) |

Nicht gelaufen: `./tools/defold rewind-access-smoke`, `semgrep` (kein sicherheitsrelevanter Code geändert; ALPHA-06 plant den Lauf), `./tools/dev`-Werkzeuge, Rennen mit `--deep`/Stufen `encore`/`legendary_set` (9 und 11 Runden), HUD-/Layout-Probes (ALPHA-03).

## 5. Abnahmekriterien

| Kriterium | Stand |
|---|---|
| Kein reproduzierbarer P0/P1 im freigegebenen Rennumfang | **erfüllt**: der einzige gefundene P1 ist behoben und mit Regressionstest und Engine-Wiederholung belegt. Rest-Einschränkung: nur Stufen warm_up, opening_act, headliner mit voller Distanz geprüft (encore/legendary_set: NOT RUN) und nur mit dem Autopiloten als Spieler |
| Alle freigegebenen Strecken abschließbar, nachvollziehbare Ergebnisse, keine Checkpoint-Exploits mit falscher Wertung | **erfüllt**: 22 volle Rennen, alle 12 Fahrer je Rennen im Ziel mit gültiger Zielzeit und Bestrunde; Exploit-/Wrong-Way-Tests je Strecke in der Voll-Validierung; zwölf echte Ergebnisse je Rennen in `championship-smoke` (der Vergleich gegen das unabhängige Punkte-Orakel, `results_standings_probe`, stammt aus Sprint 2 und ist in ALPHA-02 nicht neu gelaufen) |
| Optionale Modi bestanden oder ausgeblendet und dokumentiert | **bestanden**: Meisterschaft, Pitstop (Spieler und KI), Co-op. **Riff Rewind** in ALPHA-02 nicht erneut in der Engine geprüft (`rewind-access-smoke` NOT RUN; nur die Lua-Tests der Voll-Validierung, Engine-Beleg aus Sprint 2/4 bleibt `DOC`). Einschränkungen: Co-op-Boxenstopp nur gestellt, Controller virtuell, Co-op-Tour-Finale nicht in der Engine getestet |

## 6. Manuelle Tests

| Test | Ergebnis |
|---|---|
| Rennen von Hand fahren (Tastatur) auf allen fünf Strecken | **NOT RUN** (kein Mensch am Gerät; die Läufe sind Autopilot- und Skriptläufe) |
| Echter Controller (Xbox/PlayStation) im Rennen | **NOT RUN** (E-5 offen) |
| Windows-Rennen | **NOT RUN** |
| Release-Engine-Rennen | **NOT RUN** (Release-Build erst in ALPHA-06) |
| Visuelle Prüfung von Boxenroute und Garageneinfahrt nach dem Fix | **NOT RUN** (nur Zahlen und Engine-Abschluss; die Fahrlinie in die Box 1/2 ist jetzt enger an der Gassenmitte, bis die Mauer sich öffnet, danach ein Spurwechsel von etwa 4 m auf 5 m Länge — im Spielerauge nicht beurteilt) |

## 7. Verbleibende Risiken

- **Enger Spurwechsel in Box 1 und 2 (Thunderforge, Frostfire):** nach dem Fix bleibt die Route bis zur Garagenöffnung 1,9–2,1 m neben der Gassenmitte und wechselt dann die restlichen ≈ 4 m in ≈ 5 m. Die KI hat in allen Läufen (5 Stopps in drei Thunderforge-Rennen) sauber bedient, Spielerauge/Optik nicht geprüft. Beobachten in ALPHA-03/-09 (Screenshots).
- **Rennfeld = Autopilot:** der Menschenfahrer wird nur in Proben (Boxen, Meisterschaft, Co-op, Eingabe) simuliert; Fahrgefühl und echte Eingabelatenz sind nicht bewertet.
- **Stufen encore/legendary_set** und Wetterrennen (Regen/Schnee) sind in diesem WP nicht gefahren; sie laufen in der Voll-Validierung nur mit einer Runde je Strecke.
- **Frostfire:** 1–2 KI-Rücksetzungen je Rennen in der letzten Runde (Hellfire Leap) sind beabsichtigtes Strecken-Risiko, aber auffällig und für Wertungsvergleiche zu beachten.
- **Parallele Läufe:** Xvfb-Anzeigennummern können kollidieren und einzelne Läufe abbrechen (3 von ≈ 60), Läufe sind dann zu wiederholen.
- **Offen aus ALPHA-01** unverändert: Windows, Controller-Hardware, Lizenz-REVIEWs, Hören, Release-Engine-Performance.

## 8. Folgeaufgaben

1. ALPHA-03 (UI, Eingabe, Accessibility) kann beginnen; es soll die Boxeneinfahrt Thunderforge/Frostfire einmal im Bild prüfen.
2. Optionale Wiederholung mit `--deep` und den Stufen encore/legendary_set vor dem Release-Gate (ALPHA-10) — Rechenzeit ≈ 25–35 min je Strecke.
3. E-5 (Windows- und Controller-Tester) klären; ohne Antwort bleiben G04/G07 `NOT RUN`.

## 9. Commit-Referenz

Basis `18fc682a`. Änderungen **uncommittet** im Arbeitsbaum (Code: `game/core/pit/bay_path.lua`, `game/main/foundation_probe.lua`, `tools/validation/lua_modules.py`, `tests/pit_bay_route.lua`, `tests/test_validate_suite.py`, `tests/test_audio_final.py`; Doku: `CHANGELOG.md`, `docs/releases/alpha/`). Ich committe nicht ohne Auftrag; Rollback: `git checkout -- <Dateien>` und `rm tests/pit_bay_route.lua` (der Fix ist eine einzige Datei von 26 hinzugefügten Zeilen).
