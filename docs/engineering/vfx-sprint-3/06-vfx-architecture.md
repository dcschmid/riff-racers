# Sprint 3 (Partikel-FX und lebende Strecken) — AP-06: Event-Anbindung und schlanke Effektprofile

Stand: 2026-11-19. Paket AP-06 (Phase F, Größe M). Alle Zahlen stammen aus Läufen dieses Pakets (Zähllauf `tools/vfx_event_census.lua`, Tests) oder tragen ihre Herkunft. Nicht Vorhandenes heißt `NOT IMPLEMENTED`, `BLOCKED`, `NOT MEASURED` oder `NOT TESTED`.

## 0. Kurzfassung

* **Es gibt einen Rennbus je Rennen und keinen zentralen VFX-Dispatcher.** `session.bus` (`game/core/audio/events.lua`) trägt alle Ereignisse; jedes Präsentationsmodul hört selbst zu (Funkenpool, Fahrer-Ansicht, Audio, Wetter-Spritzer, Reaktionen). **Entscheidung: der Bus bleibt, es kommt kein zweiter Bus und keine zweite Ereignisarchitektur dazu** (Abschnitt 4).
* **Von den zehn geforderten Signalen haben fünf eine verlässliche Bus-Quelle** (Drift, Kollision, Absprung, Landung, Box). **Vier existieren nur als Zustand, nicht als Ereignis:** Gripverlust, Start, letzte Runde, Ziel. **Eins fehlt ganz:** *Überholen* (`BLOCKED`: die einzige Erkennung steckt im Reaktions-Controller und ist nicht verlässlich). Dazu fehlt das *Drift-Ende* ohne Boost (`NOT IMPLEMENTED`). Fehlende Quellen sind in den Profilen ausdrücklich so gekennzeichnet (Abschnitt 2).
* **Die Rohereignisse sind für Effekte nicht direkt brauchbar, gemessen:** aus 190 Meldungen auf fünf Strecken sind nur **37 echte Berührungen** (bis zu **68 Meldungen für eine einzige**, im Mittel 2,0 bis 10,7 je Berührung); jede Landung auf einer Landezone sendet zwei Ereignisse; Drifts flackern bis auf 0,12 s Abstand. Der Helfer kommt auf **35 Wirkungen und 2 Abweisungen wegen zu kleinem Aufprall, also genau auf die unabhängig gezählten 37 Berührungen** (Abschnitt 3).
* **Kleinste notwendige Anpassung:** ein Richtlinien-Helfer `game/core/feedback/gate.lua` über den **bestehenden** Bus (kein Zuhörer, keine Warteschlange, kein neuer Kanal) mit Datenprofilen in `game/content/foundation/vfx.json`; dazu eine Korrektur in `effects.lua` (ein Listener-Satz je Bus, vorher kamen bei jedem Riff-Rewind-Wechsel vier dazu).
* **Entkopplung belegt:** dasselbe 14-Sekunden-Rennen mit und ohne zuhörenden Effekt endet im selben Zustand und liefert dieselben Ereignisse; Effektcode schreibt nirgends auf den Bus oder in den Rennzustand (zwei Tests).
* Spielverhalten, `game.project`, Audio, HUD und Assets sind unverändert.

## 1. Bestehende Struktur

**Der Bus** (`game/core/audio/events.lua`, 13 Zeilen): `events.new()`, `events.on(bus, name, fn)`, `events.emit(bus, name, data)`. Kein Abmelden, kein Platzhalter, jede Nutzlast ist **eine Tabelle, die alle Zuhörer gemeinsam sehen**. Jedes Rennen hat einen Bus (`runtime.lua:51`), ein Neustart bringt einen neuen. Die **Riff-Rewind-Wiedergabe erzeugt einen eigenen, leeren Bus** (`game/core/rewind/playback.lua:15`): dort wird **kein** Ereignis gesendet, die Wiedergabe setzt nur aufgezeichnete Kart-Zustände.

**Wer zuhört** (Bestandsaufnahme, `git grep "events.on("`; „VFX“ = Darstellung ohne Spielwirkung):

