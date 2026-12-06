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

## 9. S5-05: Beschleunigung und Bremsen (Messung, Befund, Entscheidung)

Stand: 2026-12-01, Ausgangs-Commit `12ac83b6`, `game.project` unverändert. **Zuerst nur Messung (Abschnitte 9.1 bis 9.5, Zustand vor den Änderungen); danach auf Wunsch des Inhabers drei Änderungen am Controller (Abschnitt 9.6).** Messwerkzeug: [`tools/validation/longitudinal_probe.lua`](../../../tools/validation/longitudinal_probe.lua) (reines Lua, fester 60-Hz-Schritt wie `fixed_update_frequency = 60`, keine Zufallszahlen, zwei Läufe byte-gleich; alle zwölf Karts liefern dieselben Zahlen, `md5` gleich). Rohdaten: [`baseline/S5-05-longitudinal-probe-before.txt`](baseline/S5-05-longitudinal-probe-before.txt) (vor den Änderungen), [`baseline/S5-05-longitudinal-probe-after.txt`](baseline/S5-05-longitudinal-probe-after.txt) (danach), Rennen [`S5-05-race731-before.txt`](baseline/S5-05-race731-before.txt), [`S5-05-race731-new.txt`](baseline/S5-05-race731-new.txt) und die Probe der Bremsvariante B-1 [`S5-05-race731-b1-variant-NOT-APPLIED.txt`](baseline/S5-05-race731-b1-variant-NOT-APPLIED.txt), Mehrfach-Seeds [`S5-05-ab-multiseed-3laps.txt`](baseline/S5-05-ab-multiseed-3laps.txt), Pedale im Rennen [`S5-05-pedals-race731.txt`](baseline/S5-05-pedals-race731.txt).

### 9.1 Ist-Zustand (belegt am Quelltext)

| Gegenstand | Fundstelle | Verhalten |
|---|---|---|
| Gas | `game/core/kart/controller.lua` (`M.step`) | `forward += acceleration * traction_scale * (1 - acceleration_falloff * v / maximum_speed) * throttle * dt`; linear im Pedalwert, kein Anlauf, keine Glättung |
| Bremse | `controller.lua` | `forward = max(-reverse_speed, forward - braking_force * brake_scale * brake * dt)`; **die Bremse schiebt nach dem Stopp in den Rückwärtsgang** (bis 7 m/s) |
| Rollen | `controller.lua` | Schleppverzögerung `coast_drag` nur, wenn weder Gas noch Bremse anliegen |
| Gas und Bremse zugleich | `controller.lua` | beide wirken; die Bremse (26 m/s²) überwiegt das Gas (17 m/s², am Limit 13,3) |
| Obergrenze | `controller.lua` | `maximum_speed * speed_multiplier * speed_scale`, Abseits ×0,62, mit Boost bis `maximum_boost_speed` 38; harte Begrenzung |
| Über der Obergrenze | `controller.lua` (`if forward > maximum`) | Abbremsen mit `braking_force` (26 m/s²) zusätzlich zur Bremse (siehe 9.3, Befund B-1) |
| Wetter und Reifen | `core/weather/gameplay.lua`, `core/weather/puddles.lua`, `core/pit/tyres.lua`, `game/main/runtime.lua` | `brake_scale` (nasse Straße 0,85: 0,90; Regen 1,0: 0,88), `traction_scale` (0,96 bis 0,97 nass; Reifen 0,81 bei Zustand 0,3, 0,71 bei 0) und `speed_scale` (0,88 bis 0,81); **der Reifen setzt keinen `brake_scale`** |
| Schrittweite | `game/main/bootstrap.script` (`fixed_update`), `game.project` | fester 60-Hz-Schritt: das Fahrverhalten hängt nicht von der Bildrate ab (zwei Engine-Rennen mit verschiedener Bildzeit gaben gleiche Zielzeiten auf 0,01 s, S5-03 T-27) |
| Eingabeweg | `game/core/kart/input.lua`, `input_preferences.lua`, `core/input/devices.lua` | Gas und Bremse linear, Totzone einstellbar (Standard 0) und auf vollen Hub zurückgerechnet; der Pedalwert gelangt unverändert in den Controller (Test `input_devices`: 0,35 → 0,35); Latenz: der Zustand wird im festen Schritt gelesen, höchstens ein Schritt (16,7 ms) |
| Spieler und KI | beide gehen durch `controller.step` | gleiche Physik; die KI entscheidet nur über Gas, Bremse, Lenkung |

### 9.2 Gemessene Werte (Startkart und alle zwölf Karts gleich)

**Beschleunigung** (Vollgas, 1 s lang aus gleichmäßiger Geschwindigkeit; die Zahlen folgen der Formel):

| Start m/s | Zuwachs in 1 s | Beschleunigung erster / letzter Schritt m/s² | Formel am Start |
|---:|---:|---|---:|
| 0 | 15,81 | 17,00 / 14,67 | 17,00 |
| 5 | 15,11 | 16,25 / 14,03 | 16,25 |
| 10 | 14,42 | 15,50 / 13,38 | 15,50 |
| 15 | bis Grenze 25,00 | 14,76 / 0 | 14,76 |
| 20 | bis Grenze 25,00 | 14,01 / 0 | 14,01 |

Analoges Gas: 0,25 / 0,5 / 0,75 / 1,0 gibt exakt 0,25 / 0,5 / 0,75 / 1,0 der Vollgas-Beschleunigung. **Die Beschleunigung fällt gleichmäßig von 17,0 auf 13,3 m/s² und endet an der Obergrenze mit einer harten Kante** (13,3 m/s² im letzten Schritt, danach 0; 95 % der Höchstgeschwindigkeit nach 1,57 s, 25,0 m/s nach 1,67 s).

**Bremsen** (Weg bis zum Stillstand, volle Bremse; halbe Bremse = genau doppelter Weg, also linear im Pedal):

| Fall | von 15 m/s | von 25 m/s | Bremswert (`brake_scale`) |
|---|---|---|---:|
| trocken | 0,58 s / 4,2 m | 0,97 s / 11,8 m | 1,000 |
| nass 0,85 | 0,65 s / 4,7 m | 1,07 s / 13,1 m | 0,901 |
| Regen 1,0 | 0,67 s / 4,8 m | 1,10 s / 13,4 m | 0,880 |
| trocken, Reifen 0,3 | 0,58 s / 4,2 m | 0,92 s / **10,6 m** | 1,000 |
| trocken, Reifen 0,0 | 0,58 s / 4,2 m | 0,88 s / **9,9 m** | 1,000 |
| Regen 1,0, Reifen 0,3 (Nassreifen) | 0,67 s / 4,8 m | 1,02 s / 11,7 m | 0,880 |

Mit halber Bremse: trocken von 25 m/s 1,92 s / 23,8 m, nass 2,13 s / 26,5 m.

**Pedalwechsel** (Schritt der Geschwindigkeit im Wechsel höchstens `Kraft × dt` = 0,433 m/s): Gas→Bremse 0,433, Bremse→Gas 0,433, Wechsel alle 0,1 s 0,433; **kein Sprung der Geschwindigkeit**, nur die Beschleunigung springt (sie ist die Eingabe). Beide Pedale voll aus 20 m/s: Geschwindigkeit sinkt, geht nach etwa 3 s auf −7 m/s (Rückwärts); aus dem Stand mit beiden Pedalen: ebenfalls −7 m/s. Gas voll mit halber Bremse: Geschwindigkeit steigt weiter (22,4 m/s nach 3 s), Bremse 13 m/s² gegen Gas 14 m/s². Gas loslassen bei 25 m/s: Auslaufen mit 1,5 m/s² (22,0 m/s nach 2 s).

**Landung:** In der Luft wirken Gas und Bremse mit voller Stärke wie am Boden; im Landeschritt ändert die Landung die Geschwindigkeit nicht (Gas: +0,2357 m/s je Schritt vor, im und nach dem Landeschritt, erwartet 0,2335; Bremse −0,4333 gleich; Rollen −0,0250 gleich). **Kein Beschleunigungsloch.** Nach einem Rampensprung bei Vollgas liegt die Beschleunigung im Fenster um die Landung zwischen 0 (Obergrenze) und 13,4 m/s².

**Wandkontakt** (`controller.contact`, Rest 0,9): streifend (15°) 20 → 17,4 m/s, schräg (45°) 20 → 12,7 m/s, frontal 20 → 0; mit Gas danach sofort die volle Beschleunigung (14,5 bis 17,0 m/s² im ersten Schritt), kein Loch.

**Grenzen als Zahlen:** `maximum_speed` 25,0, `speed_multiplier` 1,000 (Welt Metal), Abseits 15,5, Boost-Grenze 38, Rückwärts 7, Boost: Spitze 33,0 m/s nach 1 s. Höchstgeschwindigkeit nach 40 s: trocken 25,0, nass 25,0, Reifen 0,3: 22,0, Reifen 0,0: 20,3 m/s. Zeit bis 95 % der trockenen Höchstgeschwindigkeit: trocken 1,57 s, nass 1,63 s, Regen 1,63 s, abgenutzte Reifen nie.

### 9.3 Befunde

| ID | Befund | Beleg | Entscheidung |
|---|---|---|---|
| B-1 | **Oberhalb der eigenen Obergrenze wirkt die Bremse doppelt.** Die Zeile `if forward > maximum then forward = max(maximum, min(forward, previous_forward) - braking_force*dt)` zieht von der bereits gebremsten Geschwindigkeit noch einmal `braking_force*dt` ab. Folge: 52 statt 26 m/s², solange der Kart über seiner Obergrenze liegt (nach einem Boost, auf dem Grünstreifen, mit abgefahrenen Reifen aus Höchstgeschwindigkeit, bei der Boxenlane-Geschwindigkeit). Beispiele (`L-06`): nach Boost aus 33 m/s Bremsweg 16,3 m statt 20,7 m; abseits aus 25 m/s 8,1 m statt 11,8 m; **Reifen 0,0 bremst aus 25 m/s kürzer (9,9 m) als neue Reifen (11,8 m)**. Ohne Bremse (Auslaufen) ist der Unterschied klein (0,02 s) | `baseline/S5-05-longitudinal-probe-before.txt` (L-02 `tyre_effect`, L-06) | **nicht geändert**, siehe 9.4 |
| B-2 | Bremse überwiegt Gas und schiebt nach dem Stopp rückwärts; mit beiden Pedalen aus dem Stand fährt der Kart rückwärts, obwohl Gas anliegt | L-03 | **geändert auf Wunsch des Inhabers (9.6, Änderung 1)**: mit beiden Pedalen hält die Bremse, rückwärts fährt nur die Bremse allein |
| B-3 | Die Reifen verändern den Bremsweg nicht über `brake_scale`; ein Reifenverschleiß verlängert den Bremsweg nicht (außer dem Effekt aus B-1 in die falsche Richtung) | L-02, `tyres.lua` | **geändert auf Wunsch des Inhabers (9.6, Änderung 2)**: abgefahrene Reifen bremsen später |
| B-4 | Harte Kante an der Obergrenze: die Beschleunigung fällt von 13,3 über 7,0 auf 0 in zwei Schritten | L-01 `top_edge` | **geändert auf Wunsch des Inhabers (9.6, Änderung 3)**: weiches Auslaufen auf die Grenze |
| B-5 | Gas und Bremse gleichzeitig haben keinen Sonderfall (`stuck` wird dadurch nicht ausgelöst, weil der Kart rückwärts mit 7 m/s fährt) | L-03 `both_pedals_stuck_timer` | kein Defekt |

### 9.4 Warum B-1 nicht geändert wurde (Messung, A/B im Rennen)

Die kleinste mögliche Änderung wäre ein Ausdruck: `math.min(forward, previous_forward - t.braking_force*dt)` statt `math.min(forward, previous_forward) - t.braking_force*dt`. Sie wurde **nur vorübergehend** auf den Quelltext angewendet (Probe `L-06`, im Skript aus dem Quelltext geladen) und einmal in der Engine im 12-Fahrer-Rennen gefahren (Iron Chorus, Headliner, 1 Runde, Seed 731, `./tools/defold foundation-smoke --difficulties headliner --laps 1`), danach `git checkout` der Datei (Baum wieder sauber). Der Ist-Stand gibt dasselbe Ergebnis wie S5-03/S5-04 (Mika 73,53 s, Zielzeiten 73,53 bis 81,35 s).

| Fahrer | Ist-Zeit s | Variante s | Differenz s | Platz Ist → Variante |
|---|---:|---:|---:|---|
| 1 mika_blaze | 73,530 | 75,849 | +2,319 | 1 → 1 |
| 2 nia_solara | 78,701 | 78,809 | +0,108 | 6 → 8 |
| 3 kira_pulse | 77,166 | 78,077 | +0,911 | 4 → 7 |
| 4 imani_reed | 81,347 | 80,366 | −0,981 | 12 → 11 |
| 5 luca_moretti | 77,018 | 76,914 | −0,104 | 3 → 4 |
| 6 jax_monroe | 78,882 | 76,627 | −2,255 | 7 → 3 |
| 7 rhythm_kaur | 80,808 | 81,210 | +0,402 | 9 → 12 |
| 8 valen_koa | 76,843 | 77,121 | +0,278 | 2 → 5 |
| 9 leo_cruz | 79,902 | 78,070 | −1,832 | 8 → 6 |
| 10 sage_chen | 78,559 | 75,861 | −2,698 | 5 → 2 |
| 11 zoe_volt | 81,084 | 80,252 | −0,832 | 11 → 10 |
| 12 tex_rivers | 81,010 | 79,795 | −1,215 | 10 → 9 |

