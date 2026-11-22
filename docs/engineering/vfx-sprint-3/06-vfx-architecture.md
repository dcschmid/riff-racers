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
| `reduced` | `{by: [Einstellung], mode: off oder calm, scale}` — verhält sich bei einer eingeschalteten Option für reduzierte Effekte; **nur die drei bestehenden Schalter** (`accessibility.reduced_flashing`, `reduced_motion`, `reduced_brightness`), keine neue Option; seit AP-20: Signale (Priorität `signal`) tragen es nicht und das Gate ignoriert es dort, Rückmeldung wird nie unter ihre schwächste Klasse gedämpft, nur Dekoration darf `off` tragen (`07-accessibility.md`) |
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
| Überholen als Bus-Ereignis | **`BLOCKED`** | die einzige Erkennung hängt am Reaktions-Controller (nicht verlässlich); eine verlässliche gehört in den Rennablauf (Gameplay, eingefroren). Ohne Freigabe kein Überhol-Effekt am Bus (AP-17: nur die Zuschauer-Ableitung aus dem Rang, siehe `05-crowd-and-event-reactions.md`) |
| Drift-Ende ohne Boost | `NOT_IMPLEMENTED` | aus der fallenden Kante von `kart.drifting` ableiten (live und in der Wiedergabe möglich) |
| Position und Oberfläche im Ereignis | nicht vorhanden | Effekt liest `session.karts[driver_id]`, reicht `surface` an den Helfer |
| Kollisionen, Box, Gefahr in der Wiedergabe | `NOT IMPLEMENTED` | die Aufnahme hält sie nicht fest |
| Wand-Ereignisse in der Simulation | `NOT MEASURED` | nur der Motor (Bullet) sendet sie; Zählung nur aus dem Quelltext |
| Startwerte der Profile | gemessen in AP-19 (`08-lod-and-budgets.md`) | Budgets, Lebensdauern und Schwellen sind Startwerte; AP-19 hat die Last je Gruppe gemessen und sie nicht verändert |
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
| AP-11 Zwölf-Fahrer-Prioritäten | `priority`, `global`, `max_active` | **Umgesetzt (Abschnitte 13 bis 21)**: Rang je Kart, Platzreserve im Gate, rangbewusster Funkenpool, Kapazität der Sprung-Cues aus dem gemessenen Bedarf |
| AP-12 Iron Chorus, Arena-Atmosphäre | `tracks.<id>.atmosphere` (neu: `cheer`, `confetti`) | **Umgesetzt (`04-metal-world-effects.md`)**: Zustand statt Ereignis (`race.go_serial`, `laps`, `finished`), kein neuer Hörer; die Antwort ist ein Zahlenwert `session.cheer`, den die bestehende Musikenergie von Publikum, Flammen und Leuchtakzenten mitliest; das Konfetti ist ein Stoß des Funkenpools (Rang 3). **Kein** Taktsignal (die hörbare Musik hat Tempo 110, der sichtbare Takt 148 und keine gekoppelte Phase). Muster für AP-13 bis AP-16 |
| AP-13 Razorline Riot, kontrollierte Intensität | `tracks.<id>.atmosphere.strikes` (neu), `cheer.route_landing` und `cheer.energy` (neu), Gate-Profil `press_strike` (Quellentyp `polled`) | **Umgesetzt (`04-metal-world-effects.md` Abschnitt 2)**: ein Zustand, der ein Modul je Bild abfragt und der trotzdem durch das Gate geht (Funken beim Aufschlag der Pressen, aus der Rennuhr und der Zyklusformel von `gimmicks.lua`), kein neuer Hörer; der Schwall von AP-12 mit eigenen Zahlen und dem Auslöser „Landung auf einer Abkürzung“. Muster für Thunderforge (Pressen, Stempel) |
| AP-14 Into the Cathedral, monumentale Tiefe | `tracks.<id>.atmosphere.motes` und `accents` (neu) | **Umgesetzt (`04-metal-world-effects.md` Abschnitt 3)**: zwei Teile aus den Knoten der Strecke (`game/core/environment/depth.lua`): Extra-Ember-Quellen für `fx.new` (der vorhandene Effekt, dasselbe Budget und dieselben Regeln wie die Flammen, Tönung nach dem `play`) und Lichtinseln für `lighting.lua`; ein Tiefenbeleg in der Engine (Quelle unter der Fahrbahn unsichtbar); kein Takt, kein Nebel, keine Geometrie |
| AP-15 Thunderforge, Schmiede, Funken, Dampf | `tracks.<id>.atmosphere.strikes.ids` (neu) und `steam` (neu) | **Umgesetzt (`04-metal-world-effects.md` Abschnitt 4)**: `strikes` benennt die Gefahren (`ids`) und gilt jetzt für die zwei Stahlhämmer; `steam` löst aus den Daten die Schlote der Dampfventile auf (`game/core/environment/steam.lua`) und `fx.lua` spielt dort den vorhandenen Einmal-Staubeffekt (`extras` der Art `puff`) auf der Kante des Zykluszählers der Gefahr, im gemeinsamen Emitter-Budget, getönt nach dem `play`; ohne Schlot kein Puff; kein neues Asset, keine neue Fabrik |
| AP-16 Frostfire Run, Frost ohne Limitüberschreitung | `tracks.<id>.atmosphere.strikes.debris` (neu) und `ash` (neu) | **Umgesetzt (`04-metal-world-effects.md` Abschnitt 5)**: `strikes` kann statt Funken **Eisstücke** des Funkenpools werfen (`debris`, `accent`), für die zwei fallenden Eisschelfe; `steam.lua` hat die zwei Teile `steam` und `ash` (derselbe Puff-Quellentyp von `fx.lua`, die Quelle muss auf der **Seite der Gefahr** stehen; das Puff-Objekt wird vor dem `play` zum Kart gedreht, weil der Staubeffekt nur einen Emitter hat); Kapazität vor und nach mit Imani und zwölf Fahrern in 5.3: kein Limit überschritten, keine Modell-Komponente, keine Fabrik |
| AP-17 Gruppenbasierte Zuschauerreaktionen | `tracks.<id>.atmosphere.crowd` (neu), `cheer.crowd` (entfernt) | **Umgesetzt (`05-crowd-and-event-reactions.md`)**: ein Zustandsleser (`game/core/environment/crowd.lua`, wie `cheer.lua`: Kanten von `race.go_serial`, `laps`, `finished`, `position`, `grounded`; kein Hörer, nichts ins Rennen geschrieben) fasst die springenden Blöcke zu Flächen zusammen und lässt sie auf Start, letzte Runde, Ziel, Überholen und Landung antworten, mit eigener Verzögerung, Stärke und Sprungphase je Block (Hash der Kennung), Priorität, Abklingzeit und höchstens vier Flächen zugleich; kein neues Objekt, keine neue Fabrik; Meisterschaft `NOT IMPLEMENTED` |
| AP-18 Bühnenlicht, Banner und Dekoration | `tracks.<id>.atmosphere.cheer` (jetzt auf allen fünf Strecken; neu: `pass`, `pass_cooldown`, `banner`) | **Umgesetzt (`05-crowd-and-event-reactions.md`, Kapitel 13)**: der Schwall von AP-12/13 auf Cathedral, Thunderforge und Frostfire, das Überholen als kleiner Auslöser (`game/core/environment/passes.lua`, die Definition der Tribünen), das Flattern der Banner als zweites Schwingen auf dem Drehpunkt (`life.lua`, ohne Neustart der nativen Animation) und die Korrektur, dass native Animationen ohne `music_gain` bei jedem Energiewechsel neu starteten; kein neues Objekt, kein Shader, keine Änderung an `lighting.lua` |
| (geplant, nicht umgesetzt) | `decoration` | erste echte Dekorationsprofile (der frühere Plan „AP-17/18“) |
| AP-19 Sichtbarkeits-LOD und Effektbudgets | `quality`-Schlüssel (unverändert), `life.lua`/`fx.lua` (Entfernung) | **Umgesetzt (`08-lod-and-budgets.md`)**: die Last jeder Effektgruppe im Profiler der Engine gemessen (keine Dekorationsgruppe belastet eindeutig), die harte Kante der Klassen-Requisiten durch ein 30-m-Band und eine Ratenbegrenzung ersetzt (A/B in der Engine: Sprünge in 49 bis 98 von 125 s gegen 0), die Entfernung auf den nächsten Menschen-Kart (Koop); kein neues Objekt; Budgets und Prioritäten in Abschnitt 9 |
| AP-20 Anbindung an die Barrierefreiheit | `reduced`, `game/core/environment/comfort.lua` | **Umgesetzt (`07-accessibility.md`)**: ein Adapter liest die drei bestehenden Einstellungen von Sprint 2 (nur Helligkeit → Blitze, nur Bewegung → Bewegung, beides → eine der beiden) und ist die einzige Stelle der Effekte dafür; reduziert wird nur Dekoration (Blitzspitze ×0,4, Pulsieren ×0,4, dekorative Quellen und Konfetti halb, Schwell, Fahnen, Gruppenreaktionen); Warnungen, Hindernis-Rückmeldung (nie unter der schwächsten Klasse), Signale und Fahrphysik nie; `reduced` aus den fünf Signal-Profilen entfernt; keine neue Option, kein Menü, kein HUD |
| AP-21 / AP-22 Sichtbarkeit, Benchmarks | keine Änderung der Architektur | **Abnahme und Messung** (`07-accessibility.md` Teil 2, `09-performance.md`): AP-22 weist im Referenzszenario Iron Chorus gegen `f4e953f` +7,4 % Median-Frametime nach (Hauptthread); die Zuordnung zu einer Gruppe ist offen (`BLOCKED`); einzige Änderung am Spiel: zusätzliche Ergebnisfelder des Entwicklungsmoduls `render_benchmark.lua` |
| AP-23 Langzeittest und Regression | `cheer.lua` | **Abnahme** (`10-regression-tests.md` Teil A): Gameplay-Freeze auf drei Wegen belegt (Statik, Hash des Rennzustands in drei Armen, Engine alt gegen neu) und am Endstand wiederholt; Langzeit in 35 Engine-Läufen ohne Absturz und ohne Shader-/Factory-/Skriptmeldung; **ein Fehler gefunden, behoben und in der Engine bestätigt:** `cheer.lua` las in der Riff-Rewind-Wiedergabe `d.laps` (die Szene der Wiedergabe hat keine Runden) und brach in jedem Bild ab; der Schwall überspringt in einer Wiedergabe den Ereignis-Block; F-02 (Speicherstufen von Besuch zu Besuch, auch auf dem Stand vor Sprint 3) eingeordnet; Audio-Pegel auf HEAD 0,12 dB im RMS unter der Basis (Ursache offen, F-13); Status **PARTIAL** (Spieler-Boxenstopp, Koop, Release-Engine `NOT TESTED`) |
| AP-24 Abschluss, Rollback, Integration | keine | **Abschluss** (`SPRINT-3-ABSCHLUSSBERICHT.md`, `11-open-issues.md`, `12-rollback.md`, Belege in `integration/`): Sprint 3 **nicht `DONE`**, Status `PARTIAL` (die 18 Quell-Abnahmekriterien nicht lieferbar, acht Pakete `PARTIAL`); alle 609 geänderten Dateien gegen die Konfliktmatrix geprüft (13 außerhalb der eigenen Bereiche, alle erklärt, eine dritte benannte Ausnahme gefunden); Rollback ausprobiert: alle Commits, Merge-Commit und jede Stufe der Leiter exakt, ein Paket allein nur eingeschränkt |
| Überholen | `BLOCKED` | Entscheidung des Inhabers (AP-17: die Zuschauer leiten es allein aus dem Rang ab, ohne Bus-Ereignis und ohne den Rennablauf zu berühren; `05-crowd-and-event-reactions.md` Abschnitt 6) |

