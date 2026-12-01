# Sprint 5 — Eventkarte, Datenflüsse und Zuständigkeiten (`02-driving-feel.md`)

Stand: 2026-12-01. Paket **S5-02** (Fundament). **Dieses Paket ändert keine Laufzeitdatei, kein `game.project`, keine KI und keine Engine.** Es besteht aus diesem Dokument, den Ergänzungen in `11-open-issues.md` und `packages/S5-02.md`. Alle Fundstellen (`Datei:Zeile`) stammen aus dem Quelltext bei Commit `c69b466c` (Spielcode identisch mit `4a6bfc69`). Was nicht gelaufen ist, steht als `NOT TESTED` oder `NOT MEASURED`. Die Statuswörter **VERIFIED** (am Quelltext oder an einem Lauf belegt) und **NOT VERIFIED** (abgeleitet, nicht belegt) folgen den Sprint-4-Dokumenten.

Der Dateiname `02-driving-feel.md` kommt aus dem Paketauftrag; der Inhalt ist die Eventkarte für alle Fahr-, Reifen-, Wetter- und Boxen-Übergänge, nicht nur das Fahrgefühl.

Methode: Alle `.lua`- und `.script`-Dateien unter `game/` wurden nach `events.emit(`, `events.on(` und den Abonnement-Hilfsfunktionen (`on("…")`, `ipairs({…})` vor `events.on`) durchsucht, die dynamischen Stellen von Hand gelesen (Abschnitt 2.3). Das Suchskript liegt nicht im Repository (Wegwerfwerkzeug, Ergebnis ist die Tabelle unten). Die Karte ist ein Beleg des Quelltextstands, kein generierter Vertrag.

## 1. Der Bus

`game/core/audio/events.lua` (13 Zeilen) ist der **einzige** Ereignisbus des Rennens:

- `events.new()` liefert `{listeners={}}`; **ein Bus pro Rennen** (`session.bus`), ein Neustart verwirft die Abonnenten (Kommentar Zeile 12). Ein Riff-Rewind-Playback läuft über einen eigenen, leeren Bus (`core/feedback/effects.lua`, Kommentar zu `bind`). VERIFIED.
- `events.on(bus,name,fn)` hängt `fn` an die Liste des Namens an; es gibt **keinen** Platzhalter, keine Prioritäten, kein Abmelden. VERIFIED.
- `events.emit(bus,name,data)` ruft alle Abonnenten **sofort und der Reihe nach** (Reihenfolge der Anmeldung) auf. `data` ist `data or {}`; **alle Abonnenten bekommen dieselbe Tabelle** (`callback(data or {})`). Es gibt **kein `pcall`**: ein Fehler in einem Abonnenten bricht die Schleife und den Sender ab. VERIFIED.
- Ein Ereignisname ohne Abonnent ist ein No-op (`if not listeners then return end`). VERIFIED.

Folgerungen: (a) Ereignisse sind **Beobachtungspunkte, kein Befehlsweg**; (b) ein neuer Abonnent darf `data` nicht verändern und nicht werfen; (c) die Reihenfolge ist die der Bindung (Rennaufbau in `game/main/runtime.lua`).

## 2. Drei Namensräume mit teils gleichen Wörtern

| Raum | Wo | Beispiele | Hinweis |
|---|---|---|---|
| **A. Bus-Ereignisse des Rennens** | `events.emit(session.bus, …)` | `jump`, `land`, `drift_boost`, `pit_stop_done`, `significant_collision` | Abschnitt 3 |
| **B. Rewind-Highlight-Arten** | `core/rewind/detect.lua` `M.emit(s,kind,…)`, `tactics.lua` `emit` → `recorder.event` | `photo`, `winning_pass`, `rivalry`, `collision`, `pileup`, `shortcut`, `multi_pass`, `save`, `jump`, `airtime`, `pit`, `drift`, `pass`, `finish`, `close`, `undercut`, `overcut`, `gamble`, `bad_stop`, `damage_loss`, `tyre_pass`, `rival_split` | Liste und Gewichte: `core/rewind/config.lua` (`scores`, `labels`). Kein Busname. |
| **C. Reaktions-Cues der Fahrer** | `core/reactions/controller.lua` `M.emit(session,event,i,ctx)` | `pre_race`, `race_start`, `overtake_completed`, `position_lost`, `close_duel`, `clean_pass`, `collision_received`, `collision_caused`, `hard_collision`, `near_miss`, `race_finished`, `podium_*`, `championship_result` | Namen aus `content/foundation/reactions.json` (`events`). Kein Busname; Sprint 7. |

`jump`, `drift`, `finish`, `pit`, `close` stehen in A und/oder B; `race_start`, `near_miss` und `hard_collision` kommen nur in C vor. Ein reines Textsuchen nach dem Namen vermischt die Räume (so geschah es bei der ersten Auswertung dieses Pakets). **Regel für alle Sprint-5-Pakete: Raum immer mit Datei nennen.**

### 2.1 Kein Bus-Ereignis: Rennstart, Runde, Ziel, Boxenzustand

Diese Zustände werden **gelesen, nicht gesendet** (VERIFIED):

