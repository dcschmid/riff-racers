# Sprint 5 (Ultimate Racing Experience) — Baseline und Inventar (`01-baseline.md`)

Stand: 2026-12-01. Paket **S5-01** (Fundament). **Dieses Paket ändert keine Laufzeitdatei, kein `game.project`, keine KI und keine Engine.** Es besteht nur aus den Dokumenten in diesem Ordner. Jede Zahl stammt aus einem Befehl, der in diesem Paket gelaufen ist (Abschnitt 7), oder trägt ihre Herkunft. Was nicht gelaufen ist, steht als `NOT TESTED` oder `NOT MEASURED`.

Auftrag: `S5-01_repository-inventar-und-schutzgrenzen.md` und `00_START_HIER/02_Verbindliche_Regeln_und_Schnittstellen.md` des Sprint-5-Pakets (liegen außerhalb des Repositorys unter `~/Downloads/Riff_Racers_Sprint_5/`). Die Dateinamen dort sind Soll-Vorschläge; hier stehen nur Pfade, die es im Repository gibt.

## 1. Arbeitsumgebung

| Feld | Wert | Herkunft |
|---|---|---|
| Repository | `/home/danielschmid/dev/github/riff-racers`, Remote `origin` (GitHub, privat) | `git config` |
| Branch | `0.2.0-alpha.1` | `git branch --show-current` |
| Start-Commit | `4a6bfc69214915e7f2370e250d8f5fcdc866bf57` (= `main` = `origin/main`) | `git rev-parse` |
| Arbeitsbaum vorher | sauber (`git status --short` leer), kein Stash | `git status`, `git stash list` |
| Worktrees | genau einer (der Hauptbaum); **keiner angelegt** | `git worktree list` |
| Engine | Defold **1.14.1**, sha1 `ee283d4d…`, `bob.jar` aus `.cache/defold`; Pin in `tools/defold-version.json` | `tools/defold-version.json` |
| Plattform | Linux 7.3.4-200.fc44 (Fedora 44), AMD Ryzen AI 9 HX 370 mit Radeon 890M, zusätzlich NVIDIA RTX 5070 Max-Q, 24 Threads, 46 GiB RAM sichtbar | `lscpu`, `lspci`, `free` |
| Zielauflösungen Sprint 5 | 1280×800 und 1280×720, 12 Fahrer | Sprint-5-Regeln |

**Warum kein Worktree:** Der Arbeitsbaum ist sauber, der Branch liegt auf `main`, und die Regel des Inhabers aus Sprint 3 („direkt auf dem Sprint-Branch, keine weiteren Branches oder Worktrees“) ist nie aufgehoben worden. Der Inhaber hat `0.2.0-alpha.1` eigens als Arbeitsbranch für Sprint 5 angelegt (O-05, geklärt); „Into the Cathedral“ ist `cathedral_of_ash` (O-01, geklärt).

## 2. Geschützte Bereiche (überprüfbare Liste)

Die Liste steht als Prüfsummendatei in [`protected-paths.sha256`](protected-paths.sha256) (52 Dateien, `sha256sum -c` gegen den Start-Commit: 0 Abweichungen). Ein späteres Paket prüft sie mit

```sh
sha256sum -c docs/engineering/gameplay-sprint-5/protected-paths.sha256 | grep -v ': OK'
```

Jede Zeile dieser Ausgabe ist eine Änderung an einem geschützten Pfad und braucht den Beleg eines Defekts und die Freigabe des Inhabers.