## 12. Reproduktion und Rollback

```sh
python3 tools/validation/run_lua.py tools/vfx_event_census.lua 200                       # Abschnitt 3 (≈ 11 Min), optional: 60 iron_chorus
python3 tools/validation/run_lua.py tests/vfx_events.lua                                 # ≈ 15 s
python3 -m unittest tests.test_vfx_events
./tools/assets data                                                                      # erzeugt game/content/foundation/vfx.lua aus vfx.json
```

**Rollback:** `git revert` der AP-06-Commits. Wirkung auf das Spiel hat nur die Korrektur in `game/core/feedback/effects.lua` (fünf Zeilen, ein Zuhörer-Satz je Bus); `gate.lua`, `vfx.json`, `vfx.lua`, Tests, Zähler und Doku haben im Spiel keinen Verbraucher.


---

# AP-11: Zwölf-Fahrer-Prioritäten und Kapazität

Stand: 2026-11-19. Paket AP-11 (Phase F, Größe S). Alle Zahlen stammen aus Läufen dieses Pakets (`tools/vfx_field_census.py`, die Zähler des Spiels `CAPFX` und der Profiler der Engine, Tests) oder tragen ihre Herkunft. Fehlendes heißt `NOT MEASURED`, `NOT TESTED` oder `NOT IMPLEMENTED`.

