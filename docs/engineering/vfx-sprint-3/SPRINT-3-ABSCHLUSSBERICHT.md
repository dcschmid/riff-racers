# Sprint 3 (Partikel-FX und lebende Strecken): Abschlussbericht (AP-24)

Stand: 2026-11-22, Stand des Repositorys `b9e0073`, Basis `f4e953f`. Der Bericht fasst die Pakete AP-01 bis AP-24 zusammen. Jede Zahl stammt aus einem Paketdokument (genannt) oder aus den Belegen in [`integration/`](integration/); nichts hier ist neu geschätzt. Fehlendes heißt `NOT MEASURED`, `NOT TESTED`, `NOT IMPLEMENTED` oder `BLOCKED`.

## 1. Urteil

**Sprint 3 ist nicht `DONE`. Status: `PARTIAL`.** Die verbindlichen Gates, die sich prüfen ließen, sind erfüllt; zwei Hindernisse bleiben:

1. **Die 18 Quell-Abnahmekriterien wurden nicht geprüft** (`BLOCKED`, B-01 in `11-open-issues.md`): ihr Wortlaut war in keinem Paketauftrag enthalten und liegt nicht im Repository. Ohne sie kann der Sprint nach der eigenen Vorgabe nicht als `DONE` gelten.
2. **8 von 24 Paketen sind `PARTIAL`** (AP-03, AP-05, AP-09, AP-10, AP-17, AP-22, AP-23, AP-24), mit benannten Gründen (Abschnitt 3); dazu kommen die Einträge `NOT TESTED` (OpenGL mit Effekten im Bild, Koop, Spieler-Boxenstopp, Release-Engine, weitere Hardware) in `11-open-issues.md` §3.

**Verbindliche Regeln der Paketaufträge, am Endstand geprüft:**

| Regel | Ergebnis | Beleg |
|---|---|---|
| `game.project` schreibgeschützt | **erfüllt**: unverändert, keine Anfrage | `git diff f4e953f b9e0073 -- game.project` leer; `integration/ownership.json` |
| Gameplay-Freeze (Physik, Drift, Sprünge, Kollisionen, KI, Boxen, Verschleiß/Wetter, Resultate, Rewind, Audio/Musik) | **erfüllt**, auf drei Wegen belegt; drei benannte Ausnahmen in geschützten Verzeichnissen (additiv bzw. rein lesend); Audio: kein Sound-Aufruf hinzugefügt, **aber** RMS 0,12 dB tiefer (F-13, offen) | `10-regression-tests.md` A.4 (Statik: 0 ungeklärte Dateien; Hash des Rennzustands 32/32 und am Endstand 10/10; Engine alt/neu 5/5), A.5.4 |
| Sprint 1 geschützt (Blender, Assets, Modelle) | **erfüllt mit einer freigegebenen Ausnahme**: drei Dateien des weicheren Dampfstrahl-Modells (Freigabe des Auftraggebers) | `11-open-issues.md` §2.3, §2.4 |
| Sprint 2 geschützt (UI, HUD, Menüs, Controller) | **erfüllt**: keine Datei unter `game/ui`, `game/app`, `native`, `game/core/preferences` | `integration/ownership.json` (Zeilen 10, 11: 0 Dateien) |
| Nur belegte Engine-APIs und echte Ereignisse | **erfüllt**; fehlende Ereignisse sind `BLOCKED`/`NOT IMPLEMENTED` (Überholen, Drift-Ende) | `06-vfx-architecture.md` §2, §9 |
| Zwölf Fahrer, fünf Strecken der Metal-Welt | **erfüllt**: jedes Rennen mit zwölf Fahrern; alle zwölf Fahrer einmal als Mensch in der Engine gefahren (AP-23); keine Strecke umgedeutet | `10-regression-tests.md` RT-18; `git diff` leer für `game/worlds`-Modelle und Kollektionen |
| Auflösungen 1280×800 und 1280×720 | **teilweise**: AP-21 (Sichtbarkeit) und AP-22 (Messung) in beiden; einzelne Pakete nur 1280×720 | `11-open-issues.md` T-04 |
| Leistungsreferenz Radeon 890M, GPU-Nutzung verifiziert | **erfüllt**: in allen 239 angenommenen Läufen wählte die Engine „AMD Radeon 890M Graphics (RADV STRIX1)“ über Vulkan; die RTX 5070 war nicht beteiligt | `09-performance.md` §4 |
| Wichtige Spielsignale nicht verdeckt | **erfüllt, mit Entscheidungen**: AP-21 prüfte alle fünf Strecken (S-01 bis S-09), kein Effekt als Fehler bestätigt | `07-accessibility.md` §14 bis §25 |
| Steam-Deck-Preset nicht vorweggenommen | **erfüllt** | `09-performance.md` §12 |
| Keine erfundenen Assets, Messungen, Events, Limitwerte | **erfüllt**; Lücken sind benannt | alle Dokumente |
| `./tools/validate`, `./tools/defold build`, `./tools/defold smoke` | **PASS** (Zahlen in Abschnitt 6) | `10-regression-tests.md` RT-23 und dieser Bericht |

