# Task Report: G06 — Wetter/Grip-Integrationsvertrag

**Worktree/Branch:** `~/dev/github/riff-racers`, `0.3.0-alpha.1`  
**Start/End:** 2026-12-07  
**Status:** `PASS`; „Hot“ existiert nicht und ist deshalb nicht prüfbar  
**Baseline commit:** `24873b852b5046ed91bf9fd6aa773bac8be8033e`  
**Final commit:** `2be66aa00c432471df686c61bf7cf031dce4c728` (Eis und Reifen), `bdb937c754d3c5c4f2eed3733634697f94ebcea6` (Vertrag); nach `origin` gepusht, kein Pull Request

## 1. Ist-Zustand und Beleg
Ein Fenster je Tick und Kart in `game/main/runtime.lua`, vor `controller.step`:

| Reihenfolge | Quelle | Modul |
|---|---|---|
| 1 | Grip-Zonen der Strecke (`grip_zones`, nur Frostfire: 3 Eisflächen) | `game/core/track/zones.lua` |
| 2 | Straße unter dem Kart (Wetter, lokale Linie) | `game/core/weather/gameplay.lua`, `lines.lua` |
| 3 | Pfützen | `game/core/weather/puddles.lua` |
| 4 | Boxengasse, Reifensatz (Mischung, Verschleiß, Schaden; Sprint 5) | `game/main/runtime.lua`, `game/core/pit/tyres.lua` |

- Echte Rennen haben immer Wetter aus dem Streckenprofil; Automatikläufe sind trocken, außer sie verlangen es (`game/app/race_options.lua`).
- Nass: Iron Chorus, Razorline Riot, Cathedral of Ash (ohne Starkregen), Machine Reign. Kalt: Frostfire (Schnee und Eis).
- **Hot: nicht vorhanden.** Keine Strecken- oder Reifentemperatur; das Glühen der Bremsscheiben (`game/core/racers/tyres.lua`) ist rein optisch.
- Befund vor der Änderung: Die Reifenpassung las nur das Wetter. Bei klarer Kälte hatte auf dem Eis der trockene Satz den meisten Grip (0,74 gegen Regen 0,65 und Schnee 0,68).

## 2. Genaue Änderungen
Vertrag (G06):
- `docs/grip-contract.md` (neu), `docs/validation.md` (Abschnitt „Grip contract“).
- `tests/grip_contract.lua` (neu): liest in der echten Rennschleife auf fünf Strecken, was am Kart ankommt; SHA-256 `ebe7e3035919d8b8`.
- `tests/test_grip_contract.py` (neu): nur vier Module dürfen die Grip-Werte schreiben; SHA-256 `ce997db07a316262`.
- `tools/validation/lua_modules.py`, `tests/test_validate_suite.py`: Modul eingetragen (160).

Eis und Reifen (vom Inhaber im Verlauf beauftragt: „trockenreifen auf schnee, ne ne“):
- `game/core/track/zones.lua`: setzt `on_ice` in Frost-Zonen.
- `game/core/pit/tyres.lua`: `tyres.ICE`, das Eis als Straßentabelle.
- `game/main/runtime.lua`: Seitenhalt, Anfahren und Bremsen des Satzes zählen auf dem Eis wie auf Schnee. Höchsttempo folgt weiter nur der Straße, damit das Auffahren aufs Eis nicht abbremst.
- `docs/pit-strategy.md`: ein Satz dazu.
- Keine neue Formel, keine neuen Zahlen in den Daten, keine Geometrie. Abseits von Frost-Zonen rechnet das Spiel unverändert.

| Grip eines neuen Satzes auf dem Eis, klarer Himmel | vorher | nachher |
|---|---|---|
| FROST (Schnee) | 0,675 | 0,691 |
| RAIN (Regen) | 0,650 | 0,626 |
| SPEED (trocken) | 0,740 | 0,610 |

