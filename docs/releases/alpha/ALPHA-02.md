# ALPHA-02 — Race Core QA & Blocker Fixes

Datum: 2026-11-29 · Branch `demo` · Basis `18fc682a07bdef6d9d1607eae2e2c8bde5d4600d` (Baseline aus ALPHA-01) plus die Änderungen dieses WP (Commits `1a47990b`, `77a1b9e0` und der Nachtrags-Commit).

**WP-Status: PASS mit Auflagen.** Alle fünf Strecken sind in vollen Rennen mit dem ganzen Zwölferfeld abgeschlossen (Warm-up bis Legendary Set, 3 bis 11 Runden, 32 Rennen; dazu fünf Wetterrennen), Wertung, Kollision, Abkürzungen, Boxengasse und Riff Rewind sind in der echten Engine geprüft, und die Voll-Validierung ist grün. Ein **P1** (endlose KI-Rücksetzschleife in der Thunderforge-Boxengasse) und ein **P2** (KI fährt nach abgelaufener Boxenanforderung die Gasse ohne Maschine) wurden gefunden und behoben. Nachtrag desselben Tages: die zunächst offenen Punkte Encore/Legendary, Wetter und `rewind-access-smoke` sind nachgeholt (§4b). Auflagen: keine Handtests, keine echten Controller, kein Windows, keine Release-Engine (alles `NOT RUN`, siehe §6); die Belege sind automatisierte Läufe mit Software-Rendering unter Xvfb. Optionale Modi (Meisterschaft, Pitstop, Co-op) sind im Scope und wurden vollständig mit den vorhandenen Proben geprüft: bestanden.

Artefakte: [race-matrix.md](race-matrix.md) (Renn-Testmatrix) · [defects.md](defects.md) Abschnitt D (Defektliste) · Regressionstest `tests/pit_bay_route.lua` · [artifacts/](artifacts/) (Rennzusammenfassung, Probenstatus, Validierungslog).

## 1. Abhängigkeit

ALPHA-01: `PASS mit Auflagen` (Entscheidungen E-1…E-7 vom Inhaber an Claude delegiert und übernommen, E-5 offen). Der Eingangsnachweis ist damit vorhanden. Die Auflagen aus ALPHA-01 (Windows, Controller, Lizenzen, Release-Engine) betreffen die Rennlogik nicht und bleiben für ALPHA-03 bis -06 offen.

## 2. Tatsächliche Änderungen

| Datei | Änderung |
|---|---|
| `game/core/pit/bay_path.lua` | **Fix des P1.** Die Route in eine Box nimmt die seitliche Verschiebung an jeder Stelle so weit zurück, dass der Abstand zur nächsten Boxenmauer ≥ `WALL_CLEAR` = 2,5 m bleibt (+26/−2 Zeilen). Spielverhalten sonst unverändert: gleiche Boxen, gleiche Geschwindigkeiten, gleiche Dienstzeiten |
| `tests/pit_bay_route.lua` (neu) | Regressionstest: alle Boxen aller fünf Strecken, Route in der schmalen Gasse ≥ 2,35 m von jeder Mauer, Route endet ≤ 1,5 m neben dem Boxenmittelpunkt; 7763 Prüfungen |
| `tools/validation/lua_modules.py`, `tests/test_validate_suite.py` | Modul `pit_bay_route` registriert (134 Module; die Zählung der Suite angepasst) |
| `game/core/pit/manager.lua`, `tests/pitstop.lua` | **Fix des P2 (A2-06).** Läuft eine Boxenanforderung der KI ab, wird ihre Boxenroute entfernt (3 Zeilen); 4 neue Prüfungen in `tests/pitstop.lua` (rot ohne Fix) |
| `game/main/foundation_probe.lua` | Entwickler-Fixture des Feldrennens: KI-Karts nach einem abgeschlossenen Stopp auf dem Ausfahrtsbogen (Thunderforge/Frostfire) werden getrennt als `exit_run` gezählt; Intrusion-Prüfung sonst unverändert |
| `tests/test_audio_final.py` | (aus ALPHA-01, E-7) Paket-Test überspringt den Squash-Commit; die Sprint-4-Historientests prüfen jetzt den Bereich bis zum Merge-Commit `18fc682a` statt bis `HEAD` (sonst wäre jeder spätere Commit „ein Commit des Sprints“) |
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
| `./tools/validate` (voll), zweimal | Erster Durchgang (nach Fix A2-01): **PASS**, 142 Lua-Module, 1438 Python-Tests, Exit 0, 646 s. Nach Fix A2-06: Lua/Content **PASS** (142 Module, `PITSTOP PASS: 174 assertions`, `PIT BAY ROUTE PASS: 7763 checks`), die Python-Tests scheiterten nur in `test_audio_final` (Historientests, siehe §4b), nach dem Pin auf den Merge-Commit `tools/validation/run_unittests.py` **1438 Tests OK**, Exit 0. Die beiden Hälften liefen nacheinander auf demselben Code ([artifacts/alpha02-validate.log](artifacts/alpha02-validate.log)) |