## 2. Ergebnisübersicht nach Themen

| Thema | Pakete | Status | Ergebnis | Dokument |
|---|---|---|---|---|
| Materialoptimierung | AP-04, AP-05 | PASS / PARTIAL | kompaktes Vertex-Format in `fx.material` und `fx_smoke.material` (−30 % Partikel-Vertex-Puffer, gemessen), zwei Lebenszyklus-Fehler behoben; `tint`-Korrektur **nicht** angewendet | 02-defold-particle-optimizations.md |
| Drift | AP-07 | PASS | Driftqualm folgt dem Querrutschen und der Boost-Stufe; größte Dichteänderung je Bild −83 % (Start) und −77 % (Ende), Spurlänge 0,1 s nach dem Start 29 m → 0,5 m; nie dichter als vorher | 03-driving-effects.md |
| Bodenkontakt | AP-08 | PASS | Staub und Gischt nach Material unter dem Kart (Asphalt, Boxengasse, Abkürzung, Metall, Kerb, Schulterdeck, Boden); nur lesend (`game/core/track/material.lua`, benannte Ausnahme E-3) | 03-driving-effects.md |
| Funken | AP-09 | PARTIAL | Kontaktfunken an Wand und Kart, Metallfunken; Wandort aus der Geometrie abgeleitet, weil Bullet nur einen Punkt in der Wanddicke meldet | 03-driving-effects.md |
| Sprung und Landung | AP-10 | PARTIAL | ruhige Absprung- und Landepuffs; Flugbahn unverändert; `jump_landing` bewusst ohne eigene Wirkung | 03-driving-effects.md |
| Crowd | AP-11, AP-17 | PASS / PARTIAL | Zwölf-Fahrer-Prioritäten (Emitter 26 von 26, Pool 18 von 18) und Gruppenreaktionen der Zuschauer; Wirkung nur in Kartnähe | 06-vfx-architecture.md, 05-crowd-and-event-reactions.md |
| Bühne | AP-18 | PASS | Bühnenlicht und Banner folgen Start, letzter Runde, Ziel und Überholen; Wirkung klein (etwa +1 bis +3 % Helligkeit, Fahnen bis 11°) | 05-crowd-and-event-reactions.md |
| Fünf Strecken | AP-12 bis AP-16 | PASS | je Strecke zwei bis drei Effekte an echten Quellen; Details in der Streckentabelle | 04-metal-world-effects.md |
| Accessibility | AP-20, AP-21 | PASS | ein Adapter über die drei Sprint-2-Einstellungen (nur Dekoration, Signale nie gedämpft); Blitzspitze in der Engine 1,0 → 0,4 (gedämpft, nicht entfernt); alle fünf Strecken in 1280×720 und 1280×800 geprüft | 07-accessibility.md |
| LOD | AP-19 | PASS | weiche LOD-Kante, nächste Menschen-Karts als Betrachter; Engine-Vergleich: mit der harten Kante hat jede Strecke in 49 bis 98 von 125 Rennsekunden einen Sprung, mit der weichen in keiner; keine Dekorationsgruppe belastet das Bild eindeutig | 08-lod-and-budgets.md |
| 890M-Performance | AP-03, AP-22 | PARTIAL | 239 angenommene Läufe auf der Radeon 890M; **eine bestätigte Regression** (Iron Chorus, Median +7,4 %), Ursache verteilt | 09-performance.md, 09-performance-baseline.md |
| Stabilität | AP-23 | PARTIAL | 35 Langzeitläufe, 326 Rennstarts, 0 Meldungen der Arten Shader, Factory, Partikel, Skript, Grafik; Gameplay-Freeze auf drei Wegen belegt; ein Fehler (F-01) gefunden und behoben | 10-regression-tests.md |

## 3. Paketstatus

16 `PASS`, 8 `PARTIAL`, 0 `BLOCKED`, 0 `FAIL` (Status je Paket wie in der Abschlussantwort und im Dokument des Pakets; AP-24 ist `PARTIAL` wegen der nicht lieferbaren Abnahmekriterien).