| Klasse | Pfade | Warum geschützt |
|---|---|---|
| **P1 allgemeine Gegner-KI** | `game/core/ai/*.lua` (15 Dateien: `driver`, `navigation`, `path`, `pace`, `speed`, `traffic`, `mistakes`, `quality`, `recovery`, `route_cost`, `special`, `pit`, `random`, `revenge`, `rivalry`) | Rennlinie, Überholen, Verteidigung, Verkehr, Aggressivität |
| **P1 Persönlichkeit, Schwierigkeit, KI-Daten** | `game/content/foundation/{ai,personalities,difficulties}.{json,lua}` | KI-Parameter, zwölf Persönlichkeiten, fünf Stufen |
| **P1 Zweikampf, Grudges, Rivalität** | `game/core/ai/{revenge,rivalry}.lua`, `game/content/foundation/rivalry.{json,lua}`, `game/core/race/{blame,incidents,contact,difficulty}.lua` | Schuldzuweisung, Rache, Rivalitätsgedächtnis |
| **P1 Reaktionen** | `game/core/reactions/*.lua` (8 Dateien), `game/content/foundation/reactions.{json,lua}` | Sprint 7; Sprint 5 nur Regression |
| **P1 `game.project`** | `game.project` (sha256 `e2e0641a…3183143`) | nie ohne ausdrückliche Freigabe |
| **P1 Regressionstests der Schutzsysteme** | `tests/ai_*.lua` (4), `competitive_ai`, `competitive_report`, `pace_lab`, `race_pace_report`, `rivalry`, `revenge`, `reactions*`, `weather_ai`, `weather_puddle_ai` | Testbasis; nicht „angepasst“, um etwas zu bestehen |
| **P2 Schnittstellen** (lesen ja, ändern nur mit Beleg) | `game/core/race/{manager,participants,telemetry,segments}.lua`, `game/core/pit/{manager,strategy,choice,advisor}.lua` (rufen KI-/Rivalitätsdaten ab), `game/core/weather/{gameplay,response}.lua` (Wetter-Fahrerfertigkeit), `game/core/audio/events.lua` (Event-Bus) | Verbraucher der Schutzsysteme |

Gemeinsam genutzte Dateien anderer Sprints (nicht anfassen ohne Abstimmung): `game/core/environment/*`, `game/core/feedback/*` (VFX, Sprint 3), `game/core/audio/*` und `assets/audio/*` (Sprint 4), `game/ui/*`, `game/app/*` (Sprint 2 UI), `game/core/rewind/*` (Riff Rewind, Sprint 9 laut Sprint-5-Zählung), `tools/dev` (Entwicklerwerkzeuge).

## 3. Modulkarte (reale Pfade)

