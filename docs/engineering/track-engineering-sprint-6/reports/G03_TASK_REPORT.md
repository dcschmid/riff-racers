# Task Report: G03 — Runden, Checkpoints, Respawn und Pit-Cut-Schutz

**Worktree/Branch:** `~/dev/github/riff-racers`, Branch `0.3.0-alpha.1`
**Start/End:** 2026-12-07 / 2026-12-07
**Status:** `PASS`; Befund 1 im Nachtrag (Abschnitt 7) behoben, Befund 2 bewusst unverändert
**Baseline commit:** `fb504393067d00a826a4395f3abad58473209b1f`
**Final commit:** `f2b9f046de36a6228332b57389b938e8fd5ab8a6` (auf `0.3.0-alpha.1`, nach `origin` gepusht, kein Pull Request)
**Belege:** `REPORTS/G03_evidence/`

## 1. Ist-Zustand und Beleg

### Dateien
| Datei | Aufgabe |
|---|---|
| `game/core/race/manager.lua` | `progress` (Gates, Runden, Ziel), `rank` (Platzierung), `recovery_spawn` (Respawnpunkt) |
| `game/core/track/query.lua` | `prepare` (Gate-Ebenen, `span`), `crossed` (Überfahrt) |
| `game/core/track/pitlane.lua` | `recovery` (Respawn in der Boxengasse) |
| `game/core/track/routes.lua` | Abkürzungen: Einfahrt, Abbruch, Bonus; vergibt keine Gates |
| `game/core/track/offtrack.lua`, `game/main/runtime.lua` | automatische und manuelle Respawns (`M.respawn`) |
| `game/core/kart/controller.lua:20` | `reset` löscht die Bewegungsmarke: ein Respawn überbrückt kein Gate |
| `tools/validation/validate.py`, `expanded.py`, `pitlane.py` | vorhandene Datenregeln (Gate-Reihenfolge, Respawns je Abschnitt, Boxengasse) |
| `tools/validation/cut_probe.py`, `pit_probe.py` | vorhandene Engine-Proben |

### Checkpoint-Runden-Zuordnung (so arbeitet der Code)
- Jede Strecke hat Gates `1..N` in fester Reihenfolge; `gate_1` ist die Ziellinie.
- Start: `last_gate=1`, `next_gate=2`. Gewertet wird **nur** das nächste Gate, **nur vorwärts**, **nur innerhalb seiner Breite** (Straße + Schultern, an der Boxengasse per `span` verbreitert).
- Die Runde zählt beim Überfahren von Gate 1, also erst nach allen Gates `2..N`.
- Höhe wird nur an Gates der Überführung (Iron Chorus) geprüft: Ein Sprung kann sonst kein Gate überfliegen.
- Ein Respawn ändert den Gate-Stand nicht und setzt in den gültigen Abschnitt `last_gate`–`next_gate`.

| Strecke | Gates | Boxengasse (Knoten) | Gates der Boxenfahrt (Engine) | Abkürzungen | Sprungstellen |
|---|---:|---|---|---:|---:|
| Iron Chorus | 18 | 347 → 18 | 18-1-2-3 | 2 | **1** |
| Razorline Riot | 24 | 333 → 17 | 22-23-24-1-2-3 | **1** | 2 |
| Cathedral | 25 | 355 → 15 | 24-25-1-2-3-4 | 2 | 3 |
| Thunderforge | 23 | 273 → 14 | 23-1-2-3-4 | 3 | 2 |
| Frostfire | 23 | 330 → 14 | 23-1-2-3-4-5 | 3 | 2 |

Sprungstellen zählen Straßenrampen und Routen-Sprünge (Entscheidung E-2). Das Paket nennt zwei Abkürzungen und zwei Sprünge je Strecke: **Iron fehlt ein Sprung, Razorline eine Abkürzung.** Geprüft wurde, was vorhanden ist.

## 2. Genaue Änderungen