| Paket | Titel | Status | Commits | Bemerkung | Dokument |
|---|---|---|---|---|---|
| AP-01 | Repository-Check und Schutzgrenzen | **PASS** | 1 (0 Code, 1 Doku) | keine Laufzeitdatei, kein `game.project`; Konfliktmatrix und Freigabeliste | `01-repository-guardrails.md` |
| AP-02 | VFX- und Render-Inventar | **PASS** | 1 (0 Code, 1 Doku) | reines Inventar; Laufzeitwerte `NOT MEASURED` (kein Engine-Lauf) | `01-vfx-audit.md` |
| AP-03 | Bildreferenzen und Baseline | **PARTIAL** | 3 (2 Code, 1 Doku) | zwei Szenengruppen fehlen; die Vorlage VFX-01..11 liegt nicht im Repository (`BLOCKED`) | `09-performance-baseline.md` |
| AP-04 | Partikelmaterialien (Defold 1.14.1) | **PASS** | 3 (2 Code, 1 Doku) | kompaktes Vertex-Format ergänzt (−30 % Partikel-Vertex-Puffer); `tint`-Korrektur vorbereitet, **nicht** angewendet | `02-defold-particle-optimizations.md` |
| AP-05 | Partikel-Lifecycle und Cleanup | **PARTIAL** | 5 (4 Code, 1 Doku) | zwei Lebenszyklus-Fehler behoben; ein Teil der Rewind-Wiedergabe nur in Mock und Simulation | `02-defold-particle-optimizations.md (Teil B)` |
| AP-06 | Event-Anbindung und Effektprofile | **PASS** | 5 (4 Code, 1 Doku) | Überholen als Bus-Ereignis `BLOCKED`, Drift-Ende `NOT IMPLEMENTED` | `06-vfx-architecture.md` |
| AP-07 | Driftqualm und Übergänge | **PASS** | 4 (3 Code, 1 Doku) | weicher Start und Auslauf, nie dichter als vorher; OpenGL, Koop, Rewind `NOT TESTED` | `03-driving-effects.md` |
| AP-08 | Oberflächenkontakte und Reifenpartikel | **PASS** | 9 (8 Code, 1 Doku) | Staub nach Material (mit Folgeauftrag); Gras, Kies, Sand, Beton gibt es in den Strecken nicht | `03-driving-effects.md` |
| AP-09 | Kollisions- und Metallfunken | **PARTIAL** | 13 (10 Code, 3 Doku) | Funken im Bild belegt; echter Kontaktpunkt der Bande nicht verfügbar (`BLOCKED`), Wandort aus der Geometrie abgeleitet; zwei Folgeaufträge | `03-driving-effects.md` |
| AP-10 | Sprung-, Flug- und Lande-VFX | **PARTIAL** | 4 (3 Code, 1 Doku) | Puff funktioniert, Flugbahn unverändert; Puff in der Rewind-Wiedergabe, GPU-Zeit, OpenGL, Koop, Schnee offen | `03-driving-effects.md` |
| AP-11 | Zwölf-Fahrer-Prioritäten | **PASS** | 4 (3 Code, 1 Doku) | Rang nach Sichtbarkeit im Bild `NOT IMPLEMENTED` | `06-vfx-architecture.md (§15 bis 20)` |
| AP-12 | Iron Chorus: Arena-Atmosphäre | **PASS** | 4 (3 Code, 1 Doku) | kein Taktsignal, das zur Musik passt (148 gegen 110 BPM): Hinweis an den Auftraggeber | `04-metal-world-effects.md (§1)` |
| AP-13 | Razorline Riot: kontrollierte Intensität | **PASS** | 4 (3 Code, 1 Doku) | Einschränkung beim zweiten Effekt (Tribünenantwort klein) | `04-metal-world-effects.md (§2)` |
| AP-14 | Into the Cathedral: monumentale Tiefe | **PASS** | 4 (3 Code, 1 Doku) | mit dokumentierten Grenzen | `04-metal-world-effects.md (§3)` |
| AP-15 | Thunderforge: Schmiede, Funken, Dampf | **PASS** | 6 (4 Code, 2 Doku) | mit dokumentierten Grenzen; Folgeauftrag weicheres Dampfstrahl-Modell (vom Auftraggeber freigegeben) | `04-metal-world-effects.md (§4)` |
| AP-16 | Frostfire Run: Frost ohne Limitüberschreitung | **PASS** | 11 (8 Code, 3 Doku) | zwei Folgeaufträge; Bildgewinn beim Fallblock-Staub klein und nur auf Frostfire belegt | `04-metal-world-effects.md (§5)` |
| AP-17 | Crowd: Gruppenreaktionen | **PARTIAL** | 4 (3 Code, 1 Doku) | Tribünen 170 bis 234 m von der Linie auf drei Strecken: Wirkung nur in Kartnähe | `05-crowd-and-event-reactions.md` |
| AP-18 | Bühnenlicht und Banner | **PASS** | 5 (4 Code, 1 Doku) | Wirkung klein (Helligkeit etwa +1 bis +3 %), Lücken benannt; Neustart-Knick gefunden und behoben | `05-crowd-and-event-reactions.md (§13)` |
| AP-19 | Sichtbarkeits-LOD und Effektbudgets | **PASS** | 5 (4 Code, 1 Doku) | keine Dekorationsgruppe belastet das Bild eindeutig; GPU-Zeit `NOT MEASURED` | `08-lod-and-budgets.md` |
| AP-20 | Barrierefreiheit der Effekte | **PASS** | 5 (4 Code, 1 Doku) | Helligkeitseinstellung erreicht die Partikel-Shader nicht (war vorher schon so, nicht angefasst); Koop `NOT TESTED` | `07-accessibility.md` |
| AP-21 | Sichtbarkeit und Barrierefreiheit je Strecke | **PASS** | 3 (2 Code, 1 Doku) | alle fünf Strecken in 1280×720 und 1280×800; Befunde S-01 bis S-09, Lücken in §24 | `07-accessibility.md (Teil 2)` |
| AP-22 | Radeon-890M-Benchmarks vorher/nachher | **PARTIAL** | 4 (3 Code, 1 Doku) | Regression Iron Chorus +7,4 % Median bestätigt; Ursache nicht auf Ebene einer Effektgruppe (`BLOCKED`) | `09-performance.md` |
| AP-23 | Langzeittest und vollständige VFX-Regression | **PARTIAL** | 15 (6 Code, 9 Doku) | Fehler F-01 gefunden und behoben; Spieler-Boxenstopp, Koop, Release-Engine `NOT TESTED`; Audio-Pegel 0,12 dB tiefer (F-13) | `10-regression-tests.md (Teil A)` |
| AP-24 | Abschluss, Rollback und kontrollierte Integration | **PARTIAL** | 3 (3 Code, 0 Doku) | Berichte, Rollback-Probe und Eigentümer-Prüfung geliefert; die 18 Quell-Abnahmekriterien nicht prüfbar (`BLOCKED`) | `11-open-issues.md, 12-rollback.md, SPRINT-3-ABSCHLUSSBERICHT.md` |