| Zuhörer | Ereignisse | Zweck | Art | Besitz |
|---|---|---|---|---|
| `game/core/feedback/effects.lua` | `land`, `drift_boost`, `remix_activated`, `special_route_complete` | Funkenstoß des Spielers | **VFX (der vorhandene Weg)** | Sprint 3 |
| `game/main/bootstrap.script:77-78` → `render/weather_fx.lua` | `puddle_splash`, `hydroplane` | GPU-Spritzer | **VFX** | Sprint 3 |
| `game/core/racers/view.lua:43-52` (ein Satz je Bus, Schutz `state.bus`) | `wall_contact`, `drift_start`, `significant_collision` | Fahreranimation | Darstellung | gemeinsam |
| `game/core/reactions/detect.lua` (ein Satz je Bus, Schutz `session.reaction_bus`) | `significant_collision`, `recovery`, `race_incident` | Fahrerreaktionen | Darstellung | gemeinsam |
| `game/core/audio/feedback.lua`, `audio/weather.lua` | fast alle Fahr-Ereignisse | Ton | Audio (eingefroren) | Audio |
| `game/core/groove/rewards.lua`, `scoring/events.lua`, `pit/damage.lua`, `race/incidents.lua`, `ai/*.lua` | Fahr-Ereignisse | Punkte, Reifenschaden, Rivalität, KI | **Spiellogik (eingefroren)** | Gameplay |
| `game/ui/hud/model.lua` | `recovery`, `tyre_damage`, `rivalry_change` | HUD | UI (Sprint 2) | Sprint 2 |
| `rewind/detect.lua`, `rewind/tactics.lua`, `race/telemetry.lua`, `app/devtools_events.lua`, `main/devcap.lua`, Proben | verschiedene | Highlights, Zähler, Protokolle | Beobachtung | gemeinsam |

Es gibt also **keinen** zweiten VFX-Weg neben dem Bus. Die zwei Zuhörer-Idiome (ein Satz je Bus mit Schutz, wie `racers/view.lua` und die Reaktionen) sind vorhanden; `effects.lua` war das einzige VFX-Modul ohne diesen Schutz.

## 2. Ereignisinventar der zehn Signale

Quelle = wer sendet; „verlässlich“ = fester Auslösepunkt, feste Nutzlast, in jedem Rennen und für jeden Fahrer. Häufigkeit aus dem Zähllauf (Abschnitt 3, 5 Strecken × 200 s Rennzeit, 12 Fahrer). Der Wiedergabe-Fallback nennt, was ein Riff-Rewind-Clip aufzeichnet (`snapshot.fields` plus `grounded`, `drifting`, Reifenwahl).