### Abgegrenzter Änderungsvorschlag (umgesetzt, nur Tests)
| Datei | Änderung |
|---|---|
| `tests/lap_integrity.lua` (neu, 161 Z.) | alle Wege je Strecke, Schummelfälle, Sprung über Überführungs-Gate |
| `tests/recovery_zones.lua` (neu, 61 Z.) | alle Respawnpunkte der 12 Fahrer gegen Straße und Hazards |
| `tools/validation/lua_modules.py` | beide Module in `./tools/validate` (auch `--quick`) |
| `tests/test_validate_suite.py` | Modulzahl 156 → 158 |

Beide Tests rufen die echten Spielfunktionen auf; sie bauen die Logik nicht nach. Laufzeit zusammen ≈25 s.
SHA-256: `lap_integrity.lua` `6f80ed92cddf4f2f…`, `recovery_zones.lua` `bb1e5a5d2775ccf7…`, `lua_modules.py` `6b1ac639a2732c44…`, `test_validate_suite.py` `fd9672abbd9bb7f9…`.

- Spielcode, Streckendaten, Assets, `game.project` (`552d076b9780cff2…`): **unverändert**.
- Importierte Assets: keine. Blender-Skill: nicht verwendet.

### Grenzwerte im Test
| Regel | Grenze | Herkunft |
|---|---|---|
| Gate wird nahe seinem Knoten gewertet | ≤ 10 m | gewählt; gemessen ≤ 8 m |
| Respawn nach vorn, je Strecke und Weg | Tabelle `FORWARD` | heutiger Messwert aufgerundet, darf nicht wachsen |

Die `FORWARD`-Werte sind der Ist-Zustand, **keine** Aussage, dass er gut ist (siehe Befund 2).

## 3. Befunde

### Was hält
- **Kein Weg überspringt ein Gate.** Straße, alle 11 Abkürzungen und alle 5 Boxengassen, je Mitte und beide Ränder: genau alle Gates, eine Runde.
- **Kein Schummelfall zählt:** ein Gate links oder rechts umfahren, fünfmal über die Ziellinie pendeln, gerade abkürzen.
- **Respawn:** immer im gültigen Gate-Abschnitt, auf der Straße (also nicht hinter der Leitplanke bei den Zuschauern) und in keinem der 35 Hazards.
- **Absichtlicher Sturz** (Engine): auf allen vier Sprungrouten langsamer als der sichere Weg.

### Befund 1 — Respawn achtet nicht auf Gegner (Abnahmekriterium nur teilweise erfüllt)
- Steht ein Kart auf dem Zielpunkt, wird trotzdem dorthin gesetzt (gemessen: Abstand 0,00 m bei Kartradius 0,85 m).
- Fahrer 7 bis 12 bekommen an derselben Stelle **denselben Punkt** (`lane = clamp((id-3)*0.6, -2.4, 2.4)`).
- Der Kontaktcode schiebt überlappende Karts auseinander; eine Schonzeit gibt es nicht. Wie sich das im Rennen anfühlt: `NOT_RUN`.

### Befund 2 — Respawn-Taste auf Abkürzungen kann nützen (Lua-Näherung)
Ein Respawn nimmt den Straßenknoten, dem das Kart am nächsten ist. Ist das auf einer Abkürzung schon der hintere Straßenteil, landet das Kart dort, bis zu **58 m weiter** im Rundenfortschritt (Thunderforge Broken Bridge).

| Fall | sichere Straße | ohne Tastendruck | mit Tastendruck |
|---|---:|---:|---:|
| Broken Bridge, 14 m/s (zu langsam) | 11,67 s | 13,93 s (Sturz) | **11,15 s** |
| Broken Gallery, 14 m/s (zu langsam) | 11,48 s | 13,50 s (Sturz) | **11,23 s** |
| Broken Bridge, 22 m/s | 11,67 s | 8,53 s (sauber) | 8,23 s |
| Glacier Cut, 22 m/s | 9,65 s | 7,93 s (sauber) | 7,82 s |