**Die Ein-Zeilen-Änderung verschiebt das ganze Rennen** (Zeiten bis ±2,7 s, Reihenfolge, Zahl der Verteidigungen 3 → 0, Überholungen, Zweikampfzeiten). Die KI bremst und fährt auf diese Physik abgestimmt; ein Eingriff in die gemeinsame Bremsphysik ändert damit das Verhalten der geschützten KI, ihrer Zweikämpfe und Ergebnisse. Das ist ein **Schutzbereichs-Verstoß** gemäß den Sprint-Regeln (nur Regressionstests am Schutzbereich, Änderungen nur nach belegtem Defekt und Freigabe). Außerdem: Der Befund betrifft enge Fälle (über der Obergrenze), und das Paket verlangt keine „künstliche Gegner- oder Spielerbremse“. **Entscheidung: B-1 nicht ändern, an den Inhaber (O-20).** Die drei vom Inhaber gewünschten Änderungen aus 9.6 haben B-1 bewusst nicht berührt. Wenn der Inhaber die Korrektur will, braucht sie danach den vollen Schutzlauf (`ai_race`, `rivalry`, `competitive_ai`, `ai_calibration`, `race_polish` und das 12-Fahrer-Rennen mit mehreren Seeds).

### 9.5 Einordnung der Abnahmekriterien

| Kriterium | Ergebnis |
|---|---|
| Messbare, konsistente Reaktion auf Gas und Bremse | **erfüllt** auf Reglerebene: lineare Pedale, formelgleiche Beschleunigung, frame-rate-unabhängig (fester Schritt), alle zwölf Karts gleich; ausgenommen B-1 |
| Keine unbegründeten Beschleunigungs- oder Bremsaussetzer | **erfüllt**: kein Loch beim Pedalwechsel, in der Luft, bei der Landung und nach Wandkontakt; B-1 ist kein Aussetzer, sondern eine Verdopplung unter bestimmten Bedingungen |
| Vergleichsdaten und minimaler Diff | Vergleichsdaten ja (9.2, 9.4, 9.6); Diff für die drei Wünsche des Inhabers in 9.6; B-1 unverändert, weil die Ein-Zeilen-Korrektur das Rennen verschiebt |

### 9.6 Umgesetzt auf Wunsch des Inhabers: vier Änderungen am Controller

Beobachtungen B-2, B-3 und B-4 sollten angegangen werden, und ein frischer Satz sollte spürbar besser bremsen (Rückmeldung des Inhabers: „ein frischer Satz ändert nichts, sollte schon besser werden“). Jede Änderung ist klein, datengetrieben und einzeln zurücknehmbar. **Sie berühren die gemeinsame Physik, die auch die KI fährt**; keine KI-Datei ist geändert, die Schutztests der KI liefen als Regression.

**Änderung 1: Gas und Bremse zugleich** (`game/core/kart/controller.lua`). Mit beiden Pedalen verzögert die Bremse den Kart gegen seine Bewegungsrichtung bis zum Stillstand und schiebt ihn nicht in den Rückwärtsgang; die Bremse allein bleibt unverändert (Rückwärts bis 7 m/s, die Wiederherstellung der KI nutzt das). Vorher −7 m/s aus dem Stand mit beiden Pedalen, jetzt 0 (`L-03`). In einem 12-Fahrer-Rennen (Seed 731, 6168 Messpunkte) trat „beide Pedale“ nie auf, und `ai/speed.lua` setzt Gas und Bremse ausschließlich exklusiv: der Eingriff verändert kein KI-Rennen.

**Änderung 2: Reifen bremsen besser frisch und schlechter verschlissen** (`core/pit/tyres.lua` `pace` liefert einen dritten Wert und `freshness`, `game/main/runtime.lua` schreibt ihn in das neue Feld `kart.tyre_brake`, das der Controller mit `brake_scale` des Wetters multipliziert; Daten `pitstop.json` `tyres.fresh_brake` 0,06 und `tyres.pace_brake` 0,5, geprüft in `tools/validation/foundation.py`, `pitstop.lua` neu erzeugt). Formel: `(1 + fresh_brake × Frische) × (1 − pace_brake × Pace-Verlust)`. Die Frische ist 1 bei einem neuen Satz und fällt linear auf 0 beim ersten Knickpunkt der Grip-Kurve (Zustand 0,7); der Pace-Verlust ist derselbe wie bei Traktion und Höchstgeschwindigkeit (begrenzt durch `pace_loss_cap` 0,34), der Bremsverlust also höchstens 17 %. **Ein neuer Satz bremst 6 % stärker, ein abgefahrener bis zu 17 % schwächer.** Das Wetter-Feld `brake_scale` bleibt dadurch rein vom Wetter bestimmt (die Prüfungen „trockene Straße lässt den Kart in Ruhe“ gelten weiter). `fresh_brake` und `pace_brake` auf 0 setzen den alten Zustand wieder her. Bremsweg ohne Reifenmodell aus 20 / 25 m/s: 7,53 / 11,81 m; Satz 1,0: 7,09 / 11,13 m (−6 %); 0,85: 7,30 / 11,46 m; 0,7: unverändert; 0,5: 7,93 m (+5 %); 0,3: 8,48 m (+13 %); 0,0: 9,10 m (+21 %, aus 20 m/s). Aus 25 m/s über der niedrigeren Obergrenze eines abgefahrenen Satzes verdeckt B-1 den Verlust (11,79 / 11,62 m). Spieler und KI gleich; die KI kennt den Bonus und Verlust nicht und bremst nach ihrer Regel wie bei Regen.

**Änderung 3: weiches Auslaufen an der Höchstgeschwindigkeit** (`controller.lua`, `tuning.lua` `top_speed_taper` = 1,2 m/s). Die letzten 1,2 m/s unterhalb der **jeweiligen** Obergrenze (Höchstgeschwindigkeit, Straßenzustand, Gras, Reifen, Boost) nehmen einen schrumpfenden Anteil der Beschleunigung, auch der Boost-Beschleunigung. Die größte Stufe der Beschleunigung in einem Schritt sinkt von 7,0 m/s² (13,3 → 7,0 → 0) auf unter 2,5 m/s²; 0 stellt die alte harte Kante wieder her. Start und Mitte bleiben bit-gleich (`gameplay_baseline`: 0 → 10/15/20 m/s in 0,62/0,95/1,30 s, 95 % der Höchstgeschwindigkeit nach 1,57 s, 105,3 m in 5 s, 230,3 m in 10 s). Die Grenze wird asymptotisch erreicht (25,00 m/s nach etwa 2,7 s statt 1,67 s) und nie überschritten.

**Änderung 4: Gas und Bremse in der Telemetrie** (`devcap.lua`, siehe `07-telemetry.md` 14.1).

**Messung vorher / nachher.**

| Szene | vorher | nachher |
|---|---|---|
| Beide Pedale aus dem Stand, 3 s | −7,0 m/s (rückwärts) | 0,0 m/s |
| Beide Pedale aus 20 m/s | −7,0 m/s nach 3 s | Stillstand nach etwa 2 s |
| Beschleunigung, größte Stufe in einem Schritt | 7,0 m/s² | unter 2,5 m/s² |
| Zeit bis 95 % der Höchstgeschwindigkeit | 1,57 s | 1,57 s |
| Bremsweg 20 m/s, neuer Satz | 7,53 m | 7,09 m (−6 %) |
| Bremsweg 20 m/s, Zustand 0,3 / 0,0 | 7,53 m | 8,48 / 9,10 m |
| Wandkontakt, danach Gas | volle Beschleunigung | volle Beschleunigung |

**Rennen (Regression, Wirkung auf die KI).**
- **12 Fahrer, Seed 731, 1 Runde** (Engine): mittlere Zielzeit 78,737 → 78,719 s (−0,02 %), aber Zeiten je Fahrer −5,0 bis +4,0 s und Plätze neu gemischt. Schon die kleinste Änderung der Physik mischt dieses Rennen neu (die Probe von B-1 tat das ebenfalls); ein einzelnes Rennen sagt nichts über eine Richtung.
- **12 analytische 3-Runden-Rennen** (2 Strecken × 6 Seeds, `S5-05-ab-multiseed-3laps.txt`, Endstand): mittlere Rundenzeit 73,44 → 73,79 s (**+0,5 %**, gepaarte Differenz +0,35 ± 0,20 s, 7 von 12 Rennen langsamer); Überholungen 8,0 → 7,6; Verteidigungen 13,2 → 10,7; Führungswechsel 4,9 → 3,7; Kartkontakte 9,7 → 10,4; Zwischenfälle 5,2 → 5,8; Fehler 32,6 → 34,3; Sprünge 17,4 → 17,9; Abkürzungen 31,7 → 33,0. **Die Kennzahlen liegen innerhalb von ein bis zwei Standardfehlern, aber die Verteidigungen (−19 %) und Führungswechsel (−25 %) deuten auf etwas weniger Zweikämpfe hin; ein belegter Effekt ist es nicht, ausgeschlossen aber auch nicht** (n = 12). Kein Rennen blieb unbeendet.
- **Schutztests der KI** (13: `ai_calibration`, `ai_perf`, `ai_race`, `ai_random`, `competitive_ai`, `pace_lab`, `race_pace_report`, `reactions_isolation`, `reactions`, `revenge`, `rivalry`, `weather_ai`, `weather_puddle_ai`): **alle bestehen**; Ausgaben mit Prüfzeilen gleich zum alten Stand. `competitive_report` ist ein Bericht ohne Ende, kein Test, abgebrochen.
- **Strategierennen** (`strategy_races.lua all`, sieben Szenarien, ein Seed je Szenario): alle Regeln halten; Boxenbesuche 0/0/5/11/18/12/4 → 0/0/0/12/16/11/1 (gesamt 50 → 40), Schadensereignisse 117 → 116. Mit einem Seed ist nicht zu trennen, ob die Verschiebung Zufall oder Wirkung ist (O-26, Mehr-Seed-Prüfung `NOT TESTED`).

**Rote Audio-Tests und ihre Behebung (O-25).** Mit den Änderungen 2 und 3 kippten zwei Sprint-4-Tests, die **einzelne** abgetastete KI-Rennspuren auf knappe Zählwerte prüfen: `tests/audio_slide.lua` (Cathedral: 0 statt mindestens 1 Drift-Druckvorgang in 45 s; im alten Stand 2; Summe über fünf Strecken 32 → 22; Bisect: die weiche Kante) und `tests/audio_air.lua` (Stopp-Pegel 0,0111 gegen 0,011; Fahrer 1 mit 2 statt mindestens 5 Sprüngen; kein hörbarer Rivalenton auf Cathedral). In den 12 Rennen oben sind Sprünge und Abkürzungen der KI unverändert, die Zählwerte schwanken von Spur zu Spur. Auf Anweisung des Inhabers („entscheide du“) wurden die knappen Einzelspur-Schwellen **minimal robust gemacht** (nicht die Prüfabsicht): Drift auf mindestens drei von fünf Strecken (statt auf jeder), Summe von Sprüngen und Landungen über beide Strecken mindestens 5 (statt je Strecke), mindestens ein gehörter Rivalenton auf einer der beiden Strecken, Stopp-Pegel der echten Runden 0,015 (etwa −36 dB; der deterministische Teil behält 0,011). Beide geänderten Prüfungen bestehen auf dem neuen **und** auf dem alten Stand. Weitere Prüfungen, die Fahrerzählwerte einer Spur schwellen, kann es im vollen Gate (`./tools/validate` ohne `--quick`) geben; das volle Gate lief nicht (`NOT TESTED`).

**Kosten gegenüber dem Stand vorher:** Rundenzeit der KI +0,5 % (0,35 s je Runde), möglicherweise weniger Zweikämpfe (nicht belegt), zwei geänderte Sprint-4-Tests.

## 10. S5-06: Lenkung und Controller-Latenz (Messung, Befund, Entscheidung)

Stand: 2026-12-02, Start-Commit `6a98dbe7`. Werkzeuge: `tools/validation/steering_probe.lua` (Messung, Ausgabe `baseline/S5-06-steering-probe-before.txt` (vor dem Totbereich, O-27) und `baseline/S5-06-steering-probe-after.txt` (danach)), `tools/validation/steering_demand.lua` (Lenkbedarf der Strecken, `baseline/S5-06-track-steer-demand.txt`), `tests/steering_feel.lua` (175 Assertions, Lua 5.4 und LuaJIT, in `lua_modules.py` CORE). Alle Szenen ohne Zufall, 60 Hz, ebener Boden, derselbe Controller wie im Rennen (`game/core/kart/controller.lua`), die Eingaben durch das echte `game/core/kart/input.lua` und `input_preferences.lua`.

### 10.1 Ist-Zustand (belegt am Quelltext)

Der Weg einer Lenkung: `on_input` (`game/main/bootstrap.script`) → `input.event` setzt den Zustand sofort → `fixed_update` (60 Hz, `game.project` `fixed_update_frequency = 60`) → `input.read` (`game/core/kart/input.lua:52`, bei zugeordneten Geräten `input_preferences.read`) → `runtime.step` → `controller.step` (`controller.lua:99-112`). Es gibt **keinen** Filter, keine Rampe, keine Selbstzentrierung und keine Lenkhilfe auf dem Weg:

* `yaw_rate = input.steer × steering_strength (2,25) × Kurve (0,85 bei Stillstand bis 0,62 bei Höchstgeschwindigkeit) × min(1, |v|/3)`, danach `k.yaw_scale` (Zonen, Wetter, beschädigter Satz), die Bodenhaftungsgrenze `k.lat_limit` (nur nasse/verschneite Straße), `k.yaw_kick` (Aquaplaning, eine Störung, keine Lenkung) und in der Luft `air_steering` (0,38). Die Gierung wird im selben Schritt angewandt (`controller.lua:112`).
* Die **Fahrtrichtung** folgt der Nase über die Haftung (`align = 1 - exp(-grip dt)`, `lateral_grip` 12 1/s): Zeitkonstante 83 ms.
* Analog (Pad): `pad_left - pad_right` (nur die x-Achse; `pad_up/pad_down` sind in `game/main/controls.input_binding` nicht gelegt, die Engine-Totzone `gamepad_deadzone = 0.0` und `game/main/gamepads.gamepads` `dead_zone: 0.0`) → Totbereich `controls.steering_deadzone` (Voreinstellung 0,2, 0 bis 0,4) → Kurve `controls.response` (LINEAR Potenz 1, SMOOTH 1,6, QUICK 0,7) → `controls.sensitivity` (0,5 bis 1,5, begrenzt auf ±1) (`input_preferences.lua:56-66`). **Der Totbereich wurde nicht auf den Restweg umgerechnet** (anders als bei Gas und Bremse, die `M.axis(..., rescale)` nutzen); so war der Stand bei der Messung, geändert in 10.7.
* Digital (Tastatur, D-Pad-Menüachsen): ein Tastendruck ist Vollausschlag im selben Lesevorgang; beide Tasten heben sich auf.
* Pit und Respawn: `runtime.lua:194` setzt die Steuerung eines gehaltenen Kart (`kart.pit_halt`: `PIT_STOPPED`, `PIT_SERVICING`) auf `idle`, sonst fährt der Spieler die Boxengasse selbst (die Gasse begrenzt nur das Tempo über `kart.pit_pace` → `speed_scale`). Kein Modul der Box, des Respawns oder der Reifen schreibt die Gierung eines Kart; nur `controller.step` und `controller.reset` tun es (geprüft im Test).
* Die zwölf Karts lenken **gleich** (`steering_*` stammt aus `tuning.lua`, die Probe ergibt für alle zwölf dieselben Zahlen bis auf den Kartnamen).

### 10.2 Gemessene Werte (`baseline/S5-06-steering-probe-before.txt` (vor dem Totbereich, O-27) und `baseline/S5-06-steering-probe-after.txt` (danach))

| Szene | Messwert |
|---|---|
| ST-01 Stufenantwort (Tempo 4/8/12/18/24 m/s, Stick 0,25/0,5/1) | Gierrate im **ersten** Schritt = stationäre (Anteil 0,999 bis 1,002): keine Verzögerung, keine Glättung. Die **Bahn** (Fahrtrichtung) holt in 0,10 bis 0,12 s auf 90 % der Nasendrehung auf (Haftung) |
| ST-02 stationär, Vollausschlag | Gierrate 1,83 rad/s bei 4 m/s bis 1,41 rad/s bei 24 m/s; Radius 2,3 m / 4,7 m / 7,2 m / 11,7 m / 17,0 m bei 4 / 8 / 12 / 18 / 24 m/s; Querbeschleunigung bis 34 m/s²; Gierrate genau Stick × Formel (Abweichung < 0,3 %); Stillstand: 0° |
| ST-03 Wechsel links/rechts bei 20 m/s | Gierrate wechselt im **ersten** Schritt, Bahnrate im dritten; seitliche Geschwindigkeit 1,24 → 1,25 → 1,24 m/s (kein Überschwingen) |
| ST-03 Loslassen bei 20 m/s | Gierrate im ersten Schritt 0, Nase bleibt, Querrutschen unter 0,1 m/s nach 0,117 s, Bahn dreht noch 3,5° nach; Geschwindigkeit nach 3 s Vollausschlag 20,03 → 20,01 m/s |
| ST-04 Stick → Lenkwert (LINEAR, Totbereich 0,2), **vor** 10.7 | 0,20 → 0, **0,21 → 0,21**, 0,5 → 0,5, 1,0 → 1,0. SMOOTH: 0,21 → 0,082, 0,5 → 0,330. QUICK: 0,21 → **0,335**, 0,5 → 0,616. Totbereich 0,4: kleinster Lenkwert 0,40 (LINEAR) |
| ST-05 Kette | Ereignis, Lesen und Schritt im selben Zeitschritt: 0 Schritte Verzug, 1,52° im ersten Schritt bei 15 m/s; Taste: Vollausschlag im ersten Lesen, Loslassen null im ersten Lesen |
| ST-06 Grenzen | Luft: 0,379 der Bodenlenkung (Datenwert `air_steering` 0,38); nach 0,5 s Luft Nase 16,4°, Bahn 12,8°; Respawn: Stick gehalten, Stillstand: keine Drehung |