| # | Signal | Reale Quelle (Datei:Zeile) | Nutzlast | Verlässlich | Gemessen je 200 s und Strecke | Falle | Fallback in der Wiedergabe | Profil, Status |
|---|---|---|---|---|---|---|---|---|
| 1 | **Drift** | `controller.lua:56` `drift_start` (Kante), `:57` `drift_charge` (Stufenwechsel), `:48` `drift_boost` (Loslassen mit Stufe ≥ 1); `runtime.lua:242` setzt `driver_id` | `{driver_id}`, `{driver_id, tier}` | ja | start 68 bis 222 (kleinster Abstand 0,117 s), charge 94 bis 316, boost 48 bis 155 | `drift_start` kann innerhalb 0,12 bis 0,4 s erneut feuern (Flackern an der Lenkschwelle); **kein Ereignis fürs Drift-Ende ohne Boost** | `drifting` wird aufgezeichnet: Drift-Effekte aus dem Zustand ableiten | `drift_start`, `drift_charge`, `drift_boost`: Bus; `drift_end`: **`NOT_IMPLEMENTED`** |
| 2 | **Gripverlust** | **kein Ereignis.** Zustand: `kart.drifting`, `kart.lat_capped` (Kurvenlimit des Wetters), `session.tyres[i].lock_front/rear`, `smoke_front/rear` (kosmetisch, `racers/tyres.lua`, von `racers/view.lua:275-280` veröffentlicht) | — | als Zustand ja | — | nur in der Engine (die Ansicht rechnet ihn), nicht in der analytischen Simulation | der Zustand wird in der Wiedergabe aus den aufgezeichneten Feldern `brake`, `speed`, `drifting` neu berechnet | `grip_loss`: Zustand |
| 3 | **Kollision** | Kart: `race/contact.lua:22-23` `significant_collision` **jeden Physiktick, je Kart**. Wand: `kart/body.script:14` `wall_contact` (je Bullet-Kontaktantwort, mehrfach je Frame) und `:20` `significant_collision` (nur bei Eindringtiefe > 0, ohne `contact_id`). Zusätzlich `race/incidents.lua:145` `race_incident` (eine Episode, mit Blame, **erst nach der Auswertungszeit**) | `{driver_id, other_id, kind, contact_id, impact_speed, severity}`; Wand: `{driver_id, kind="barrier", contact_id, impact_speed, tangent_speed}` | ja, aber **nicht entprellt** | 16 bis 96 Meldungen je 200 s, darin 6 bis 9 echte Berührungen | **bis 68 Meldungen für eine Berührung**; beide Fahrer melden dasselbe; `wall_contact` und `significant_collision` für dieselbe Wand | keine Bus-Ereignisse in der Wiedergabe; Kollisionen sind dort nicht rekonstruierbar (`NOT IMPLEMENTED`) | `collision_kart`, `collision_wall`, `wall_scrape`: Bus mit Entprellung |
| 4 | **Absprung** | `runtime.lua:262` `jump` an Rampen (mit `ramp_id`). `controller.lua:113` `jump` aus der Eingabe **feuert nie**: `input.lua:56` setzt `out.jump=false`, die KI ebenso | `{driver_id, ramp_id}` | ja (nur Rampen) | 24 bis 57 | zwei Sendestellen, eine tot | `grounded` wird aufgezeichnet: Absprung = Kante `grounded` wahr → falsch | `jump_takeoff`: Bus |
| 5 | **Landung** | `controller.lua:125` `land` bei **jedem** Wiederaufsetzen aus der Luft (auch winzigen); `runtime.lua:243` ergänzt `ramp_id`; `track/landings.lua:19` `jump_landing` **zusätzlich** in einer Landezone | `{driver_id, airtime, impact_speed, ramp_id}`, `{driver_id, ramp_id, zone_id, quality}` | ja | `land` 24 bis 57; `jump_landing` im selben Tick bei 20 bis 42 davon; unter dem Hörschwellenwert des Audios: 0 bis 5 | **eine Landung = zwei Ereignisse**; winzige Landungen (Frostfire 5 von 39) | `grounded`-Kante, Fallzeit aus den Zeitstempeln | `landing`, `landing_bonus`: Bus (zwei Wirkungsarten) |
| 6 | **Überholen** | **kein Bus-Ereignis.** `reactions/detect.lua:150` `overtake_completed` geht an den Reaktions-Controller (nur Fahrer in der Nähe eines Menschen, nur bei eingeschalteten Reaktionen) | — | **nein** | — | siehe Spalte Quelle | — | `overtake`: **`BLOCKED`** |
| 7 | **Start** | **kein Bus-Ereignis.** `race.phase` `countdown` → `racing` (`race/manager.lua:48`), `race.go_serial`; Audio (`audio/feedback.lua:53`) und Reaktionen (`reactions/detect.lua:121`) lesen den Zustand | — | als Zustand ja | — | — | nicht nötig (Wiedergabe startet mitten im Rennen) | `race_start`: Zustand |
| 8 | **Box** | `pit/manager.lua:294` `pit_release`, `:309` `pit_stop_done`, `:127` `tyres_fitted`. Einfahrt: Zustand `kart.pit.state` | `{driver_id, bay}`, `{driver_id, entry}` | ja | nur Into the Cathedral: je 1 in 200 s (Stopps sind selten) | — | `pit`-Zustand wird nicht aufgezeichnet (`NOT IMPLEMENTED` in der Wiedergabe) | `pit_release`, `pit_stop_done`: Bus |
| 9 | **Letzte Runde** | **kein Bus-Ereignis.** `race.drivers[i].laps >= track.laps - 1` (gelesen in `audio/feedback.lua:55-56` und `reactions/detect.lua:127`) | — | als Zustand ja | — | — | nicht nötig | `final_lap`: Zustand |
| 10 | **Ziel** | **kein Bus-Ereignis.** `race.drivers[i].finished`, `race.phase == "finished"` (`audio/feedback.lua:58`) | — | als Zustand ja | — | — | nicht nötig | `finish`: Zustand |

Weitere vorhandene Bus-Quellen mit Profil: `boost_pad` (`runtime.lua:250`, `{driver_id, pad_id}`), `hazard_hit` (`track/gimmicks.lua:76`); `puddle_splash`/`hydroplane` (`weather/puddles.lua`, schon am Ursprung entprellt: 0,22 s) bleiben bei ihrem Verbraucher `weather_fx.lua`.

**Positionen:** Außer den Wetter-Ereignissen trägt **kein** Ereignis eine Position. Ein Effekt liest `session.karts[driver_id]` (`x, y, z, yaw, speed, surface`) im Augenblick des Ereignisses. **Oberfläche:** kein Ereignis trägt sie; der Aufrufer reicht `kart.surface` an `gate.accept` weiter.

## 3. Messung: was der Bus wirklich liefert

