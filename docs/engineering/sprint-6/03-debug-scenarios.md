# Debug-Szenarien der Spielsysteme (Phase C)

Stand: 2026-11-12. Ziel: vorhandene Systeme **nachvollziehbar untersuchen**, nicht verändern. Gelesen wird über zwei Wege, beide ohne Schreibzugriff auf Spielzustand:
(1) den DAP-Debugger (`02-dap-debugger.md`, `evaluate` nur mit Lesezugriffen) und (2) passive Ereignis-Marker `RR_EV`/`RR_CTX` (`game/app/devtools_events.lua`: Listener auf dem Session-Bus + Zustandsabfrage
je Bild, geprüft durch `tests/devtools.lua`: der Session-Zustand ist vor/nach den Markern identisch, es wird keine Zufallszahl gezogen).

## C1 Rennlogik

| Punkt | Wie sichtbar | Beleg |
|---|---|---|
| Renninitialisierung, Aufstellung | `RR_EV session` (Strecke, Schwierigkeit, Seed, Runden, 12 Fahrer, Fahrer/Kart des Menschen, Wetter); DAP `race/manager.lua:16` (`start` ← `restart` ← `init`) | `dap-race-start.json`, Bugreport-Beispiel |
| Countdown, Start | `RR_EV phase` (countdown → racing → finished); bedingter Breakpoint an `manager.lua:33` (`race.countdown <= 0`) | gemessen: Treffer mit `countdown = -1,56e-07` |
| Rundenwechsel | `RR_EV lap` (Runde, Platz, beste Zeit) | 3 Ereignisse im 3-Runden-Warm-Up |
| Rennende, Zieleinlauf | `RR_EV finish` (Platz, Zeit); `phase finished` | 1 Ereignis; Aufnahme lief über das Ende hinaus (`11-test-results.md`) |
| Foto-Finish, Meisterschaftsfortschritt | gleiche Mittel wären anwendbar (`game/app/results_flow.lua`, `championship_flow.lua`) | **NOT TESTED** — kein Meisterschaftslauf in diesem Sprint |

Im vollständigen 4-Minuten-Lauf (Warm-Up, Iron Chorus, Seed 731, Autoplay) kamen diese Ereignisse in `RR_EV`: `boost_pad` 178, `remix_activated` 55, `special_route_enter`/`_complete` je 48,
`jump`/`jump_landing` je 36, `drift_start`/`_end` je 18 (nur der Mensch), `significant_collision` 16, `rewind_highlight` 6, `tyre_damage` 4, `race_incident` 4, `phase` 3, `lap` 3, `rivalry_change` 1,
`finish` 1, `marker` 1. Keine Boxenereignisse (in einem 3-Runden-Warm-Up gibt es keinen Stopp).

## C2 Boxenstopps und Strategie

| Punkt | Ergebnis |
|---|---|
| Boxen-Zustand lesen | DAP-Fall `pit-state` (Breakpoint in `pit/manager.lua` `M.step`, jeder Kart): Kart 1 `p.state="RACING"`, `p.bay=0`, `p.s=0`, Reifenzustand 1, `P.enabled=true`, Platz 2, Runde 0, Wetter `clear` — gemessen |
| Boxen-Ereignisse | `RR_EV` für `pit_release`, `pit_stop_done` (inkl. Stopp-Datensatz als `entry_*`), `tyres_fitted`, `tyre_damage`, `weather_change`, sowie `pit_state` (Menschen-Kart: Zustandswechsel `from`/`to`) — **Marker getestet nur durch Unit-Test**, im echten Lauf traten keine Boxenereignisse auf |
| Stopp selbst (Einfahrt, Crew, Reifenwechsel, Ausfahrt) unter dem Debugger | **NOT TESTED** |