- Rennphase: `session.race.phase` = `ready` → `countdown` → `racing` → `finished` (`core/race/manager.lua`, `M.start`, `M.step`, `M.progress`).
- Runde, Ziel, Platz: `session.race.drivers[i]` (`laps`, `finished`, `finish_time`, `position`, `lap_times`, `sector_times`), `race.finish_order`. Das Ziel eines Fahrers setzt `d.finished` in `M.progress` (`manager.lua:69`); die Wertung beginnt in `app/results_flow.lua:28`, sobald `phase=="finished"` oder `classification_timeout` seit dem letzten Zieleinlauf vergangen ist.
- Boxenzustand: `session.pit[i].state` (Zustandsmaschine in `core/pit/manager.lua`, Abschnitt 4.4). Nur drei Übergänge senden ein Ereignis (`tyres_fitted`, `pit_release`, `pit_stop_done`).
- Wertung und Fahrerleistung: `session.scoring[i]` (`core/scoring/events.lua` bindet die Bus-Ereignisse in eine Punktetabelle).

### 2.2 Wie Abonnenten gebunden werden

Das übliche Muster ist ein `on(name,fn)` je Modul mit Rennphasen-Filter (`core/scoring/events.lua:7`, `core/rewind/detect.lua:20`, `core/rewind/tactics.lua:39`: nur bei `race.phase=="racing"` und nicht für Fahrer, die schon im Ziel sind). Die Oberflächen (`ui/hud/model.lua:37`, `core/feedback/effects.lua`) binden **einmal pro Bus** und prüfen `m.bus==bus`, damit ein Neustart keinen zweiten Abonnenten erzeugt. VERIFIED.

### 2.3 Dynamische Stellen (von Hand gelesen)

| Stelle | Was sie tut |
|---|---|
| `main/runtime.lua:239-244` | Der Fahrzeugregler `controller.step` meldet über einen Rückruf `drift_start`, `drift_charge`, `drift_boost`, `jump` (Hüpfen), `land`; der Rückruf setzt `data.driver_id`, bei `land` auch `data.ramp_id=kart.ramp`, und sendet auf den Bus. Direkt danach ruft er bei `land` mit Rampe `landings.land` auf (Quelle von `jump_landing`). |
| `main/runtime.lua:262-269` | Streckendaten `music_triggers` senden ein Ereignis mit dem Namen aus `track.json` (`bell_tower_approach`, `bridge_approach`, `dragons_maw_approach`, `forge_approach`, `frozen_fang_start`, `grand_apse_approach`, `lightning_climb_start`, `stage_approach`, `valhalla_descent_start`); Nutzlast `{driver_id,trigger_id}`. Ein Abonnent im Spiel wurde **nicht gefunden** (siehe I-05). |
| `core/kart/body.script:17,23` | Der Kollisions-Skriptteil der Karts sendet `wall_contact` und, bei Eindringtiefe, `significant_collision` (`kind="barrier"`). |
| `core/scoring/events.lua`, `core/rewind/detect.lua`, `core/race/telemetry.lua`, `core/feedback/effects.lua`, `core/audio/feedback.lua`, `app/devtools_events.lua` | Abonnement-Listen über `ipairs({…})` oder eine lokale `on`-Hilfe; die Namen stehen in der Tabelle unten in der Spalte „Empfänger“. |

## 3. Bus-Ereignisse: Sender, Empfänger, Tests

Die Tabelle gilt für den Stand `c69b466c`. „Empfänger im Spiel“ sind Laufzeitmodule; Sonden unter `game/main/*_probe.lua`, `qa_observe.lua`, `devcap.lua`, `human_benchmark.lua` und `app/devtools_events.lua` (nur lesende Entwicklerwerkzeuge) sind nicht aufgeführt. „Tests“ nennt Dateien in `tests/`, die den Namen in Anführungszeichen enthalten; das ist **kein Nachweis, dass sie den Übergang prüfen** (NOT VERIFIED), nur ein Fundort.