| Bereich | Pfade (Zeilen oder Dateizahl) | Datenquellen |
|---|---|---|
| **Spielerhandling** | `game/core/kart/{controller,input,input_config,input_preferences,tuning}.lua` (`controller.lua` 143, `tuning.lua` 14), `kart.collisionobject`, `body.script`; `game/core/input/devices.lua`; Eingabe-Bindings `game/app/input_router.lua`, `game/main/controls.input_binding`, `gamepads.gamepads` | `tuning.lua` (`maximum_speed 25`, `lateral_grip 12`, `drift_grip 3.0` u. a.), Karts in `game/content/karts/` |
| **KI** (P1) | `game/core/ai/*` (15 Dateien), `game/content/foundation/ai.json` | siehe Abschnitt 2 |
| **Boxenstopp und Strategie** | `game/core/pit/{manager 390, strategy 210, forecast 131, choice 139, damage 90, rejoin 103, bay_path 87, tyres 98, advisor 77}.lua`; Bahn `game/core/track/pitlane.lua`; Crew `game/core/racers/{pit_service,service_motion}.lua`, `game/content/pit/`; KI-Seite `game/core/ai/pit.lua` (P1) | `game/content/foundation/pitstop.{json,lua}` |
| **Reifen** | `game/core/racers/tyres.lua` (183), `game/core/pit/{tyres,damage}.lua`; Audio `game/core/audio/tyres.lua` | `foundation/pitstop.json` |
| **Wetter** | `game/core/weather/*` (14 Dateien, u. a. `manager`, `gameplay`, `response`, `surface`, `puddles`, `ladder`, `scenario`, `rng`, `shelter`, `profile`, `timeline`, `debug`) | `foundation/weather.{json,lua}` |
| **Strecken** | `game/core/track/{bullet,query,routes,zones,gimmicks,landings,material,offtrack,pitlane,debug}.lua`; `game/worlds/metal/track.lua`, je Strecke `game/worlds/metal/<id>/track.lua`; Registry `game/content/tracks.json`, `foundation/tracks.{json,lua}`, `game/worlds/catalog.lua` | `game/worlds/metal/**/track.json` |
| **Rennablauf, Ergebnis** | `game/core/race/{manager,participants,intro,segments,championship,difficulty,incidents,blame,contact,telemetry}.lua`, `game/core/results/*`, `game/core/scoring/*`, `game/core/championship/*`, `game/app/{flow,results_flow,result,championship_flow}.lua` | `foundation/{scoring,results,championships}.*` |
| **Ereignisse** | Bus `game/core/audio/events.lua` (`events.on` / `events.emit`), Auswertung `game/core/scoring/events.lua`, `game/core/rewind/detect.lua`, `game/core/reactions/detect.lua` | 55 verschiedene Ereignisnamen (Abschnitt 4) |
| **Replay (Riff Rewind)** | `game/core/rewind/{recorder,snapshot,detect,director,playback,storage,strategy,tactics,audio,config}.lua`, `game/main/rewind.lua`, `game/app/rewind_flow.lua` | Docs `docs/riff-rewind.md` |
| **Telemetrie** | `game/core/race/telemetry.lua` (239): **vorhanden**, opt-in (`enabled`), eine Zeile je Fahrer (Kontakte, Shortcuts, Sprünge, Boost, Rundenzeiten u. a.); `game/main/automation.lua`; Werkzeuge `tools/dev perf`, `tools/validation/ai_matrix.py`, `human_vs_ai.py`, `race_balance.py` | S5-03 erweitert diese Datei, baut keine zweite Telemetrie |
| **HUD, UI, Audio, VFX** | `game/ui/*` (199 Lua-Dateien), `game/core/audio/*` (33), `game/core/environment/*`, `game/core/feedback/*` | andere Sprints |
| **Kein Zugriff nötig** | `assets/source` (nie ändern), `build/`, `dist/` | `AGENTS.md` |

Lua-Dateien je Verzeichnis (`find … -name '*.lua'`): `game/core` 178, `game/ui` 199, `game/app` 34, `game/main` 31, `game/content` 30, `game/render` 18, `game/worlds` 18. `tests/` enthält 209 Lua- und 116 Python-Dateien (plus Fixtures), `tools/validation/` die Probe-Skripte.

## 4. Ereignisnamen auf dem Bus (aus `emit(…, "name")` in `game/core`, `game/main`, `game/worlds`)

`airtime bad_stop beat belt_enter boost_lane boost_pad clean_pass close close_duel collision_caused collision_received damage_loss drift finish gamble groove_gain hard_collision hazard_hit hydroplane jump jump_landing music_section near_miss overcut overtake_completed photo pit pit_release pit_stop_done position_lost pre_race puddle_splash race_incident race_start recovery remix_activated remix_ended remix_requested rivalry rivalry_change rivalry_resolved rival_split save section_enter shortcut significant_collision special_route_complete special_route_enter special_route_failed tyre_damage tyre_pass tyres_fitted undercut weather_change zone_enter`

Einige Namen werden nur mit einer Konstante oder in einem anderen Aufrufmuster ausgelöst; die Liste ist ein Grep, kein Vertrag. Der Vertrag ist Gegenstand von S5-02.

## 5. Strecken und Schwierigkeiten (Soll des Pakets gegen Repository)