## 4. Trackstatus (Metal-Welt 1)

| Strecke | Pakete | gebaut | Belege (Last, Bild) | Status | offen / Grenzen |
|---|---|---|---|---|---|
| Iron Chorus | AP-12 (+ AP-17, AP-18, AP-19, AP-20, AP-21) | Arena-Antwort auf GO, letzte Runde und Zieleinlauf eines Menschen-Karts (Licht, Publikum, Flammen), Konfetti am Ziel aus dem vorhandenen Funkenpool | kein Emitter, kein Shader, kein neues Objekt; 0,5 µs je Bild; Pool 14 von 18 | PASS | Beat-Wirkung `NOT IMPLEMENTED` (148 BPM gegen 110 BPM, Hinweis); OpenGL, Koop, Regen, 1280×800 `NOT TESTED`; **Regression VFX-01 +7,4 % Median** (AP-22) |
| Razorline Riot | AP-13 (+ AP-17, AP-18, AP-19, AP-20, AP-21) | Funken, wo ein Pressstempel aufschlägt (sechs Pressen), Antwort der Tribünen auf GO, letzte Runde, Flagge, Landung auf der Abkürzung | Funkenstreifen 25 m vor dem Kart noch zu sehen; Bildhelligkeit +1 bis +3,6 %; kein roter Flächenanteil | PASS | zweiter Effekt klein; OpenGL, Koop, Regen und Schnee, 1280×800 `NOT TESTED` |
| Into the Cathedral | AP-14 (+ AP-17, AP-18, AP-19, AP-20, AP-21) | warme Ember-Schwebeteilchen (14 Quellen) und Lichtinseln der Glasfenster, ohne Nebelwand, ohne Geometrie | Fahrbahn +8 bis +23 % nur dort, wo Licht fällt; Spielobjekte 2107 → 2121 von 4 096 | PASS | Lichtkegel, Nebelinseln, Aschepartikel `NOT IMPLEMENTED` (Regeln des Sprints); OpenGL, Koop, Regen `NOT TESTED` |
| Thunderforge | AP-15 + Folgeauftrag (+ AP-17, AP-18, AP-19, AP-20, AP-21) | Funken am Hammerkopf (zwei Hämmer), Dampfimpuls der Ventile, weicheres Dampfstrahl-Modell (vom Auftraggeber freigegeben) | Funken 0,22 bis 0,27 % der Bildfläche; Spielobjekte 1 821 → 1 823; Partikel-Komponenten 32 → 34 | PASS | Musik 120 BPM (Periodizität 0,854), Phase `NOT MEASURED`; S-01 und S-09 (Signale, nicht geändert); OpenGL, Koop, dynamisches Wetter `NOT TESTED` |
| Frostfire Run | AP-16 + zwei Folgeaufträge (+ AP-17, AP-18, AP-19, AP-20, AP-21) | Eissplitter beim fallenden Eisschelf, Aschepuff am Lavaschlot, Dampfpuff (nach Folgeauftrag zurück), gedrehter Fallblock-Staub | Spielobjekte 2 119 → 2 123, Partikel-Komponenten 95 → 99; kein Limit über 78 % | PASS | im Schneetreiben Splitter und Aschepuff auf Entfernung nicht zu sehen; OpenGL, Koop `NOT TESTED` |