## 13. Kurzfassung

* **Es gab schon Prioritäten, nur keine, die nach dem Spieler fragten.** Umgebungs-Emitter spielen nächster-zuerst (52 von 64 Emittern, AP-05), die GPU-Felder blenden nach der Entfernung zum verfolgten Kart aus (34 bis 78 m, hinter der Kamera nichts), der Funkenpool hat 18 Einträge, das Cue-Gate staffelt Signal vor Rückmeldung vor Dekoration. **Was fehlte:** welches Kart die Platzgrenzen füllt, entschied die Reihenfolge der Ereignisse.
* **Gemessen in dichten Rennen (12 KI-Karts, fünf Strecken × 100 s, plus ein Paket aus zwölf Karts vor einer Rampe):** höchstens 6 bis 11 der 12 Karts liegen im Bereich der GPU-Felder, höchstens 3 bis 5 davon rauchen; der Funkenpool war auf **drei von fünf Strecken voll (18 von 18)**; die Partikel-Effekte der Engine erreichten 8 bis 26 (Razorline Riot und Iron Chorus **am Budget**: 26 Effekte = 52 Emitter); Spielobjekte 1 821 bis 2 119 (**konstant**); Zeichenaufrufe 306 bis 350.
* **Zwei echte Engpässe, beide nur bei dichtem Feld:** (1) im Funkenpool nahm auf Razorline Riot ein Funkenstoß eines anderen Karts dem **Spielerkart zwei seiner Funken** weg; (2) die Absprung- und Landungs-Cues hatten bei der Standardqualität (0,7) **vier** Plätze, der gemessene Bedarf ist **sechs** gleichzeitig (Razorline Riot): vier Cues gingen verloren, **alle von Karts innerhalb von 25 m um den Spieler**.
* **Kleinster Mechanismus (keine neue Architektur, kein neuer Hörer, kein neues Objekt):** (a) jedes Kart bekommt einen **Rang** (3 = ein Menschen-Kart, 2 = innerhalb von 25 m um eines, 1 = sonst im Wirkbereich); (b) das Gate hält **den letzten Platz** einer Art für den Rang 3 frei und lässt Rang 2 höchstens 85 %, Rang 1 höchstens 65 % der Plätze (`vfx.json global.relevance`); (c) der Funkenpool lässt einen Stoß **nie** einem Funken eines wichtigeren Karts den Platz nehmen; (d) die Kapazität der beiden Sprung-Arten steigt von 6 auf 8 (bei Standardqualität 6 Plätze: der gemessene Bedarf).
* **Nachgewiesener Nutzen (Engine, dasselbe Rennen vorher und nachher):** Razorline Riot: **0 statt 2** Funken des Spielers genommen, 22 statt 20 angenommene Sprung-Cues, **2 statt 4** verlorene Cues naher Karts; Thunderforge: **0 statt 2** verlorene Cues; die übrigen Strecken unverändert (kein Engpass). **Zwölf Fahrer bleiben aktiv**, keine Gegner-KI, kein Spielzustand berührt.
* **Keine Runtime-Limits geändert:** `game.project` unberührt; die Engine-Grenzen (64 Emitter, 18 Funken, die GPU-Felder) bleiben, geändert sind nur Daten der eigenen Cue-Budgets in `vfx.json`.