`tools/vfx_event_census.lua` fährt je Strecke 200 s Rennzeit mit 12 KI-Fahrern in der analytischen Simulation (Seed 731, Headliner, kein Motor) und zählt jedes `events.emit`. Rohdaten: [`events/census-200s.txt`](events/census-200s.txt), [`events/census-gate-200s.txt`](events/census-gate-200s.txt). **Grenzen:** die Simulation hat keinen Bullet-Boden, also **keine** `wall_contact` und keine Wand-Kollisionen (diese Zahlen stehen oben nur aus dem Quelltext); Reifenzustand und Positionen der Kamera fehlen; Wetter aus.

Zahl der Meldungen in 200 s Rennzeit (in Klammern: kleinster Abstand zweier gleicher Meldungen desselben Fahrers):

| Ereignis | Iron Chorus | Razorline Riot | Into the Cathedral | Thunderforge | Frostfire Run |
|---|---|---|---|---|---|
| `drift_start` | 158 (min. 0.200 s) | 144 (min. 0.117 s) | 222 (min. 0.200 s) | 187 (min. 0.433 s) | 68 (min. 0.300 s) |
| `drift_charge` | 231 (min. 0.867 s) | 161 (min. 0.800 s) | 266 (min. 0.867 s) | 316 (min. 0.867 s) | 94 (min. 0.867 s) |
| `drift_boost` | 95 (min. 0.883 s) | 91 (min. 1.133 s) | 151 (min. 0.933 s) | 155 (min. 1.083 s) | 48 (min. 0.900 s) |
| `boost_pad` | 136 (min. 4.217 s) | 131 (min. 5.800 s) | 130 (min. 5.783 s) | 122 (min. 4.750 s) | 118 (min. 0.000 s) |
| `jump` | 24 (min. 70.583 s) | 49 (min. 27.633 s) | 57 (min. 8.150 s) | 33 (min. 35.150 s) | 34 (min. 23.450 s) |
| `land` | 24 (min. 70.433 s) | 49 (min. 27.433 s) | 57 (min. 8.200 s) | 33 (min. 35.583 s) | 39 (min. 0.733 s) |
| `jump_landing` | 24 (min. 70.433 s) | 35 (min. 73.267 s) | 42 (min. 8.200 s) | 23 (min. 89.367 s) | 20 (min. 94.617 s) |
| `significant_collision` | 44 (min. 0.017 s) | 16 (min. 0.800 s) | 96 (min. 0.000 s) | 16 (min. 0.050 s) | 18 (min. 0.017 s) |
| `race_incident` | 7 (min. 0.250 s) | 8 (min. 0.800 s) | 9 (min. 0.117 s) | 6 (min. 0.083 s) | 6 (min. 9.783 s) |
| `hazard_hit` | 0 | 4 (min. 112.733 s) | 3 | 1 | 2 |
| `pit_release` | 0 | 0 | 1 | 0 | 0 |
| `pit_stop_done` | 0 | 0 | 1 | 0 | 0 |

**Kart-Berührungen** (eine Berührung = eine `contact_id`, die 0,12 s ruhig bleibt, derselbe Abstand wie in der Audio-Entprellung):

| Strecke | Meldungen | Berührungen | Meldungen je Berührung (Mittel / größte) | längste Berührung | Meldungen im selben Tick wie eine andere |
|---|---:|---:|---|---|---:|
| Iron Chorus | 44 | 7 | 6.3 / 16 | 0.13 s | 64% |
| Razorline Riot | 16 | 8 | 2.0 / 2 | 0.00 s | 0% |
| Into the Cathedral | 96 | 9 | 10.7 / 68 | 0.57 s | 78% |
| Thunderforge | 16 | 7 | 2.3 / 4 | 0.07 s | 0% |
| Frostfire Run | 18 | 6 | 3.0 / 8 | 0.08 s | 22% |

* **Die Rohereignisse sind keine Berührungen.** Der Kontaktlöser sendet jeden Physiktick, solange sich zwei Karts überlappen, einmal je Kart (`race/incidents.lua:2-3` beschreibt es selbst so); ein Effekt, der darauf direkt einen Funken setzt, setzt bis zu 68 in einer halben Sekunde.
* **Landung ist keine Landung.** `land` kommt bei jedem Wiederaufsetzen (auch Kantenhüpfer ohne Rampe), `jump_landing` nur in Landezonen: bei 51 bis 100 % der 24 bis 57 `land` je Strecke folgt im selben Tick ein `jump_landing`; 5 von 39 `land` auf Frostfire Run liegen unter der Hörschwelle des Audios (Wiederaufsetzen ohne Rampe).
* **Drift kann flackern:** der kleinste Abstand zweier `drift_start` desselben Fahrers beträgt 0,117 s (Razorline Riot).