Alle fünf Strecken: Layout, Hindernisse, Fallen, Rampen, Abkürzungen, Boxengasse, Modelle und `game.project` unverändert; `git diff` ist für `game/worlds/**/*.model`, `*.collection` und die Rennkollektionen leer. Kein Effekt ist an die Musik gebunden (Takt: kein passendes Signal).

## 5. Abnahmekriterien

### 5.1 Die 18 Quell-Abnahmekriterien: **BLOCKED**

Der Wortlaut dieser 18 Kriterien ist in keinem der 24 Paketaufträge, in keiner Datei des Repositorys und in keinem Memory-Eintrag zu Sprint 3 enthalten (Datei-Memory und TinyContext durchsucht). Er wurde nicht rekonstruiert. Sobald er vorliegt, lässt sich jedes Kriterium einem Beleg dieses Berichts zuordnen (Abschnitte 2, 4, 6 und `11-open-issues.md`); bis dahin gilt das Gate „sämtliche verbindlichen Gates erfüllt“ als **nicht nachgewiesen**.

### 5.2 Abnahme dieses Pakets (AP-24)

| Abnahmepunkt | Ergebnis | Beleg |
|---|---|---|
| Jeder relevante Commit ist nachvollziehbar | **erfüllt**: alle 125 Commits tragen den Paketbezug im Betreff (`Sprint 3 AP-NN` oder `follow-up to AP-NN`) und sind nach Art getrennt (Code, Tests, Werkzeuge, Dokumentation); hinzu kommt der Dokumentations-Commit dieses Berichts | `integration/commits.json`: 0 Commits ohne Paket |
| … und einzeln rückbaubar | **teilweise**: Gesamt-Rollback und Merge-Rollback exakt; jedes Paket samt Späterem exakt (Leiter, 26 von 26); ein einzelner Commit allein nur bei 25 von 125 ohne Konflikt; ein Paket allein (alle Dateien) nur bei AP-04, AP-15-FU, AP-24, die Laufzeitteile allein bei 5 von 21 Paketen mit Spielanteil (`12-rollback.md` §4) | `12-rollback.md` §1 bis §4 |
| Keine fremden Sprints überschrieben; ausstehende Freigaben offen | **erfüllt**: 13 Dateien außerhalb der eigenen Bereiche, jede erklärt (3 freigegebene Assets, 3 benannte Ausnahmen, 7 erlaubte Haken); die Freigaben F-2, F-3, F-4 und D-01 bis D-08 stehen offen | `11-open-issues.md` §2 |
| `DONE` nur bei nachgewiesen bestandenen Abnahmekriterien | **nicht `DONE`** (Abschnitt 1) | dieser Bericht |

## 6. Teststatus