| Sprint-5-Name | Repository-ID | Name im Spiel | Laufzeitmodul | `track.json`: `ramps` / `shortcuts` (Rohzahl) |
|---|---|---|---|---|
| Iron Chorus | `iron_chorus` | Iron Chorus | `game.worlds.metal.track` | 2 / 2 |
| Razorline Riot | `razorline_riot` | Razorline Riot | `game.worlds.metal.razorline_riot.track` | 3 / 1 |
| Into the Cathedral | `cathedral_of_ash` | **Cathedral Circuit** | `game.worlds.metal.cathedral_of_ash.track` | 5 / 2 |
| Thunderforge | `machine_reign` | Thunderforge | `game.worlds.metal.machine_reign.track` | 3 / 3 |
| Frostfire Run | `frostfire_run` | Frostfire Run | `game.worlds.metal.frostfire_run.track` | 3 / 3 |

„Into the Cathedral“ ist im Repository nur der Musiktitel von Cathedral Circuit (siehe Projektnotiz UI-Paket 06). Die Rohzahlen zählen Einträge in `track.json` (Rampen enthalten die Varianten `normal` und `risk`); sie belegen **nicht**, dass jede Strecke „zwei riskante Abkürzungen und zwei Sprünge“ hat. Die Prüfung im Spiel ist Sache von S5-20 bis S5-26.

Schwierigkeiten (`game/content/foundation/difficulties.json`): `warm_up` 3 Runden, `opening_act` 5, `headliner` 7, `encore` 9, `legendary_set` 11, jeweils `racer_count` 12. Das entspricht den 25 Zeilen der Testmatrix des Pakets (Strecken × Runden). `rubber_band` ist in allen fünf Stufen `1.0`, `pace_lift` ist `1.0`, bei `legendary_set` `0.5` (siehe O-02 in `11-open-issues.md`).

Fahrer: 12 in `game/content/drivers/` (`*.go`/`*.model`), Karts in `game/content/karts/`.

## 6. Befehle (Bestand und Ausführbarkeit)

| Zweck | Befehl | Ausführbar? |
|---|---|---|
| Vollständige Validierung | `./tools/validate` (`--quick`, `--deep`, `--jobs N`, `--no-cache`; `--help` startet den vollen Lauf) | `--quick` hier gelaufen (T-02); voller Lauf `NOT TESTED` |
| Build | `./tools/defold build` | gelaufen (T-01) |
| Smoke Rendering/Physik/Gameplay | `./tools/defold smoke` | `NOT TESTED` (Paket ändert nichts; Bildschirmsperre-Regel) |
| Smoke Eingabe | `./tools/defold input-smoke` | `NOT TESTED` |
| Weitere Sonden | `./tools/defold <aktion>` (u. a. `audio-smoke`, `automation-smoke`, `championship-ui-smoke`), `./tools/qa`, `./tools/dev` (DAP, MP4, Capture, Perf, `release-check`) | `NOT TESTED` |
| Einzelne Lua-Datei | `python3 tools/validation/run_lua.py tests/<name>.lua` | gelaufen (T-03 bis T-07) |
| Einzelne Python-Tests | `tools/validation/run_unittests.py` (über `validate`) | im `--quick`-Lauf enthalten |
| Defold MCP | `tools/defold-mcp/start.sh` (127.0.0.1:9810) | nicht gestartet; nie parallel zu `validate` oder `tools/defold` |
| Lint | kein eigener Lint-Befehl im Repository gefunden; die Prüfung übernimmt `tools/validation/validate.py` („516 Lua files“) | über T-02 |

## 7. Ausgeführte Läufe

Umgebung für alle: Start-Commit `4a6bfc69`, Branch `0.2.0-alpha.1`, Defold 1.14.1, Linux/Fedora 44, kein Spielerlauf (keine Strecke, kein Fahrer, keine Reifen, kein Wetter, kein Seed, keine Eingabe: **nicht zutreffend**, reine Code- und Build-Prüfungen).