## 14. Was es schon gab (Bestand, Quelltext geprüft)

| Ebene | Regel | Quelle |
|---|---|---|
| Umgebungs-Emitter (Glut, Rauch, Funken der Strecke) | nächster-zuerst innerhalb von 110 m (× Qualität) um das Spielerkart, höchstens 26 Effekte (52 von 64 Emittern), ein Effekt behält seinen Platz, bis er außer Reichweite ist, ausklingende zählen mit (7 s) | `game/core/environment/fx.lua` |
| GPU-Felder (Reifenqualm und Staub, Gischt, Spuren) | je Kart feste Vierecke (zwölf Karts), Ausblendung 34 bis 78 m vom verfolgten Kart, hinter der Kamera (9 m hinter dem Kart) nichts, ein Feld ohne Quelle wird nicht gezeichnet | `game/render/tyre_smoke.lua`, `weather_spray.lua` |
| Funkenpool | 18 Einträge; frei, dann Dekoration, dann Kontaktfunken mit der kürzesten Restzeit | `game/core/feedback/effects.lua` |
| Cue-Gate (Funken, Puffs) | je Art `max_active` × Qualitätsanteil, Gesamtbudget 24 (Signal 100 %, Rückmeldung 80 %, Dekoration 50 %), Entprellung, reduzierte Darstellung | `game/core/feedback/gate.lua` |
| Reichweite der Cues | nur Karts näher als 60 m (Funken) und 80 m (Puffs) an einem **Menschen-Kart** | `hits.lua`, `jumps.lua` |
| Last | die automatische Qualität (`game/render/auto_quality.lua`) und die Qualitätsanteile `particles`, `sparks`, `smoke` (Standard 0,7 / 0,7 / 0,65) skalieren Dichte und Budgets | `game/render/quality*.lua` |