| Prüfung | Stand / Umgebung | Ergebnis |
|---|---|---|
| `./tools/validate` (voll) | `899e0f6` (Stand nach den ersten Werkzeug- und Teständerungen von AP-24; danach kamen im Integrationswerkzeug die Dateiliste, Tests der Berichte und die Laufzeit-Probe dazu) | **PASS**: 548 s, 141 Lua-Module, 494 Lua-Dateien, 617 Python-Tests |
| `./tools/validate --quick` | `b9e0073`, am Endstand der Werkzeuge (die 17 langsamen Simulationsmodule und zwei lange Testdateien sind dabei ausgelassen, ausgewiesen) | **PASS**: 236 s, 572 Python-Tests |
| `./tools/defold build` | normale Umgebung nach dem Neustart, 09:38; seitdem hat sich keine Datei unter `game/`, `assets/` oder `game.project` geändert (letzte Spieländerung: Entwicklungszeile `FX_BUS`, `149353a`) | **PASS**: 0 Fehler, 208 s |
| `./tools/defold smoke` | dasselbe | **PASS**: `RUNTIME PASS: five drivers, Bullet ground/ramp queries, three valid laps`, 438 s |
| `./tools/defold audio-smoke --mode race` | HEAD, normale Umgebung | **PASS** (264,5 s, Spitze −12,07 dB, 0 übersteuerte Samples); Pegel gegen die Basis: **−0,12 dB RMS** (F-13) |
| Gameplay-Freeze | Statik, Hash des Rennzustands (3 Arme, 49 Schlüssel), Engine alt/neu mit zwei A/A-Kontrollen; am Endstand wiederholt | **PASS** (32/32 und 10/10 Vergleiche; 0 ungeklärte Dateien in geschützten Verzeichnissen) |
| Langzeit (AP-23) | 35 Engine-Läufe auf der Radeon 890M, 326 Rennstarts, 1 261 Schnappschüsse | **PASS**: 0 Meldungen Shader/Factory/Partikel/Skript/Grafik, Szenengraph und Hörer konstant; **PARTIAL** wegen der in `11-open-issues.md` genannten Punkte |
| Riff-Rewind-Wiedergabe in der Engine | drei Strecken, Vulkan und OpenGL | **PASS** (0 Skriptfehler, vorher 152 auf Razorline) |
| Rollback-Probe (AP-24) | Scratch-Klon, alle 125 Commits | **PASS** für Gesamt-, Merge-Rollback und Leiter; Einzelrückbau 25/125 (`12-rollback.md`) |
| Eigentümer-Prüfung (AP-24) | alle 609 geänderten Dateien gegen die Matrix von AP-01 | **PASS**: 0 ungeklärte Dateien in fremden Bereichen (13 erklärt); dabei wurde die dritte benannte Ausnahme `game/core/track/material.lua` gefunden (Lücke der AP-23-Statikprüfung, behoben) |
| Werkzeug-Tests | `tests/test_vfx_soak.py` (68), `tests/test_vfx_integration.py` (20) | **PASS**; absichtliche Fehler in den Werkzeugen alle gefangen: 54 (Freeze und Langzeit: 52 in AP-23, 2 für die erweiterte Schutzliste) und 20 (Integrationswerkzeug) |

Nicht ausgeführt: Release-Engine, Spieler-Boxenstopp, Koop, OpenGL mit den Effekten im Bild, Hardware außer der Radeon 890M, Verhalten nach einem Teil-Rollback (`11-open-issues.md` §3.3).

## 7. Performancevergleich (Radeon 890M, Vulkan, vorher `f4e953f` gegen nachher)

Aus `09-performance.md` §5 (AP-22; Serien 1 und 2 der Tabelle; 239 angenommene Läufe in allen acht Serien; zwölf Fahrer, 30 s Aufwärmen und 60 s Messfenster, VSync aus, HIGH). V = Vorher, N = Nachher; „gepaart“ = Median über die Wiederholungen von (N − V)/V. **Warnschwelle:** Median > 5 %, P99 > 10 %; bestätigt nur bei gleicher Richtung in den Paaren.

| ID | Szene | Läufe V/N | Median ms V → N | Δ | gepaart | P99 ms V → N | Δ | FPS V → N | Warnung |
|---|---|---|---|---|---|---|---|---|---|
| VFX-01 | Iron Chorus trocken, 1280×800 (Referenz) | 10/10 | 12,78 → 13,38 | +4,8 % | +7,0 % | 26,3 → 28,1 | +7,1 % | 78,7 → 74,2 | Median **bestätigt** |
| VFX-02 | Razorline Riot trocken, 1280×800 | 3/3 | 12,68 → 13,17 | +3,9 % | +3,9 % | 26,0 → 27,3 | +4,9 % | 79,5 → 76,1 | – |
| VFX-03 | Into the Cathedral trocken, 1280×800 | 8/8 | 9,04 → 9,42 | +4,2 % | +4,5 % | 19,7 → 20,4 | +3,3 % | 106,3 → 102,7 | – |
| VFX-04 | Thunderforge trocken, 1280×800 | 3/3 | 10,14 → 10,30 | +1,5 % | +1,5 % | 21,6 → 20,9 | −3,2 % | 94,5 → 94,3 | – |
| VFX-05 | Frostfire Run trocken, 1280×800, zwölf Fahrer | 3/3 | 10,69 → 10,82 | +1,2 % | −1,5 % | 20,3 → 22,0 | +8,1 % | 92,5 → 90,5 | – |
| VFX-06 | Iron Chorus trocken, 1280×720 | 3/3 | 9,51 → 9,52 | +0,1 % | +10,9 % | 21,2 → 21,8 | +2,9 % | 103,5 → 102,8 | Median unbestätigt |
| VFX-07 | Frostfire Run trocken, 1280×720 | 3/3 | 10,72 → 10,53 | −1,8 % | −1,8 % | 20,6 → 21,2 | +2,8 % | 91,9 → 94,0 | – |
| VFX-08 | Frostfire Run `heavy_snow`, 1280×800 | 3/3 | 12,62 → 12,65 | +0,2 % | +4,8 % | 26,1 → 26,7 | +2,1 % | 78,2 → 79,9 | – |
| VFX-09 | Thunderforge `heavy_rain`, 1280×800 | 3/3 | 12,51 → 11,96 | −4,4 % | +5,4 % | 24,3 → 23,5 | −2,9 % | 80,2 → 83,5 | Median unbestätigt |
| VFX-10 | Iron Chorus `heavy_rain`, 1280×800 | 3/3 | 16,09 → 16,52 | +2,6 % | +5,6 % | 33,6 → 35,6 | +6,0 % | 60,4 → 57,7 | Median unbestätigt |
| VFX-11 | Iron Chorus Startaufstellung, statisch, 1280×800 | 3/3 | 10,53 → 10,60 | +0,7 % | −0,3 % | 17,5 → 17,7 | +0,8 % | 94,0 → 93,4 | – |