| ID | Befehl | Erwartet | Ergebnis |
|---|---|---|---|
| T-01 | `./tools/defold build` (Start 11:09:33, Ende 11:10:16, `Engine build took 19.7 s`) | Build ohne Fehler | **PASS**, Exit 0 |
| T-02 | `./tools/validate --quick` | Exit 0 | **PASS**, 265 s Wandzeit: 516 Lua-Dateien, 122 Lua-Module in 223 s, 1403 Python-Tests in 264 s („OK“). Kein Release-Gate; 17 langsame Module und 2 lange Testdateien übersprungen. Das Projekt nennt 39 s für `--quick` (Notiz „Validation speed“, 2026-11-12); heute 265 s, Abweichung nicht untersucht |
| T-03 | `tests/rivalry.lua` | Exit 0 | **PASS** (162 Assertions) |
| T-04 | `tests/revenge.lua` | Exit 0 | **PASS** (541) |
| T-05 | `tests/reactions.lua` | Exit 0 | **PASS** (2437) |
| T-06 | `tests/reactions_isolation.lua` | Exit 0 | **PASS** (fünf Strecken, zwölf Fahrer, Kart/Rennen/Wertung/KI/Grudge-Zustand bit-gleich) |
| T-07 | `tests/ai_random.lua` | Exit 0 | **PASS** (24107) |
| T-08 | `sha256sum -c protected-paths.sha256` vor und nach den Läufen | 0 Abweichungen | **PASS** (52 von 52 `OK`) |
| T-09 | `git status` / `git diff` vor und nach | nur neuer Ordner `docs/engineering/gameplay-sprint-5/` | **PASS** (sonst keine Änderung; Build und Validierung schreiben nur unter `build/`, `.cache/`) |
| T-10 | `game.project` Prüfsumme vor Build, nach Build, nach Validierung | gleich | **PASS** `e2e0641a6fb054cf5c56e1c7d16f469ce55dbe44778998fff6fa7cea35183143` |

Ausdrücklich nicht gelaufen: voller `./tools/validate`, `./tools/defold smoke`, `input-smoke`, jedes Rennen mit Fahrer und Seed, Leistungsmessung auf der Radeon 890M (`NOT MEASURED`), die restlichen Schutztests (`ai_race`, `ai_calibration`, `competitive_ai`, `weather_ai` u. a., sie laufen im vollen Gate).

## 8. Ist/Soll-Fazit

- Ziel des Pakets „Ist-Zustand und Schutzgrenzen“: **bereits erfüllt, soweit es ohne Codeänderung geht**; alle Umsetzungsschritte 1 bis 7 sind durch dieses Dokument, die Prüfsummenliste und `11-open-issues.md` abgedeckt.
- Keine Gameplay-, KI-, `game.project`- oder Engine-Änderung. Die Befunde stehen in `11-open-issues.md`.

## 9. S5-04: Referenzszenen, Fahr- und Strategiebaseline (Commit `cccd5911`)

Stand: 2026-12-01. Rohdaten unter [`baseline/`](baseline/), Leistung in [`09-performance.md`](09-performance.md), Test-IDs in [`07-telemetry.md`](07-telemetry.md) Abschnitt 13. Die Baseline gilt für diesen Spielstand (Spieldateien seit `4a6bfc69` unverändert). **Jede spätere Änderungsphase vergleicht gegen diese Dateien, nicht gegen alte Zahlen.**

### 9.1 Szenen und wie man sie wieder startet

Alle Szenen nutzen vorhandene Werkzeuge. „Analytisch“ = Lua-Prüfstand ohne Engine (byte-gleich wiederholbar, ebener Boden, 60 Hz); „Engine“ = echte Engine mit Bullet unter Xvfb (CPU-Rasterung) oder verschachteltem Xwayland.