## 15. Gemessen: Kapazität im dichten Feld

Methode: **eine Engine je Strecke** (Vulkan, Radeon 890M, 1280×720), das KI-Feld fährt (`racing.autoplay`, Seed 731, Stufe `headliner`, trocken), 100 s Renndauer; die Zähler der Engine (`racing.profile_census`, jede Sekunde: `rmtp_ParticleFx`, `rmtp_ParticleVertexCount`, `rmtp_GOInstances`, `rmtp_DrawCalls`) und die des Spiels (`racing.cap_fx`, `CAPFX` alle 0,5 s: Karts im Feldbereich, Karts mit Qualm, Staub oder Puff, lebende Einträge des Funkenpools, Summen beider Gates). Dazu ein **Paket auf Anweisung**: alle zwölf Karts auf der Geraden vor der Razorline-Rampe (30 s), der dichteste Augenblick, den ein Rennen bringen kann. „Im Feldbereich“ = die Regel des GPU-Feldes (näher als 78 m am Menschen-Kart und höchstens 9 m hinter ihm).

| Strecke | Karts im Feldbereich (max / p95) | davon mit Qualm, Staub oder Puff | Funkenpool lebend (max / p95) | davon Kontaktfunken | Partikel-Effekte der Engine (max) | Partikel-Eckpunkte (max) | Spielobjekte | Zeichenaufrufe (max) |
|---|---|---|---|---|---|---|---|---|
| Iron Chorus | 8 / 7 | 5 | 12 / 8 | 3 | 24 | 948 | 2 025 | 306 |
| Razorline Riot | 8 / 6 | 4 | **18** / 8 | 18 | **26** | 2 220 | 2 092 | 330 |
| Into the Cathedral | 8 / 8 | 4 | **18** / 8 | 14 | 15 | 408 | 2 107 | 309 |
| Thunderforge | 6 / 5 | 5 | **18** / 10 | 14 | 8 | 4 116 | 1 821 | 331 |
| Frostfire Run | 11 / 6 | 3 | 14 / 8 | 8 | 21 | 11 088 | 2 119 | 342 |
| Zwölfer-Paket (Razorline) | **12** / 4 | **11** | 8 / 6 | 3 | 20 | 1 992 | 2 092 | 350 |

**Lesen:** die Spielobjekte sind **statisch** (jeder Effekt ist beim Laden angelegt, der Verlauf ändert sie nicht: 1 821 bis 2 119 je Strecke, Abschnitt 19), die GPU-Felder kosten je Bild gleich viel, ob zwölf oder ein Kart raucht (feste Vierecke, nur Ausblendung). Wirklich **veränderlich** sind der Funkenpool (bis 18), die Partikel-Effekte der Umgebung (bis 26 am Budget), die Cue-Plätze und die Zahl der Karts mit sichtbarem Qualm (bis 11 im Paket, 3 bis 5 im Rennen). Eckpunkte von Frostfire Run: der Schnee (Rückfall-Niederschlag, vier Kopien).