## 3. Tests (nie erfinden)
| Test | Laufbefehl/Szene | Ergebnis | Beleg/Log |
|---|---|---|---|
| Grip-Vertrag | `tests/grip_contract.lua` | PASS, 1378 Prüfungen | `G06_evidence/validate.log` |
| Eingebaute Fehler (Straße doppelt, KI-Bonus, Wert bleibt hängen, Mischung egal) | `G06_evidence/g06-negative.lua <Fehler>` | PASS: alle vier erkannt | – |
| `./tools/validate` | 1. Lauf | FAIL: Modulzähler stand auf 159 | – |
| `./tools/validate` | 2. Lauf nach Korrektur | PASS: 1541 Python-Tests, 518 Lua-Dateien | `G06_evidence/validate.log` |
| Build, Smoke | `./tools/defold build`, `smoke` | PASS (Smoke fährt Iron Chorus) | – |
| Engine, 12 KI, 2 Runden, je trocken und Wetter | `weather_probe.py`, alle fünf Strecken, **vor** der Eis-Änderung | PASS: alle Rennen beendet, keine Skriptfehler | `G06_evidence/native-before.log` |
| Engine, Frostfire **nach** der Änderung | dieselbe Probe | PASS: beide Rennen beendet | `G06_evidence/native-after.log` |
| Testfeld Frostfire, klare Kälte, je Mischung | `G06_evidence/g06-ice.lua` (12 Fahrer, 3 Runden, 3 Seeds) | PASS: 36/36 im Ziel, 0 Wandkontakte | `ice-before.txt`, `ice-after.txt` |
| Spielgefühl am Controller | – | `NOT_RUN` | – |
| Screenshots | – | nicht nötig: keine sichtbare Änderung | – |

Engine-Zeiten (Mittel, ein Seed je Zelle):

| Strecke | trocken | nass/Schnee | Wandkontakte nass | Rücksetzer nass |
|---|---|---|---|---|
| Iron Chorus | 151,84 s | 165,66 s | 14 | 0 |
| Razorline Riot | 158,55 s | 167,83 s | 10 | 0 |
| Cathedral of Ash | 197,73 s | 206,77 s | 23 | 3 |
| Machine Reign | 191,28 s | 206,77 s | 7 | 0 |
| Frostfire, vorher | 194,75 s | 214,20 s | 5 | 1 |
| Frostfire, nachher | 196,36 s | 213,92 s | 5 | 0 |

- Die `ERROR:`-Zeilen in den Engine-Logs sind ausschließlich `SOCKET: Unknown result code` aus dem abgeschotteten Netz.
- Nach der Änderung im trockenen Frostfire-Rennen: Feld 1,6 s langsamer, 1 Wandkontakt (vorher 0).

## 4. Regessions-/Release-Schutz
- Unverändert: allgemeine KI, Rivalitäten, Fahrphysik (`controller.lua`), Wetterformeln, Reifendaten, Audio, `game.project`.
- Geändert: was ein Reifensatz auf den drei Eisflächen von Frostfire bekommt. Frostfire-Rundenzeiten können dadurch leicht abweichen.
- FPS/Frametime: `NOT_RUN` (eine Zuweisung und ein weiterer Funktionsaufruf je Kart und Tick).
- 12-Kart-Fälle: siehe Tabellen; Boxenfälle über die vorhandenen Tests.
- Rollback (nicht ausgeführt): `zones.lua`, `tyres.lua`, `runtime.lua` zurücksetzen und die Eis-Prüfungen im Vertragstest entfernen.