| ID | Szene | Zustand (Seed, Kart, Reifen, Wetter, Eingaben, Dauer) | Befehl | Status |
|---|---|---|---|---|
| S-01 | Start | Starterkart `hard_rock_kart` (alle 12 Karts haben dieselben Handlingwerte 1,0), Stand, Gas 1, trocken, 30 s | `python3 tools/validation/run_lua.py tools/validation/gameplay_baseline.lua` (G-01) | MEASURED, analytisch |
| S-02 | Enge Kurve | volle Lenkung, Geschwindigkeit 15/20/25 m/s gehalten, ohne Driftknopf, trocken, 3 s | dasselbe (G-03) | MEASURED, analytisch; **Engine NOT TESTED** |
| S-03 | Drift | 20 m/s, Driftknopf plus volle Lenkung 4 s, dann loslassen, trocken | dasselbe (G-04); Ereignisreihenfolge in der Engine: S5-03 T-26/T-27 | MEASURED, analytisch; Engine: Ereignisse MEASURED (`drift_*` im 12-Fahrer-Lauf), Bahn NOT TESTED |
| S-04 | Sprung und Landung | Hüpfen und alle 16 Rampenimpulse der fünf Strecken auf ebenem Boden, 20 m/s | dasselbe (G-05); Engine: `lap-probe` (S5-03 T-26: 3 Sprünge, 3 Landungen, Rundenzeiten 79,20 / 83,88 / 80,55 s) | MEASURED analytisch; Engine PARTIAL |
| S-05 | Boxenstopp | synthetische Lane aus `tests/pitstop.lua`, Seed 7, trocken, ein Stopp | dasselbe (G-06); strategische Rennen siehe 9.4 | MEASURED, analytisch; **Engine mit Service NOT TESTED** |
| S-06 | Regen | `heavy_rain` (Straße 1,0), Handlingtabelle über alle Untergründe; Leistung `heavy_rain`, Wetter-Seed 483927 | `python3 tools/validation/run_lua.py tests/weather_handling_report.lua report`; Leistung `perf_baseline.py --rain` | MEASURED, analytisch und Leistung; Fahrt im Regen in der Engine NOT TESTED |
| S-07 | 12-Fahrer-Rennen | Iron Chorus, Headliner (7 Runden, Probe stoppt nach 1), **Seed 731**, Autoplay (alle KI), trocken, 320×180, `racing.cap_log=1` | `RIFF_EXTRA_CONFIG=racing.cap_log=1 ./tools/defold foundation-smoke --difficulties headliner --laps 1`, dann `tools/validation/telemetry_export.py` | MEASURED, Engine |
| S-08 | Lange Rennphase | 11 Runden Legendary Set, zwölf Fahrer | `tools/validation/long_race_probe.lua`, `tools/vfx_soak_run.py run --plan s536_long` | **MEASURED seit S5-36** (analytisch 19 Läufe, Engine ein Rennen mit 15 Stopps; Speicher und Zähler, keine Bildzeit): `09-performance.md` §9.12; Bildzeit des langen Rennens: §9.6 (S5-35) |

### 9.2 Fahrwerte des Reglers (`baseline/gameplay-baseline.txt`, zweimal byte-gleich)

Alle zwölf Karts liefern **dieselben Werte** (`racers.json`: alle `handling`-Werte 1,0). Zwischenstand der Gegenprobe: `tests/weather_handling_report.lua` (trockene Zeile) gibt dieselbe Beschleunigung und denselben Bremsweg.