**Der Bedarf der Cues** (dieselben Läufe mit **aufgehobenen Grenzen**, `racing.cap_fx_unbounded`: wie viele Cues einer Art waren gleichzeitig am Leben): Landung (Puff) 6 Razorline Riot / 5 Thunderforge / 4 Frostfire Run / 3 Paket / 2 Cathedral / 1 Iron Chorus; Absprung 6 / 5 / 3 / 3 / 1 / 1; Landefunken höchstens 3; Kart-Kontakt höchstens 3 (Thunderforge); Wand 1. Die Standardqualität (0,7) gibt von sechs Plätzen **vier** (`⌊6 · 0,7 + 0,5⌋`): bei Landung und Absprung ist der Bedarf **größer als die Grenze**, bei allen anderen Arten nicht.

## 16. Befunde und Mechanismus

| Nr. | Befund (Engine, Vorher-Lauf) | Wirkung |
|---|---|---|
| P-1 | Razorline Riot: **zwei Funken des Spielerkarts** wurden von Stößen anderer Karts übernommen (Pool voll, der neue Stoß nimmt den mit der kürzesten Restzeit, gleich wessen) | der Spieler verliert Sicht auf **seinen** Kontakt zugunsten eines Gegner-Kontakts |
| P-2 | Absprung- und Landungs-Cues: Grenze 4, Bedarf 6; auf Razorline Riot **vier** Cues verloren (alle Karts innerhalb von 25 m), auf Thunderforge zwei (weiter weg) | sichtbare Nachbarn ohne Puff, während ein Kart weiter weg ihn hat (wer zuerst kam) |
| P-3 | die Nähe zählt nur zum **Menschen-Kart** (`session.humans`), nicht danach, ob der Kontakt dem Spieler **gehört** | kein Fehler, aber ohne Rang ist kein Vorrang möglich |

**Mechanismus (`hits.relevance`, `gate.accept(..., relevance)`, `effects.claim(state, rank, stamp)`):**

| Teil | Regel | Datei |
|---|---|---|
| Rang | 3 = das Kart **ist** ein Menschen-Kart (Co-op: beide), 2 = innerhalb `relevance.near_radius` (25 m) um eines, 1 = sonst innerhalb der Reichweite (60 / 80 m), nichts darüber; ein Kart-Kontakt hat den **höheren** Rang seiner beiden Karts | `hits.lua` |
| Gate | ein Cue vom Rang 2 darf höchstens `near` (0,85), vom Rang 1 höchstens `far` (0,65) der Plätze einer Art füllen, **nie den letzten** (der gehört dem Rang 3); eine Art mit **einem** Platz bleibt „wer zuerst kommt“; das Gesamtbudget wird mit denselben Anteilen gekürzt; Grund der Ablehnung `reserved` (gezählt wie `kind_full`) | `gate.lua` |
| Pool | ein Stoß nimmt **nie** einen Funken eines wichtigeren Karts und **nie** einen seines eigenen Stoßes; weit entfernte Stöße (Rang 1) nehmen auch nicht die stehenden Funken des Spielers; kein Platz: die Funken werden nicht gezeichnet (`denied`, gezählt) | `effects.lua` |
| Kapazität | `jump_takeoff` und `landing`: `max_active` 6 → 8 (6 Plätze bei Qualität 0,7 = gemessener Bedarf) | `vfx.json` |
| Entwicklerwerkzeuge | `CAPFX`-Zeile, `racing.cap_fx`, `racing.cap_fx_unbounded` (nur Entwicklung, schreibt nichts ins Rennen) | `game/main/devcap.lua`, `tools/vfx_field_census.py` |

**Warum klein:** kein Manager, keine Warteschlange, kein neuer Zuhörer, kein neues Objekt; der Rang kostet **6 µs** für zwölf Karts je Aufruf (`tools/vfx_surface_bench.lua`, Lua 5.4: Obergrenze), das Gate mit Rang so viel wie ohne. Ohne Rang (nil) verhält sich das Gate **wie vor AP-11** (Tests aller früheren Pakete laufen unverändert).

## 17. Vorher / nachher (Engine, dasselbe Rennen: Seed 731, 100 s je Strecke)