**Was der Helfer daraus macht** (derselbe Lauf, der Helfer läuft live mit):

Rohe Ereignisse → angenommene Wirkungen (Helfer mit den Profilen aus `vfx.json`, alle zwölf Karts, keine reduzierten Effekte, keine Qualitätsdrosselung):

| Wirkungsart | Iron Chorus | Razorline Riot | Into the Cathedral | Thunderforge | Frostfire Run |
|---|---|---|---|---|---|
| `collision_kart` | 44 → 7 | 16 → 8 | 96 → 9 | 16 → 7 | 18 → 4 |
| `drift_start` | 158 → 157 | 144 → 142 | 222 → 217 | 187 → 187 | 68 → 67 |
| `drift_charge` | 231 → 231 | 161 → 161 | 266 → 266 | 316 → 316 | 94 → 94 |
| `drift_boost` | 95 → 95 | 91 → 91 | 151 → 150 | 155 → 155 | 48 → 48 |
| `jump_takeoff` | 24 → 24 | 49 → 49 | 57 → 57 | 33 → 33 | 34 → 34 |
| `landing` | 24 → 24 | 49 → 49 | 57 → 57 | 33 → 33 | 39 → 34 |
| `landing_bonus` | 24 → 23 | 35 → 32 | 42 → 42 | 23 → 23 | 20 → 20 |
| `boost_pad` | 136 → 136 | 131 → 131 | 130 → 128 | 122 → 122 | 118 → 104 |
| `hazard_hit` | 0 | 4 → 4 | 3 → 3 | 1 → 1 | 2 → 2 |
| `pit_release` | 0 | 0 | 1 → 1 | 0 | 0 |
| `pit_stop_done` | 0 | 0 | 1 → 1 | 0 | 0 |

Abweisungen insgesamt über alle fünf Strecken: 153 Duplikate (Berührungen), 16 Mindestabstände (Boost-Pads desselben Fahrers, ein Drift-Flackern), 14 volle Arten (zwölf Karts passieren das erste Boost-Pad fast gleichzeitig, Grenze 6), 5 unter der Landungs-Untergrenze, 2 Berührungen unter 2 m/s. `collision_kart` nimmt je Strecke genau so viele Wirkungen an, wie der getrennte Zähler Berührungen findet (7 / 8 / 9 / 7 bei 7 / 8 / 9 / 7; Frostfire Run 4 plus 2 zu schwache bei 6).

## 4. Entscheidung: Bus weiterverwenden, Richtlinien-Helfer statt zweiter Architektur

**Kein zweiter Bus, kein Dispatcher, keine Warteschlange.** Begründung: (1) der Bus liefert alle nötigen Ereignisse an einer Stelle und in einer Reihenfolge; (2) es gibt zwei erprobte Zuhörer-Idiome im Spiel; (3) ein weiterer Kanal würde die Rohereignisse nur weiterreichen, nicht verbessern; (4) das Rewind-Verhalten (leerer Bus) lässt sich mit einem zweiten Kanal nicht lösen, sondern nur mit Zustandslesen.

**Was die Rohereignisse nicht können, liefert ein kleiner Helfer** (`game/core/feedback/gate.lua`, 145 Zeilen, reine Lua-Funktionen, kein Zustand außer seinem eigenen): Entprellung nach Schlüssel (Fahrer, Berührungspaar, Kontakt), Intensitätsklassen, Untergrenzen, Instanzgrenzen, Vorrang, Qualitätsstufe, reduzierte Darstellung, Oberfläche, Streckenfaktor. **Nachweis der Notwendigkeit** sind die Zahlen aus Abschnitt 3 (bis 68 Meldungen je Berührung, bei 51 bis 100 % der Landungen zwei Ereignisse, flackernde Drifts) und dass die vorgesehenen Pakete (AP-09 Kollisionsfunken, AP-10 Sprung/Landung, AP-11 Zwölf-Fahrer-Prioritäten, AP-19 Budgets) alle dieselbe Entprellung und dasselbe Budget brauchen: ohne den Helfer bekäme jedes Paket seine eigene, uneinheitliche Fassung.

**Wo der Helfer sitzt:** im Zuhörer eines Effekts, nicht davor. Beispiel (Muster für die Folgepakete):