**Verzug:** Vom Eingabeereignis bis zur Nasendrehung gibt es im Spiel **keinen** Verzug (Defold ruft nach der Eingabephase `fixed_update` auf, [Lebenszyklus](https://defold.com/manuals/application-lifecycle/): „Input“ vor „Update“ mit `fixed_update` 0..N-mal je Frame). Höchstens ein fester Schritt (16,7 ms, im Mittel 8,3 ms) liegt zwischen einem Ereignis und seiner Wirkung, wenn in diesem Frame kein `fixed_update` fällt; das ist die Folge der festen Taktung und kein Filter. Die Zeit bis zum Bild (Anzeige, Treiber, Stick-Abtastung des Geräts): **NOT MEASURED** (kein Messaufbau mit Kamera oder Hardware im Repository).

### 10.3 Einordnung der Abnahmekriterien

* **Direktes und reproduzierbares Lenkverhalten:** bereits erfüllt für die Steuerung selbst (Zahlen oben, byte-gleiche Ausgabe, 175 Assertions; Gierung eines Menschen im Rennen gleicht dem nackten Controller auf das letzte Bit, `tests/steering_feel.lua` Abschnitt 5). Eine Einschränkung beim Pad (B-S1) ist auf Wunsch des Inhabers behoben, siehe 10.7.
* **Keine neu eingeführte Input-Latenz:** erfüllt, es wurde nichts am Eingangsweg geändert (kein Spielcode geändert); die Messung zeigt 0 Schritte Verzug.
* **Keine unsichtbare Kurskorrektur gegen den Spielerinput:** erfüllt. `track_guidance` blendet nur den nächsten Kontrollpunkt und die Route im HUD ein (`game/ui/hud/present.lua:124`, `triggers.lua:41`) und lenkt nicht; die zweite Fahrhilfe `auto_recovery` hat in `runtime.lua:289` nur das Rücksetzen nach Festfahren (eine Versetzung, kein Lenken); Pit, Respawn und Reifen schreiben die Gierung nicht.

### 10.4 Befunde

| Nr. | Befund | Beleg | Entscheidung |
|---|---|---|---|
| B-S1 | **Kein feines Lenken unterhalb des Totbereichs, Sprung an seiner Kante** (Pad). Der Totbereich wird nicht umgerechnet: ab Stickwert 0,2025 steuert das Pad sofort 0,20 (LINEAR), 0,335 (QUICK, Potenz 0,7) oder 0,08 (SMOOTH); bei Totbereich 0,4 (Maximum) ist der kleinste Lenkwert 0,40. Eine Linie mit Lenkbedarf unter 0,2 muss durch Pendeln um den Totbereich gehalten werden. Lenkbedarf je Strecke bei 80 % der Höchstgeschwindigkeit (Schätzung aus dem Knotenzug, `steering_demand.lua`): 7,0 % (Iron Chorus), 28,9 % (Razorline Riot), 23,7 % (Cathedral of Ash), 19,1 % (Machine Reign), 36,7 % (Frostfire Run) der Streckenlänge brauchen einen Lenkwert zwischen 0,01 und 0,2 | `input_preferences.lua:56-66`, ST-04, `baseline/S5-06-track-steer-demand.txt` | **Geändert auf Wunsch des Inhabers (O-27)**, siehe 10.7 |
| B-S2 | Tastatur und D-Pad lenken digital: Vollausschlag ab dem ersten Lesen (bei 24 m/s 34 m/s² Querbeschleunigung) | ST-05; die Einstellungstexte sagen es („keyboard and D-pad steering stay unchanged“) | **Nicht geändert** (eine Rampe wäre eine neue Verzögerung, der Auftrag verbietet das) |
| B-S3 | In der Luft bleibt die Lenkung mit 38 % wirksam (Nase 16°, Bahn 13° in 0,5 s Vollausschlag) | ST-06, `tuning.lua` `air_steering` | **Bereits erfüllt:** ein dokumentierter Datenwert, kein unbeabsichtigter Zustand; nicht geändert |
| B-S4 | Der Lenkwert war nicht in der Telemetrie (`steering_value` NOT MEASURED seit S5-03) | `07-telemetry.md` | **Behoben:** neue CAP-Spalte `steer` (siehe 10.5) |

### 10.5 Durchgeführte Änderung 1 (nur Telemetrie, kein Spielverhalten)

`game/main/devcap.lua`: die CAP-Zeile endet jetzt mit `round(k.visual_steer or 0,2)` (der Wert, den der Kart bekam; `runtime.lua:212`; + = links). `tools/validation/telemetry_export.py`: Spalte `steer` (21 Spalten), `steering_value` MEASURED; Logs von Builds vor S5-06 (18 oder 20 Spalten) bleiben lesbar und melden `NOT MEASURED`. Rein additiv und nur mit `racing.cap_log=1` aktiv. 10-Hz-Takt: die Spalte liefert die Kennlinie (Lenkwert zu Gierrate im Rennen), keine Verzugsmessung auf Schrittebene.

### 10.6 Nicht gemessen oder nicht geprüft

* Photon-Latenz (Gerät bis Bild) und die Abtastung echter Sticks: **NOT MEASURED**; Pad-Hardware (nur das virtuelle uinput-Pad der Sprint-2-Probes): **NOT TESTED**.
* Szenen mit dem Spieler in der Engine (feste Kurse mit Stickprofil): **NOT TESTED**; die Spalte `steer` macht sie später möglich.
* Pit-Eingang mit gehaltenem Stick in der Engine: **NOT TESTED** als eigene Szene; geprüft sind die Quelle (Abschnitt 10.1) und der Kopplungstest (Mensch im Rennen = nackter Controller).

### 10.7 Änderung 2 auf Wunsch des Inhabers: Totbereich der Lenkung wird umgerechnet (O-27)

Auf die Frage, ob B-S1 behoben werden kann, hat der Inhaber die Umsetzung verlangt (damit gilt die Sprint-2-Abstimmung als erteilt; Gas und Bremse rechnen den Totbereich schon so um).

**Änderung** (`game/core/kart/input_preferences.lua`, `M.read`, eine Zeile): außerhalb des Totbereichs gilt `x = sign(x) × (|x| - dz) / (1 - dz)`, danach unverändert Kurve (LINEAR/SMOOTH/QUICK) und Empfindlichkeit. Der Totbereich selbst (0 bis 0,4, Voreinstellung 0,2), die Kurven und die Grenzen bleiben. Tastatur, D-Pad-Menüachsen und der ungemappte Zweig (`state.mapped` falsch) sind unberührt. Nur ein zugeordnetes Pad ist betroffen.

| Stickwert | Lenkwert vorher (LINEAR) | nachher (LINEAR) | nachher QUICK | nachher SMOOTH |
|---|---|---|---|---|
| 0,20 | 0 | 0 | 0 | 0 |
| 0,21 | 0,210 | 0,012 | 0,047 | 0,001 |
| 0,30 | 0,300 | 0,125 | 0,233 | 0,036 |
| 0,50 | 0,500 | 0,375 | 0,503 | 0,208 |
| 0,75 | 0,750 | 0,688 | 0,769 | 0,549 |
| 1,00 | 1,000 | 1,000 | 1,000 | 1,000 |

* **Kein Sprung mehr:** der erste Lenkwert hinter dem Rand ist 0,004 bis 0,003 (Totbereich 0,1 bis 0,4); der Bereich von 0,01 bis 0,2 Lenkwert (bei 12 m/s Gierrate 0,02 bis 0,34 rad/s) ist jetzt mit dem Stick erreichbar, vorher nicht (7 bis 37 % der Streckenlänge, `S5-06-track-steer-demand.txt`). Vollausschlag bleibt 1,0 bei jedem Totbereich.
* **Kostenpunkt (Gefühl):** mit der Voreinstellung LINEAR lenkt ein mittlerer Ausschlag 0,5 jetzt 0,375 statt 0,5. Wer den alten mittleren Ausschlag will: **QUICK lenkt jetzt bei 0,5 mit 0,503**, also fast wie vorher LINEAR, und beginnt am Rand ohne Sprung. Die Voreinstellung bleibt LINEAR (kein Eingriff in gespeicherte Profile).
* **Prüfungen:** `tests/steering_feel.lua` (186 Assertions) nagelt die neue Kennlinie fest (kein Sprung am Rand für fünf Totbereiche, Vollausschlag, Monotonie, Kurven, Empfindlichkeit); `tests/input_devices.lua` (Wert −0,73 → −0,6625) und `tests/settings_model.lua` (0,5 → −0,375, zwei Stellen) auf die neue Rechnung angepasst; `audio_access_persistence` (nimmt `settings_model` mit) besteht. Die KI und die Tastatur benutzen den Weg nicht.
* **Grenzen:** keine echte Pad-Hardware, keine Kalibrierung echter Sticks (`NOT TESTED`, siehe O-29); das virtuelle uinput-Pad der Engine-Probes läuft durch dieselbe Strecke. Rücknahme: die eine Zeile in `input_preferences.lua` auf `if x*x+y*y<=deadzone*deadzone then x=0 end` zurücksetzen (und die drei Testwerte zurück).

## 11. O-20 nachgeholt: Bremse über der eigenen Obergrenze (B-1), auf Wunsch des Inhabers mit Abbruchkriterien

Stand: 2026-12-02, Ausgangs-Commit `f4d6a822`. Der Inhaber hat die Korrektur von B-1 beauftragt (Vorschlag: Änderung für alle Fahrer, danach A/B über viele Seeds, Rücknahme bei Verfehlen der Kriterien).

**Änderung** (`game/core/kart/controller.lua`, eine Zeile): `forward = math.max(maximum, math.min(forward, previous_forward - t.braking_force*dt))` statt `math.min(forward, previous_forward) - t.braking_force*dt`. Das Abklingen über der eigenen Obergrenze ist jetzt **eine** Verzögerung von höchstens `braking_force` ab der Geschwindigkeit zu Beginn des Schritts; sie addiert sich nicht mehr auf die Bremse, die schon gewirkt hat. Unter der Obergrenze ändert sich nichts. Rücknahme: die alte Zeile (siehe 9.4) wiederherstellen.

**Wirkung (Reglerszenen, Startkart):**

| Fall | vorher | nachher |
|---|---|---|
| Bremsweg aus 25 m/s, neuer Satz (+6 %) | 11,13 m | 11,13 m |
| ohne Reifenmodell | 11,81 m | 11,81 m |
| halb abgefahren (Zustand 0,5) | 11,89 m | 12,38 m |
| ganz abgefahren (Zustand 0,0) | 11,62 m | 13,49 m |
| Vollbremsung abseits der Straße aus 25 m/s | 8,1 m (2 × Kraft) | 11,8 m |
| Vollbremsung nach einem Boost aus 33 m/s | 16,3 m | 20,7 m |
| Boxengasse (Tempo 16) aus 25 m/s | 8,4 m | 11,8 m |

Damit bremst ein abgefahrener Satz aus der Höchstgeschwindigkeit länger als ein neuer (vorher kürzer als halb abgefahren): die Reihenfolge frisch < ohne Modell < halb < abgefahren stimmt jetzt für jede Startgeschwindigkeit. Die Probe `L-06` vergleicht seitdem den neuen Quelltext mit der alten Form (aus dem Quelltext geladen, Datei unberührt).

**A/B über viele Seeds (Abnahmekriterien vorab festgelegt):**

| Kriterium | Ergebnis |
|---|---|
| Rundenzeit der KI innerhalb ±0,3 % | **erfüllt:** 73,712 → 73,568 s (−0,2 %, ±0,23 s, |z| 0,6), 20 Rennen (Iron Chorus, Razorline Riot × Seeds 1..10, Headliner, 3 Runden, gepaart), `baseline/O-20-ai-ab-20races.txt` |
| Verteidigungen und Führungswechsel nicht klar schlechter (< 2 Standardfehler) | **erfüllt:** Verteidigungen 11,55 → 11,10 (−3,9 %, |z| 0,4), Führungswechsel 4,00 → 4,05 (+1 %); Überholungen 8,45 → 6,95 (−18 %, |z| 1,6, nicht belegt), Kontakte −11 % (|z| 1,0), Zwischenfälle −13 % (|z| 1,0) |
| Strategie-Rennen: Regeln halten | **erfüllt:** 70 Läufe (zehn Seeds × sieben Szenarien), alle Exit 0; Boxenbesuche je Seed 43,3 → 44,5 (+1,2 ± 1,9, nicht belegt), `baseline/O-20-strategy-multiseed.txt` |
| 13 Schutztests der KI, `validate --quick`, Smokes | siehe 07-telemetry.md T-77..T-82 |

Die frühere Befürchtung (ein einzelnes Rennen verschiebt sich um bis zu 2,7 s und die Zweikämpfe ändern sich) ist für einzelne Rennen weiter richtig: jede Physikänderung mischt ein 12-Fahrer-Rennen neu. Über 20 gepaarte Rennen gibt es aber keinen belegten Unterschied in Tempo oder Zweikämpfen; eine kleine Abnahme der Überholungen (−18 %) ist nicht auszuschließen. **Entscheidung: angenommen.**

### 11.1 Testprotokoll für den echten Controller (O-27, O-29; etwa zehn Minuten)

Voraussetzung: ein echtes Pad am Rechner, Iron Chorus, Headliner, Trockenrennen. Einstellungen: STEERING DEADZONE 0,2 (Voreinstellung), SENSITIVITY 1,0.

1. **Mitte:** Stick loslassen, 10 s geradeaus fahren. *Erwartung:* der Kart zieht nicht zur Seite. *Wenn er driftet:* STEERING DEADZONE um 0,05 erhöhen und notieren, bei welchem Wert er ruhig liegt.
2. **Feines Lenken:** eine lange, flache Kurve (zum Beispiel die Kurve nach der Startgeraden) mit leichtem Stick fahren, ohne zu pendeln. *Erwartung:* eine ruhige Linie; der Stick muss dafür ein Stück über den Totbereich hinaus bewegt werden, nicht zackig.
3. **Mittlere Ausschläge:** dieselbe Strecke mit STEERING RESPONSE LINEAR, danach QUICK. *Frage:* welche Einstellung fühlt sich beim halben Stickweg richtig an (LINEAR lenkt dort 0,375, QUICK 0,503)? Notieren, welche Sie lieber als Voreinstellung hätten.
4. **Haarnadel:** eine enge Kurve voll eingeschlagen. *Erwartung:* der volle Lenkausschlag ist erreichbar, kein „Nachschieben“.
5. **Links-rechts:** schnelle Richtungswechsel bei hohem Tempo. *Erwartung:* der Kart folgt dem Stick ohne Verzögerung und ohne Überschwingen.
6. **Loslassen:** aus voller Lenkung den Stick loslassen. *Erwartung:* der Kart hört sofort auf zu drehen, das Heck rutscht kurz nach und fängt sich.
7. **Bremsen:** auf der Geraden aus Höchstgeschwindigkeit voll bremsen, einmal mit neuem Satz, einmal nach einigen Runden verschlissen. *Erwartung:* der verschlissene Satz braucht merklich länger (bis +21 %, aus 25 m/s 13,5 gegenüber 11,1 m).

Rückmeldung bitte als kurze Liste: Punkt, „passt“ oder „passt nicht“, bei „passt nicht“ ein Satz. Daraus folgt entweder nichts, oder eine Voreinstellung (LINEAR → QUICK, ein Einzeiler in `schema.lua`), oder ein anderer Totbereich.

## 12. S5-07: Traktion, Reifen und Oberflächen (Inventar, Messung, Befund)

Stand: 2026-12-02, Start-Commit `e9b6cdb6`. Werkzeuge: `tools/validation/grip_probe.lua` (Messung, Ausgabe `baseline/S5-07-grip-probe.txt`, byte-gleich bei Wiederholung), `tests/grip_surfaces.lua` (Gate, in `lua_modules.py` CORE als 139. Modul). Alle Szenen ohne Zufall, 60 Hz, ebener Boden, Startkart; die Reglerszenen setzen die Multiplikatoren in derselben Reihenfolge wie `game/main/runtime.lua`. **Es wurde kein Spielcode geändert.**

### 12.1 Inventar (belegt am Quelltext)

**Was die Fahrphysik von der Oberfläche liest:** nur `env.surface(x,z,y)` = `"road"` oder `"offroad"` (`query.surface`; `controller.lua:37`, `:68`). Neben der Straße sinkt allein die **Höchstgeschwindigkeit** auf `off_road_multiplier` 0,62; Haftung und Lenkung bleiben die der Straße; Drift ist abseits der Straße nicht möglich. Die sieben Materialklassen von `game/core/track/material.lua` (asphalt, pit, route, metal, kerb, deck, ground) sind nur für Effekte und Ton und tragen **keinen Haftwert** (Kopf des Moduls: „READ-ONLY“; `tests/track_material.lua` nagelt jede Klasse an `query.surface`). Gras, Schotter und Sand gibt es in den Strecken nicht. **Es existieren keine weiteren Oberflächen** (und es wurden keine eingeführt).

**Woher die Haftung kommt** (`runtime.lua:191-238`, Reihenfolge je Kart und Schritt, für Spieler und KI derselbe Code):

| Schritt | Quelle | schreibt (Slot am Kart) |
|---|---|---|
| Boxengasse | `pit.step` → `kart.pit_pace` | `speed_scale` (Tempo der Gasse) |
| Zonen | `core/track/zones.lua` `M.grip`, Daten `track.json` `grip_zones` (nur Frostfire Run: `ice_lake` Haftung 0,74, `ice_shelf` 0,70, `ice_glaze` 0,72, Lenkung 1,12) | `grip_scale`, `yaw_scale`, `charge_scale` |
| Straßenzustand unter dem Kart | `core/weather/lines.lua` (Rennlinie gegen Rand, Abschnitte à 45 m, Dach, Eisflecken), Tabelle `core/weather/gameplay.lua` aus `foundation/weather.json` `grip` | `grip_scale`, `yaw_scale`, `slide_scale`, `exit_scale`, `exit_time_scale`, `brake_scale`, `traction_scale`, `drift_steer_scale`, `lat_limit`, `speed_scale` |
| Pfützen | `core/weather/puddles.lua` | `grip/slide/brake_scale`, `yaw_scale`, `lat_limit`, `yaw_kick` (Aquaplaning) |
| Reifensatz | `core/pit/tyres.lua`: `scale` (Verschleiß × Mischung × Schaden), `pace`, `damage_scales`; Daten `pitstop.json` `tyres`, `damage` | `grip_scale`, `speed_scale`, `traction_scale`, `tyre_brake`, `slide_scale`, `yaw_scale` |
| Regler | `controller.lua`: `grip_scale` → seitliche Haftung, `lat_limit` → Obergrenze der Gierrate (Untersteuern), `speed_scale` → Höchstgeschwindigkeit, `brake_scale`/`tyre_brake` → Bremskraft, `traction_scale` → Beschleunigung | – |

**Längs- und Seitenhaftung:** getrennt. Längs: `brake_scale` und `tyre_brake` (Bremse), `traction_scale` (Gas), `speed_scale` (Obergrenze). Seitlich: `grip_scale` (Rückführung der Querbewegung `exp(-grip dt)`), `slide_scale`/`exit_scale` (Drift), `yaw_scale` (Lenkwirkung), `lat_limit` (Querbeschleunigung der Oberfläche). Reifen und Straße wirken auf beide Richtungen mit **verschiedenen** Anteilen (Datentabelle `grip` in `weather.json` und `tyres` in `pitstop.json`).

**Dokumentierte Unterschiede Spieler und KI:** (1) Die KI fährt mit dem Leistungs-Kart (`definitions.performance_kart`, Startkart) statt des gezeigten Karts; seit der Entscheidung vom 19.10.2026 sind alle Karts in der Fahrphysik ohnehin gleich (`tests/racers.lua`), der Schutz hält das fest. (2) Das Rücksetzen nach Festfahren ist für die KI immer aktiv, für den Spieler nur mit der Fahrhilfe `auto_recovery`. (3) Die KI erhält nach einem Rücksetzen eine Pause (`recover_reset_penalty`). Keiner dieser Unterschiede berührt Haftung oder Oberfläche.

### 12.2 Grip-Matrix (Straßenzustand, `baseline/S5-07-grip-probe.txt` GP-01)

| Straße | Haftung | Rutsch | Bremse | Traktion | Lenkung | Obergrenze | Querbeschl.-Grenze m/s² |
|---|---|---|---|---|---|---|---|
| trocken | 1,000 | 1,000 | 1,000 | 1,000 | 1,000 | 1,00 | keine |
| feucht 0,25 | 0,974 | 0,973 | 0,977 | 0,992 | 0,994 | 1,00 | 33,1 |
| nass 0,50 | 0,941 | 0,939 | 0,948 | 0,983 | 0,987 | 1,00 | 28,1 |
| nass 0,85 | 0,889 | 0,885 | 0,901 | 0,967 | 0,975 | 1,00 | 25,2 |
| Regen 1,0 + nass 1,0 | 0,845 | 0,839 | 0,862 | 0,954 | 0,966 | 1,00 | 24,0 |
| Schnee lose 0,30 | 0,931 | 0,947 | 0,952 | 0,981 | 0,989 | 1,00 | 26,8 |
| Schnee lose 0,75 | 0,811 | 0,854 | 0,869 | 0,949 | 0,971 | 1,00 | 23,0 |
| Schnee fest 0,75 | 0,709 | 0,752 | 0,752 | 0,971 | 0,964 | 1,00 | 20,1 |
| Matsch 0,75 / 0,65 | 0,847 | 0,876 | 0,869 | 0,781 | 0,949 | 0,93 | 24,0 |
| Tiefschnee 1,0 | 0,740 | 0,800 | 0,820 | 0,930 | 0,960 | 1,00 | 21,0 |
| Abseits der Straße | unverändert | – | unverändert | unverändert | unverändert | 0,62 | – |

Reifensatz (`GP-01`, Haftungsmultiplikator nach Zustand 1,0 / 0,7 / 0,5 / 0,3 / 0,0): passende Mischung 1,000 / 1,000 / 0,900 / 0,780 / 0,540; falsche Mischung kostet bis `fit_loss` 0,22 (Trocken auf nass 0,885, Regen auf trocken 0,879, Frost auf trocken 0,912).

**Haltende Kurve** (GP-02, Tempohaltung, letzte Sekunde von 4 s; Vollausschlag bei 24 m/s): trocken Radius 17,1 m, Querbeschleunigung 33,3 m/s², Schräglauf 3,4°; nass 0,85 23,0 m (+35 %), 24,8 m/s², 2,8°; fest verschneit 28,9 m (+69 %), 19,8 m/s², 2,8°; abgefahrener Satz (Zustand 0,0) auf nasser Straße Radius 16,3 m, 24,9 m/s², **7,0°** bei nur 20,1 m/s (die Obergrenze sinkt), neuer passender Satz 23,0 m, 2,8°, 23,9 m/s.

### 12.3 Befund je Abnahmekriterium

* **Grip folgt sichtbaren/freigegebenen Bedingungen:** erfüllt. Die Tabelle ist je Eingang geordnet (mehr Nässe oder Schnee gibt nie mehr Haftung oder Bremskraft) und stammt aus dem Straßenzustand unter dem Kart, nicht aus der Wetterbeschriftung; die Anzeige (Wortlaut, Pfützen, Reifenspuren) liest dieselben Zahlen (`lines.lua` Kopf). Weniger Haftung ist **spürbar** (Kreis +35 % nass, +69 % verschneit bei Vollausschlag) und bleibt **kontrollierbar** (Schräglauf unter 12°, `tests/grip_surfaces.lua` Abschnitt 5).
* **Keine unmotivierten Sprünge in Fahrzuständen:** erfüllt für den **Zustand** des Karts. Jede Tabellengröße ist stetig (größter Schritt für 0,005 Eingang: Haftung 0,0014, Bremse 0,0010, Traktion 0,0032, Reifenhaftung 0,0040, Mischungspassung 0,0022; Querbeschleunigungsgrenze 0,20 m/s²); Rennlinie gegen Rand ist stetig (größter Schritt 0,0004 je 0,05 m). Ein **sofortiges** Umschalten der ganzen Tabelle unter einem fahrenden, lenkenden Kart (schlimmster Fall, Trocken auf fest verschneit) ändert die Geschwindigkeit um höchstens 0,08 m/s² und die Querbewegung um höchstens 2,5 m/s² je Sekunde (alle sieben Fälle der Probe GP-04), die Position springt nicht (Abweichung 0).
* **Keine stillschweigende Sonderbehandlung für KI:** erfüllt. In einem nassen Rennen (Machine Reign, `wet_day`, Seed 731, zwölf Fahrer, ein menschlicher Eintrag fährt mit den Steuerwerten der KI) ist der Haftungsmultiplikator jedes Karts (Mensch und KI) in 3561 Stichproben (davon 300 des menschlichen Eintrags, 28 s Rennen) gleich dem Produkt aus Straßenhaftung und Reifen (außerhalb von Pfützen; 0 Abweichungen); der Quelltextblock zwischen Zonen und Reglerschritt fragt nicht nach dem Fahrer.
* **Weniger Haftung verteilt sich auf Reifen und Straße, nicht auf die Querbeschleunigungsgrenze der Oberfläche:** Der Verschleiß senkt Haftung, Tempo und Traktion, nicht `lat_limit`; auf nasser Straße ist die Grenzquerbeschleunigung des abgefahrenen Satzes (24,9 m/s²) deshalb gleich der des neuen (24,8), nur das erreichte Tempo ist niedriger (20,1 gegen 23,9 m/s). So ist die Wirkung des Satzes gewollt eine Tempo- und Schräglaufwirkung. Keine Änderung.

### 12.4 Einzige Auffälligkeit: Stufen am Rand eines Abschnitts (O-30)

Der Straßenzustand ist je Abschnitt von 45 m gespeichert und wird **längs** nicht gemischt (`lines.lua` `section`; quer ist er gemischt). Wo benachbarte Abschnitte verschieden sind, steigt die Haftung einer Rennlinie in **einem** Schritt: Cathedral of Ash (Dach, 112 m): 0,117 (Regen), 0,039 (Abtrocknen); Frostfire Run (Eisflecken): 0,213 (Schnee), 0,296 (Abtrocknen); offene Strecken (Iron Chorus, Razorline Riot, Machine Reign): 0. Das sind gewollte Gefahrenstellen (Tunnel, Schattenfleck), die Stufe ist aber auf die 45-m-Abschnitte gerundet. Der **Fahrzustand** bleibt dabei stetig (Messung oben: der Fall „trocken auf fest verschneit“ ist eine Stufe von 0,29 und ändert die Querbewegung um 2,5 m/s²). Eine Längsmischung (lineare Interpolation zwischen den Abschnittsmitten) würde die Stufen zu 45-m-Rampen machen, die Eisflecken verbreitern und die Pfützenfüllung (liest den Abschnittswert) von der Haftung trennen und alle Wetterrennen der KI verschieben. **Nicht geändert, Entscheidung des Inhabers (O-30).**

### 12.5 Anschlussfelder für die Reifen-, Boxen- und Wetterpakete (S5-14 bis S5-19 und später)

`03-tire-and-pitstop-strategy.md` existiert im Repository nicht (die Sprint-Dokumente sind `01`, `02`, `07`, `09`, `11`); die Anschlussfelder stehen hier, die fachliche Beschreibung des Systems in `docs/pit-strategy.md`, `docs/pitstop.md` und `docs/weather.md`.

1. **Eine neue Einwirkung auf die Haftung** gehört in genau eine der bestehenden Stellen: Tabellenwert (`weather.json` `grip`), Satzformel (`pitstop.json` `tyres`/`damage`) oder Zone (`grip_zones` in `track.json`). Kein Slot am Kart wird im Regler beschrieben; er liest nur.
2. **Slots werden jeden Schritt neu gesetzt:** `zones.grip` setzt `grip_scale`, `yaw_scale`, `charge_scale` auf nil und neu; `weather_gameplay.apply` setzt bei trockener Straße die anderen Slots auf nil. Wer einen Slot im Rennschritt multipliziert (`(kart.x or 1)*f`, wie Boxentempo und Reifen), muss ihn **nach** dieser Löschung tun, sonst wächst er von Schritt zu Schritt. Ein neuer Slot muss vom Wetter oder von den Zonen gelöscht werden und im Regler `(k.slot or 1)` lesen (trocken bleibt unverändert, Test `tests/grip_surfaces.lua` Abschnitt 1).
3. **Reifenzustand** `kart.tyres.condition` (1,0 bis 0,0), `compound` (`dry`/`wet`/`snow`), `damage`, `set`; Funktionen `tyres.scale`, `tyres.pace` (Tempo, Traktion, Bremse), `tyres.fit`, `tyres.road` (Wasser- und Schneeanteil der Straße). Die Mischung wird aus dem **Straßenzustand** beurteilt, nie aus dem Himmelsetikett.
4. **Ereignisse** (Bus): `tyres_fitted`, `tyre_damage`, `pit_stop_done`; kein Ereignis für den Straßenwechsel (die Tabelle wird jeden Schritt gelesen). Telemetrie: CAP-Spalten `tyre_condition`, `tyre_compound`, `throttle`, `brake`, `steer` (07-telemetry.md).
5. **Nicht vorhanden:** eine Reifentemperatur, ein Reifendruck, eine eigene Boxen-Haftung; ein neuer Wert dafür braucht einen eigenen Auftrag und die Prüfreihe oben.

### 12.6 Nachtrag (2026-12-02): Sichtvergleich, Engine-Fahrten im Wetter, volles Gate (O-32)

**Sichtvergleich der Abschnittsränder.** Die Eisflecken von Frostfire Run (Abschnitte ab 361 m) haben **keine gezeichnete Kante und keine Ansage**: der Straßenzustand eines Abschnitts mit Eis ist Schnee mit Eisanteil, und die Anzeige „LINE x/SIDE y“ erscheint nur, wenn Rennlinie und Rand verschieden sind; beide Bänder eines Eisflecks heißen `ICE`, also blieb die Straßenzeile beim globalen Wort („SNOW ON ROAD“). Die Haftung fiel dort um bis zu 0,30 ohne sichtbare oder lesbare Ursache; nur der Ton (Schneewischen, höher auf Eis) folgte. Das widersprach „Grip folgt sichtbaren Bedingungen“. Das Dach von Cathedral of Ash ist gebaut und sichtbar; seine Haftungskante liegt auf dem 45-m-Raster und kann bis etwa 22 m neben der gebauten Dachkante liegen (nicht in der Engine vermessen, nur nach den Zahlen).

**Änderung (nur Anzeige, keine Physik):** `game/ui/hud/present.lua`: ist die Straßenzeile unter dem Kart in beiden Bändern `ICE`, sagt die HUD-Zeile `ICE`. Sie liest dasselbe Abschnittsraster wie die Haftung (`lines.words`): Ansage und Haftungskante fallen **genau** zusammen. Test `tests/grip_surfaces.lua` Abschnitt 11 (Wort wechselt bei 100,0 m und 200,0 m, genau am Abschnittsrand). In der Engine bestätigt: `baseline/S5-07-ice-hud-sheet.jpg` (Frostfire Run, Runde 2, Schneefall; Straßenzeile „SNOW ON ROAD“ bis 122 s, „ICE“ ab 125 s, Eisfleck ab etwa 361 m). Die Straße selbst sieht im Eisfleck wie die Umgebung aus (kein Bild-Unterschied); die Ansage ist der Hinweis. Nicht geändert: die Stufe selbst (O-30), die Geschwindigkeit der KI, die Physik.

**Engine-Fahrten im Wetter** (`tools/validation/weather_probe.py`, echte Engine, Bullet, zwölf KI, Headliner, 2 Runden, Rennseed 731, Xvfb mit Software-Rasterisierung; kein GPU-Leistungstest): Machine Reign trocken 195,4 s mittlere Zielzeit, `clearing_rain` (Wetter-Seed 1001, Nässe bis 0,85) +1,2 %, `wet_day` (1002, Nässe 1,0) +4,6 %; Frostfire Run trocken 198,3 s, Starkschnee dauerhaft (Schnee 1,0) +9,1 %; Cathedral of Ash `changing_clouds` / `unstable` / `clearing_rain` (Seeds 1001..1003) 200,5 / 198,0 / 202,8 s. In allen 8 Rennen: **0 Rücksetzungen, 0 Fehlermeldungen**, eine Warnung wie im Trockenrennen; Wandkontakte 4 und 8 (Regen), 5 (Schnee), 3 bis 6 (Cathedral) gegen 0 bis 3 trocken. Das bestätigt, dass Haftung, Pfützen und Zonen in der Engine mit Bullet-Boden fahrbar bleiben; es ist **kein** Vorher-Nachher-Vergleich der Physik (S5-05 ist analytisch mit 12 Rennen gemessen). Die Forcierung `heavy_rain` auf Cathedral of Ash wird vom Profil der Strecke nicht erlaubt (Rennen blieb trocken, deshalb mit Wetter-Seeds wiederholt).

**Volles Gate:** `./tools/validate` (ohne `--quick`) lief zuerst **rot**: `tests/iron_chorus_pit.lua` („a bot given the pit line drives the whole lane (0 ticks)“). Ursache (belegt): der Test setzt der KI im ersten Tick des Fensters die Boxenlinie ein; die Strecke wird verworfen, wenn das Kart weiter als `width/2 + 3 = 7,0 m` von ihrem ersten Punkt liegt. Bei drei Fahrpaces lag es 6,89 / 7,01 / 7,15 m entfernt: bestanden oder durchgefallen hing an einem Zehntelmeter. Auf dem Stand **vor** S5-05 (`12ac83b6`) schlägt der Test bei den Paces 0,97, 0,98 und 1,01 ebenfalls fehl; jede Änderung der Fahrphysik hat ihn nur umgeworfen (er war vor S5-05 zufällig grün und das schnelle Gate lässt ihn aus). Behoben **im Test**: die Strecke wird erst eingesetzt, wenn das Kart innerhalb der Toleranz der Strecke liegt (`route.width/2 + 1`); damit bestehen sechs Paces (0,97 bis 1,02) auf beiden Ständen mit 904 bis 954 Schritten auf der Boxengasse (vorher 0 oder um 920). Dasselbe Muster haben `tests/razorline_pit.lua` und `tests/cathedral_pit.lua` (beide waren grün) und sind gleich gehärtet. Danach: `./tools/validate` **PASS**, 584 s (1463 Python-Tests, 147 Lua-Module).

## 13. S5-08: Drift-Einleitung, Kontrolle und Ausleitung (Messung, Befund, Entscheidung)

Stand: 2026-12-02, Start-Commit `9d392d0b`. Werkzeuge: `tools/validation/drift_probe.lua` (Messung DP-01..DP-07, Ausgabe `baseline/S5-08-drift-probe.txt`, byte-gleich bei Wiederholung), `tools/validation/drift_ai_share.lua` (Anteil der KI-Drifts mit fast mittigem Stick, `baseline/S5-08-ai-drift-share.txt`), `tests/drift_feel.lua` (Gate, 511 Assertions, Lua 5.4 und LuaJIT, in `lua_modules.py` CORE als 140. Modul). Alle Szenen ohne Zufall, 60 Hz, ebener Boden, Startkart, Tempohaltung per Gas, Multiplikatoren in der Reihenfolge von `game/main/runtime.lua` (Wetter, dann Reifensatz). **Es wurde kein Spielcode geändert.**

### 13.1 Ist-Zustand: die Driftphasen (belegt am Quelltext, `controller.lua:38-63`)

| Phase | Regel | Zahlen (Startkart) |
|---|---|---|
| Bedingung | `input.drift` und am Boden und `surface=="road"` und `forward > drift_min_speed` und (schon im Drift **oder** `|steer| > 0,18 × drift_steer_scale`) | 8 m/s; Stick 0,19 trocken, 0,17 nass 0,5, 0,16 nass 0,85, 0,15 fest verschneit (DP-01, DP-05) |
| Einleitung | Ereignis `drift_start` einmal je steigender Flanke; Haftung `lateral_grip` 12 → `drift_grip` 3 × `slide_scale` × `grip_scale`, Gierrate × `drift_steering` 1,35 | Gierratensprung 1,42 rad/s je Schritt (nur Lenken: 1,05); Beschleunigung 28 m/s² (nur Lenken: 21) |
| Halten | Querwinkel folgt dem Stick, Ladung wächst mit `drift_charge_rate` × `charge_scale`; `drift_charge` bei 0,65 / 1,5 / 2,5 s | Winkel 7,2° / 12,5° / 18,0° bei Stick 0,4 / 0,7 / 1,0, **unabhängig vom Tempo** (12 bis 24 m/s), eingeschwungen in 0,4 bis 0,65 s; Tempo unter Vollgas gehalten (24,4 bis 25,0 m/s, bei Vollausschlag 21,6 bis 24,3) |
| Lastwechsel im Drift | Gas weg: das Kart verliert etwa 8 m/s² (Driftreibung; geradeaus 1,5, in der Kurve ohne Drift 2,3); Bremse: der Winkel bleibt unter 23° (ab 8 m/s endet der Drift), danach rückwärts, wenn die Bremse gehalten wird (das ist die Bremse allein, keine Drehung) | DP-03 |
| Ausleitung | Loslassen: `drift_boost` mit der erreichten Stufe (Stärke `6 + 1,5 × Stufe`, Dauer `0,55 × Stufe`), `drift_exit_grip` 19 für 0,22 s | Querwinkel nach dem Loslassen unter 2° nach 0,03 bis 0,1 s, kein Überschwingen; Gegenlenken (Stick 0 bis −1 für 0,3 s) hält den Winkel bei höchstens 13,0° und der Pfad ist 0,2 s nach dem Ende gerade |
| Abbruch | unter 0,65 s Halten: keine Stufe, kein Boost, keine Ladung, ein Start | DP-04 |
| Ende ohne Loslassen | Tempo unter 8 m/s, Luft, Abseits: der Drift endet, die Ladung ist weg, **kein** Ereignis (kein `drift_end` auf dem Bus; Audio, Anzeige und Entwicklerwerkzeuge leiten das Ende aus `kart.drifting` ab, `core/audio/drive_state.lua`, `app/devtools_events.lua`) | DP-06 |

### 13.2 Verschleiß und Wetter (DP-05, Drift 20 m/s, Stick 0,7, 1,5 s)

Spitzenwinkel / Tempo beim Loslassen, trocken: neuer Satz 12,5° / 25,2 m/s, halb 14,1° / 23,7, abgefahren **24,4° / 19,2**; nass 0,85: ohne Reifenmodell 15,4°, passender nasser Satz 15,4°, trockener Satz neu 17,7°, abgefahren **34,6°** (16,8 m/s); fest verschneit, abgefahrener Satz: **48,6°** (14,7 m/s). Jede Zeile startet den Drift, endet in 0,03 bis 0,10 s gerade, gibt einen Boost, und die Drehung in 1,5 s bleibt im Bereich 97° bis 122°. Der Winkel wächst **monoton** mit mehr Wasser, Schnee und Verschleiß (kein Zustand gibt weniger Winkel als ein besserer); der passende Satz driftet mit weniger Winkel als der falsche. Die Wirkung kommt nur über die Slots `slide_scale`, `grip_scale`, `exit_scale`, `drift_steer_scale`, `lat_limit`, `speed_scale` und ist für Spieler und KI und alle zwölf Karts dieselbe (siehe 12.1, `tests/grip_surfaces.lua`).

### 13.3 Befund je Abnahmekriterium

* **Wiederholt absichtlich auslösen und sauber beenden:** erfüllt. Die Schwelle ist scharf (0,19 gegen 0,15 trocken, DP-01), die Einleitung gleich bei jedem Versuch (byte-gleiche Probe), die Ausleitung ohne Überschwingen, ein abgebrochener Drift hinterlässt keinen Zustand.
* **Keine unstetigen Statewechsel, keine unmotivierte Ausrichtung:** erfüllt für Lage, Ausrichtung und Geschwindigkeit (alle stetig, kein Sprung der Position; der Querwinkel bleibt auf allen Straßen und Sätzen unter 52°, kein Drehen; die 179° einer ersten Messung waren der Rückwärtsgang bei gehaltener Bremse nach dem Stillstand, nicht ein Dreher). Zwei Stellen mit großem Tempo der Änderung, **nicht geändert** (O-34, O-35, unten).
* **Verschleiß-/Wetterwirkung fair:** erfüllt (monoton, nur über die gemeinsamen Slots, dieselbe Kennlinie für jeden Fahrer; ein abgefahrener Satz auf nasser Straße driftet mit mehr als doppeltem Winkel und 6 bis 8 m/s weniger Tempo, kontrollierbar und spürbar).
* **Ereignisflanken ohne Duplikate (Schritt 7, Negativfall 5):** erfüllt. Ein `drift_start` je steigender Flanke (auch bei Tastenprellen mit 5, 10 und 30 Hz, bei springendem Bodenflag und beim Abseits-und-zurück: Starts = Anstiege), die Stufen je einmal und in Reihenfolge, ein Boost nur aus einem Drift mit genau der erreichten Stufe. Über zwölf KI-Karts auf Iron Chorus und Razorline Riot, je eine Runde (48 Drifts, 52 Stufenereignisse, 28 Boosts): jedes Ereignis passt zum Zustand des Karts, kein Ereignis doppelt in einem Schritt, jeder Drift endet. In der Engine (Smoke, fünf Fahrer, drei Runden, `racing.cap_log=1`): 84 `drift_start`, 84 `drift_boost`, **0 doppelte Ereignisse**.

### 13.4 Zwei Auffälligkeiten, nicht geändert (beide berühren die geschützte KI)

* **O-34: ein Drift lädt auch bei mittigem Stick weiter.** Die Stickschwelle gilt nur für den Start. Ein Tipp von 0,1 s mit Stick 0,3, danach den Stick mittig und die Taste 3,2 s gehalten, gibt einen Boost der Stufe 3 (`drift_feel` Abschnitt 7): ein Boost von einem Drift, der nie gelenkt hat, und die Punkte „perfect_drift“. Die KI fährt aber **28,4 % ihrer Drift-Schritte auf Razorline Riot (4,4 % auf Iron Chorus) mit |Stick| unter 0,18** (`drift_ai_share.lua`); jede Bedingung der Ladung an Stick oder Winkel würde die Boosts der KI und damit die geschützten Rennen verschieben. Nicht geändert.
* **O-35: die Ausleitung richtet den Pfad in wenigen Schritten aus.** Beim Loslassen fällt der Querwinkel im ersten Schritt von 12,5° auf 6,5° und ist nach 3 bis 6 Schritten unter 2° (Haftung 3 → 19, Zeitkonstante etwa 27 ms); die Fahrtrichtung dreht dabei mit bis zu 6,7 rad/s und 133 m/s² (Einleitung 28 m/s², Lenkung allein 21 m/s²). Das ist der gewollte „Snap-out“ (`drift_exit_grip` 19, 0,22 s), stetig in Lage und Geschwindigkeit. Ein weicherer Wert (zum Beispiel 10) wäre eine Tuning-Änderung für **alle** Fahrer samt KI und braucht den A/B mit mehreren Seeds; nicht ohne Wunsch des Inhabers.

Weitere gemessene Eigenheiten ohne Handlungsbedarf: Auf der Stelle bei Tastenprellen mit 30 Hz entstehen 60 Starts in 2 s (je einer je Anstieg; die Tonausgabe sperrt sich selbst, solange der Rutsch-Ton aktiv ist); ein Drift, der von der Straße rutscht oder in der Luft endet, verliert seine Ladung ohne Hinweis und startet bei gehaltenem Knopf neu (`drift_start` zweimal).

## 14. S5-09: Kollisionen, Sprunglandungen und Recovery (Messung, Befund, Entscheidung)

Stand: 2026-12-02, Start-Commit `f813bb62`. Werkzeuge: `tools/validation/impact_probe.lua` (IP-01..IP-04, Ausgabe `baseline/S5-09-impact-probe.txt`, byte-gleich bei Wiederholung), `tools/validation/contact_share.lua` (was Kartkontakte den KI-Karts nehmen, `baseline/S5-09-ai-contact-share.txt`), `tests/impact_feel.lua` (Gate, 148 Assertions, Lua 5.4 und LuaJIT, in `lua_modules.py` CORE als 141. Modul), der vorhandene Engine-Test `tools/validation/collision_probe.py` (Bullet, echte Geometrie). Reglerszenen ohne Zufall, 60 Hz, ebener Boden, Startkart; die Wand ist eine analytische Ebene, die wie `game/core/kart/body.script` mit `controller.contact` herausschiebt. **Es wurde kein Spielcode geändert.**

### 14.1 Ist-Zustand (belegt am Quelltext)

* **Wand** (`game/core/kart/body.script`, `controller.lua:147` `M.contact`): jede Bullet-Berührung schiebt das Kart um die Resteindringtiefe heraus und entfernt die Geschwindigkeit **in Richtung der Wand** (Normale), den Rest der Geschwindigkeit mit `collision_recovery` 0,9 multipliziert, nur wenn das Kart in die Wand hinein fährt. Es gibt **keinen** Drehimpuls, keinen Rückprall und keine Rotationsgrenze: die Nase dreht sich bei keinem Kontakt (Messung unten).
* **Kart gegen Kart** (`game/core/race/contact.lua`): bei Abstand unter 2 × Radius (0,85) und Höhenunterschied unter 1,2 m werden beide Karts nach Gewicht auseinandergeschoben (`depth × w_andere / (w_a + w_b)`), und jedes Kart verliert **seine eigene** Geschwindigkeit in Richtung der Kontaktnormalen (nicht die relative). Je Kart und überlappendem Schritt ein Ereignis `significant_collision` (kind `kart`, `impact_speed` = Annäherung der beiden, `severity` = die eigene Annäherung des Karts); `core/race/incidents.lua` faltet sie zu einem Vorfall je Paar und Kontaktepisode; Klasse nach `impact_speed` (brush unter 2,5 m/s, ordinary unter 5,5, meaningful unter 9, severe), ein brush erzeugt keinen Groll (`tests/rivalry.lua`).
* **Sprung und Landung** (`controller.lua:127-139`): Der Flug läuft mit `air_steering` 0,38 (Lenkung und Haftung), `gravity_multiplier` 1,65; bei Bodenkontakt mit `vy ≤ 0` rastet das Kart auf die Fahrhöhe, `vy = 0`, `grounded = true`, **ein** Ereignis `land` (`airtime`, `impact_speed`); `game/core/track/landings.lua` vergibt in Landezonen `jump_landing`. Neigung und Rollen gleiten mit `rotation_stabilization` 10 zurück. Es gibt weder Rückprall noch Landeschaden am Regler (der Reifenschaden aus Landungen liegt in `core/pit/damage.lua`).
* **Recovery** (`runtime.lua:283-295`, `offtrack.lua`, `M.respawn` → `race_manager.recovery_spawn` → `controller.reset`; **nie** Gate-Gutschrift): (1) `kart.y < -8` („fell out of world“); (2) Boden unter der Straße um mehr als 4 m länger als 1,2 s auf dem Boden („fell below road“); (3) **Stillstand** `kart.stuck > recovery_timeout` (3,0 s; KI mit Qualitätsprofil `recover_reset_after` 6,0 s) für die KI immer, für einen Menschen nur mit der Fahrhilfe AUTO RECOVERY („stationary“); (4) KI `hard_reset_requested`; (5) Wächter `offtrack`: 3 s Dauerfahrt im Gelände oder 1 s jenseits der Barrierenlinie plus 3 m, Flugzeit pausiert, für jeden Fahrer gleich; (6) Taste RECOVER des Menschen („manual“).

### 14.2 Gemessene Werte (`baseline/S5-09-impact-probe.txt`)

| Fall | Messwert |
|---|---|
| Wand frontal (10 / 25 / 36 m/s) | Tempo im Kontakt auf unter 0,5 m/s, kein Rückprall, Eindringtiefe höchstens 0,25 m (0,12 m bei 36 m/s, ein Schritt bewegt 0,60 m), nie durch die Wand |
| Wand, Streifwinkel 30° bei 25 m/s | nach 0,1 s 7,8 m/s, nach 0,5 s 1,5 m/s; die Bahn endet entlang der Wand (30°), die Nase dreht **nicht** mit (0°) |
| Wand, Streifwinkel 10° bei 25 m/s, Stick mittig | nach 0,5 s 3,2 m/s, dauerhaft **2,5 m/s** (Nase 10° in der Wand: jeder Kontaktschritt nimmt 10 % des Tempos längs der Wand); Gegenlenken 0,25 s ab dem ersten Kontakt: 8 Kontaktschritte, 17,1 m/s nach 0,5 s, 23,9 m/s nach 1 s, danach 24,9 m/s; Gegenlenken nur 0,1 s: bleibt bei 2,8 m/s hängen; Stick in die Wand: 0,3 m/s |
| Frontal gegen die Wand gehalten | Stuck-Zähler 5,6 s nach 6 s (Grenze 3,0 s: die gemeinsame Recovery greift); die Bremse allein fährt das Kart in 0,27 s einen Meter von der Wand weg |
| Kart: paralleler Streifkontakt (0,25 m Überlappung bei 20 m/s) | ein Überlappungsschritt, kein Tempoverlust, nichts dreht sich, Klasse brush |
| Kart: seitlicher Schlenker (Stick 0,3 s in das andere Kart bei 20 m/s) | 4 Überlappungsschritte, Überlappung 0,03 m, das andere Kart dreht nicht |
| Kart: frontal 15 / 15 m/s, auf derselben Stelle gesetzt | beide stehen, ein Überlappungsschritt; die Überlappung 1,7 m wird in einem Schritt aufgelöst |
| **Kart: Auffahren von hinten** | das hintere Kart verliert **sein ganzes Tempo** (25 → 0,0 m/s), das vordere nichts (18 m/s), auch bei einer Annäherung von nur 1 m/s (25 gegen 24 m/s: 25 → 0,0); das hintere Kart braucht danach 1,5 s, um wieder 22 m/s zu fahren |
| Landung (normal, nach Rampensprung, schräg 20°, 40°, 70°, seitlich 90°) | immer ein `land`-Ereignis, kein Rückprall (am Boden, `vy` 0), Nase und Bahn unter 2° nach 0,02 bis 0,12 s, Neigung und Rollen zurück; gerade Landung ohne Tempoverlust; schräge Landung verliert Tempo durch das Ausrichten (70°: 22 → 11,8 m/s, 90°: 22 → 4,9 m/s), in wenigen Schritten, kein Sprung des ganzen Tempos in einem Schritt (< 35 % je Schritt) |
| Eingabe nach der Landung | die Lenkung im ersten Bodenschritt gleich der am Boden (1,465 gegen 1,461 rad/s; im Flug 38 %) |

**Engine, echte Geometrie** (`collision_probe.py`, Bullet, Debug-Engine, Xvfb mit Software-Rasterisierung, Iron Chorus): Standardlauf 391 Trials (263 Wandstücke, 70 Hindernisse, 4 Rampenkörper, 18 Öffnungen, 36 Sprünge): **PASS**, nichts wurde durchfahren. Zerstörerischer Lauf `--abuse --boost` (476 Trials, dazu 24 Seitenstarts und 67 Wandversuche von außen bei 36 m/s und 60°): **ein** Versuch, `wallout_438`, besteht in etwa der Hälfte der Läufe nicht, siehe 14.5 (O-41).

### 14.3 Befund je Abnahmekriterium

* **Kollisionen und Landungen wirken plausibel:** Landungen und Wand: erfüllt im Sinn des Spiels (arcade, kein Rückprall, Nase unverändert, Eindringtiefe klein, Kontrolle sofort zurück). Zwei Eigenschaften sind hart und nicht geändert: O-38 (Wandstreifen mit der Nase in der Wand hält das Kart bei 2,5 m/s fest, bis der Spieler weglenkt) und **O-39 (Auffahren von hinten nimmt dem hinteren Kart das ganze Tempo, auch bei 1 m/s Annäherung)**.
* **Keine dauerhaften Stuck-/Rotationszustände:** erfüllt. Kein Kontakt dreht die Nase (Rotation 0); ein an der Wand haftendes Kart wird durch die Bremse (Rückwärts), das Weglenken oder die gemeinsame Recovery nach 3 s Stillstand (KI, Mensch mit AUTO RECOVERY) befreit; ohne diese Hilfe bleibt dem Menschen die Bremse und die Taste RECOVER.
* **Resultate und Checkpoints bleiben intakt:** erfüllt. Jede Recovery (Sturz aus der Welt, Stillstand für KI und Mensch mit Hilfe, manuell) setzt das Kart in das gültige Gate-Intervall, ohne Gate- oder Rundengutschrift, im Stand und ohne Drift; ohne die Hilfe löst der Stillstand eines Menschen keine Recovery aus; nach einer Recovery fährt das Gas das Kart sofort los (`tests/impact_feel.lua` Abschnitt 4).

### 14.4 Zwei Auffälligkeiten, nicht geändert

* **O-38: die Wand hält ein streifendes Kart fest.** Der Kontakt multipliziert jeden Schritt mit `collision_recovery` 0,9 die Geschwindigkeit längs der Wand, solange die Nase in die Wand zeigt (und der Regler die Bahn jeden Schritt zur Nase zieht). Ein Streifen von 5° bei 25 m/s gleicht damit einem Stopp auf 2,7 m/s, bis weggelenkt wird (0,25 s Gegenlenken genügen für ein Kart, das 1 s später wieder 24 m/s fährt). Die KI lenkt von der Wand weg; die Rennen haben je nach Strecke 0 bis 8 Wandkontakte (`weather_probe`); eine Änderung (nur die Annäherung entfernen, die Längsgeschwindigkeit nicht dämpfen) würde die Wandkontakte der KI verändern.
* **O-39: die Kontaktauflösung zwischen Karts rechnet mit der eigenen, nicht der relativen Geschwindigkeit.** Das auffahrende Kart verliert seine ganze Geschwindigkeit in Kontaktrichtung, das vordere nichts. In den KI-Feldern ist der Fehler selten spürbar (Iron Chorus 3 Runden Seed 731: 18 Ereignisse, mittlere Annäherung 6,7 m/s gegen 7,3 m/s genommen, **ein** sanfter Kontakt mit Annäherung unter 2 m/s (6 %), Razorline Riot: 28 Ereignisse, keiner), weil die KI Abstand hält; ein Mensch, der im Windschatten klebt, erlebt ihn. Die Korrektur (relative Annäherung, Impulsaustausch nach Gewicht, vorsichtig 0,9) ist eine Änderung der Kontaktphysik **aller** Fahrer und liegt im Schutzbereich (Zweikampf, Verkehr, Rivalität): ausdrücklich **nicht** in diesem Paket, nur mit Freigabe, A/B über mehrere Seeds und vollem Schutzlauf (wie O-20).

Weitere gemessene Eigenheiten ohne Handlungsbedarf: Die Auflösung zweier Karts auf derselben Stelle versetzt sie in einem Schritt um 0,85 m (ein Spawn-Notfall, kein Spielzustand); `significant_collision` kommt je Kart und Schritt (zwei je Überlappungsschritt), `core/race/incidents.lua` faltet das zu einem Vorfall.

### 14.5 Engine-Befund: ein flackernder Boost-Versuch von außen (O-41)

`--abuse --boost` (alles bei Boosttempo, dazu das Gegenstück „von außen über die Barriere“): 475 von 476 Trials bestehen immer; `wallout_438` (Iron Chorus, bei x 148,8 / z 307,9: ein Kart 3 m außerhalb der Barriere, 36 m/s, 60° in die Barriere, Gas) besteht **nicht in jedem Lauf**: auf dem aktuellen Stand 4 von 6 Läufen **FAIL** (und 4 weitere Einzelläufe: 1 von 4), auf dem Stand **vor Sprint 5** (`12ac83b6`, eigener Bau) 3 von 6 FAIL: **kein Befund der Sprint-5-Änderungen**. Die Rohzeile eines Fehlers: `crossed=1 max_s=0.01 … walls=9 recov=1 end=(-1.2, 0.3)`, eines Erfolgs: `crossed=0 max_s=-0.00 … recov=1` (gleicher Endpunkt). Das Kart erreicht also mit der Mitte genau die Mittelebene der Barriere (`max_s` −0,00 gegen +0,01 m, der Unterschied ist ein Zentimeter und kommt aus dem Frame-Takt der Software-Rasterisierung), wird vom Wächter nach 1 s jenseits der Barriere zurückgesetzt (`recov=1`) und endet deshalb auf der Straße; der Richter wertet „Ebene überquert und Endpunkt befahrbar“ als „über die Barriere hineingekommen“. Zwei Aussagen daraus: (1) bei 36 m/s und 60° gibt es am Ende des Eindringens **keine Reserve** gegen die Mittelebene (die Ersatzwand im Regler hält 0,12 m, die Bullet-Wand lässt das Kart bis zur Mitte); (2) ein echtes Durchtunneln (Kart bleibt innen) wurde in keinem der Läufe beobachtet. **Nicht geändert:** Wanddicke und Kollisionsdetektion gehören zum Streckenbau (Sprint 6), der Versuch läuft nicht im Gate (`validate`), und der Richter der Probe wurde nicht aufgeweicht. Vorschlag für Sprint 6: dickere oder doppelte Barrierenstücke an dieser Stelle oder eine Toleranz von 0,05 m für `max_s` im Richter, wenn der Endpunkt eine Wächter-Recovery ist.

### 14.6 Nicht getestet, nicht gemessen

* Recovery „Boden unter der Straße um 4 m für 1,2 s“ (braucht eine Brücke oder ein Deck): `NOT TESTED` im Ersatz.
* Tunneling bei Bildraten-Einbrüchen (Engine mit `physics.max_fixed_timesteps` 2) und auf der GPU: `NOT MEASURED` (alle Engine-Läufe mit Software-Rasterisierung).
* Kartkontakte und Landungen im Engine-Rennen mit dem Spieler und einem echten Pad: `NOT TESTED`.

## 15. S5-10: Federungsreaktion und Gameplay-Feedback (Messung, Befund, Entscheidung)

Stand: 2026-12-02, Start-Commit `3797bcf6`. Werkzeuge: `tools/validation/feedback_probe.lua` (Messung FB-01..FB-04, Ausgabe `baseline/S5-10-feedback-probe.txt`; bis auf die CPU-Zeiten der Rennschritte byte-gleich), `tests/feedback_sync.lua` (Gate, 50 Assertions, Lua 5.4 und LuaJIT, in `lua_modules.py` CORE als 142. Modul). Die Engine-Aufrufe (`vmath`, `go`, `msg`, `factory`, `model`, `sound`, `physics`) sind aufgezeichnete Platzhalter; Kart, Rennlauf, Ansicht, Kamera und alle Zuhörer sind die echten Module. Anfangs wurde kein Spielcode geändert; **auf Wunsch des Inhabers** kamen danach zwei kleine Änderungen hinzu (O-42 und O-43, Abschnitt 15.5).

### 15.1 Ist-Zustand: Animation- und Event-Mapping (belegt am Quelltext)

**Rein kosmetische Kartreaktionen** (keine liest die Physik zurück):

| Reaktion | Quelle | Wert |
|---|---|---|
| Gewichtsverlagerung (Nicken beim Bremsen und Beschleunigen) | `core/racers/view.lua` `weight_transfer`, `M.pitch`; nur `game/main/bootstrap.script` addiert sie zur Neigung des Modells (weder Regler noch Kamera lesen `racer_view`) | höchstens 0,05 rad (2,86°) bei 12 m/s² und mehr, Filter erster Ordnung (Beschleunigung 8/s, Neigung 10/s), in der Luft null |
| Seitenneigung | `controller.lua` `k.roll` (Lenkung × 0,06 rad, im Drift × 0,13 rad, gleitend mit `rotation_stabilization` 10) | 3,4° bei vollem Lenkeinschlag, 7,4° im Drift |
| Neigung in der Luft | `controller.lua` `k.pitch` aus `vy` (höchstens 0,2 rad), am Boden die Steigung | 4,8° nach Rampensprung, 7,3° nach kleinem Hüpfer, 8,5° nach 3 m Fall, wieder eben nach 0,32 bis 0,38 s |
| Fahrer-Clips (Landung, Boost, Drift, Treffer) | `core/racers/driver_motion.lua` aus dem Zustand (`grounded`, `boosted`, `drifting`) und aus Ereignissen (`wall_contact`, `significant_collision`, `drift_start` Handbremse) | Clip `drive_land` beim Wechsel von Luft zu Boden |
| Räder, Bremsscheiben, Reifenqualm | `core/racers/view.lua`, `core/racers/tyres.lua` aus `kart.brake`, `kart.drifting`, Reifenzustand | Zustand, keine Ereignisse |

**Kamera** (`core/camera/chase.lua`, Konfiguration je Strecke in `worlds/metal/*overlay.lua`): kein Wackeln, keine Zufalls- oder Zeitbewegung (Quelltext enthält weder `random` noch `noise`, `shake`, `os.clock`); Folgen mit Glättung (`follow` 8, `heading_follow` 5, in der Luft `jump_follow` 3 bis 6), Versatz im Drift `−roll × drift_frame × 5` (höchstens 0,49 m), Sichtfeld aus Tempo und Boost (`speed_fov` 0,16°/(m/s), `boost_fov` 3°), Schnitt statt Gleiten nach einer Rückholung (`snap_distance` 25 bis 30 auf allen fünf Strecken). Die Einstellung SPEED CAMERA (`gameplay.speed_effects` OFF/LOW/FULL) skaliert **nur** das Sichtfeld; REDUCED MOTION (Sprint 2) betrifft laut Einstellungstext Menüs, Ergebnisse und die Renn-HUD, nicht die Rennkamera. Einen Kamera-Shake-Regler gibt es nicht, weil es keinen Kamera-Shake gibt.

**Ereignisse und Zuhörer** (ein Zuhörer je Verbraucher, synchron im Schritt, in dem das Ereignis entsteht, weil `controller.step` es über `emit` sofort auf den Bus gibt): `land` (zehn Verbraucher in einem Rennen: Wertung `core/scoring/events.lua`, Groove `core/groove/rewards.lua`, Telemetrie `core/race/telemetry.lua`, Reifenschaden `core/pit/damage.lua`, Riff Rewind `core/rewind/detect.lua`, Ton des Spielers `core/audio/feedback.lua`, Ton der Rivalen `core/audio/air.lua`, Kontakteffekte `core/feedback/hits.lua`, Absprung-/Landewölkchen `core/feedback/jumps.lua`, Konfetti-Stoß `core/feedback/effects.lua`; die Ansicht sieht die Landung am Zustandswechsel, nicht am Ereignis), `jump` (Ton, Wölkchen, Telemetrie, Wertung), `drift_start` (Ton, Handbremse des Fahrers), `drift_charge` (Ton, Groove), `drift_boost` (Ton, Wertung, Groove, Konfetti-Stoß), `wall_contact` und `significant_collision` (Ton `core/audio/contact.lua`, Funken `hits.lua`, Vorfälle `core/race/incidents.lua`, Telemetrie, Fahrerreaktion). Der Fluss in einem Bild (`bootstrap.script`): `fixed_update` → `runtime.step` (Ereignisse, Ton und Funken sofort) → Pose des Modells (mit der Neigung der Ansicht vom letzten `update`); `update` → Kamera, Funken-Pool, Ansicht (Fahrer-Clips, Räder, Neigung). Ton, Funken und Wertung eines Ereignisses entstehen also im selben Schritt, die Fahrer-Clips höchstens ein Bild (16,7 ms) später.

### 15.2 Gemessene Werte (`baseline/S5-10-feedback-probe.txt`)

| Szene | Messwert |
|---|---|
| FB-01 Bremsen aus 25 m/s (0,5 s), dann stetiges Tempo, dann Vollgas | Nicken bis zur Grenze 2,86° (Bremsnicken und Anheben gleich), **kein** Überschwingen über die Grenze (0,000°), wieder unter 0,17° nach **0,53 s** bei stetigem Tempo, Ende 0,0003°; nach `view.reset` 0 |
| FB-02 Lenken und Landen | Seitenneigung 3,4° / 7,4°; Neigung nach der Landung gerade nach 0,32 bis 0,38 s, am Ende Neigung und Seitenneigung 0 (kein Dauerzustand); das Modell wird in der Landung in **einem Schritt** um 0,70 bis 0,76 m auf die Fahrhöhe gesetzt (`ground_snap` 0,65: der Regler fängt das Kart bis 0,93 m über dem Boden); kein Einfedern, keine Rückfederung |
| FB-03 Kamera, Strecke Iron Chorus (nach 3 s Einschwingen) | größte Beschleunigung der Kamera: Vollbremsung 49, Drift 103, Links-Rechts alle 0,5 s 53, Sprung 57, Boost 41, **Wandstopp in einem Schritt 252 m/s²** (Stoß der Glättung); seitlicher Versatz zum Kart 4,8 m im Drift und 3,8 m im Links-Rechts (Nachlauf der Blickrichtung, glatt); Sichtfeldänderung 4 (Bremsen), 15 (Boost-Beginn, +3°) und 19°/s (Wandstopp); nach einer Rückholung 40 m zurück **Schnitt** (Kamera sofort hinter dem Kart) |
| FB-03 SPEED CAMERA über einen Boost | FULL 61,2 bis 66,8° (5,5°), LOW 59,6 bis 62,4° (2,8°), OFF 58,0° (0°); die **Position** der Kamera ist in allen drei Modi bit-gleich |
| FB-04 ein Sprung (22 m/s) | Ereignisse jump 1, land 1; Ton: ein Absprung, eine Landung (medium); Wölkchen 2 (Absprung und Landung) |
| FB-04 ein Drift 2,2 s | Ereignisse drift_start 1, drift_charge 2, drift_boost 1; Ton: Start 1, Stufe 1 und 2 je 1, Boost 1, Loslassen 1 (dazu Boost-Beginn und -Ende) |
| FB-04 Taste getippt mit 5 / 10 / 30 Hz | Starts 10 / 19 / 53 in 2 s; Ton: **ein** Start-Akzent (Halte des Rutschmodells), ein Loslass-Ton je Loslassen (10 / 19 / 53, bei 30 Hz ohne Ratenbegrenzung im Aufruf; in der Engine begrenzt `sounds.json` `cooldown` 0,08 s und die Stimmenzahl die Wiedergabe); größter Rennschritt unter 10 ms wie ohne Ereignisse |
| FB-04 Bremsen und Gas | kein Ereignis, kein Ton |
| FB-04 ein Wandstoß (3 Kontaktmeldungen im Schritt) und 1 s Streifen (2 je Schritt) | 123 `wall_contact` und 1 `significant_collision`; **ein** Knall, ein Funkenstoß, ein Streifen |
| FB-04 Kartkontakt | ein Ereignis für das Kart des Spielers, ein Knall (medium), ein Funkenstoß |

### 15.3 Befund je Abnahmekriterium

* **Rückmeldungen sind synchron und nachvollziehbar:** erfüllt. Ton, Funken, Wölkchen und Wertung eines Ereignisses entstehen im selben Physikschritt; die Kartreaktionen kommen aus dem Zustand (kein Ereignis nötig) und sind kosmetisch (3° Nicken, 3,4° und 7,4° Seitenneigung), ohne Rückwirkung auf Regler oder Kamera (Test: weder `controller.lua` noch `chase.lua` nennen `racer_view`). Sie täuschen keine Fahrphysik vor: sie sind kleiner als jede Fahrwirkung und enden ohne Zustand.
* **Keine doppelte Triggerlogik:** erfüllt. Jedes Ereignis kommt einmal je Übergang (Engine-Smoke: 284 Ereignisse, 0 doppelt; analytisch: ein `jump`, ein `land`, ein `drift_start`, zwei `drift_charge`, ein `drift_boost`), jeder Verbraucher reagiert einmal (je ein Ton und je ein Wölkchen für eine Landung, ein Knall für 123 Wandmeldungen). Die Zuhörerzahl je Ereignis ist festgenagelt (Rennen: `land` 4, `drift_boost` 3; Ton des Spielers, Kontakteffekte und Sprungeffekte fügen 3, 0 und 1 hinzu): ein zweites Binden fällt im Test auf.
* **Keine unkontrollierte Kamerabewegung:** erfüllt. Kein Wackeln, Beschleunigungen der Kamera in allen Szenen unter 110 m/s² (Drift 160), der einzige Stoß ist der Wandstopp (252 m/s² für einen Schritt, im Test unter 320 festgenagelt), Rückholungen sind Schnitte, SPEED CAMERA OFF hält die Linse still und ändert die Position der Kamera nicht.

### 15.4 Auffälligkeiten und Hinweise (keine Änderung in diesem Paket)

* **O-42 (behoben, siehe 15.5): keine Landekompression, das Modell sprang in der Landung in einem Schritt um bis zu 0,76 m nach unten.** Der Regler fängt das Kart bis 0,93 m über dem Boden und setzt es auf die Fahrhöhe (`ground_snap` 0,65, gewollt, hält das Kart auf Neigungen am Boden); die Kamera glättet das (Folgen 3 bis 8/s), das Modell nicht. Eine Landekompression mit Rückfederung wäre eine **rein visuelle** Zugabe (ein abklingender Höhenversatz des Modells im Schritt der Landung, ohne Asset); sie gehört zu Sprint 3 (Effekte/Ansicht) und wird hier **gemeldet, nicht gebaut** (der Auftrag schließt neue Animationen aus; der Zustand ist kein Fehler).
* **O-43 (behoben, siehe 15.5): REDUCED MOTION erreichte die Rennkamera nicht, und es gibt keinen Regler für den seitlichen Nachlauf (3,8 bis 4,8 m in harten Kurven) und den Drift-Versatz (0,49 m).** Der Einstellungstext (Sprint 2) nimmt die Rennkamera ausdrücklich aus; SPEED CAMERA deckt das Sichtfeld ab. Hinweis an Sprint 2: wenn REDUCED MOTION die Rennkamera beruhigen soll, wäre der kleinste Schritt, `speed_effects` LOW daraus abzuleiten; das ist eine Änderung des Barrierefreiheitsvertrags und nicht Teil dieses Pakets.
* **Loslass-Ton bei Tastenprellen:** ein Ton je Loslassen ohne eigene Ratenbegrenzung im Aufruf (die Engine begrenzt über `cooldown` 0,08 s je Klang und die Stimmenzahl); kein Doppel, keine Spitze (größter Rennschritt unter 10 ms), keine Änderung.
* **Integrationsnotiz für Sprint 3 und 4:** alle Verbraucher binden je Bus einmal (`hits.bind`, `jumps.bind`, `feedback.bind`); die Zuhörerzahlen stehen in `tests/feedback_sync.lua` (Rennen `land` 4, `drift_boost` 3; mit Ton des Spielers und Effekten `land` 7, `drift_start` 1, `drift_boost` 4, `wall_contact` 4, `significant_collision` 7). Wer einen Verbraucher hinzufügt, ändert diese Zahlen bewusst; wer ein Ereignis zweimal sendet, fällt im Test auf.
* **Nicht getestet:** das Bild der Neigung und des Modellsprungs in der Engine (Screenshots, GPU), die Kamera in der Engine mit echtem Pad (nur analytisch mit Platzhaltern), `NOT TESTED`; die Ereignisströme in der Engine sind belegt (Smoke mit `racing.cap_log=1`: 284 Ereignisse ohne Duplikat; `audio-smoke` PASS).

### 15.5 Auf Wunsch des Inhabers umgesetzt: Landefederung und REDUCED MOTION an der Rennkamera (O-42, O-43)

**O-42, Landefederung** (`game/core/racers/view.lua` `landing_spring`, `M.lift`; `game/main/bootstrap.script` addiert den Wert zur Höhe der **Modellposition**; Konstanten `LAND_KEEP` 0,6, `LAND_LIMIT` 0,45 m, `LAND_FREQ` 24 rad/s, `LAND_DAMP` 0,5): beim Wechsel von Luft zu Boden behält das Modell 60 % des Fangens des Reglers (bis 0,76 m, höchstens 0,45 m) als Höhenversatz; eine gedämpfte Feder bringt ihn in etwa 0,3 s auf null (ein wenig Einfedern, ein kleiner Rückfederer, dann eben). Gemessen (Startkart, `baseline/S5-10-feedback-probe.txt` FB-02b): kleiner Hüpfer, Rampensprung und Fall aus 3 m geben einen Versatz von 0,32 / 0,32 / 0,28 m, ein Einfedern unter die Fahrhöhe von 4,7 / 4,7 / 4,0 cm und sind nach 0,32 / 0,32 / 0,22 s eben. Rein kosmetisch: `kart.y`, Regler, Kamera und Effekte sehen den Versatz nicht (Test: die Höhen des Reglers sind mit und ohne Feder bit-gleich); der Versatz bleibt unter 0,45 m, damit die Mitte der Kollisionskugel des Karts (0,28 + 0,6 + Versatz) unter der Oberkante der Barrierenkästen (1,4 m) bleibt und die Wandberührung auf der Fläche liegt. **REDUCED MOTION** (`comfort.motion()`) schaltet die Feder aus: das Kart landet wie vorher. Eine lange Bildzeit (Ruckler, erstes Bild) wird in Schritten von höchstens 1/30 s gerechnet; ein erster Entwurf ohne diese Grenze ergab im Engine-Smoke `nan` in der Position (`bootstrap.script:179`), das der Smoke sofort gemeldet hat und das der Test jetzt mit Bildern von 0,25 s und 1 s festhält.

**O-43, REDUCED MOTION und Rennkamera** (`game/core/camera/chase.lua`): mit REDUCED MOTION läuft eine **FULL**-Geschwindigkeitskamera wie **LOW** (Sichtfeldaufweitung halbiert: 2,76° statt 5,52° über einen Boost); ein gewähltes LOW oder OFF wird nie angehoben, die gespeicherte Auswahl wird nicht umgeschrieben (das Menü zeigt weiter, was der Spieler gewählt hat), die **Position** der Kamera ist bit-gleich. Der Einstellungstext von REDUCED MOTION (`core/preferences/schema.lua`) nennt es jetzt („eases the speed camera and landings“; passt in die sieben Zeilen, `settings_model` und `ui_text_fit` bestehen). Der seitliche Nachlauf der Kamera bleibt wie er ist.

Tests: `tests/feedback_sync.lua` (616 Assertions) Abschnitt 3b und 3c; `racers_view`, `ui_text_fit`, `settings_model`, `audio_access_persistence`, `ui_motion` bestehen; Engine-Smoke PASS. Rücknahme: `landing_spring(visual,k,dt)` in `view.lua` und die zwei Zeilen in `bootstrap.script` entfernen (Federn); die Zeile `mode="LOW"` in `chase.lua` und den Satz im Schematext entfernen (Kamera).