| Strecke | Funken des Spielers genommen (Rang 3) | Cues verloren: Spieler / nah / fern | Sprung-Cues angenommen | Ablehnungen der Sprung-Cues | nicht gezeichnete Funken (ferne Stöße, Pool voll) |
|---|---|---|---|---|---|
| Iron Chorus | 0 → 0 | 0 / 0 / 0 → 0 / 0 / 0 | 4 → 4 | — → — | 0 → 0 |
| Razorline Riot | **2 → 0** | 0 / 4 / 0 → 0 / **2** / 0 | **20 → 22** | `kind_full` 4 → `reserved` 2 | — → 0 |
| Into the Cathedral | 0 → 0 | 0 / 0 / 0 → 0 / 0 / 0 | 15 → 15 | — → — | 0 → 0 |
| Thunderforge | 0 → 0 | 0 / 0 / **2** → 0 / 0 / **0** | **22 → 24** | `kind_full` 2 → — | — → 6 |
| Frostfire Run | 0 → 0 | 0 / 0 / 0 → 0 / 0 / 0 | 18 → 18 | — → — | 0 → 0 |
| Zwölfer-Paket | 0 → 0 | 0 / 0 / 0 → 0 / 0 / 0 | 10 → 10 | — → — | 0 → 0 |

**Lesen:** (1) der Spieler verliert **keine** Funken und **keine** Cues mehr an andere (P-1, P-2); (2) die **zwei** verbleibenden Verluste auf Razorline Riot sind Cues naher Karts, die der gehaltene letzte Platz kostet (`reserved`): der Preis des Vorrangs, kleiner als die vier vorher; (3) die sechs Funken auf Thunderforge sind **ferne** Stöße (Rang 1), die nicht gezeichnet wurden, weil der Pool von näheren Funken belegt war: so gewollt; (4) in einem Rennen **ohne** Engpass ändert sich nichts. Die Bildzeiten dieser Läufe (Profiler an) schwanken je Lauf stärker als jede Wirkung des Mechanismus (Frostfire Run 76 → 112 Bilder/s zwischen **gleichen** Läufen): **nicht vergleichbar**, der Beleg für die Kosten ist die CPU-Messung (Abschnitt 16) und die unveränderte Zahl der Objekte, Emitter und Zeichenaufrufe.

## 18. Sichtbarkeitswechsel, Auslauf, Konsistenz der zwölf Karts

Geprüft in `tests/vfx_priority.lua` gegen den echten Renderer-Code (`tyre_smoke.sample`/`apply`) und die Reifenzustände:

* **Stetig:** die Ausblendung eines Karts sinkt mit der Entfernung von 1 auf 0 **ohne Stufe** (größte Änderung je 2 m: unter 0,2); ein Kart, das den Bereich verlässt und wiederkommt, hat **dieselbe** Ausblendung wie vorher, seine Verlaufsdaten bleiben erhalten (nichts springt ins Bild).
* **Konsistent:** zwölf rauchende Karts um das verfolgte: genau die Karts im Feldbereich werden gezeichnet; spiegelbildlich gestellte Karts haben dieselbe Ausblendung; jedes Kart hat seine eigenen Hüllkurven.
* **Auslauf:** raucht kein Kart mehr, läuft die Zeichnung noch **unter 2,1 s** (der Verlauf reicht 1,75 s zurück) und wird dann **übersprungen** (`active` falsch); ein Kart hinter der Kamera (mehr als 9 m hinter dem verfolgten) wird nicht gezeichnet, 8,5 m dahinter schon (die einzige Stufe im Bild liegt hinter der Linse).
* **Pool:** nie mehr als 18 lebende Funken, kein neues Objekt (18 Objekte bei `effects.new`), deterministisch bei gleicher Reihenfolge.

## 19. Leck-Prüfung (Ereignisse, Emitter, Objekte)