Warum nicht: Ein Stopp trat in den Läufen dieses Sprints nicht auf. (a) Kein KI-Stopp in einem 7-Runden-Headliner-Lauf mit Seed 731, trocken, Autoplay über 15 min Wartezeit (`tyres_fitted` nie gesehen).
(b) Die vorhandenen Start-Fixtures `racing.qa_scenario=ai_pitstop` und `pitstop` (mit echtem T-Tastendruck, `PIT_REQUESTED` wurde ausgelöst) rückten in diesem Start nicht über den Anfangszustand hinaus
(Kart `speed ≈ 0,4`, keine weiteren `QA_SCENARIO`-Ereignisse in über 100 s) — auch nicht mit den Start-Argumenten der QA-Lane (`menu_probe`, `graphics_quality=LOW`, `max_fixed_timesteps=8`, `max_time_step=0.2`).
**Vermutung (nicht geprüft):** Die Fixtures stammen vom 2026-11-07 und die Strategieschicht kam am 2026-11-09 (`708562d`); die Annahmen der Fixtures („Strategie ist in Runde 5 fällig“) könnten überholt sein. Prüfung gehört
zu `./tools/qa smoke --case pitstop|ai_pitstop` (in diesem Sprint nicht ausgeführt: braucht Xvfb, hier nicht installiert). Ein angehängter Debugger verlangsamt die Rennszene zudem ≈ 28× (`02`, §4), weshalb ein
Stopp nicht „unter dem Debugger abgewartet“ werden kann; die Methode (ohne Client laufen lassen, bei `tyres_fitted` anhängen) ist als Fall `dap-test --case pit-stop` hinterlegt und liefert bei Timeout ehrlich `ERROR`.

## C3 Gegner-KI (nur lesen)

DAP-Fall `ai`: Breakpoint in `ai/pit.lua` `M.decide`. Gemessen: Fahrer 2, `ai.state = "YIELD"`, `kart.speed = 0`, Platz 3, Runde 0, Reifenzustand 1, `ai.pit = nil`, Rennzeit 0,033 s. Weitere lesbare Größen:
Position, Geschwindigkeit, Zustandsautomat (`ai.state`), Pit-Entscheidung (`ai.pit`, `ai.pit_reason`, `ai.pit_compound`), Navigation (`ai.node`, `ai.lane`). **Keine** KI-Datei, kein Parameter, keine Rivalitätslogik wurde geändert;
`git diff a228c5e --stat` enthält kein `game/core/ai`.

## C4 Riff Rewind (unabhängig vom Recorder)

* Erkennung/Puffer: DAP-Fall `rewind` (Breakpoint in `rewind/recorder.lua` `M.event`): Ereignis `multi_pass`, Wertung 60, Fahrer 11, Mindestwertung 55, Puffer 62 Bilder, 1 Clip, `closed=false` — gemessen.
  `RR_EV rewind_highlight` (Clip-Anzahl und Art) im Lauf: 6 Highlights.
* Unabhängigkeit: `devtools*.lua` lesen nur `session.rewind.clips` (Länge, Art) und schreiben nie hinein; `game/core/rewind/*` kennt weder `devtools` noch `recorder`
  (`grep -rn "devtools\|recorder\." game/core/rewind` findet nur das Rewind-eigene `rewind.recorder`-Modul). Der Entwickler-MP4-Recorder zeichnet kein Rennen über Riff Rewind auf.
* Wiedergabe, Überspringen, dauerhaftes Speichern, Ressourcenfreigabe: **NOT TESTED** (brauchen Ergebnis-Flow nach einem fertigen Rennen; `racing.rewind_probe` ist ein eigener, bestehender Test).

## C5 Komponenten- und Factory-Limits

Aktueller Stand gegen `game.project` (`./tools/riff-capacity report`, nur lesend): Frostfire Run 310 von `model.max_count` 400 (292 bei Rennstart), `collection.max_instances` 2131 von 4096, höchstes
`factory.max_count`-Szenario Thunderforge 140 von 256. Die historischen Werte 304/306 sind überholt (Limits früher mit Freigabe angehoben). Der Debugger und die Dev-Tools **verändern kein Limit** und lesen auch keines
zurück; `game.project` ist unverändert. Eine Überschreitung würde sich weiter als fehlgeschlagener Rennstart zeigen (`DEFOLD_CAPACITY_MANAGEMENT.md`).