```lua
events.on(session.bus,"significant_collision",function(data)
    local cue=gate.accept(state.gate,data.kind=="kart" and "collision_kart" or "collision_wall",data,session.race.elapsed,session.karts[data.driver_id].surface)
    if cue then spawn_sparks(cue.driver_id,cue.intensity) end        -- reads the kart's own position there; writes nothing back
end)
```

**Bestehende VFX-Module bleiben wie sie sind** (`effects.lua`, `weather_fx.lua`): sie bekommen den Helfer erst, wenn ein Paket ihr Verhalten ohnehin ändert. Der Helfer hat heute **keinen Verbraucher im Spiel**; der erste ist AP-09. Das ist bewusst (Grundlage für die Folgepakete) und hier ausgesprochen.

## 5. Profile (`game/content/foundation/vfx.json`)

Von Hand gepflegte JSON, `./tools/assets data` erzeugt `vfx.lua` (wie die anderen Fundament-Dateien). 19 Profile, Schlüsselfelder:

| Feld | Bedeutung |
|---|---|
| `source` | `{type: "bus", event, kind?, payload[]}` — ein Ereignis, das **wirklich** gesendet wird (Test prüft es gegen den Quelltext); `{type: "state", reads[]}` — Zustandsfelder, die es **wirklich** gibt (Test prüft sie gegen `controller.new`, `tyres.new`, den Rewind-Snapshot, `manager.new`); `{type: "none", status: "NOT_IMPLEMENTED" or "BLOCKED", reason}` — fehlt |
| `priority` | `signal` (spielrelevant: Gefahr, Boost-Pad, Absprung, Boxen-Freigabe) > `feedback` (Drift, Kollision, Landung) > `decoration` (noch kein echtes Profil; Zuschauer und Beleuchtung folgen in AP-17/18) |
| `key`, `gap`, `cooldown` | Entprellung: Schlüssel (`driver`, `pair`, `contact`), Ruhezeit, die eine Episode beendet, und Mindestabstand zweier Wirkungen |
| `metric`, `classes[]`, `floor` | Intensität: Messgröße (`impact_speed`, `tier`, `tangent_speed`), Klassen ab Schwelle mit Intensität 0 bis 1, Untergrenze (`landing`: nichts, wenn Fallzeit < 0,08 s **und** Aufprall < 2 m/s) |
| `life`, `max_active` | Lebensdauer einer Wirkung und höchstens so viele gleichzeitig je Art |
| `quality` | Schlüssel der Qualitätsstufe (`particles`, `smoke`, `sparks`, aus `quality_presets.lua`), dessen Anteil das Limit skaliert; 0 = aus |
| `surfaces` | verlangte Oberfläche (`road`, `offroad`) |
| `reduced` | `{by: [Einstellung], mode: off oder calm, scale}` — verhält sich bei einer eingeschalteten Option für reduzierte Effekte; **nur die drei bestehenden Schalter** (`accessibility.reduced_flashing`, `reduced_motion`, `reduced_brightness`), keine neue Option |
| `tracks.<id>` | `intensity`, `max_active_scale` je Strecke; **alle fünf Strecken neutral (1,0)**, bis die Streckenpakete (AP-12 bis AP-16) messen |
| `global` | Gesamtbudget `max_active` 24, `feedback_share` 0,8, `decoration_share` 0,5 |

**Alle Zahlen sind Startwerte, nicht gemessen** (`status: starting_values_not_measured` in der Datei). Die Intensitätsklassen für Aufprall und Landung **spiegeln absichtlich** `game/core/audio/contact.lua` (ein Funke und sein Krachen stimmen überein); ein Test prüft die Übereinstimmung über ein Raster von Fallzeiten und Aufprallgeschwindigkeiten.

## 6. Regeln