* **Hörer:** AP-11 fügt **keinen** Hörer und kein Ereignis hinzu; die Zählung je Bus bleibt (`tests/vfx_events.lua`: `land` 3, `jump` 1, `significant_collision` 1, `wall_contact` 1; auch nach mehrfachem Binden und in der Wiedergabe).
* **Objekte:** der Pool bleibt die einzige Quelle (`tests/test_vfx_sparks.py`, `tests/test_vfx_priority.py`: ein `factory.create`); die Spielobjekte sind in allen Läufen **konstant** (Tabelle in Abschnitt 15).
* **Emitter und Komponenten über Neustarts, in der Engine** (`tools/vfx_lifecycle_run.py`, wie AP-05: je Strecke Rennen, Drift, Pause, Weiter, **zwei Neustarts** mit Pause → NEUSTART, Wechsel der Strecke; Engine-Zähler und `/scene_graph`): die Szene hat auf **allen fünf Strecken** vor, nach dem ersten und nach dem zweiten Neustart **dieselben** Zahlen an Spielobjekten, Modellen, Fabriken, Partikel-Komponenten und Kollisionsobjekten, und sie sind **gleich denen des Laufs von AP-05** (Iron Chorus 2 025 / 270 / 127 / 87 / 1 093; Razorline Riot 2 092 / 290 / 135 / 104 / 1 113; Cathedral 2 107 / 283 / 137 / 81 / 1 147; Thunderforge 1 821 / 278 / 140 / 32 / 925; Frostfire Run 2 119 / 292 / 137 / 95 / 1 160). Der Spitzenwert der laufenden Partikel-Effekte ist wie dort 24; 203 Zählerzeilen, 0 Fehler, 0 Protokollauffälligkeiten. Der Engine-Zähler `rmtp_Resource` liegt um **konstant 6** über dem Lauf von AP-05 (3 646 / 3 696 / 3 758 gegen 3 640 / 3 690 / 3 752: die Lua-Module der Pakete AP-07 bis AP-11 sind Ressourcen), wächst aber im Lauf nicht. Rohdaten: `lifecycle/ap11-run.json`.

## 20. Grenzen, offene Punkte, Übergabe

* **Der Rang kennt nur Menschen-Karts und Entfernung.** Ob ein Kart **im Bild** ist, ist nicht bekannt (die Reichweite ist eine Kugel um den Spieler, keine Sichtpyramide); `NOT IMPLEMENTED` (bräuchte die Kameramatrix im Verbraucher).
* **Last:** eine zusätzliche Lastregel gibt es **nicht**: die gemessenen Spitzen liegen unter allen Grenzen oder am bewussten Budget (Emitter 26 von 26, Pool 18 von 18, Cues bis zum gemessenen Bedarf). Reicht ein Gerät nicht, übernimmt die automatische Qualität (Anteile `particles`, `sparks`, `smoke`); **auf Hardware unter der Radeon 890M `NOT MEASURED`**.
* **Frostfire Run bei Schnee, Regen auf Thunderforge, Co-op-Splitscreen:** die Läufe sind trocken (Wetter aus) und Einzelspieler; Co-op ist im Rang (zwei Menschen-Karts) getestet, in der Engine `NOT TESTED`.
* **GPU-Zeit:** `NOT MEASURED` für den Mechanismus (er ändert keine Zeichenaufrufe; die Zahlen der Engine sind unverändert).
* **Übergabe:** AP-12 bis AP-16 setzen `tracks.<id>.intensity` und `max_active_scale` mit den Zahlen aus Abschnitt 15 (Bedarf je Strecke); AP-19 (Budgets) kann `relevance.near` und `far` je Qualitätsstufe verfeinern.

## 21. Dateien, Befehle, Rollback

```sh
python3 tools/validation/run_lua.py tests/vfx_priority.lua                                    # Rang, Gate, Pool, GPU-Feld, Paket
python3 -m unittest tests.test_vfx_priority
tools/vfx_field_census.py run --out DIR [--tracks razor_pack,iron_chorus,...] [--seconds 100] [--label before|after] [--extra racing.cap_fx_unbounded=1]
python3 tools/validation/run_lua.py tools/vfx_surface_bench.lua HEAD                          # CPU des Rangs
./tools/assets data                                                                           # vfx.lua aus vfx.json
```

Geändert: `game/core/feedback/{hits,gate,jumps,effects}.lua`, `game/render/tyre_smoke.lua` (nur zwei Konstanten herausgeführt), `game/content/foundation/vfx.json`, `vfx.lua`, `game/main/devcap.lua` (nur Entwicklung); neu: `tests/vfx_priority.lua`, `tests/test_vfx_priority.py`, `tools/vfx_field_census.py`. **Rollback:** `git revert` der AP-11-Commits; ohne sie gilt „wer zuerst kommt“ wie vorher, das Gate ohne Rang ist unverändert.