Nicht gelaufen: `semgrep` (kein sicherheitsrelevanter Code geändert; ALPHA-06 plant den Lauf), `./tools/dev`-Werkzeuge, HUD-/Layout-Probes (ALPHA-03).

## 4b. Nachtrag: die zunächst nicht gelaufenen Punkte

| Punkt | Ergebnis |
|---|---|
| Encore (9 Runden) und Legendary Set (11 Runden), fünf Strecken | **10 von 10 PASS** (nach Fix A2-06; [race-matrix.md §1b](race-matrix.md)); in diesen Rennen stoppen 7–11 von 12 KI-Fahrern |
| Regen- und Schneerennen | **5 von 5 PASS** (3 Runden, erzwungenes Wetter je Strecke); über die volle Distanz und mit Zufallswetter NOT RUN |
| `./tools/defold rewind-access-smoke` | **PASS** (alle Fälle: empty, offer, mash-enter, mash-esc, keys, pad, mouse, library, followup; 20 + 13 Prüfungen, 0 Fehlschläge) |
| Optik der Boxeneinfahrt | **teilweise**: Engine-Bild der Einfahrt gelang nicht (der Spieler stoppte nicht), Ersatz ist eine Draufsicht aus den Streckendaten, die den Knick an der Mauerecke zeigt ([race-matrix.md §2c](race-matrix.md)) |
| Handtests, echte Controller, Windows | **NOT RUN**, nicht ohne Mensch/Gerät möglich (E-5 offen) |
| Release-Engine | **NOT RUN**: die Proben setzen die Debug-Engine voraus (Entwicklerschalter sind in Release-Builds wirkungslos, `docs/releases.md`); Release-Rennen gehören in ALPHA-06 mit dem Release-Bundle |

Fund des Nachtrags: A2-06 (P2, behoben), siehe [race-matrix.md §2b](race-matrix.md). Außerdem scheiterte die Voll-Validierung nach dem Commit des Fixes, weil die Sprint-4-Historientests den Bereich `118b04c..HEAD` prüften und damit jeden späteren Commit als Teil des Sprints sahen; der Bereich ist jetzt auf den Merge-Commit begrenzt.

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
| Visuelle Prüfung von Boxenroute und Garageneinfahrt nach dem Fix | **teilweise**: Draufsicht aus Streckendaten (Knick von etwa 60° an der Mauerecke vor Box 1/2); Engine-Bild mit Kart an der Box und Urteil aus Spielersicht **NOT RUN** |

## 7. Verbleibende Risiken

- **Knick in der Route zu Box 1 und 2 (Thunderforge, Frostfire):** nach dem Fix bleibt die Route bis zur Garagenöffnung ≈ 2 m neben der Gassenmitte und knickt dann um etwa 60° in die Box. Die KI hat das in allen Läufen sauber bedient (Thunderforge: 11 von 12 Fahrern in Encore und Legendary); der Eindruck im Bild ist nicht beurteilt. Beobachten in ALPHA-03/-09 (Screenshots).
- **Rennfeld = Autopilot:** der Menschenfahrer wird nur in Proben (Boxen, Meisterschaft, Co-op, Eingabe) simuliert; Fahrgefühl und echte Eingabelatenz sind nicht bewertet.
- **Wetter:** Regen- und Schneerennen nur 3 Runden mit erzwungenem Zustand; volle Distanz und Zufallswetterfolgen nicht gefahren.
- **Frostfire:** 1–2 KI-Rücksetzungen je Rennen in der letzten Runde (Hellfire Leap) sind beabsichtigtes Strecken-Risiko, aber auffällig und für Wertungsvergleiche zu beachten.
- **Parallele Läufe:** Xvfb-Anzeigennummern können kollidieren und einzelne Läufe abbrechen (3 von ≈ 60), Läufe sind dann zu wiederholen.
- **Offen aus ALPHA-01** unverändert: Windows, Controller-Hardware, Lizenz-REVIEWs, Hören, Release-Engine-Performance.

## 8. Folgeaufgaben

1. ALPHA-03 (UI, Eingabe, Accessibility) kann beginnen; es soll die Boxeneinfahrt Thunderforge/Frostfire einmal im Bild prüfen.
2. Vor dem Release-Gate (ALPHA-10): Wetterrennen über die volle Distanz und die Feldrennen auf dem Release-Kandidaten wiederholen.
3. E-5 (Windows- und Controller-Tester) klären; ohne Antwort bleiben G04/G07 `NOT RUN`.

## 9. Commit-Referenz

Basis `18fc682a`; Fix und Regressionstest `1a47990b`, Berichte `77a1b9e0`, Nachtrag (A2-06, Test-Pin, Berichte) im darauf folgenden Commit (`git log --oneline -5`). Rollback je Commit mit `git revert <Commit>`; der Fix des P1 ist eine Datei (`game/core/pit/bay_path.lua`, +26/−2), der des P2 drei Zeilen in `game/core/pit/manager.lua`.