| Ereignis | Sender (Datei:Zeile) | Empfänger im Spiel (Datei:Zeile) | Tests (Dateien) |
|---|---|---|---|
| `beat` | `core/audio/clock.lua:9` | — | (Namensähnlichkeit, siehe Anmerkung) |
| `belt_enter` | `core/track/zones.lua:68` | — | lap_harness, zones |
| `boost_lane` | `core/track/gimmicks.lua:155` | `core/groove/rewards.lua:77` | lap_harness, track_features |
| `boost_pad` | `main/runtime.lua:250` | `core/groove/rewards.lua:76`, `main/bootstrap.script:74` | ai_race, gameplay, lap_harness, pace_lab, test_vfx_soak +5 |
| `drift_boost` | `core/kart/controller.lua:48` | `core/feedback/effects.lua:38`, `core/groove/rewards.lua:57`, `core/scoring/events.lua:14`, `main/bootstrap.script:72` | ai_race, lap_harness, pace_lab, polish, track_features +2 |
| `drift_charge` | `core/kart/controller.lua:57` | `core/audio/feedback.lua:28`, `core/groove/rewards.lua:54` | polish |
| `drift_start` | `core/kart/controller.lua:56` | `core/audio/feedback.lua:27`, `core/racers/view.lua:48` | audio, audio_slide, devtools, racers_view, vfx_events |
| `groove_gain` | `core/groove/rewards.lua:10` | — | lap_harness |
| `hazard_hit` | `core/track/gimmicks.lua:76` | `core/ai/rivalry.lua:44`, `core/audio/session.lua:67`, `core/pit/damage.lua:56`, `core/race/incidents.lua:26`, `core/scoring/events.lua:43` | ai_race, hazards, lap_harness, revenge, test_audio_contact +3 |
| `hydroplane` | `core/weather/puddles.lua:111` | `core/audio/weather.lua:36`, `main/bootstrap.script:78` | weather_hydro |
| `jump` | `core/kart/controller.lua:113`, `main/runtime.lua:262` | `core/audio/air.lua:130`, `core/audio/feedback.lua:31`, `core/feedback/jumps.lua:57`, `core/race/telemetry.lua:99`, `core/scoring/events.lua:15` +1 | audio_air, audio_arena, audio_rewind, cathedral_circuit, cathedral_cuts +26 |
| `jump_landing` | `core/track/landings.lua:19` | `core/audio/feedback.lua:44`, `core/groove/rewards.lua:67`, `core/race/telemetry.lua:102`, `core/rewind/detect.lua:44`, `core/scoring/events.lua:19` | audio_air, cathedral_circuit, frostfire_circuit, lap_harness, rewind +4 |
| `land` | `core/kart/controller.lua:125` | `core/audio/air.lua:137`, `core/audio/feedback.lua:35`, `core/feedback/effects.lua:38`, `core/feedback/hits.lua:204`, `core/feedback/jumps.lua:58` +6 | audio_air, audio_contact, cathedral_circuit, competitive_ai, competitive_report +13 |
| `music_section` | `core/audio/clock.lua:14` | `main/runtime.lua:120` | gameplay |
| `pit_release` | `core/pit/manager.lua:297` | `core/audio/feedback.lua:33`, `core/rewind/detect.lua:48` | rewind, vfx_comfort |
| `pit_stop_done` | `core/pit/manager.lua:312` | `core/rewind/detect.lua:49`, `core/rewind/tactics.lua:40` | devtools, strategy_races, tactics_highlights |
| `puddle_splash` | `core/weather/puddles.lua:116` | `core/audio/weather.lua:35`, `main/bootstrap.script:77` | weather_audio, weather_gpu |
| `race_incident` | `core/race/incidents.lua:145` | `core/ai/rivalry.lua:40`, `core/reactions/detect.lua:38` | ai_perf, ai_race, devtools, reactions, rivalry |
| `recovery` | `main/runtime.lua:158`, `ui/hud/preview.lua:155` | `core/ai/rivalry.lua:43`, `core/race/incidents.lua:24`, `core/race/telemetry.lua:29`, `core/reactions/detect.lua:37`, `core/rewind/detect.lua:51` +2 | ai_calibration, cathedral_circuit, cathedral_cuts, cathedral_pit, competitive_report +21 |
| `remix_activated` | `core/remix/interface.lua:17` | `core/audio/feedback.lua:48`, `core/feedback/effects.lua:38`, `core/scoring/events.lua:25` | ai_race, pace_lab |
| `remix_ended` | `core/remix/interface.lua:27` | `core/audio/feedback.lua:49` | polish |
| `remix_requested` | `core/remix/interface.lua:6` | `core/remix/interface.lua:9` | gameplay |
| `rivalry_change` | `core/ai/rivalry.lua:122`, `ui/hud/preview.lua:182` | `core/race/telemetry.lua:46`, `ui/hud/model.lua:54` | hud_model, hud_tactics |
| `rivalry_resolved` | `core/ai/rivalry.lua:163` | `core/race/telemetry.lua:46`, `core/rewind/detect.lua:47`, `ui/hud/model.lua:55` | ai_race, hud_model, rewind |
| `section_enter` | `main/runtime.lua:308` | — | lap_harness, track_features |
| `significant_collision` | `core/kart/body.script:23`, `core/race/contact.lua:22`, `core/race/contact.lua:23` | `core/ai/driver.lua:26`, `core/audio/contact.lua:217`, `core/audio/feedback.lua:47`, `core/audio/session.lua:65`, `core/feedback/hits.lua:196` +7 | ai_perf, audio_contact, racers_view, reactions, revenge +8 |
| `special_route_complete` | `core/track/routes.lua:108` | `core/audio/feedback.lua:52`, `core/feedback/effects.lua:38`, `core/groove/rewards.lua:71`, `core/rewind/detect.lua:45`, `core/scoring/events.lua:20` | cathedral_cuts, competitive_report, frostfire_cuts, frostfire_world, lap_harness +4 |
| `special_route_enter` | `core/track/routes.lua:120`, `core/track/routes.lua:87` | `core/ai/driver.lua:27`, `core/audio/feedback.lua:50`, `core/race/telemetry.lua:41` | cathedral_cuts, competitive_ai, competitive_report, final_polish, frostfire_cuts +5 |
| `special_route_failed` | `core/track/routes.lua:68`, `core/track/routes.lua:99`, `main/runtime.lua:150` | `core/audio/feedback.lua:51`, `core/pit/damage.lua:57`, `core/race/telemetry.lua:29`, `core/rewind/detect.lua:46` | cathedral_cuts, competitive_report, frostfire_cuts, lap_harness, pace_lab +3 |
| `tyre_damage` | `core/pit/damage.lua:36`, `ui/hud/preview.lua:279` | `core/rewind/tactics.lua:56`, `ui/hud/model.lua:51` | hud_tactics, strategy_races, tactics_highlights, tyre_damage |
| `tyres_fitted` | `core/pit/manager.lua:127` | — | strategy_races, test_audio_pit_events |
| `wall_contact` | `core/kart/body.script:17`, `main/audio_probe.lua:48` | `core/audio/contact.lua:216`, `core/audio/feedback.lua:46`, `core/audio/session.lua:64`, `core/feedback/hits.lua:201`, `core/race/incidents.lua:25` +3 | ai_race, audio_contact, cathedral_circuit, frostfire_circuit, lap_harness +8 |
| `weather_change` | `main/runtime.lua:62` | — | **keiner** |
| `zone_enter` | `core/track/zones.lua:48` | — | lap_harness, zones |