* **Eine bestätigte Regression: Iron Chorus (VFX-01).** Gebündelt über 31 gepaarte Läufe: Median **+7,4 %** (95-%-Intervall +6,2 bis +11,6 %), P99 **+9,4 %**; Hauptthread-CPU 102 %, GPU-Zeit 35 → 32 %, Speicher +4 MiB: das Spiel bleibt hauptthread-gebunden. Die Ursache ist **verteilt** (Treppe über AP-06 bis AP-18, jede Stufe im Rauschen), die Lua-Mikro-Messungen aller neuen Pro-Bild-Kosten ergeben zusammen etwa 0,07 ms (Lua 5.4, Obergrenze). `BLOCKED` auf Gruppenebene (B-04), Entscheidung D-01.
* **Alle anderen zehn Szenarien: keine bestätigte Regression**; drei Warnungen über 5 % (VFX-06, -09, -10) sind unbestätigt; VFX-03 (Cathedral) +4,5 % (+0,7 bis +15,4 %) liegt unter der Schwelle, aber nicht darunter gesichert.
* **Messgenauigkeit:** dieselbe Konfiguration zweimal (A/A-Kontrolle) weicht im Median um 2,0 % ab, die Läufe eines Arms streuen um 18 bis 30 %; Einzelstufen unter etwa 3 % lassen sich mit der Bildzeit nicht zuordnen.
* **Speicher (AP-23):** der Prozessspeicher steigt von Besuch zu Besuch stufenweise, **auf der Basis und auf HEAD gleich** (sechs Läufe mit zehn Besuchen: Mittel +0,81 gegen +0,82 MiB je Besuch); kein Wachstum nach dem zehnten Besuch gemessen; der GPU-Speicher ist von Besuch zu Besuch gleich (±0,5 %).
* **Nicht gemessen:** GPU-Zeit je Effektgruppe (kein Zähler), Release-Engine, 1920×1080, Koop, andere Hardware, Steam Deck.

## 8. Branch- und Commitübersicht

Zweig `sprint3-particle-fx-living-tracks`, am 2026-11-18 von `demo` (`f4e953f`) abgezweigt, **125 Commits** (davon 0 Merge-Commits), lokal; auf `origin` liegt der Stand bis AP-05 (`2f8da7d`). `main`, `demo`, `origin/main` und `origin/demo` stehen unverändert auf `f4e953f`: **kein Konflikt mit Sprint 1 oder 2 möglich, ein Fast-Forward ist möglich** (`git merge-base --is-ancestor main HEAD`). Geänderte Dateien: 609 (Dokumentation und Belege 462, Spiel 36, Tests 44, Werkzeuge 64, Assets 3).