| Wert | Messung | Gegenprobe (`weather_handling_report`, trocken) |
|---|---|---|
| Beschleunigung 0 → 10 / 15 / 20 m/s | 0,62 / 0,95 / 1,30 s; 95 % der Höchstgeschwindigkeit (25 m/s) nach 1,57 s | 15 m/s 0,95 s, 20 m/s 1,30 s |
| Strecke nach 5 s / 10 s | 105,3 m / 230,3 m | – |
| Bremsen aus 25 m/s | 0,97 s, **11,8 m**; aus 15 m/s 0,58 s, 4,2 m | 11,8 m, 0,95 s |
| Kurvenradius bei voller Lenkung, 15 / 20 / 25 m/s | 9,1 / 13,0 / 17,5 m | 9,3 / 13,2 / 17,8 m (Abweichung unter 2 %: Geschwindigkeit wird dort anders gehalten) |
| Drift (20 m/s, Knopf plus Lenkung, 4 s) | `drift_start` 0,00 s, Stufe 1 bei 0,63 s, Stufe 2 bei 1,50 s, Stufe 3 bei 2,50 s, `drift_boost` (Stufe 3) beim Loslassen bei 4,00 s; Geschwindigkeit beim Loslassen 24,43 m/s, 2 s danach 26,83 m/s | – |
| Hüpfen (Sprungknopf, 20 m/s) | Höhe 1,46 m, Flugzeit 0,75 s, Aufprall vy 5,14 m/s | – |
| Rampenimpulse (16 Rampen, vy = Impuls) | Impuls 7,0 bis 11,6 m/s; Höhe 1,46 bis 4,06 m, Flugzeit 0,75 bis 1,37 s, Aufprall 5,14 bis 10,52 m/s (ebener Boden; in der Engine hängen Höhe und Landung an der Rampengeometrie) | – |
| Boxenstopp synthetisch | `PIT_REQUESTED` 0,02 s → `PIT_ENTRY` 0,50 → `PIT_SPEED_LIMITED` 1,02 → `PIT_APPROACH` 1,03 → `PIT_STOPPED` 2,17 → `PIT_SERVICING` 2,18 → `tyres_fitted` 4,65 → `pit_release` 6,02 (`PIT_RELEASE` 6,03) → `PIT_EXIT` 7,55 → `PIT_MERGE` 12,15 → `pit_stop_done` 12,18 → `RACING` 12,20 s | gleiche Zeitleiste wie S5-03 §8 |

Ramps je Strecke aus dem Prüfstand (Antwort auf O-04, aus den Laufzeitmodulen gelesen, nicht im Spiel gefahren): Iron Chorus 2, Razorline Riot 3, Cathedral Circuit 5, Thunderforge 3, Frostfire Run 3 Rampen (je mit `normal`- und `risk`-Varianten, plus Sonderrampen `cut_kicker`, `gallery_kicker`, `bridge_kicker`, `leap_kicker`). Die Zahl der **Abkürzungen** (`track.json` `shortcuts`: 2 / 1 / 2 / 3 / 3) bleibt unverändert; das Fahren im Spiel prüfen S5-20 bis S5-26.

### 9.3 Wetter: Handling auf jedem Untergrund (`baseline/weather-handling-report.txt`)

Auszug (Starterkart, gleiche Manöver): trocken `t20` 1,30 s, Bremsweg 11,8 m, Radius bei 25 m/s 17,8 m; nasse Straße (0,85) 1,35 s / 13,1 m / 24,6 m; Starkregen (1,0) 1,35 s / 13,5 m / 25,3 m; loser Schnee 1,37 s / 13,6 m / 27,0 m; gepresster Schnee 1,33 s / 15,8 m / 30,9 m; Schneematsch: Beschleunigung auf 24 m/s nicht erreicht (`99,00` im Bericht); starker Schnee 1,40 s / 14,4 m / 29,6 m. Die ganze Tabelle steht in der Rohdatei.

### 9.4 12-Fahrer-Rennen und Ergebnisse (Engine, `baseline/scenes/S5-04-S07-iron_chorus-headliner-731-r1.json`)