Anmerkungen zur Tabelle:

- `beat`: die Treffer in `test_vfx_*` und `test_final_lap` sind Namensähnlichkeiten; ein Abonnent im Spiel existiert nicht (die Musikzeit läuft über `music_section`).
- `wall_contact` in `main/audio_probe.lua:48` ist nur ein Test-Fixture; der echte Sender ist `core/kart/body.script:17`.
- `significant_collision` hat **drei Sendestellen** mit unterschiedlicher Nutzlast (Abschnitt 5, I-03).
- `recovery` sendet `main/runtime.lua:158` (`M.respawn`) für Rückholung durch Spieler und KI; `ui/hud/preview.lua:155` und `:182`, `:279` sind Vorschau-Generatoren für das HUD (Sprint 2), kein Rennbetrieb.

### 3.1 Nutzlasten (aus den Sendestellen; nur die wichtigen)

Alle Fahrzeugereignisse tragen `driver_id` (Index 1…12 in `session.karts`).

| Ereignis | Felder |
|---|---|
| `drift_start` | `{driver_id}` |
| `drift_charge` | `{driver_id, tier}` (1…3, aus `drift_tiers` in `core/kart/tuning.lua`) |
| `drift_boost` | `{driver_id, tier}` |
| `jump` (Hüpfen, `controller.lua:113`) | `{driver_id}`, **ohne** `ramp_id` |
| `jump` (Rampe, `runtime.lua:262`) | `{driver_id, ramp_id}` |
| `land` | `{driver_id, airtime, impact_speed, ramp_id}` (`ramp_id` nil ohne Rampe) |
| `jump_landing` | `{driver_id, ramp_id, zone_id, quality}` |
| `boost_pad` / `boost_lane` | `{driver_id, pad_id, kind}` / `{driver_id, lane_id}` |
| `significant_collision` (Kart) | `{driver_id, other_id, kind="kart", contact_id, impact_speed, severity}` (zwei Aufrufe je Paar, einer je Seite, `core/race/contact.lua:22-23`) |
| `significant_collision` (Wand) | `{driver_id, kind="barrier", impact_speed, severity, px,py,pz, nx,nz}` |
| `wall_contact` | `{driver_id, kind="barrier", contact_id, impact_speed, tangent_speed, px,py,pz, nx,nz}` |
| `hazard_hit` | `{driver_id, hazard_id}` |
| `special_route_enter/complete/failed` | `{driver_id, route_id}` / `+reward` / `+reason, impact, contact, x,y,z` |
| `recovery` | `{driver_id, reason, x,y,z, speed, node, ai_state, ramp_id, airtime, route_id, surface}` (`runtime.lua:145`) |
| `race_incident` | Vorfallsliste aus `core/race/incidents.lua:100` (`t,duration,a,b,class,rank,peak,offender,victim,confidence,reason,ambiguous,lost,swapped,speed_loss,off,hazard,pass_attempt`) |
| `rivalry_change` / `rivalry_resolved` | `{holder,target,from,to,value,class,reason,time}` / `{holder,target,value,time}` (geschützt, P1) |
| `tyres_fitted` | `{driver_id, compound, from, damage}` |
| `tyre_damage` | `{driver_id, amount, total, cause, serious, lap, position}` |
| `pit_release` | `{driver_id, bay}` |
| `pit_stop_done` | `{driver_id, entry}`; `entry` = Protokoll des Stopps (`id, place, place_merge, expected_loss, compound_to, damage_repaired, fitted_at, merged_at, merged_progress, aborted`) |
| `weather_change` | `{from, to}` (Wetterzustand, `runtime.lua:62`) |
| `puddle_splash` / `hydroplane` | `{driver_id, x,y,z, vx,vz, speed, depth}` / `+hydro` |
| `zone_enter`, `belt_enter`, `section_enter` | `{driver_id, zone_id, kind}` / `{driver_id, belt_id, speed}` / `{driver_id, zone_id, name}` |
| `remix_requested/activated/ended` | `{driver_id, world_id, groove}` / `{…, duration}` / `{driver_id}` |
| `groove_gain` | `{driver_id, amount, reason}` |

NOT VERIFIED: ob jedes Feld in jedem Pfad belegt ist (z. B. `pit_stop_done.entry.place_merge`); die Felder stammen aus den Sendezeilen.

## 4. Flüsse (Start- und Endzustände)

### 4.1 Rennen