## 5. Offene Punkte und Entscheidung
- Auf der ganzen Runde bleibt SPEED bei klarer Kälte am schnellsten (im Testfeld rund 11 s vor FROST über 3 Runden): Das Eis ist nur ein kurzer Teil, das Höchsttempo bleibt gleich. Empfehlung, KI-Boxenstopps und Straßenfunk lesen nur das Wetter.
- Bei leichtem Schneetreiben (ein Fünftel der Straße bedeckt) passt SPEED weiterhin am besten; ab leichtem Schnee FROST.
- Hot: bräuchte ein Temperaturmodell. Das schließen die harten Regeln des Pakets aus (neue Fahrphysik/Wetter); nicht gebaut.
- Sprint 14/20: laut Master-Prompt Tag/Nacht bzw. neues Drift-/Physiksystem; Schnittstellen noch nicht definiert, Anschlusspunkte im Vertrag.
- Akzeptanzkriterien: Gripkonsistenz JA; neutral ohne Wetter-Features JA; anschlussfähig JA (Anschlusspunkte benannt, nicht getestet).
- Folgetask (nur Empfehlung): keiner automatisch.

## 6. Nachtrag 2026-12-07: Eis härter, Schnee ab der ersten Decke
Der Inhaber hat den Vorschlag aus der Rückfrage „was wäre denn realistischer?“ beauftragt (zunächst ohne Commit). Baseline `bdb937c7`.

Änderungen:
- `pitstop.json`/`.lua`: je Mischung ein `ice`-Wert (SPEED 0,67, RAIN 0,75, FROST 0,93); SPEED zusätzlich `snow_ideal` 0 (vorher 0,05), `snow_rate` 0,48, `snow_cap` 0,14.
- `game/core/pit/tyres.lua`: Eis nutzt den `ice`-Wert; SPEED zahlt auf jeder Schneedecke.
- `game/core/pit/forecast.lua`: Die Vorhersage vermutet keinen Schnee, wo der Himmel keinen hergibt. Ohne das riet sie bei klarem Himmel 20 % der Fahrer zu FROST.
- `tests/grip_contract.lua` (zwei neue Regeln), `docs/grip-contract.md`, `docs/pit-strategy.md`.

Grip auf dem Eis, klarer Himmel: FROST 0,69, RAIN 0,55, SPEED 0,50 (28 % unter FROST, vorher 12 %).

Testfeld (12 Fahrer, 3 Runden, 3 Seeds), Vorsprung des besseren Satzes:

| Lage | vorher | nachher | Startwahl FROST vorher → nachher |
|---|---|---|---|
| klarer Himmel | SPEED 11,1 s | SPEED 10,6 s | 0 → 0 von 36 |
| Schneetreiben | SPEED 2,7 s | FROST 4,3 s | 6 → 31 von 36 |
| leichter Schnee | FROST 2,6 s | FROST 17,7 s | 29 → 36 von 36 |
| starker Schnee | FROST 26,5 s | FROST 28,0 s | 36 → 36 von 36 |

Engine (Frostfire, 12 KI, 2 Runden, Seeds 731/100/2024, Summen über drei Rennen):

| Lage | Zeit im Mittel vorher → nachher | Wandkontakte | Rücksetzer |
|---|---|---|---|
| starker Schnee | 213,99 → 214,33 s | 12 → 16 | 0 → 1 |
| Schneetreiben | 201,08 → 204,76 s | 2 → 4 | 0 → 0 |

Klarer Himmel nachher: 195,41 / 198,72 / 198,13 s, Wandkontakte 1/1/0, Rücksetzer 0 (Vorher-Vergleich nur ein trockenes Rennen: 196,36 s, 1 Kontakt).

| Test | Ergebnis |
|---|---|
| `./tools/validate` | PASS (1541 Python-Tests); ein früherer Lauf schlug in `drift_feel` an (53,6 statt unter 52 Grad), behoben durch `snow_cap`, Test unverändert |
| Build, Smoke | PASS (Smoke fährt Iron Chorus) |
| Engine-Vergleich | 12/12; vier Rennen mussten wiederholt werden (mein Messskript teilte einen virtuellen Bildschirm) |
| Spielgefühl am Controller | `NOT_RUN` |

- Regenstrecken sind unverändert (alle neuen Werte wirken nur bei Schnee und auf Frost-Zonen).
- Rollback (nicht ausgeführt): `git revert febfd025`.
- Commit: `febfd0251139e2bfdda51ac5577112a3d865b062`, nach `origin` gepusht.