* **Duplikate:** Ein Berührungspaar ist **ein** Schlüssel (beide Fahrer melden dasselbe): eine Episode, solange die Ruhezeit 0,12 s nicht überschritten ist, jede weitere Meldung **verlängert** sie und wird verworfen; danach höchstens alle 0,25 s eine Wirkung. Eine Landung liefert **zwei Wirkungsarten** (`landing` und `landing_bonus`), nie zwei Staubwolken. `wall_contact` speist nur `wall_scrape` (Schleifen, nach `tangent_speed`), `significant_collision` den Aufprall; **Quelle des Aufpralls an der Wand ist `significant_collision`**, nicht `wall_contact` (das feuert mehrfach je Frame). `race_incident` ist für Funken zu spät und gehört der Rivalität.
* **Vorrang:** Die Gesamtbudget-Grenze liegt bei 100 % für Signale, 80 % für Rückmeldung, 50 % für Dekoration; ist es voll, fällt **zuerst Dekoration**, dann Rückmeldung weg, Signale zuletzt (getestet mit 10 Plätzen: 5 / 8 / 10 belegt).
* **Fehlende Daten:** fehlt ein Feld, ist das eine Ablehnung mit Grund (`no_data`), **nie ein Fehler**; ein Profil ohne Quelle liefert nie eine Wirkung (`blocked`); eine unbekannte Strecke ist neutral.
* **Kein Rückschreiben:** der Helfer ändert weder die Nutzlast (geprüft: dieselben Felder und Werte nach jedem Aufruf) noch Kart- oder Rennzustand; abgelehnte Aufrufe bauen keine Zeichenketten und legen keine Tabellen an.
* **Neustart und Schnitt:** `gate.reset(state)` vergisst alles (Neustart, Riff-Rewind-Wechsel).

## 7. Riff Rewind: keine Ereignisse in der Wiedergabe

Die Wiedergabe hat einen leeren Bus. **Folge:** Effekte, die nur auf Bus-Ereignissen beruhen, **erscheinen in Wiederholungen nicht**; Effekte, die aus Kart-Zuständen abgeleitet werden (`drifting`, `boost_time`, `grounded`, `brake`, `speed`), erscheinen. Die Spalte „Fallback in der Wiedergabe“ in Abschnitt 2 sagt je Signal, welcher aufgezeichnete Zustand genügt. Absprung, Landung, Drift und Boost sind daraus ableitbar, **Kollision, Box und Gefahr nicht** (`NOT IMPLEMENTED` in der Wiedergabe; das aufzuzeichnen wäre eine Änderung der Rewind-Aufnahme und ist hier nicht Sache der VFX).

**Korrektur dazu (`effects.lua`):** `bind` wurde bei jedem Wechsel und beim Ende der Wiedergabe aufgerufen und hängte jedes Mal vier weitere Zuhörer an einen Bus, der sie schon hatte (Live-Bus nach einer Wiedergabe: 2, nach drei: 4 …). Heute unsichtbar (der Handler setzt nur `burst=6`), aber jeder künftige Handler, der etwas anlegt, hätte mehrfach ausgelöst. Jetzt ein Zuhörer-Satz je Bus und Zustand, Zurücksetzen läuft weiter bei jedem Aufruf.

## 8. Entkopplung

* **Rennen unverändert:** `tests/vfx_events.lua` Abschnitt 10: dasselbe Rennen (12 Fahrer, Seed 731, 14 s) einmal ohne und einmal mit einem Zuhörer, der **jedes** Ereignis der Profile an den Helfer gibt: Endzustand aller Karts (Ort, Tempo, Tore, Fortschritt) und der Ereignisstrom sind **identisch**; der Helfer hat dabei Wirkungen angenommen.
* **Nutzlast unberührt:** derselbe Test vergleicht jede Nutzlast vor und nach dem Aufruf (kein Feld geändert, keins hinzugefügt).
* **Kein Schreiben:** `tests/test_vfx_events.py` verbietet in `game/core/feedback/*.lua`, `core/environment/fx.lua` und `game/render/*.lua` jedes `events.emit(`, jedes Schreiben auf `session.race.*` und auf `karts[...].*`.
* **Keine erfundenen Quellen:** jedes Bus-Profil nennt ein Ereignis, das der Quelltext sendet; jede genannte Zustandsgröße gibt es.

## 9. Blocker und offene Entscheidungen

| Punkt | Status | Folge |
|---|---|---|
| Überholen als Bus-Ereignis | **`BLOCKED`** | die einzige Erkennung hängt am Reaktions-Controller (nicht verlässlich); eine verlässliche gehört in den Rennablauf (Gameplay, eingefroren). Ohne Freigabe kein Überhol-Effekt |
| Drift-Ende ohne Boost | `NOT_IMPLEMENTED` | aus der fallenden Kante von `kart.drifting` ableiten (live und in der Wiedergabe möglich) |
| Position und Oberfläche im Ereignis | nicht vorhanden | Effekt liest `session.karts[driver_id]`, reicht `surface` an den Helfer |
| Kollisionen, Box, Gefahr in der Wiedergabe | `NOT IMPLEMENTED` | die Aufnahme hält sie nicht fest |
| Wand-Ereignisse in der Simulation | `NOT MEASURED` | nur der Motor (Bullet) sendet sie; Zählung nur aus dem Quelltext |
| Startwerte der Profile | `NOT MEASURED` | Budgets, Lebensdauern und Schwellen sind Startwerte; AP-19 misst |
| `max_active` im Spiel gegen die Engine-Emitter | `NOT MEASURED` | der Helfer zählt Wirkungen, nicht Emitter; der Zusammenhang mit dem 64er-Budget (AP-05) wird bei der Anbindung gemessen |