```text
ready ──(Intro beendet / Start-Taste / hold abgelaufen; race/manager.lua M.start, M.release, M.skip_intro)──▶ countdown (3 s)
countdown ──(countdown<=0; go_serial=1)──▶ racing                       Bus: kein Ereignis; Reaktions-Cue race_start (Raum C)
racing:  jeder Tick  runtime.lua: Controller → Zonen/Pads/Rampen → Gimmicks → Kontakte → pit.step → Rangfolge (race/manager.lua M.rank)
         Fahrer überquert letztes Tor mit laps>=track.laps  → d.finished, finish_order sortiert (M.progress)
         alle Fahrer finished → phase=finished                           Bus: kein Ereignis (Raum B: finish/photo über rewind/detect.lua)
Ergebnis: app/results_flow.lua:28 (phase=="finished" oder classification_timeout) → core/results/complete.lua commit → core/progression/records.lua
```
Quellen: `core/race/manager.lua`, `main/runtime.lua`, `app/results_flow.lua`. VERIFIED an Quelltext; ein Lauf wurde in diesem Paket nicht gemacht (T-20 zeigt einen Lauf mit Zieleinlauf `fin=true`, ohne Phasenprüfung).

### 4.2 Sprung

```text
Rampe (track.json ramps): Kart im Endbereich der Rampe, kart.y>p.y+height*.45, speed>5   (runtime.lua:253-263)
   → kart.vy=ramp.impulse, kart.ramp=ramp.id           Bus: jump {driver_id, ramp_id}         [Sender runtime.lua:262]
   Luft: controller.lua Schwerkraft ×gravity_multiplier, airtime wächst
Landung: controller.lua:120 (k.y<=height+ride_height+ground_snap, vy<=0)
   → Bus: land {driver_id, airtime, impact_speed, ramp_id}                                    [controller.lua:125 via runtime.lua:242]
   → landings.land(session,i,data) nur wenn ramp_id gesetzt                                   [runtime.lua:244]
      Landezone getroffen (track.landing_zones) → Boost (zone.boost_strength) + Bus: jump_landing {…, quality}   [landings.lua:19]
   → Folgen (Empfänger siehe Tabelle): Wertung (scoring), Rewind-Highlight `jump` (nur quality=="perfect") und `airtime`, Reifenschaden (pit/damage.lua landing), Audio air/feedback, VFX feedback/jumps, Telemetrie (risky_jump_*)
Ausnahme: Hüpfen auf ebenem Boden (input.jump, controller.lua:111-113) sendet ebenfalls `jump`, aber ohne ramp_id.
```

### 4.3 Drift

```text
Eingabe drift + Boden (surface=="road") + Vorwärtsgeschwindigkeit > drift_min_speed + Lenkung > 0.18  (controller.lua:38)
   Start:   Bus: drift_start {driver_id}                       [controller.lua:56]
   Aufladen: charge += dt*drift_charge_rate; Stufe 1..3 aus drift_tiers {0.65,1.5,2.5}   → Bus: drift_charge {tier} beim Stufenwechsel
   Ende (Taste los, auf Straße): tier>0 → controller.boost(strength+tier*1.5, duration*tier)  → Bus: drift_boost {tier}   [controller.lua:48]
   Drift-Ausgang: drift_exit_duration, drift_exit_grip
Empfänger: Wertung (drift/perfect_drift), Groove, VFX effects, Audio feedback/slide, racers/view (Rad-/Fahrzeugsicht)
Rewind-Highlight `drift` (Raum B): rewind/detect.lua:85, wenn der Drift > drift_seconds (2.5 s) dauert; kein Busname.
```
Ein Drift in der Luft oder abseits der Straße startet **nicht** (Bedingung `k.grounded and k.surface=="road"`).

### 4.4 Boxenstopp

Zustandsmaschine `core/pit/manager.lua` (Zustände aus `transit`, `M.update`): `RACING` → `PIT_REQUESTED` (Anfrage, Mensch per Taste oder KI-Entscheidung, `pit/strategy.lua`, `pit/choice.lua`) → `PIT_ENTRY` → `PIT_SPEED_LIMITED` → `PIT_APPROACH`/`PIT_WAITING` (Bucht-Zuteilung) → `PIT_STOPPED` → `PIT_SERVICING` (Dauer `p.duration`; bei `service>=.74` werden die Reifen getauscht: **Bus `tyres_fitted`**, `manager.lua:127`) → `PIT_RELEASE` (Freigabe, **Bus `pit_release`**, `manager.lua:297`) → `PIT_EXIT` → `PIT_MERGE` → `RACING` (**Bus `pit_stop_done {entry}`**, `manager.lua:312`, nur wenn gewechselt wurde; ein abgebrochener Besuch setzt `entry.aborted` und sendet nichts).
Weitere Zustandsbeobachtung: `print("RIFF_PIT …")` auf Standardausgabe (`manager.lua:68, 325, 373, 381`) für Proben (`tools/validation/pit_probe.py`).
Reifenschaden: `pit/damage.lua` hört auf `significant_collision`, `hazard_hit`, `special_route_failed`, `land` (Landung) und sendet `tyre_damage`. Reifenverschleiß und Wirkung auf Fahren: `pit/tyres.lua` (`scale`, `pace`, `damage_scales`) über Faktoren am Kart (`grip_scale`, `speed_scale`, `slide_scale`, `yaw_scale`; `runtime.lua:225-236`). Wetter-Wirkung: `core/weather/gameplay.lua`, `response.lua` (Griff, Pfützen).

## 5. Zuständigkeiten und Änderungsrecht je Zielsystem