- Ein perfekt getimter Druck macht aus einem Fehlversuch einen kleinen Gewinn (0,25–0,52 s) gegenüber der Straße und umgeht so den Sturzverlust. Gegenüber sauberem Fahren sind es höchstens 0,3 s.
- Die Zeiten stammen vom Lua-Pilot, nicht aus der Engine (`NOT_RUN`). Der Catwalk-Fall im Skript zählt nicht: Der Pilot stürzt dort gar nicht.
- Reproduktion: `G03_evidence/recovery_press_repro.lua` (≈20 s).

### Befund 3 — Lange Strecke ohne Respawnpunkt (Beobachtung)
Frostfire: 209 m zwischen den Punkten ab Knoten 76 (Straße unter der High Road); die anderen Strecken liegen bei höchstens 77–111 m. Kein Abkürzungsrisiko, aber ein hoher Verlust nach einem Fehler dort.

## 4. Tests (nie erfinden)

### Mini-Checks (Input → Expected → Actual; Defekte nur im Speicher, Dateien unverändert)
| Input | Expected | Actual |
|---|---|---|
| Gate 5 auf 2 m verschmälert | Abbruch | „must credit all 18 gates (got 3)“ |
| Gate-Reihenfolge nicht erzwungen | Abbruch | „missing gate 2 still counted“ |
| Respawn 60 m nach vorn | Abbruch | „136 recoveries left the validated gate interval“ |
| Respawn 30 m seitlich | Abbruch | „recovery spot off the road“ |
| Hazard auf einen Respawnpunkt verlegt | Abbruch | „forge_press_a1 hits node 23 driver 12“ |
| Überführungs-Gate hinter eine Rampe gelegt | Abbruch | „ramp speaker_normal can jump over overpass gate 17“ |

Wiederholung: `python3 -B <…>/G03_evidence/negative_cases.py` aus dem Repo-Wurzelverzeichnis.

### Läufe
| Test | Laufbefehl/Szene | Ergebnis | Beleg |
|---|---|---|---|
| Neue Tests | `lap_integrity`, `recovery_zones` | PASS: 827 + 3832 Prüfungen | — |
| Volle Validierung | `./tools/validate` | PASS: 166 Lua-Module, 1537 Python-Tests, 661 s | — |
| Build | `./tools/defold build` | PASS (vor den Testdateien; sie sind nicht Teil des Spiels) | — |
| Boxengasse, 5 Strecken, Engine | `pit_probe.py`, Xvfb, `unshare -rn` | PASS: 55/55 Szenarien | `pit-probe.log` |
| Sprungrouten, 4 Strecken, Engine | `cut_probe.py`, Xvfb, `unshare -rn` | PASS: 68/68 Szenarien | `cut-probe.log` |
| Straßenrampen mit Controller, Engine | `ramp_probe.py` | `NOT_RUN` | speist ein virtuelles Gamepad ins ganze System ein |
| Respawn-Taste auf Abkürzung, Engine | — | `NOT_RUN` | Probe kann keinen Tastendruck |
| Smoke, 12-Kart-Rennen, Screenshots, Performance | — | `NOT_RUN` | keine Änderung an Spiel oder Bild |

## 5. Regessions-/Release-Schutz
- Unveränderte Systeme: allgemeine KI, Rivalitäten, Physik, Wetter, Audio, `game.project`, Strecken.
- FPS/Frametime: nicht betroffen (nur Testcode).
- Rollback (nicht ausgeführt): `git revert f2b9f046`.

## 6. Offene Punkte und Entscheidung

### Grenzen des Validators
- Statisch bzw. Lua: Bullet-Boden und Wände prüft er nicht.
- Er fährt vorhandene Wege ab. Ein Durchbruch durch eine Barrierenlücke ist Sache des Streckenvertrags (G01) und des Collision-Audits.
- Wer ein Gate auslässt, bekommt keine Runde. Ob das Spiel den Fahrer darauf hinweist, wurde nicht geprüft.