| Paketgruppe | Commits | davon Code/Tests/Werkzeuge | davon Dokumentation | Dateien | Commit-Bereich (erster–letzter) |
|---|---|---|---|---|---|
| AP-01 | 1 | 0 | 1 | 1 | `9a365d7–9a365d7` |
| AP-02 | 1 | 0 | 1 | 1 | `f251d59–f251d59` |
| AP-03 | 3 | 2 | 1 | 106 | `230e8d5–ac8b7e5` |
| AP-04 | 3 | 2 | 1 | 31 | `ccc18da–b7c4456` |
| AP-05 | 5 | 4 | 1 | 28 | `df5fb6d–2f8da7d` |
| AP-06 | 5 | 4 | 1 | 11 | `97cf8e9–cd2cbc5` |
| AP-07 | 4 | 3 | 1 | 16 | `758cbae–9093a1c` |
| AP-08 | 9 | 8 | 1 | 38 | `913cfb2–2ff765c` |
| AP-09 | 13 | 10 | 3 | 35 | `74e255d–316b50a` |
| AP-10 | 4 | 3 | 1 | 31 | `fdb30f4–18e92e3` |
| AP-11 | 4 | 3 | 1 | 24 | `75540cd–264210e` |
| AP-12 | 4 | 3 | 1 | 23 | `744438c–f6f19e6` |
| AP-13 | 4 | 3 | 1 | 25 | `6793342–b97423f` |
| AP-14 | 4 | 3 | 1 | 29 | `65c423f–546965a` |
| AP-15 | 4 | 3 | 1 | 29 | `d3ce638–87414e8` |
| AP-15-FU | 2 | 1 | 1 | 9 | `75316ac–9ec5c0b` |
| AP-16 | 4 | 3 | 1 | 32 | `414e98a–b06d232` |
| AP-16-FU | 7 | 5 | 2 | 29 | `5370c1f–4e6f89f` |
| AP-17 | 4 | 3 | 1 | 37 | `6f3faf4–68a0004` |
| AP-18 | 5 | 4 | 1 | 60 | `ad2e0c3–cea8641` |
| AP-19 | 5 | 4 | 1 | 20 | `d6607c4–9c4c252` |
| AP-20 | 5 | 4 | 1 | 31 | `426d91e–dda3dcc` |
| AP-21 | 3 | 2 | 1 | 46 | `9d9eb50–0f7c292` |
| AP-22 | 4 | 3 | 1 | 44 | `7fd56fc–22bdc7d` |
| AP-23 | 15 | 6 | 9 | 112 | `fcd3315–314fa50` |
| AP-24 | 3 | 3 | 0 | 4 | `899e0f6–b9e0073` |

Dateien nach Eigentümer (Matrix von AP-01): GAMEPLAY-FREEZE (row 13): 3, S1 (row 8): 3, S3 (row 15): 460, S3 (row 16): 2, S3 (row 2): 2, S3 (row 3): 9, S3+S1 (row 5): 3, S3-OTHER: 123, SHARED (row 14): 2, SHARED (row 4): 1, SHARED (row 6): 1.

## 9. Freigabeliste (ausstehend)

Die vollständige, nach Art getrennte Liste steht in `11-open-issues.md` §2. In Kürze:

| Art | ausstehend |
|---|---|
| `game.project`, Limits, Kapazität | **nichts** beantragt, nichts nötig |
| Globale Shader und Materialien | F-2 (`tint` vormultiplizieren), F-3 (Helligkeit der Partikel-Shader), F-4 (echter Alpha-Blend für Rauch): **offen** |
| Assets | keine ausstehend (das Dampfstrahl-Modell ist freigegeben und angewendet) |
| Sprint-übergreifende Dateien | keine ausstehend; 13 erklärt (3 benannte Ausnahmen E-1 bis E-3 in geschützten Verzeichnissen zur Kenntnis) |
| Entscheidungen | D-01 bis D-08 (Regression Iron Chorus, Takt, Überholen, Stärke der Wirkungen, Cathedral-LOD, Staub, Thunderforge-Signale, Audio-Pegel) |
| Übergaben | Sprint 2: S-02, S-08, Texte der Einstellungen; Sprint 1: S-03, S-07, die drei Assets |

## 10. Rollback

Siehe `12-rollback.md`: Gesamt-Rollback `git revert --no-commit $(git rev-list f4e953f..HEAD)` (exakt der Baum von `f4e953f`), bei Merge-Commit `git revert -m 1`, je Paket die Leiter; ein Paket allein nur eingeschränkt (spätere Pakete bauen in denselben Spieldateien weiter).

## 11. Nächste Schritte (Vorschlag, nicht beauftragt)

1. Wortlaut der 18 Quell-Abnahmekriterien liefern; danach ein Durchgang über die Belege (kurz).
2. Entscheidungen D-01 bis D-08 und Freigaben F-2 bis F-4 treffen.
3. Integrationsform wählen (Fast-Forward oder `--no-ff`-Merge) und erst dann nach `demo`/`main` integrieren; **bis dahin wird nichts gepusht oder gemerged**.
4. Optional: ein Lauf des Audio-Smoke mit allen Effekten aus (etwa 8 Minuten) klärt F-13.