„Eigentümer“ ist der Sprint oder Bereich, der das System gebaut oder verantwortet hat, nach dem Sprint-5-Paket (`02_Verbindliche_Regeln…`, Sprintnamen vor Nummer, O-03) und den Repository-Dokumenten. „Sprint 5 darf“ ist die Obergrenze für dieses Paket und die Folgepakete.

| Zielsystem | Pfade | Eigentümer | Sprint 5 darf | Vorhandene Tests (Auswahl) |
|---|---|---|---|---|
| Spielerhandling | `core/kart/*`, `racers/driver_motion`, `content/karts` | Gameplay (Sprint 5: Fahrgefühl S5-05..10) | belegten Defekt minimal beheben | `racers_view`, `lap_timing`, `human_benchmark` (Spielerläufe), `gameplay` |
| Gegner-KI, Rivalität, Rache | `core/ai/*`, `foundation/{ai,personalities,rivalry,difficulties}` | geschützt (P1) | nur Regressionstest | `ai_race`, `rivalry`, `revenge`, `competitive_ai`, `pace_lab` |
| Reaktionen der Fahrer | `core/reactions/*` | Character Reactions & Rivalries (Sprint 7 laut Paket) | nur Regression | `reactions`, `reactions_isolation` |
| Boxenstopp, Strategie, Reifen | `core/pit/*`, `racers/{tyres,pit_service,service_motion}` | Pit-Strategie (Repo-Doku `docs/pit-strategy.md`); Overhaul: Tactical Pitstop (Sprint 8) | kleine belegte Fehler | `pitstop`, `pit_bay_route`, `tyre_choice`, `tyre_damage`, `strategy`, `strategy_races`, `forecast`, `hud_tactics` |
| Wetter | `core/weather/*`, `foundation/weather` | Wetter 3.0 (`docs/weather-3.0.md`) | Prüfung, kleine Fehler | `weather_*` (viele), `weather_ai` (Schutz) |
| Strecken, Rampen, Zonen | `core/track/*`, `worlds/metal/**` | Track Engineering (Sprint 6 laut Paket) | nur Prüfung vorhandener Shortcuts/Sprünge/Trigger | `tracks`, `zones`, `track_features`, `hazards`, `*_cuts`, `*_circuit`, `*_exploit`, `*_pit` |
| Rennablauf, Ergebnis, Wertung | `core/race/*`, `core/results/*`, `core/scoring/*`, `app/results_flow.lua` | Rennkern | Prüfung | `lap_harness`, `results_model`, `foundation` |
| Riff Rewind | `core/rewind/*`, `main/rewind.lua`, `app/rewind_flow.lua` | Riff Rewind (Sprint 9 laut Paket) | nur echte Eventquellen prüfen | `rewind*`, `tactics_highlights` |
| Telemetrie | `core/race/telemetry.lua`, `main/automation.lua` | Rennkern / QA | erweitern, nicht duplizieren (S5-03) | `competitive_report`, `race_pace_report`, `ai_race` |
| HUD, Controller, UI | `ui/hud/*`, `app/input_router.lua`, `core/input/*` | UI/UX (Sprint 2) | nur Daten-/Eventfehler belegen | `hud_model`, `hud_tactics`, `ui_*`, `input_devices` |
| VFX | `core/feedback/*`, `core/environment/*` | Particle FX (Sprint 3) | Feedback-Events prüfen | `vfx_*` |
| Audio | `core/audio/*`, `content/audio/*` | Audio (Sprint 4) | Trigger/Timing prüfen | `audio_*`, `test_audio_*` |

Regel aus Sprint 3 und 4 (Kommentare in `contact.lua`, `pit.lua`-Vertrag): **VFX und Ton lesen, sie schreiben nie** in Physik, KI, Wertung oder Rennstand. Jeder neue Abonnent in Sprint 5 gehört in dieselbe Klasse.

### 5.1 Abhängigkeiten zu späteren Sprints

| Sprint (Name, Nummer laut Paket) | berührt diese Verträge | Was dort entschieden werden muss |
|---|---|---|
| Track Engineering (6) | `jump`, `land`, `jump_landing`, `special_route_*`, `zone_enter`, `section_enter`, `music_triggers`, `track.json` (`ramps`, `shortcuts`, `landing_zones`) | Neue Abschnitte müssen dieselben Namen und Felder senden; die neun Musik-Trigger sind ohne Abonnent (I-05) |
| Character Reactions & Rivalries (7) | `race_incident`, `rivalry_change`, `rivalry_resolved`, `significant_collision`, `recovery`, Raum C | Nutzlast `race_incident` und `rivalry_*` ist Vertrag der P1-Systeme |
| Tactical Pitstop (8) | `tyres_fitted`, `pit_release`, `pit_stop_done`, `tyre_damage`, Zustandsmaschine `PIT_*` | Zustandswechsel senden keine Ereignisse (I-07); jeder neue Zustand bricht die Leser von `p.state` (HUD, KI, Audio, Rewind) |
| Riff Rewind (9) | alle Quellen von `rewind/detect.lua` | Highlight-Arten (Raum B) hängen an Bus-Ereignissen und an `race.drivers`; Umbenennungen brechen sie |

## 6. Integrationsrisiken (Befunde)