## 10. Tests

| Test | Ergebnis |
|---|---|
| `tests/vfx_events.lua` (15 s): Profile, Quellen, Entprellung gegen den **echten** Kontaktlöser, Wand-Folge, Landung (Raster gegen das Audio), Vorrang und Budget, Qualität/reduziert/Oberfläche/Strecke, fehlende Daten, ein Listener-Satz je Bus, Rennen unverändert | **PASS** (scheitert auf dem alten `effects.lua` am doppelten Listener) |
| `tests/test_vfx_events.py`: Lua-Test, jede Bus-Quelle existiert im Quelltext, fehlende Quellen bleiben fehlend, die bekannten Doppel-Sender, kein Schreiben in Effektcode | **PASS** (5 Tests) |
| Zähllauf `tools/vfx_event_census.lua` 5 Strecken × 200 s | ausgeführt (Abschnitt 3) |
| `./tools/defold build`, `./tools/defold smoke`, `./tools/validate` | **PASS**: Build 0 Fehler; Smoke `RUNTIME PASS` (fünf Fahrer, Bullet-Boden/-Rampe, drei gültige Runden); Validate 347 s, 482 Lua-Dateien, 417 Python-Tests (5 neue), Lua-Suite 124 Module |
| Engine-Lauf der Spielfolge mit dem Helfer | **`NOT TESTED`** (der Helfer hat noch keinen Verbraucher im Spiel) |

## 11. Übergabe an die Folgepakete

| Paket | Nutzt | Hinweis |
|---|---|---|
| AP-07 Driftqualm | Zustand `grip_loss` (`drifting`, `session.tyres`), `drift_start`/`drift_boost` | **Umgesetzt (`03-driving-effects.md`)**: nur Zustand (`drifting`, `drift_tier`, Schlupf aus `vx/vz/yaw`), **kein** Ereignis und **nicht** der Helfer: so gibt es keinen Doppeltrigger, und die Wiedergabe funktioniert; Drift-Ende = Kante des Zustands samt Auslauf |
| AP-08 Oberflächenkontakte | `grip_loss`, `kart.surface`, Wetterzustand | |
| AP-09 Kollisions- und Metallfunken | `collision_kart`, `collision_wall`, `wall_scrape` | **erster Verbraucher des Helfers**; Entprellung und Klassen sind schon da |
| AP-10 Sprung/Flug/Landung | `jump_takeoff`, `landing`, `landing_bonus` | **Umgesetzt (`03-driving-effects.md`, Sprung)**: zweiter Verbraucher des Helfers (`game/core/feedback/jumps.lua`), Puff im Reifenqualm-Feld; `landing_bonus` hat bewusst keine eigene Wirkung; Flug = `grounded` falsch (nichts wird geworfen) |
| AP-11 Zwölf-Fahrer-Prioritäten | `priority`, `global`, `max_active` | nur sichtbare Karts anfragen lassen |
| AP-12 bis AP-16 | `tracks.<id>` | Streckenfaktoren messen und setzen |
| AP-17/18 | `decoration` | erste echte Dekorationsprofile |
| AP-19 | Budgets, `quality` | Startwerte messen |
| AP-20 | `reduced` | Anbindung an die Einstellungen, ohne neue Option (Sprint-2-Schnittstelle) |
| Überholen | `BLOCKED` | Entscheidung des Inhabers |

## 12. Reproduktion und Rollback

```sh
python3 tools/validation/run_lua.py tools/vfx_event_census.lua 200                       # Abschnitt 3 (≈ 11 Min), optional: 60 iron_chorus
python3 tools/validation/run_lua.py tests/vfx_events.lua                                 # ≈ 15 s
python3 -m unittest tests.test_vfx_events
./tools/assets data                                                                      # erzeugt game/content/foundation/vfx.lua aus vfx.json
```

**Rollback:** `git revert` der AP-06-Commits. Wirkung auf das Spiel hat nur die Korrektur in `game/core/feedback/effects.lua` (fünf Zeilen, ein Zuhörer-Satz je Bus); `gate.lua`, `vfx.json`, `vfx.lua`, Tests, Zähler und Doku haben im Spiel keinen Verbraucher.