### Entscheidungen für dich (beides wäre Spiellogik und nicht Teil von G03)
1. Befund 1: Respawn auf einen freien Platz legen oder kurz ohne Kollision?
2. Befund 2: Respawn auf Abkürzungen auf den Einfahrtsabschnitt begrenzen?

### Abnahme
- Keine illegale Rundenverkürzung: **JA** für Gate- und Rundenzählung; Einschränkung Befund 2 (Zeitvorteil, keine übersprungene Runde).
- Kein Respawn in Gegner-/Zuschauerzone: Zuschauerzone und Hazards **JA**, Gegner **NEIN** (Befund 1).
- Reproduktionsfälle: **JA**.
- Folgetask: nicht gestartet.

## 7. Nachtrag 2026-12-07: Entscheidungen und Behebung von Befund 1
Der Inhaber hat mir die zwei offenen Entscheidungen übertragen.

- **Befund 1 (Gegner): behoben.** Ist der Respawnpunkt belegt, weicht das Kart seitlich aus.
- **Befund 2 (Respawn-Taste): unverändert.** Eine Korrektur würde jeden Sturz auf einer Abkürzung härter bestrafen und die in Sprint 5 abgestimmten Verluste verschieben, für höchstens 0,5 s bei perfektem Timing und ohne Engine-Beleg. `FORWARD` in `lap_integrity` verhindert eine Verschlechterung.

### Verhalten
- Frei ist ein Platz, wenn kein fahrendes Kart näher als 2,0 m ist oder in der nächsten halben Sekunde darüber fährt. Karts im Ziel zählen nicht (sie stoßen nirgends an).
- Ist der gewohnte Platz frei, ändert sich nichts. Sonst: gleiche Stelle der Strecke, seitlich 0 / ∓2,1 / ∓4,5 m (Boxengasse 0 / ∓2,1 m). Nie weiter nach vorn.
- Ist auch dort alles belegt, bleibt es beim gewohnten Platz wie bisher. Geprüft sind fünf gleichzeitige Fahrer auf der Straße, drei in der Boxengasse.

### Dateien
| Datei | Änderung |
|---|---|
| `game/core/race/free_spot.lua` (neu, 30 Z.) | Frei-Prüfung und Platzwahl |
| `game/core/race/manager.lua` | `recovery_spawn` nimmt das Feld als viertes Argument |
| `game/core/track/pitlane.lua` | `recovery` nimmt den Querversatz statt der Fahrernummer |
| `game/main/runtime.lua` | übergibt die Karts |
| `tests/recovery_zones.lua` | Fälle: Gedränge, herannahendes, stehendes und fertiges Kart, freier Platz unverändert |

`game.project`, Strecken, Physik, KI, Rivalitäten: unverändert.

### Tests
| Test | Ergebnis |
|---|---|
| Gegner auf dem Zielpunkt, `runtime.respawn` (Lua) | vorher 0,00 m Abstand, nachher 3,30 m |
| `recovery_zones` mit abgeschaltetem Ausweichen | bricht wie erwartet ab („drivers 7 and 8 share a spot“) |
| `recovery_zones` / `lap_integrity` | PASS: 10741 / 827 Prüfungen |
| `./tools/validate` | PASS: 166 Lua-Module, 1537 Python-Tests |
| `./tools/defold build`, Smoke (Xvfb) | PASS |
| Sprungprobe Thunderforge (Engine) | PASS 17/17 |
| Boxengassenprobe Cathedral (Engine) | PASS 11/11, Werte wie vorher; erster Lauf: Engine-Absturz beim Start von „late“ (Assert, vor jedem Spielcode, `fix-pit-late-crash.log`), vier Wiederholungen sauber |
| Zwei Karts am Respawnpunkt in der Engine, Gefühl im Rennen | `NOT_RUN` (keine Probe dafür) |

- Rollback (nicht ausgeführt): `git revert 57129d95`.
- Commit: `57129d9541df1098adb0d6e2d762bcdcb892371b` (auf `0.3.0-alpha.1`, nach `origin` gepusht, kein Pull Request).