| ID | Risiko | Beleg | Schwere (meine Einschätzung) |
|---|---|---|---|
| I-01 | **Drei Namensräume** mit gleichen Wörtern (Abschnitt 2) | `rewind/config.lua`, `reactions.json`, Bus | mittel: Fehlinterpretation bei Suche und bei neuen Paketen |
| I-02 | **`jump` hat zwei Bedeutungen**: Hüpfen auf dem Boden (ohne `ramp_id`) und Rampenabsprung (mit `ramp_id`). Verbraucher unterscheiden sich: `scoring/events.lua:15` wertet nur mit `ramp_id`; Telemetrie nutzt `risk[data.ramp_id]`; `audio/air.lua:130` und `feedback/jumps.lua:57` reagieren auf jedes `jump` | `controller.lua:113`, `runtime.lua:262` | niedrig-mittel: Paket „Landung“ (S5-09) muss beide Fälle prüfen |
| I-03 | **`significant_collision` hat drei Sendestellen** mit verschiedenen Feldern: Kart-Paar (`other_id`, `contact_id`), Wand mit Eindringtiefe (`px…nz`, **kein** `contact_id`/`other_id`) | `race/contact.lua:22-23`, `kart/body.script:23` | mittel: Empfänger, die `other_id` voraussetzen, müssen `kind` prüfen |
| I-04 | **Kein Registrierungs- oder Schema-Ort** für Bus-Nutzlasten. Verträge stehen verteilt: Kommentare in `core/audio/contact.lua:1-10`, `docs/engineering/audio-sprint-4/pitstop-audio-event-contract.md`, `vfx-sprint-3/06-vfx-architecture.md`, `docs/rivalry.md`, `docs/pit-strategy.md` | siehe links | mittel; dieses Dokument ist die erste Gesamtkarte |
| I-05 | **Neun Musik-Trigger-Ereignisse ohne Abonnenten im Spiel**: `bell_tower_approach`, `bridge_approach`, `dragons_maw_approach`, `forge_approach`, `frozen_fang_start`, `grand_apse_approach`, `lightning_climb_start`, `stage_approach`, `valhalla_descent_start` werden gesendet (`runtime.lua:269`), kein `events.on` mit diesem Namen gefunden. Möglich: nur Entwicklerwerkzeuge (`devcap`, `devtools_events`) oder Altlast. NOT VERIFIED, ob Audio sie über eine andere Brücke nutzt | `main/runtime.lua:265-270`, `worlds/**/track.json` | niedrig |
| I-06 | **Rennstart, Runde und Ziel sind keine Bus-Ereignisse.** Wer sie braucht (Highlights, HUD, Reaktionen), liest `race.phase` und `race.drivers[i]` und merkt sich den Vorzustand selbst (z. B. `rewind/detect.lua`, `reactions/detect.lua:121`). Ein neues Sprint-5-Paket darf diese Zustände lesen, nicht ein zweites Ereignis dafür einführen | `core/race/manager.lua` | niedrig |
| I-07 | **Boxenzustände wechseln ohne Ereignis** (nur `RIFF_PIT`-Log und drei Ereignisse an den Enden). HUD, KI, Audio und Rewind lesen `p.state` direkt; ein neuer Zustand (Sprint 8) bricht alle Leser gleichzeitig | `pit/manager.lua:66-68` | mittel (für Sprint 8) |
| I-08 | **Ein werfender Abonnent bricht Sender und Rennen** (`events.emit` ohne `pcall`) und **alle Abonnenten teilen eine Tabelle** | `core/audio/events.lua:7-10` | mittel: neue Abonnenten defensiv schreiben, `data` nicht ändern; Prüfung durch Review |
| I-09 | **Emittierte, aber testlose Ereignisse**: `weather_change` (kein Test in `tests/`; einziger Nutzer `app/devtools_events.lua`), `tyres_fitted` (nur `strategy_races`, `test_audio_pit_events`), `belt_enter`, `zone_enter`, `section_enter`, `groove_gain` (nur Rennläufe `lap_harness`/`zones`) | Tabelle Abschnitt 3 | niedrig; wichtig für S5-11..19 (Wetterwechsel) |
| I-10 | **Zeitaufwändige Tests**: `strategy_races` brauchte in diesem Paket mehr als 400 s (Zeitlimit des Laufs, nicht ausgewertet; T-21). Er läuft im vollen Gate | T-18 | niedrig |

Zusätzlich keine Befunde zu Doppelungen: Es gibt **einen** Bus, **eine** Telemetriedatei (`core/race/telemetry.lua`), **ein** Replay-System (`core/rewind`), **eine** Boxenmaschine (`core/pit/manager.lua`), **ein** HUD-Modell (`ui/hud/model.lua`), **ein** Audio-Modul (`core/audio`), **ein** VFX-Modul (`core/feedback`, `core/environment`). Die drei Namensräume sind keine zweiten Systeme, sondern getrennte Aufgaben (Beobachtung, Highlights, Fahrer-Reaktionen).

## 7. Kleinste sichere Erweiterungspunkte (Empfehlungen, nichts umgesetzt)