Commit `cccd5911`, Iron Chorus, Headliner, Seed 731, Autoplay, 1 Runde: Zielzeiten **73,53 / 76,84 / 77,02 / 77,17 / 78,56 / 78,70 / 78,88 / 79,90 / 80,81 / 81,01 / 81,08 s** (Fahrer 1, 8, 5, 3, 10, 2, 6, 9, 7, 12, 11; Fahrer 4 beendete die erste Runde nicht, `NOT TESTED`, nicht untersucht). 189 Ereignisse (`boost_pad` 56, `drift_start` 40, `drift_boost` 23, `special_route_*` 13/13, `jump`/`land`/`jump_landing` 12, `race_incident` 6, `recovery` 1, `rivalry_change` 1). **Gegenprobe:** derselbe Lauf bei `f7eb03d1` (S5-03 T-27) hat dieselben Zielzeiten, Plätze und dieselben 189 Ereignisse mit denselben Zeitstempeln; die Spieldateien beider Stände sind identisch.

### 9.5 Strategie (analytisch, zwölf Fahrer, Seed 731, `tests/strategy_races.lua all`, `baseline/strategy-races.txt`)

LuaJIT-Läufe (`tools/validation/run_luajit.py tests/strategy_races.lua all`, Wanduhr je Szene 21 bis 71 s). Jeder Lauf prüft die Regeln (eine Reifenwahl je Stopp, Runden gezählt, niemand bleibt stehen); die Zahlen sind das Verhalten, **nicht eine Sollvorgabe**:

| Szenario | Strecke, Stufe, Runden, Wetter | Besuche der Lane (0/1/2 Stopps) | Gründe | Spitze in der Lane / Buchten | Reifenschadenereignisse | Lane-Zeitverlust `loss` (s) |
|---|---|---|---|---|---:|---:|
| dry_warmup | Iron Chorus, Warm-Up, 3, `stable_clear` | 0 (12/0/0) | – | 0 / 0 | 2 | 24,0 s |
| changeable | Razorline Riot, Opening Act, 5, `unstable` | 0 (12/0/0) | – | 0 / 0 | 10 | 29,0 s |
| headliner | Cathedral Circuit, Headliner, 7, `changing_clouds` | 5 (7/5/0) | DAMAGE 4, TYRES 1 | 3 / 3 | 28 | 18,5 s |
| encore | Thunderforge, Encore, 9, `wet_day` | 11 (1/11/0) | COVER 2, DAMAGE 4, TYRES 1, UNDERCUT 4 | 6 / 6 | 19 | 21,6 s |
| legendary | Razorline Riot, Legendary Set, 11, `rain_front` | 18 (1/5/6, 17 bedient, **1 aufgegeben**) | COVER 1, DAMAGE 4, UNDERCUT 2, WEATHER 10 | 8 / 6 | 30 | 17,2 s |
| frost | Frostfire Run, Encore, 9, `heavy_snow` | 12 (1/10/1) | COVER 1, DAMAGE 1, TYRES 3, UNDERCUT 3, WEATHER 4 | **10 / 9** | 16 | 21,9 s |
| damage | Iron Chorus, Encore, 9, `stable_clear`, Schlag auf Fahrer 7 bei 100 s | 4 (8/4/0) | DAMAGE 1, TYRES 3 | 3 / 3 | 12 | 18,8 s |

(`loss` ist die Schätzung des Zeitverlusts eines Boxenbesuchs, `s.pit_stats.loss` oder `core/pit/rejoin.lua` `loss`; ohne Besuch ist es der Standardwert des Rennens, bei Besuchen der im Rennen gelernte Wert, `core/pit/manager.lua` `rejoin.learn`.) Beobachtungen ohne Wertung: In Warm-Up und im unbeständigen Opening-Act-Rennen hält kein Fahrer an; in Frostfire sind bis zu zehn Karts gleichzeitig in der Lane, mit neun belegten Buchten. Beide Befunde gehören zu den Prüfpaketen S5-14 bis S5-19 und zu Track Engineering (Sprint 6) beziehungsweise Tactical Pitstop (Sprint 8); nicht in diesem Paket bewertet.
