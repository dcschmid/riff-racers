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