1. **Lesender Abonnent je Bus** nach dem Muster `ui/hud/model.lua:37` oder `core/feedback/effects.lua`: `events.on(session.bus,name,fn)` einmal pro Bus binden, `data` nicht ändern, in `racing`-Phase filtern. Für S5-03 und die Prüfpakete (S5-09 Landung, S5-14 Boxenstopp, S5-31..33 Ereignisse).
2. **Telemetrie-Zähler**: neue Zähler in `core/race/telemetry.lua` (Tabelle `counters`, Zeile 11; Zeilenfeld in `M.new`; Export `main/automation.lua:69-70`). Kein neues Telemetriesystem (R-01).
3. **Bereits gesendete, noch ungehörte Ereignisse nutzen** statt neue zu erfinden: `weather_change`, `tyres_fitted`, `zone_enter`, `section_enter`, `belt_enter`, `groove_gain`. Sie sind Beobachtungspunkte für Prüfpakete, ohne Sender zu ändern.
4. **Rennzustand lesen** (`race.phase`, `race.drivers[i]`, `pit[i].state`) statt neue Ereignisse für Start, Ziel und Boxenzustand einzuführen (I-06, I-07). Ein neues Ereignis für `PIT_*` ist Sache von Tactical Pitstop (Sprint 8).
5. **Daten statt Code**: Gewichte und Namen der Highlights in `core/rewind/config.lua`, Parameter in `content/foundation/*.json`.
6. **Beobachtung ohne Codeänderung**: `app/devtools_events.lua` (`M.BUS`, Zeile 8: 18 Namen) schreibt mit `racing.devtools=1` jede Bus-Nachricht als `RR_EV`-Zeile; `RIFF_PIT`-Zeilen und `RIFF_TELEMETRY` (opt-in) sind weitere Quellen. `M.BUS` enthält **nicht** `land`, `drift_*`, `wall_contact`, `zone_enter` und andere; ein Paket, das diese braucht, ergänzt die Liste (Entwicklerwerkzeug, kein Gameplay) nach Rücksprache.

## 8. Prüfungen dieses Paketes

Umgebung: Commit `c69b466c`, Branch `0.2.0-alpha.1`, Defold 1.14.1, Linux/Fedora 44. Reine Quelltext- und Lua-Testläufe, **kein Rennen mit Spieler**: Track, Fahrer/Kart, Reifen, Wetter, Seed, Eingabe nicht zutreffend (die Lua-Tests bringen ihre eigenen festen Seeds und Strecken mit; sie wurden nicht verändert).

| ID | Befehl | Ergebnis |
|---|---|---|
| T-11 | `python3 tools/validation/run_lua.py tests/zones.lua` | **PASS** (24 Assertions; Pads, Gurte, Zonen) |
| T-12 | `tests/hazards.lua` | **PASS** (1450; Fallen, Kollisionen, KI-Ausweichen), 8 s |
| T-13 | `tests/tyre_damage.lua` | **PASS** (24; `tyre_damage` aus `significant_collision`/Landung) |
| T-14 | `tests/tactics_highlights.lua` | **PASS** (31; `pit_stop_done`, `tyre_damage` → Rewind-Arten) |
| T-15 | `tests/hud_model.lua` | **PASS** (192; echte Rennen 74,6 s, Neustart-Sicherheit der Abonnenten), 76 s |
| T-16 | `tests/hud_tactics.lua` | **PASS** (162) |
| T-17 | `tests/racers_view.lua` | **PASS** (Rad-, Lenk-, Drift-Ansicht aus `drift_start`, `wall_contact`) |
| T-18 | `tests/pitstop.lua` | **PASS** (174; Zustandsmaschine) |
| T-19 | `tests/track_features.lua` | **PASS** (38; Respawn, Gimmicks, Landezonen, Groove, KI-Routen) |
| T-20 | `tests/lap_timing.lua` | **Exit 0**, 116 s; das Skript druckt Messwerte statt einer PASS-Zeile (Rundenzeiten 84,12 / 83,50 / 83,68 s, `fin=true`, `boosts=15 jumps=3`); keine Assertion-Zusammenfassung, daher nur „lief ohne Fehler“ |
| T-21 | `tests/strategy_races.lua` mit Zeitlimit 400 s | **NOT COMPLETED**: Zeitlimit erreicht (Exit 124), kein Fehlerbefund; der Test gehört zu den langen Simulationen des vollen Gates; bleibt `NOT TESTED` bis zu einem Lauf mit größerem Limit |
| T-22 | Ereignisnamen, Sender und Empfänger gegen den Quelltext | **PASS**: 34 Bus-Namen mit Fundstellen (Abschnitt 3); Einzelprüfungen der dynamischen Stellen von Hand (Abschnitt 2.3) |
| T-23 | `sha256sum -c protected-paths.sha256`; `git status`; `game.project` | **PASS**: 0 Abweichungen, Baum sauber (außer den neuen Dokumenten), `game.project` unverändert (`e2e0641a…`) |

Nicht gelaufen: voller `./tools/validate`, `./tools/defold build/smoke`, die Schutztests `ai_race`, `rivalry` u. a. (in S5-01 einzeln gelaufen, hier nicht wiederholt, da nichts am Code geändert ist), jeder Spieler- oder Eingabelauf.

Szenario 3 des Pakets („Review: keine parallelen Systeme geplant“): **PASS** durch Abschnitt 6 (letzter Absatz) und Abschnitt 7: Alle Empfehlungen erweitern vorhandene Dateien (`telemetry.lua`, `events.on` am bestehenden Bus, `rewind/config.lua`); kein neues HUD-, Audio-, VFX-, Replay-, Telemetrie- oder Boxensystem ist vorgesehen.
