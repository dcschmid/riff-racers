# Sprint 4 (Audio) — Teilbereich D: Reifen, Oberflächen und Physik-SFX

Dieses Dokument wächst mit den Paketen des Teilbereichs D (S4-16 bis S4-19). Der erste Abschnitt ist **S4-16: Oberflächen- und Wetteraudio-Matrix**; die Abschnitte für Reifenrollen/Drift/Bremsen (S4-17), Sprung/Flug/Landung (S4-18) und Kollisionen (S4-19) stehen dort, wo diese Pakete sie anlegen.

Kennzeichnung: **VERIFIED** = gemessen oder an Dateien/Code belegt; `NOT MEASURED` / `NOT TESTED` nach den gemeinsamen Regeln. Gehört habe ich nichts: jedes „klingt“ unten ist eine Rechnung oder eine Zahl. Die Hörproben (Kerb-Dateien, S4-12 und S4-15) hat der Inhaber am 2026-11-24 vorläufig freigegeben („hör proben sind erstmal freigegeben“).

---

## S4-16 — Oberflächen- und Wetteraudio-Matrix

Stand: 2026-11-24, Basis `a70c4eb`. Lieferung: `surface-audio-matrix.csv` (die Matrix), dieses Dokument, `game/core/audio/ground.lua` (neu), Änderungen in `feedback.lua`, `weather.lua`, `session.lua`.

### 1. Kurzfassung

1. **Befund:** Das Spiel kennt auf diesen fünf Strecken **sieben Böden** (Sprint-3-Klassifizierung `game/core/track/material.lua`: asphalt, pit, route, metal, kerb, deck, ground) und **sechs Straßenzustände** (HUD-Wörter DRY, DAMP, WET, SNOW, PACKED, ICE aus `game/core/weather/lines.lua`). Schotter, Sand und Gras **gibt es nicht** (`material.lua` sagt es, ein Test pinnt es). Drei Rollklänge (`surface_road/metal/offroad`) und fünf Wetterklänge decken das ab; **kein Klang war einem Zustand zugeordnet, der nicht existiert**, aber zwei Dinge waren nicht so, wie es der Auftrag verlangt: die Wetterschichten lasen nur das **globale** Wetter (nicht die Fahrbahn unter dem Kart), und der Rollklang folgte **jedem** Grenzübergang (Zittern an der Kante: 680 Klassenwechsel in 20 s; Pendeln über den Rand: 15 Stimmenstarts und 14 Stopps in 20 s).
2. **Änderung:** ein einziger Bodenkontakt-Emitter bleibt (`feedback.lua`), liest jetzt die Sprint-3-Klasse und bekommt **Mindestdauer** (0,10 s), **Nachlauf** (0,5 s) und **Rückfälle** (`ground.lua`); die Wetterschichten (`weather.lua`) lesen die **lokale Fahrbahn** (dieselben Zahlen wie Grip und HUD) und fragen die Klasse des einen Emitters. Kein neuer Klang, kein neuer Emitter, kein Eingriff in Fahrphysik, Wetter oder Rennen.
3. **Gemessen:** 261 Prüfungen im Referenz-Lua (245 in der LuaJIT-Spur der Engine), darunter alle Grenzszenarien auf der **echten** Geometrie der fünf Strecken, echte Runden auf allen fünf (der Rollpegel ist bitgleich zum alten Verhalten) und die Isolation der Simulation; **15 Gegenproben**, die alle fallen; im alten Emitter dieselben Szenarien: §6.2.
4. **In der echten Engine:** Grenzversuche mit dem echten Bullet-Kart auf allen fünf Strecken (6 Überfahrten des Fahrbahnrands je Strecke, 12 Klassenwechsel für 12 echte Wechsel, keine zusätzlichen), Wetterfahrten unter Starkregen und Schnee (lokale Fahrbahn gelesen, Rückfall bei gesperrtem Wetter), ein volles Rennen mit Mitschnitt: ohne Engine-Fehler, ohne Stimmen-Leck, §6.4.
5. **Offen / nicht belegt:** **kein eigenes Hörurteil von mir** (die Hörproben des Kerbs hat der Inhaber am 2026-11-24 vorläufig freigegeben, §10.5; das Verhalten an den Grenzen und die Wetterschichten hat keine Hörprobe); Absorption eines Kerb-Streifens ist in der Engine bei `a9a34ad` nicht aufgetreten (Szenarien auf der echten Geometrie belegen sie; die Neuaufnahme nach dem Kerb-Klang zählt einmal einen absorbierten Wechsel: §10.4); wie Menschen den Kerb befahren, ist nicht gemessen; kein eigener Eisklang (S4-26); Rewind-Wiedergabe nicht in der Engine geprüft (§8).
6. **Freigaben:** keine. `game.project` unberührt, kein neues Asset, kein globales Limit. (Stand des Pakets bei `a9a34ad`. **Danach** hat der Auftraggeber den Kerb-Klang verlangt: das ist ein neues Asset und steht in §10.)
7. **Rollback:** `git revert` der S4-16-Commits (§9).

### 2. Ausgangslage (VERIFIED)

**Wer macht welchen Bodenklang (vor S4-16):**

| Modul | Eingang | Ausgang |
|---|---|---|
| `feedback.lua` | `k.surface` (`query.surface`: nur `road` oder `offroad`), Metall-Override aus `session.routes[i].active` und `metal_routes` | Schleifen `surface_road` / `surface_metal` / `surface_offroad`, Pegel `gain × min(1, v/35)`, mit 0,15 s geglättet; `drift_loop` mit Pegel je Boden |
| `weather.lua` (Audio) | **globales** `session.weather` (`road_wetness`, `snow_amount`), `k.surface ~= "offroad"` | `wx_tire_wet`, `wx_snow_swish` (Schleifen), `wx_splash` (Ereignisse `puddle_splash`, `hydroplane`), `wx_rain_*` |
| `tyres.lua` (Audio) | `session.tyres[i]` (Sprint-3-Sichtzustand der Reifen) | `tyre_skid`, `disc_sizzle`, `tyre_lockup` — **nicht vom Boden abhängig**, S4-17 |

**Was es wirklich gibt** (aus den Daten abgeleitet, `tools/audio_pipeline/surface_matrix.py facts`; die Böden mit dem echten Klassifizierer über die echte Geometrie gemessen, dasselbe Raster wie `tests/track_material.lua`):

| Zustand | iron_chorus | razorline_riot | cathedral_of_ash | machine_reign | frostfire_run |
|---|---|---|---|---|---|
| asphalt, pit, kerb, deck, ground | ja | ja | ja | ja | ja |
| Route (nicht Metall) | amp_cut, backstage_cut | — | cloister_cut, broken_gallery | broken_bridge | high_road, glacier_cut |
| **Metallroute** (`metal_routes`) | — | catwalk_cut | — | furnace_cut, maintenance_cut | hellfire_leap |
| Regen (Regenleiter) / nasse Fahrbahn | ja | ja | ja | ja | nur Schmelzwasser (Tauwetter) |
| Schnee, Festschnee | — | — | — | — | ja |
| Eisfleck, **Frostzonen** | — | — | — | — | ice_lake, ice_shelf, ice_glaze (Grip 0,74 / 0,70 / 0,72) |
| Pfützen (Anzahl) | 13 | 18 | 20 | 14 | 0 |
| Dach (Schutzbox) | 1 | 0 | 1 | 0 | 0 |

**Was es nicht gibt:** Schotter, Sand, Gras (`material.lua`: „nothing in the track data tells them from the floor“). Die drei Rollklänge sind CC0-Quellen ohne Schotter-Anspruch: `surface_road` = ein Kart-Rollgeräusch (`Karting.flac`, freesound), `surface_metal` = `rattle1.wav`, `surface_offroad` = `mechanical1.wav` (OpenGameArt, „Mechanical Sounds“). **`surface_offroad` ist also kein Schotter, sondern die Textur des Kerbs, des Schulterdecks und des Arenabodens** (seit dem Kerb-Klang, §10, nur noch die des Decks und des Bodens; der Kerb hat `surface_kerb`).

**Was die KI tut (gemessen):** Auf je einer echten Lua-Physik-Runde aller fünf Strecken (76,8 / 80,0 / 98,5 / 101,6 / 104,6 s) bleibt das Kart **100 % der Zeit auf Asphalt**: 0 Materialwechsel, 0 Wechsel der Oberfläche. Die aufgezeichnete echte Engine-Fahrt von S4-10 (Iron Chorus, 90 s, 1800 Zeilen) hat 0 Wechsel, die Wandkontakt-Aufnahme genau einen echten (Fahrbahn → Gelände). Grenzflächen kommen im Rennen mit KI also selten vor und müssen mit geskripteten Fahrten getestet werden.

**Das alte Verhalten an den Grenzen** (geskriptetes Kart auf der echten Geometrie, alle fünf Strecken, Zahlen in §6.2): jeder Grenzübergang wurde sofort weitergegeben. Das Zittern auf der Kante (3 cm, 60 Hz) wechselte das Oberflächenwort **680-mal in 20 s** (der Pegel war durch die 0,15-s-Glättung ruhig, aber `state.surface` — gelesen vom Driftpegel und vom Nassgeräusch — flackerte); ein Streifen des Kerbs von 0,08 s startete und stoppte eine Offroad-Stimme; ein Pendeln mit 0,77 Hz (das Schnellste, was das Kart kann) startete die Rollschleifen **15-mal neu**, 14-mal gestoppt.

### 3. Die Matrix

`surface-audio-matrix.csv` (20 Zeilen, erzeugt von `tools/audio_pipeline/surface_matrix.py write`, Spalten: `row_id, family, real_state, source, tracks, sound_ids, emitter, level, transition, fallback, status, owner_pkg, evidence`). **Jede** Strecken-Spalte ist abgeleitet, nicht getippt; `surface_matrix.py check` prüft: die CSV ist die erzeugte, jede Quelle/Evidenz (`src:`, `json:`, `test:`) trifft zu, jeder Klang der Domäne hat eine Zeile, jeder registrierte Klang, den `weather.lua` oder die Rollklang-Inhalte nennen, steht in einer Zeile, kein Zustand mit Klang existiert auf keiner Strecke, ein Zustand ohne Existenz hat keinen Klang.

| Zeile | Zustand | Klang | Strecken | Status |
|---|---|---|---|---|
| G-01 | asphalt | `surface_road` | alle fünf | COVERED |
| G-02 | pit (Boxengasse, Vorfeld) | `surface_road` | alle fünf | COVERED |
| G-03 | Route, nicht Metall | `surface_road` | iron_chorus, cathedral_of_ash, machine_reign, frostfire_run | COVERED |
| G-04 | **metal** (Metallroute) | `surface_metal` | razorline_riot, machine_reign, frostfire_run | COVERED |
| G-05 | kerb | `surface_kerb` (seit §10; vorher `surface_offroad`) | alle fünf | COVERED |
| G-06 | deck (Schulterdeck, erhöhter Abschnitt) | `surface_offroad` | alle fünf | COVERED |
| G-07 | ground (Arenaboden) | `surface_offroad` | alle fünf | COVERED |
| G-08 | Schotter, Sand, Gras | — | **keine** | NO_STATE |
| G-09 | Kart in der Luft | — (blendet aus) | alle fünf | NO_SOUND (S4-18) |
| G-10 | Driften auf road/metal | `drift_loop` (Pegel je Boden, seit S4-17 nach Rutschstärke) | alle fünf | COVERED (S4-17) |
| C-01 | DRY | — | alle fünf | NO_SOUND |
| C-02 | DAMP/WET | `wx_tire_wet` | die vier Regenstrecken; frostfire_run nur Tauwasser | COVERED |
| C-03 | SNOW/PACKED | `wx_snow_swish` | **nur** frostfire_run | COVERED |
| C-04 | ICE (Eisfleck, Frostzonen) | `wx_snow_swish` mit dem Pegel des vollen Schneerauschens und +30 % Tonhöhe (S4-26, ungehört) | **nur** frostfire_run | COVERED (S4-26) |
| C-05 | Pfütze | `wx_splash` (Ereignis `puddle_splash`) | iron_chorus 13, razorline_riot 18, cathedral_of_ash 20, machine_reign 14 | COVERED |
| C-06 | Aquaplaning | `wx_splash` (Ereignis `hydroplane`) | die vier mit Pfützen | COVERED |
| C-07 | Regen | `wx_rain_light`, `wx_rain_heavy` | die vier Regenstrecken | RESERVED (S4-26) |
| C-08 | Dach | Regen unter dem Dach 65 % leiser | iron_chorus, cathedral_of_ash | COVERED |
| C-09 | neben der Straße / Luft | Wetterschichten aus | alle fünf | NO_SOUND |
| E-01 | `zone_enter` kind=frost | gelesen wird der Zustand `zone_state` (`weather.lua frost_of`); das Ereignis hat weiter keinen Verbraucher | **nur** frostfire_run | COVERED (S4-26) |

`RESERVED` heißt: der Zustand existiert, der heutige Klang trägt als Rückfall, und das genannte spätere Paket entscheidet über mehr (Eisklang, Regen-Gestaltung, Drift/Reifen). Ich habe dort nichts vorweggenommen.

### 4. Das Modell (`game/core/audio/ground.lua`)

* **Klasse:** `ground.CLASS` bildet die sieben Materialien auf Klangklassen ab: asphalt/pit/route → `road`, metal → `metal`, deck/ground → `offroad`, **kerb → `kerb`** (seit §10; bei `a9a34ad` war es noch kerb/deck/ground → `offroad`). Die Familie ist die der Fahrphysik (`query.surface`: Kerb, Deck und Boden nennt sie off-road); `tests/track_material.lua` pinnt dieselbe Aufteilung, und `ground.is_offroad` gibt sie für alles weiter, was nicht der Rollklang ist (Driftpegel, Wetterschichten).
* **Rückfälle (`ground.class_of`):** unbekanntes oder fehlendes Material → das Wort der Fahrphysik (`surface`: off-road oder road) → die Straße. Das ist der Klang, der für ein Auto auf einer Rennstrecke nie falsch ist.
* **Mindestdauer `DWELL` 0,10 s:** ein neuer Boden muss so lange tragen, bevor der Klang die Klasse wechselt (der erste Wert eines Rennens gilt sofort). Ein Streifen des Kerbs (der Kerb ist 0,45 m breit: bei 4,5 m/s Quergeschwindigkeit ist man in 0,1 s drüber) und jedes Zittern auf der Kante kommen nicht durch.
* **Nachlauf `LINGER` 0,5 s:** eine Schleife, die ausgeblendet ist, läuft noch so lange stumm weiter, bevor sie gestoppt wird. Das Ausblenden dauert bei Pegel 0,86 rund 0,65 s bis zur Hörschwelle 0,01 (Zeitkonstante `FADE` 0,15 s, unverändert); wer innerhalb von rund 1,15 s auf einen Boden zurückkommt, bekommt keine neue Stimme.
* **Die Werte sind gewählt, nicht an Menschen gemessen.** `DWELL` folgt aus der Kerbbreite, `LINGER` aus dem Ausblenden; wie Menschen den Kerb tatsächlich befahren, ist `NOT MEASURED` (keine Daten). Dass sie auf **Plateaus** und nicht auf einer Kante sitzen, zeigt das Parameterfeld in §6.2.
* **Ein Emitter:** `feedback.lua` ruft `track_material.of` (dieselbe Funktion, die `racers/view.lua` für die Reifen ruft), schreibt `state.material` und `state.surface` (die Klasse; `AUDIO_DEBUG` und `drift_loop` lesen dasselbe Wort wie bisher). `weather.lua` bekommt diese Klasse von `session.lua` (`weather_audio.step(…, state.feedback.surface)`); ohne Klasse (alter Aufruf) entscheidet `k.surface`.
* **Lokale Fahrbahn (`weather.lua`, `road_under`):** `lines.state` liefert Nässe, Schnee und Eis des Abschnitts und der Spur unter dem Kart — die Zahlen, aus denen der Grip, die Pfützen und die HUD-Wörter berechnet werden (ein Dach trocknet, die Rennlinie trocknet vor dem Rand, ein Eisfleck zählt wie Schnee, `snow + 0,9 × ice`, wie beim Grip). Die Schwellen und Pegelformeln (`step(Nässe, 0,12, 0,7)`, `step(Schnee, 0,1, 0,6)`, Drift +35 %/+40 %, Tonhöhe) sind **unverändert**.
* **Rückfall der Wetterschichten:** keine lokale Oberfläche (Wetter aus, nicht auf der Strecke, kein `track_node`) oder gesperrtes Entwicklerwetter (`w.lock`, wie `lines.gameplay`) → das globale Wetter, wie vorher.

### 5. Übergänge und Rückfälle (das Verhalten)

| Fall | Verhalten |
|---|---|
| Kerb gestreift < 0,10 s, Zittern auf der Kante | wird nicht gehört, keine Stimme startet, kein Klassenwechsel |
| Boden wechselt (≥ 0,10 s) | Klasse wechselt nach `DWELL`, Pegel blenden mit 0,15 s über; Schritte von höchstens 0,1 je Tick |
| Pendeln über den Rand (bis 1,7 Hz, was das Kart physikalisch fährt) | die Klasse wechselt mit dem Kart, **keine Stimme startet neu, keine stoppt** |
| Boden länger als ≈ 1,15 s verlassen | die Schleife stoppt und startet beim Zurückkommen neu: **ein Start je Besuch** |
| Metallroute betreten und verlassen | `surface_metal` startet einmal; auf einer Strecke ohne Metallroute **nie** |
| Sprung, Flug | alle Rollklänge blenden aus; Sprung < 1,15 s: keine neue Stimme |
| Boxengasse | wie Straße, kein Wechsel |
| Material fehlt oder unbekannt, kein `track`, kein `routes`, kein Oberflächenwort | Rückfallkette: Wort der Fahrphysik, sonst Straße; kein Fehler |
| Wetter: Abschnittsgrenze trocken/nass | Pegel folgt mit 0,5 s Zeitkonstante, nie schneller (`1,2 × (1 − e^(−dt/0,5))` je Tick) |
| Wetter: neben der Straße, in der Luft | Nass- und Schneeschicht Ziel 0 |

### 6. Nachweise

#### 6.1 Tests (VERIFIED)

| Test | Inhalt |
|---|---|
| `tests/audio_surface_matrix.lua` (beide Spuren: 261 Prüfungen Referenz-Lua, 245 LuaJIT `-joff` ohne die echten Runden) | **Regeln:** jedes der sieben Materialien hat eine Klasse, jede Klasse einen registrierten Rollklang, kein Schotter/Sand/Gras; Rückfälle, Mindestdauer, Nachlauf, Glättung. **Grenzen auf der echten Geometrie aller fünf Strecken** (echte Ränder durch Bisektion mit dem echten Klassifizierer, Kerb 0,45 m, Rand wenige cm hinter der halben Breite): Streifen, Kerb-Schnitt, Pendeln bei 1,0 / 1,7 / 0,77 / 0,4 Hz (die Grenze folgt aus `steering_strength × steering_high_speed × maximum_speed` = 34,9 m/s²), ein Pendeln, das kein Kart fahren kann (24 g), Zittern auf Rand und Kerb/Boden, Verlassen für 3 s, Deck und Boden, Flackern und Sprünge, Boxengasse, **jede Abkürzung jeder Strecke** (Metall und nicht Metall), kein Metallklang ohne Metallroute, jede Metallroute ist eine echte Abkürzung der Strecke. **Rückfälle durch den Emitter.** **Wetter:** lokal gegen global, Eisfleck, Festschnee, neben der Straße, Rückfälle, Stetigkeit an Abschnittsgrenzen. **Echtes Engine-Replay:** der Wechsel Fahrbahn → Gelände der Wandkontakt-Aufnahme wird nach `DWELL` gefolgt. **Echte Runde auf allen fünf Strecken:** der Rollpegel ist gegen die alte Formel auf < 1e-9 gleich, kein Wechsel; die Simulation (zwölf Karts, 14 s) ist mit und ohne Audio **identisch**. |
| `tests/test_audio_surface.py` | beide Lua-Spuren; die Matrix gegen die Rohdaten **unabhängig** neu abgeleitet (Metallrouten, Schnee, Frostzonen, Pfützen, Dächer, Nässe, Routen je Strecke); die Pegelaussagen der CSV gegen `weather.lua`, `feedback.lua` und die erzeugten Inhalte; jeder genutzte Klang hat einen realen Zustand, kein Klang auf einem nicht existierenden; die **Gegenproben des Prüfers** (ein Zustand auf einer Strecke, die ihn nicht haben kann, ein nicht registrierter Klang, Schotter existiert, ein Klang ohne Zeile, eine Evidenz, die nirgends steht, ein Klang auf keiner Strecke); die aufgezeichneten Engine-Versuche. |
| `tests/test_audio_gap_matrix.py`, `weather_audio.lua`, `audio.lua` | unverändert grün; `weather_audio.lua` prüft weiter den Rückfall auf das globale Wetter |

`./tools/validate --quick`: **PASS**, 751 Python-Tests, 500 Lua-Dateien. Freeze-Beweise (`00-scope-and-safety.md`, Zeilen 112/114/115, gegen den Arbeitsbaum): 2 und 3 leer, 1 nur die bekannten benannten Ausnahmen; `game.project` unberührt.

**Gegenproben (15, jede fällt, wie sie soll):** reine Regeln (7): `DWELL` 0, `LINGER` 0, Deck→road, Route→metal, eine Klasse „gravel“, Boxengasse→offroad, Rückfall→metal. Nur im Emitter, sodass die Regelprüfung das echte Modul sieht und der **Szenariotest** allein fällt (8): ohne `DWELL` wird ein Kerb-Streifen mit Pegel 0,31 gehört (statt < 0,01), ohne `LINGER` starten die Schleifen beim 0,77-Hz-Pendeln 15-mal neu, Kerb→road, Deck→road, Boxengasse→offroad, Route→metal; Wetter: die lokale Fahrbahn durch einen festen Nasswert ersetzt (0,96 Zischen auf einer trockenen Fahrbahn), Eis nicht als Schnee gezählt. (Zwei weitere Mutationen, ein ersetztes `lines`-Modul und ein fehlendes Material, ließen den Test am Testaufbau scheitern; ich zähle sie nicht.)

#### 6.2 Vorher / nachher, dieselben Szenarien (alle fünf Strecken, 20 s, 60 Hz; Bereich über die Strecken)

| Szenario | alt: Starts road/off/metal, Klassenwechsel, Stopps | neu |
|---|---|---|
| Streifen des Kerbs 0,08 s | 1/1/0, 2, 1 | **1/0/0, 0, 0** |
| Zittern auf der Fahrbahnkante (3 cm) | 1/1/0, **680**, 0 | **0/1/0, 0, 0** |
| Pendeln Straße ↔ Boden 0,77 Hz (±1,5 m) | **15**/1/0, 30, **14** | **1/1/0**, 30, **0** |
| Pendeln Straße ↔ Kerb 1,0 / 1,7 Hz (±0,3 m) | 1/1/0, 39–40 / 67–68, 0 | 1/1/0, 39 / 67, 0 |
| Pendeln Straße ↔ Boden 0,4 Hz (1,25 s je Seite) | 8/8–9/0, 15–16, 15 | 8/8/0, 15, 14 (**ein Start je Besuch**) |
| Kerb-Schnitt 0,3 s, Verlassen für 3 s, Sprung 0,5 s alle 3 s | unverändert | unverändert |
| Metallroute betreten/verlassen mit 0,5 Hz | **10**/0/**10**, 19, **19** | **1**/0/**1**, 19, **0** |

Die Klassenwechsel beim Pendeln sind echte Wechsel des Bodens (die Klasse folgt dem Kart, wie es soll); gespart werden Stimmenstarts, Stopps und die Blips unterhalb der Mindestdauer.

**Parameterfeld** (Razorline Riot, derselbe Test-Emitter, ein Wert variiert, der andere bei 0,10 s / 0,5 s; Streifen 0,08 s = Pegel der Offroad-Schleife, Kerb-Schnitt 0,3 s = Klassenwechsel, Zittern = Klassenwechsel in 20 s, Pendeln = Stimmenstarts / Stopps in 20 s):

| `DWELL` | `LINGER` | Streifen 0,08 s | Kerb-Schnitt 0,3 s | Zittern 3 cm | Pendeln 0,77 Hz | Pendeln 0,4 Hz |
|---|---|---|---|---|---|---|
| 0 | 0,5 | **0,308 (gehört)** | 2 | **680** | 2 / 0 | 17 / 15 |
| 0,05 | 0,5 | **0,308 (gehört)** | 2 | 0 | 2 / 0 | 16 / 15 |
| **0,10** | 0,5 | **0** | 2 | 0 | 2 / 0 | 16 / 14 |
| 0,20 | 0,5 | 0 | 2 | 0 | 2 / 0 | 16 / 14 |
| 0,30 | 0,5 | 0 | **0 (verschluckt)** | 0 | 2 / 0 | 16 / 14 |
| 0,10 | 0 | 0 | 2 | 0 | **16 / 14** | 16 / 15 |
| 0,10 | 0,25 | 0 | 2 | 0 | 2 / 0 | 16 / 15 |
| 0,10 | **0,5** | 0 | 2 | 0 | 2 / 0 | 16 / 14 |
| 0,10 | 1,0 | 0 | 2 | 0 | 2 / 0 | 2 / 0 |

Lesart: `DWELL` 0,10 bis 0,20 verhält sich gleich (Plateau); darunter wird der Streifen gehört, ab 0,30 geht ein echter Kerb-Schnitt von 0,3 s verloren. `LINGER` 0,25 bis 0,5 verhält sich beim schnellsten fahrbaren Pendeln gleich; 1,0 würde auch das 0,4-Hz-Pendeln ohne Neustart tragen, hält dafür stumme Stimmen bis zu 1,65 s lang offen (Stimmenbudget). Gewählt ist jeweils der kleinste Wert des Plateaus. Das Feld ersetzt keine Messung an Menschen.

#### 6.3 Kosten

Mikro-Benchmark (LuaJIT `-joff`, neunmal 200 000 Schritte, abwechselnd alt/neu, Stub-Dienst, eine Straßenfahrt): `feedback.step` **2,52 → 2,98 µs** (Median, +0,46), `weather.step` mit lokaler Fahrbahn **3,08 → 3,73 µs** (+0,65): zusammen **+1,1 µs je Physikschritt**, 0,007 % von 16,67 ms. Im Rennen (§6.4) liegt der Audio-Schritt im Streubereich der früheren Läufe (0,143 bis 0,226 ms): nicht zu trennen.

#### 6.4 In der echten Engine (Defold 1.14.1 Debug, Radeon 890M, 640 × 360 im eingebetteten Xwayland, `sound.device` null bzw. Wave-Gerät im Rennen)

**Grenzversuche** (`tools/audio_pipeline/surface_trials.py run`, Fixture `tests/fixtures/surface_trials_engine_1_14_1.json`): die Kollisionssonde des Spiels setzt das echte Bullet-Kart 1,2 m innerhalb der Fahrbahnkante auf eine flache gerade Strecke, gezielt auf die Kante bei 8°, 16° und 30° und zwei Tempi (7 und 10 m/s): das Kart fährt über Kante und Kerb auf den Boden, stößt an die Bande, die Sonde setzt es zurück. Je Strecke 7 Versuche (6 Überfahrten und ein Auslaufversuch), **alle fünf Strecken: 7/7 beendet, 0 Engine-Fehler**, 22 rohe Materialwechsel, **12 Klassenwechsel** (6 Überfahrten und 6 Rückkehrer, also einer je echtem Wechsel, **keine zusätzlichen**), `starts` road 6, offroad 4, metal 0. Die Zahlen sind auf allen fünf Strecken gleich, weil die Versuche relativ zur Straßenbreite gleich gesetzt sind (fünf getrennte Läufe, getrennte Logs). **Streifversuche** (Iron Chorus, Razorline Riot; 8 flache Winkel/Gegenlenken plus Auslauf): 9/9 beendet, 0 Fehler, aber `absorbed` 0: das echte Kart streifte den Kerb nie kürzer als 0,1 s (es fährt ganz drüber oder gar nicht). **Pilotversuche** (`--kind follow`, Iron Chorus und Razorline Riot): der Fahrer-Pilot des Spiels (lenkt auf einen Punkt 9 m voraus auf einer Spur und hält das Tempo) wurde auf sechs Spuren entlang der Kante gesetzt (−0,5 m bis +0,25 m um die halbe Breite): 7/7 beendet, 0 Fehler; wo er den Kerb berührte, blieb er **1,5 s bis 3,0 s** drüber, nie kürzer. In den 67 aufgezeichneten Versuchen (35 Überfahrten, 18 Streifversuche, 14 Pilotspuren) war der kürzeste Aufenthalt neben der Straße **0,5 s**. **Das Abfangen eines Streifens unter der Mindestdauer ist daher in dieser Aufnahme (Stand `a9a34ad`) in der Engine `NOT TESTED`** (die Neuaufnahme nach dem Kerb-Klang zählt einmal einen absorbierten Wechsel: §10.4): das echte Kart und der Pilot fahren ganz über die Kante oder gar nicht; es ist durch die Szenarien auf der echten Geometrie belegt (§6.1).

**Rewind** (`./tools/defold rewind-access-smoke --cases followup` mit `RIFF_EXTRA_CONFIG=racing.audio_debug=1`): Rennen, Angebot der Höhepunkte, Wiedergabe, Rückkehr in die Bibliothek und ein zweites Rennen: 13 Prüfungen, 0 fehlgeschlagen, **kein Skript- oder Ressourcenfehler im Engine-Log**, 34 `AUDIO_GROUND`-Zeilen. Dass die Wetterschichten in der Wiedergabe auf das globale Wetter zurückfallen, ist dort nicht eigens beobachtet (`NOT TESTED`), der Rückfall selbst ist getestet.

**Wetterfahrten** (`surface_trials.py weather`, KI fährt, 80 s): **Iron Chorus, `heavy_rain`:** die lokale Fahrbahn wird in allen 15 Zeilen gelesen, Nässe lokal = global = 1,00 (die Voreinstellung sättigt die Straße), Zischen bis 0,88, **die KI fährt von selbst mehrfach von der Straße** (`class offroad`, das Zischen fällt auf 0,13 und 0,29), Zähler am Ende: 15 rohe Materialwechsel, 8 Klassenwechsel, `starts` 3/0/4, `voice_audit=ok`, 0 veraltete Rückrufe, 0 unbeantwortete Stopps. **Frostfire Run, `heavy_snow`:** lokale Fahrbahn in 16/16 Zeilen, Schnee 1,00/1,00, Schneegeräusch bis 0,89, Nässe 0, die KI nimmt die Metallroute (`starts` 2/2/0: `surface_metal` startet zweimal). **Frostfire Run, `packed_road`:** lokale Fahrbahn in **0**/15 Zeilen gelesen (die Voreinstellung sperrt den Straßenzustand: der dokumentierte Rückfall auf das globale Wetter), Schneegeräusch bis 0,88. Alle drei ohne Fehlerzeile.

**Volles Rennen** (`./tools/defold audio-smoke`, Iron Chorus, Headliner, 3 Runden, KI, 265 s, Wave-Gerät): `AUDIO PLAYBACK PASS`; Spitze −12,6 dBFS, **0 übersteuerte Samples**; im Mitschnitt keine Stille über 10 ms während des Rennens (zwei Stillen von 1,2 s und 2,2 s liegen in den ersten 3,8 s, dem Engine-Start vor dem Rennen); `AUDIO_GROUND` am Ende: `changes=1` (am Ende des Mitschnitts steht das Kart auf dem Boden, `class=offroad`; die Ursache habe ich nicht untersucht), `starts` 4/0/0; `voice_audit=ok`, `stale_callbacks=0`, `stop_unconfirmed=0`, `voice_failures=0`, `denied=0/0/141/0/0` (die bekannten gedrosselten `crowd_stage`-Anfragen), **0 Fehlerzeilen** im Engine-Log; Audio-Schritt im Mittel 0,202 ms (p95-Bucket 1,0 ms in diesem **einen** Lauf; S4-15: 0,182 ms und p95 0,5 ms; wiederholt habe ich das nicht: die Streuung früherer Einzelläufe war 0,143 bis 0,226 ms). Das Build-Protokoll des Wrappers zeigt viele Hinweise „Invalid non-ASCII character“: das sind Meldungen der Skript-Kompilierung für vorhandene Dateien mit Umlauten (`driver_bios.lua`, UI-Texte), nicht aus den Dateien dieses Pakets (keine Nicht-ASCII-Zeichen darin) und nicht aus dem Engine-Log (0 Treffer). Sie stehen schon in den `audio-smoke`-Protokollen von S4-10 (671 und 1257 Zeilen), also vor diesem Paket.

### 7. Neue Zähler und Werkzeuge

* `AUDIO_DEBUG` bleibt, neu die Zeile `AUDIO_GROUND class= material= raw= absorbed= changes= starts=road/metal/offroad/kerb wet=lokal/global snow=lokal/global local_road= hiss= swish=` (nur lesend, nur mit `racing.audio_debug=1`).
* `tools/audio_pipeline/surface_matrix.py` (`write`, `check`, `facts`), `tools/audio_pipeline/surface_trials.py` (`run --kind cross|graze`, `weather`, `judge`).

### 8. Risiken und offene Punkte

* **Von mir nicht gehört** (die Hörproben des Kerbs sind vorläufig freigegeben, das Verhalten an den Grenzen und die Wetterschichten hatten keine Hörprobe). Der Pegel des Rollklangs ist bitgleich zum alten Verhalten, solange das Kart auf einem Boden bleibt; hörbar ändert sich nur das Verhalten an Grenzen (Streifen unhörbar, keine Neustarts) und die Wetterschichten dort, wo die lokale Fahrbahn vom globalen Wert abweicht (Dach, Rennlinie, Eisfleck). Ob das gut klingt, entscheidet nur das Ohr: `NOT TESTED`.
* **`DWELL` und `LINGER` sind gewählt, nicht an Menschen gemessen.** Wie Menschen den Kerb befahren, ist `NOT MEASURED`.
* **Der Kerb klang wie der Boden** (`surface_offroad`), solange es kein Asset dafür gab: das ist durch §10 erledigt (eigene Klasse, eigene Schleife, der Auftraggeber hat es verlangt).
* **Eis:** bis S4-26 hatten `ICE` und die drei Frostzonen von Frostfire Run **keinen eigenen Klang**; seit S4-26 rollt dort das Schneerauschen leiser und höher (`08-metal-world-soundscapes.md` §17, ungehört, im Mix nicht messbar). Ein aufgenommenes Eis-Rollgeräusch (GM-DRF-08) ist nicht erzeugt.
* **Rewind-Wiedergabe:** `playback.lua` setzt `scene.surface=nil`; fehlt die lokale Oberfläche, lesen die Wetterschichten das globale Wetter (der Rückfall ist getestet). Ob und wie die Audio-Sitzung in der Wiedergabe läuft, habe ich in der Engine nicht geprüft (`NOT TESTED`).
* **Co-op:** das Wetter-Audio folgt weiter dem ersten Kart (unverändert); jede menschliche Kart-Seite hat ihren eigenen Boden-Zustand (`state.feedback`, `state.feedback2`).
* **Gegner** haben keinen Bodenklang (unverändert); ihre Reifen sind S4-17.
* **Abschnittsgrenzen des Wetters:** `lines.state` blendet zwischen Rennlinie und Rand, nicht zwischen Abschnitten; die Stufe an einer Grenze fängt die Glättung von 0,5 s ab (getestet).
* **Kosten:** +1,1 µs je Schritt (Mikro-Benchmark); die Rennmessung ist ein Einzellauf (siehe §6.4). **Die abwechselnde A/B-Serie des Rennens ist vorbereitet, aber nicht gelaufen** (`NOT MEASURED`): das Messwerkzeug startet nur bei entsperrtem Bildschirm und ruhigem Rechner (ein gesperrter Bildschirm drosselt das eingebettete Fenster auf 1 fps und macht jede Zeit ungültig), und der Bildschirm war über 40 Minuten gesperrt. Beide Stände sind gebaut (`build/s416-cost/old` = `a70c4eb`, `build/s416-cost/new` = `a9a34ad`, je rund 190 MB, nicht im Repository). Wiederholung, wenn der Bildschirm entsperrt ist und niemand am Rechner arbeitet (rund 25 Minuten): `.cache/ui-qa/bin/python tools/audio_pipeline/race_cost.py run --old build/s416-cost/old/game.projectc --new build/s416-cost/new/game.projectc --out build/s416-cost/series --reps 4`.
* **Freigaben:** `game.project` nur um die eine freigegebene Zeile `max_sound_data = 160` (A-13), sonst unberührt; keine Gameplay-Datei. (Das neue Asset des Kerb-Klangs: §10.)

### 10. Nachtrag: der Kerb-Klang (Auftrag des Inhabers, 2026-11-24)

**Auftrag.** Zu den Restpunkten von S4-16 („Der Kerb klingt wie der Boden … ein eigener Kerb-Klang wäre ein neues Asset“) hat der Inhaber geschrieben: „Ein Kerb-Klang: Er bräuchte ein neues Asset, und S4-16 soll nur freigegebene Klänge zuordnen. mach das bitte“. Das ist die Freigabe für das neue Asset. Es gilt weiter: freie Pakete zuerst, nur CC0, nichts Erfundenes als Messung, kein Eingriff in die Fahrphysik, `game.project` unberührt.

#### 10.1 Quellen: was frei zu haben ist (gemessen, nicht gehört)

Freesound-Suche mit dem CC0-Filter („rumble strip“, „curb rumble“, „kerb“, „go kart“, „bumpy road“, „washboard“), dann die Seiten gelesen (Beschreibung, Lizenz) und die Vorschau-MP3 vermessen (`tools/audio_pipeline/kerb_sound.py`, Ergebnis im Ledger `kerb-candidates.json`):

| Quelle | Was es ist | Messung | Urteil |
|---|---|---|---|
| **62652** `rumble strip exit 41.wav` (bsumusictech, 16,6 s, CC0) | Autofahrt über die Rüttelschwelle einer Autobahnausfahrt, im Wagen aufgenommen („Getting off of I69. Zoom recorder for group JAA.“) | von 8,8 s bis 11,4 s stetig (±0,4 dB); ein Impulszug bei **97 Hz** mit Obertönen bis etwa 500 Hz; im Band 80 bis 125 Hz liegt praktisch die ganze Energie (alle anderen Bänder ≥ 16 dB darunter) | **verwendet als Körper**: echt, stetig, schleifenfähig; allein ein Brummen im Wageninnenraum, das kleine Lautsprecher kaum wiedergeben |
| 176215 (sengjinn, 13,3 s, CC0) | ein Auto, das über Rüttelschwellen vorbeifährt | breitbandiges Straßenrauschen (Schwerpunkt ≈ 570 Hz), **keine Pulsstruktur**, der Pegel bewegt sich in einer Sekunde um 10 dB | nicht verwendet (nicht stetig, kein Rüttel-Rhythmus) |
| 104634 (cognito perceptu, 31,4 s, CC0) | Limousine über Rüttelschwellen, danach Zikaden | 20 bis 80 Hz tragen praktisch die ganze Energie; ein Kommentar des Hochladenden-Umfelds sagt, die Schwellen verzerren | nicht verwendet |
| „go kart“, „bumpy road“, „washboard“ | Kart-Fahrten (schon im Spiel: `Karting.flac`), Taxifahrten über holprige Straße (2 bis 4 Minuten, kein Kerb), Waschbrett als Schlaginstrument | – | nicht passend |

Es gibt also **keine fertige CC0-Aufnahme eines Kart-Kerbs**. Das Beste ist die echte Rüttelschwelle 62652, und sie braucht einen Zusatz, damit sie auf kleinen Lautsprechern trägt.

#### 10.2 Der Klang (`surface_kerb`, Kandidat `kerb_rumble`)

Zwei Schichten, gerendert vom Rezept-Renderer des Projekts (`tools/audio_pipeline/dsp.py`, **unverändert**; `./tools/audio process` erzeugt die Datei bitgleich):

1. **Körper:** 62652 von 9,0 bis 10,68 s, **eineinhalbmal schneller** abgespielt (97 → 146 Hz: hörbar auch ohne Tiefbass), Bandpass 90 bis 1800 Hz, Pegel 1,6.
2. **Schläge:** ein Korn der Kenney Impact Sounds (`impactWood_light_000`, CC0, L32), auf **eine Periode** (23,1 ms) geschnitten und wiederholt: **43,3 Hz**, genau 45 Schläge in der 1,04 s langen Schleife, damit die Naht der Schleife nahtlos ist. **Diese Abfolge ist meine Konstruktion, keine Aufnahme**: das Spiel hat kein Kerb-Profil (der Kerb ist ein flaches Band), also ist der Rhythmus eine Stilentscheidung, kein gemessener Rüttelabstand.

Danach die Kette des Projekts: Sättigung (`tanh`), Schleifennaht (Raised-Cosine-Überlappung 0,08 s), Spitze −18 dB wie die anderen Rollklänge, Vorbis-Ableitung (22 KB). Tonhöhe im Spiel `0,9 + min(0,25, v/160)` (wie `surface_offroad`): bei Höchsttempo steigen Schlagrate und Körper um 28 % gegenüber Stillstand.

Vermessen (A-gewichtet, Schwerpunkt, Bänder) neben den drei vorhandenen Schleifen:

| Schleife | A-gewichteter Pegel | Schwerpunkt | Puls | Pegeldrift in der Schleife | Naht |
|---|---:|---:|---:|---:|---:|
| `surface_road` | −34,3 dB | 2133 Hz | 85,7 Hz | 1,13 dB | 0,46 σ |
| `surface_metal` | −36,9 dB | 1998 Hz | – | 8,45 dB | 0,26 σ |
| `surface_offroad` | −37,9 dB | 3524 Hz | – | 3,11 dB | 0,58 σ |
| **`surface_kerb` (`kerb_rumble`)** | **−36,3 dB** | **206 Hz** | **43,3 Hz** | **0,79 dB** | **0,04 σ** |
| `kerb_ticks` (Schläge allein) | −32,5 dB | 337 Hz | 43,3 Hz | 0,27 dB | 0,15 σ |
| `kerb_deep` (Körper bei 97 Hz, schwerer) | −37,6 dB | 149 Hz | 43,3 Hz | 0,79 dB | 0,04 σ |

Lesart: im Spektrum **bewusst anders**: die drei anderen Schleifen tragen ihre Energie über 320 Hz, der Kerb zwischen 80 und 640 Hz (Band 80 bis 160 Hz: −1,7 dB gegenüber −39 dB beim Boden). Er soll als dumpfes Rattern unter dem Motor hörbar sein und nicht als zweites Boden-Rasseln.

**Der Pegel im Spiel (gewählt, nicht gehört).** Genau dort, wo der Kerb liegt, liegt auch der Motor. Gerechnet mit den echten Schleifen und den Spielpegeln (Klang-`gain` × `surfaces.json`-`gain` × Tempo 30 m/s = 0,86; Motor: `engine_low` 0,6 × 0,23 und `engine_high` 0,6 × 0,69, die Werte der `AUDIO_DEBUG`-Zeile), Leistung je Band **relativ zur Summe der beiden Motorschichten** in dB:

| Band (Hz) | 63–125 | 125–250 | 250–500 | 500–1000 | 1000–2000 | 2000–4000 | 4000–8000 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Kerb bei `gain` 0,2 (wie der Boden) | −27,3 | −6,6 | −6,3 | −9,5 | −15,9 | −18,3 | −26,0 |
| **Kerb bei `gain` 0,32 (gewählt, +4,1 dB)** | −23,2 | **−2,5** | **−2,2** | **−5,4** | −11,8 | −14,2 | −21,9 |
| Boden-Rasseln (`surface_offroad`) | −62,3 | −43,7 | −24,3 | −15,3 | −8,6 | −1,4 | +6,1 |
| Straße (`surface_road`) | −46,2 | −29,3 | −15,4 | −10,7 | −7,0 | −2,2 | +5,4 |

Das Boden-Rasseln und die Straße liegen über 1 kHz fast auf dem Motor oder darüber (frei hörbar); der Kerb läge mit 0,2 in seinen drei Bändern 6 bis 10 dB **unter** dem Motor, das ist ungefähr die Kante, ab der ein Motor dieser Stärke ein Rauschen nicht mehr durchlässt. Mit **0,32** liegt er 2 bis 5 dB darunter: als Rumpeln unter dem Motor zu hören, ein Bett und kein Solist. Das ist eine Rechnung über Leistung je Band, **keine Wahrnehmungsmessung**; dass der Kerb im Rennen wirklich zu hören ist, entscheidet nur das Ohr (`NOT TESTED`). Der A-gewichtete Pegel der Kerbschleife allein steigt dadurch auf −32,2 dB (Straße −36,8 dB, Boden −37,9 dB, jeweils mit ihrem Spielpegel), er ist also die lauteste der Rollschleifen, aber im Spiel immer noch unter dem Motor.

Eine Aufnahme des Engine-Mixes (OpenAL-Wave-Gerät, Pilotversuch auf Iron Chorus, 39 s) zeigt den 43-Hz-Puls des Kerbs **nicht** (Prominenz des Pulses in 0,5-s-Fenstern höchstens 5,3; die Schleife allein zeigt 6 bis 10; das Rennen ohne Kerb höchstens 6,8): bei Pegel 0,2 ist er im Mix nicht herauszulesen. Das ist der Grund für den höheren Pegel; dass der Puls bei 0,32 im Mix zu messen wäre, habe ich **nicht** geprüft.

#### 10.3 Der Spielcode (nur Ton)

* `ground.CLASS.kerb = "kerb"` (vorher `"offroad"`); Deck und Boden bleiben `offroad`. `ground.is_offroad(klasse)` sagt für `offroad` **und** `kerb` „neben der Straße“.
* `feedback.lua`: der Driftpegel (`surface_gain`) und die Zählung laufen über `ground.is_offroad` (auf dem Kerb driftet es wie auf dem Boden: 0,25); die Schleifen der vier Klassen laufen über dieselbe Tabelle `surfaces` wie bisher.
* `weather.lua`: die Nass- und Schneeschichten sind neben der Straße aus (`on_road`), und der Kerb ist neben der Straße (`ground.is_offroad`), wie vorher.
* `session.lua`: `AUDIO_GROUND ... starts=road/metal/offroad/kerb`.
* `surfaces.json`: `kerb` (`surface_kerb`, Pegel 1,0 wie der Boden, Tonhöhe 0,9). `sounds.json`: `surface_kerb` wie `surface_offroad` (gleiche Stimmen, Priorität, Bank), aber **`gain` 0,32 statt 0,2** (§10.2). Kein Eingriff in Fahrphysik, Wetter, Rennen oder Kart.

**Folgen für die Übergänge (gemessen im Test auf der echten Geometrie):** die Straße ist vom Boden jetzt durch den 0,45 m breiten Kerb getrennt, und die Klasse wechselt erst nach `DWELL` 0,10 s. Wer den Kerb schneller als in 0,10 s quert (Quergeschwindigkeit über 4,5 m/s), hört **nur** Straße → Boden, der Kerb kommt nicht durch (Szenario „leave at 6 m/s“: kein Kerb-Start); wer ihn langsamer quert (1,5 m/s: 0,3 s) oder entlang fährt, hört den Kerb einmal, ohne Neustart und ohne Stufen größer als 0,1 je Tick.

#### 10.4 Nachweise

| Nachweis | Ergebnis |
|---|---|
| `tests/audio_surface_matrix.lua` (beide Spuren) | **317 Prüfungen** Referenz-Lua (vorher 261): dazu der Kerb als eigene Klasse, `is_offroad`, ein eigener registrierter Schleifenklang, **drei Sekunden auf dem Kerb** = eine Kerb-Stimme mit vollem Pegel und keine Boden-Stimme, **Verlassen über den Kerb mit 1,5 / 3 / 6 m/s**, der Driftpegel auf dem Kerb gleich dem auf dem Boden, keine Nass-/Schneeschicht auf dem Kerb; alle früheren Szenarien unverändert grün (Pendeln beginnt jetzt auf der Straße, nicht auf der Grenze); echte Runden auf allen fünf Strecken: Rollpegel gleich der alten Formel (< 1e-9), kein Wechsel |
| `tests/test_audio_kerb.py` (10) | die Quelle ist registriert, CC0, hash-fest; die verdrahtete Schleife ist das Rezept des Ledgers (Bytes); Formate, Naht, Puls = Schlagrate, Pegeldrift, Pegel nahe dem Boden, **nicht** eine Kopie des Boden-Rasselns (Schwerpunkt unter einem Viertel, 80 bis 160 Hz), Neurendern gleich dem Ledger |
| `tests/test_audio_surface.py` | die Matrix gegen die Daten (Zeile G-05 `surface_kerb`), die Pegel der Matrix gegen den erzeugten Inhalt |
| `tests/test_audio_gap_matrix.py` | `registry_ids` 98 → 99, kein Klang ohne Zeile |

**Echte Engine** (`surface_trials.py run`, dieselben Versuche wie §6.4, neu gebaut mit dem Kerb; Fixture `tests/fixtures/surface_trials_engine_1_14_1.json` neu aufgenommen): **alle neun Läufe beendet, 0 Engine-Fehler** (5 Überfahrten-Läufe zu 7 Versuchen, 2 Streif-Läufe zu 9, 2 Pilot-Läufe zu 7).

| Lauf | rohe Materialwechsel | Klassenwechsel | `starts` Straße / Kerb / Boden | absorbiert |
|---|---:|---:|---|---:|
| Überfahrten, alle fünf Strecken (je gleich) | 22 | **16** (= 12 + 4) | 6 / **4** / 4 | 0 |
| Streifen, Iron Chorus | 22 | 16 | 5 / **4** / 4 | 0 |
| Streifen, Razorline Riot | 16 | 12 | 5 / **4** / 2 | 0 |
| Pilot auf den Spuren an der Kante, Iron Chorus | 14 | 11 | 6 / **5** / 1 | **1** |
| Pilot auf den Spuren an der Kante, Razorline Riot | 12 | 11 | 6 / **4** / 1 | 0 |

Lesart: das echte Kart wird auf dem Kerb **gehört** (in jedem der neun Läufe 4 bis 5 Kerb-Starts); von den 6 Überfahrten je Strecke bleibt es in 4 so lange auf dem Kerb, dass die Klasse wechselt (**12 Wechsel der alten Zählung plus ein Wechsel je Kerb-Start = 16**, die Zahl ist auf allen fünf Strecken gleich, weil die Versuche relativ zur Straßenbreite gleich gesetzt sind); in den beiden anderen wechselt die Klasse nicht über den Kerb (nach der Rechnung, weil das Kart ihn schneller als `DWELL` quert; je Überfahrt aufgeschlüsselt habe ich es nicht). Die Pilotversuche (Kart wie in einem Rennen, Lenkung wiegt) fahren 3 s auf dem Kerb: 4 bis 5 Kerb-Starts, 1 Boden-Start. **Zum ersten Mal zählt der Zähler in der Engine einen absorbierten Wechsel** (1, Iron Chorus, Pilot; in den 67 früheren Versuchen waren es 0): eine Berührung, die vor Ablauf von 0,10 s wieder weg war. Welche Berührung es war, ist nicht aufgeschlüsselt, und die 8-Hz-Sonde kann sie nicht sehen (sie ist kürzer als 0,125 s: die aufgezeichneten Aufenthalte neben der Straße sind weiter alle ≥ 0,5 s). Das Abfangen eines Streifens in der Engine ist damit **einmal gezählt, nicht je Berührung nachgewiesen** (`PARTIAL`).

**Volles Rennen** (`./tools/defold audio-smoke`, Iron Chorus, Headliner, 3 Runden, KI, 264,5 s, Wave-Gerät; zweimal: mit dem Kerb bei Pegel 0,2 und im Endstand mit 0,32): beide `AUDIO PLAYBACK PASS`; Spitze −12,4 dBFS und −10,9 dBFS (das Rennen der KI schwankt, der Kerb war nicht beteiligt), **0 übersteuerte Samples**; `AUDIO_GROUND` am Ende `starts=4/0/0/0`: **die KI berührt den Kerb im Rennen nie** (0 Kerb-Starts, der Kerb-Klang ist ein Klang für Menschen und für Ausrutscher; die Engine-Läufe oben sind der Beleg, dass er läuft); `voice_audit=ok`, `stale_callbacks=0`, `stop_unconfirmed=0`, `voice_failures=0`, `denied=0/0/141/0/0` (die bekannten gedrosselten `crowd_stage`-Anfragen), **0 Fehlerzeilen** im Engine-Log; Audio-Schritt im Mittel 0,212 ms und 0,201 ms (p95-Bucket je 1,0 ms; früher 0,202 ms; Einzelläufe, nicht zu trennen). Das Build-Protokoll zeigt wie vorher die Hinweise „Invalid non-ASCII character“ aus bestehenden Dateien mit Umlauten.

#### 10.5 Hörprobe und wie man tauscht

**Freigabe:** der Inhaber hat die Hörproben am 2026-11-24 freigegeben („hör proben sind erstmal freigegeben“; welche Fassung er bevorzugt, hat er nicht gesagt, deshalb bleibt die verdrahtete `kerb_rumble`; von mir nicht gehört). Ledger `kerb-candidates.json`: `kerb_rumble` `owner_approved_provisional`, die beiden anderen `pending`. Drei Fassungen, untereinander pegelgleich (A-gewichtet auf `kerb_rumble` abgeglichen, auf dem Spielpegel 0,32 und +20 dB über Spiel wie die früheren Hörproben), in `build/audio-evidence-s416-kerb/`:

* `kerb_rumble-speed.wav` (die verdrahtete Fassung über den Tempo-Bereich, Tonhöhe 0,90 bis 1,15), `kerb_rumble-in-context.wav` (Straße → Kerb → Boden → Kerb → Straße mit den echten 0,15-s-Überblendungen, Boden und Straße mit ihrem Spielpegel) und **`kerb_rumble-with-engine.wav`** (dasselbe unter den beiden Motorschichten bei 30 m/s, mit den Spielpegeln: das beantwortet, ob der Kerb im Rennen zu hören ist; **ein Modell**, kein Spielmitschnitt, gesamt 8 dB leiser als die anderen Dateien, damit nichts übersteuert);
* dieselben drei für `kerb_ticks` (nur die Schläge, heller, ohne Aufnahme) und `kerb_deep` (die Aufnahme bei 97 Hz, schwerer, am tiefsten).

**Tauschen** (wenn eine andere Fassung besser klingt): in `tools/audio_pipeline/kerb_sound.py` `WIRED = 'kerb_ticks'` (oder `kerb_deep`), dann `python tools/audio_pipeline/kerb_sound.py apply && ./tools/audio process --only surface_kerb && ./tools/audio generate` (den Spielpegel `SOUND_GAIN` in `kerb_sound.py` ggf. um die `listening_level_match_db` des Ledgers anpassen) und das Ledger mit `build` neu schreiben. Ausschalten (zurück zum Boden-Rasseln): `ground.CLASS.kerb = "offroad"`; die Matrix- und Test-Zeilen zeigen dann, was zu ändern ist.

#### 10.6 Risiken und offene Punkte (Kerb-Klang)

* **Von mir nicht gehört**, und die Wahl der Fassung ist meine; die Hörproben hat der Inhaber vorläufig freigegeben, ohne eine Fassung zu nennen. Die Schlagrate (43,3 Hz) und die Tonhöhe des Körpers (146 Hz) sind Stilentscheidungen, kein gemessener Rüttelabstand des Spiels.
* **Die Schläge sind meine Abfolge**, nur das Korn und der Körper sind Aufnahmen (CC0). Die Schlagrate folgt dem Tempo nur über die Tonhöhe der Schleife (0,9 bis 1,15), nicht über einen Rüttelabstand.
* **Herkunft:** CC0-Etikett, die Urheberkette der Aufnahme 62652 ist nicht geprüft (**L37**, REVIEW, geringes Risiko). Credits: `game/content/credits.json` nennt den Urheber (der Credits-Bildschirm hat dadurch einen Eintrag mehr).
* **Speicher:** eine Schleife von 22 KB (Vorbis) und 92 KB (WAV im Repository); `./tools/riff-capacity report` (nach dem Kerb): `sound.max_component_count` **153 von 192** (79,7 %, **OK**; der Kerb trägt `a_surface_kerb_0_0` und `_0_1` bei; die 149 aus S4-09 sind ein älterer Stand, die Differenz habe ich nicht aufgeschlüsselt) und `sound.max_sound_data` **113 von 128** (88,3 %, WARN wie vorher bei 112 von 128: eine Datei mehr). **Danach hat der Inhaber die Anhebung auf 160 freigegeben** („freigegeben“, 2026-11-24, `00-scope-and-safety.md` A-13): eine Zeile `max_sound_data = 160` in `[sound]` von `game.project` (mit `riff-capacity apply`, Rücknahme `riff-capacity rollback`); neu gebaut 113 von 160 (70,6 %), **OK**; danach `./tools/validate --quick` grün (762 Python-Tests, alle Lua-Module) und ein volles Rennen `AUDIO PLAYBACK PASS` (Spitze −11,0 dBFS, 0 übersteuerte Samples, 0 Fehlerzeilen, `voice_audit=ok`, Audio-Schritt im Mittel 0,180 ms, p95-Bucket 0,5 ms; ein Einzellauf).
* **Menschliches Fahren am Kerb ist `NOT MEASURED`**; wie oft und wie lange Menschen den Kerb befahren, bestimmt, wie oft der Klang zu hören ist.
* **Co-op, Rewind-Wiedergabe:** nicht eigens in der Engine geprüft (wie bei §8).

### 9. Befehle und Rollback

```bash
python3 tools/audio_pipeline/surface_matrix.py check                       # die Matrix gegen die Daten
python3 tools/audio_pipeline/surface_matrix.py write                       # die Matrix neu erzeugen
.cache/ui-qa/bin/python -m unittest tests.test_audio_surface               # Lua-Spuren, Matrix, Engine-Versuche
python3 tools/validation/run_lua.py tests/audio_surface_matrix.lua         # nur der Lua-Test (SURFACE_TRACE=true als Global druckt die Tabellen)
./tools/defold build                                                       # vor den Engine-Versuchen
.cache/ui-qa/bin/python tools/audio_pipeline/surface_trials.py run --out build/s416-trials                    # Grenzversuche aller fünf Strecken
.cache/ui-qa/bin/python tools/audio_pipeline/surface_trials.py weather --out build/s416-weather --track frostfire_run --preset heavy_snow
RIFF_AUDIO_EVIDENCE=build/audio-evidence-s416-race ./tools/defold audio-smoke   # das volle Rennen mit AUDIO_GROUND
```

**Rollback:** `git revert` der S4-16-Commits stellt den alten Emitter (jede Grenze sofort, Wetter aus dem globalen Zustand) her; Spielstände, Assets und Konfiguration sind nicht betroffen.


---

## S4-17 — Reifenrollen, Drift & Bremsen

Stand: 2026-11-24, Basis `509d288`. Lieferung: `game/core/audio/slide.lua` (neu), Änderungen in `feedback.lua`, `weather.lua` (Audio), `session.lua` (nur die Debug-Zeile und die Weitergabe), Tests `tests/audio_slide.lua` und `tests/test_audio_slide.py`, Werkzeuge `tools/audio_pipeline/slide_race.py` und `drift_reference.py`. **Kein neues Asset, keine Änderung an `game.project`, an der Fahrphysik, am Grip, an den Reifen oder am Wetter.**

### 11. Kurzfassung

1. **Befund (an echten KI-Runden gemessen, §12):** Der Drift-Klang war ein **Schalter auf dem Knopf** (`k.drifting`): er startete in einem Bild bei Pegel 0,40, stand je Boost-Stufe auf einem festen Pegel (0,4 + 0,1 je Stufe) **unabhängig davon, ob das Kart überhaupt rutscht**, und wurde beim Loslassen von 0,5 bis 0,7 auf null **abgeschnitten**. Ein flackernder Knopf (Lücken unter 0,35 s: 1 bis 2 je Runde) stoppte und startete die Stimme neu und löste den Startklang ein zweites Mal aus; ein Stufenwechsel sprang um 0,1 in einem Bild; Nässe und Schnee kannte er nicht. Der Pegel hing mit der echten Rutschstärke kaum zusammen (Korrelation mit der Stärke des Rutschens 0,67 / 0,07 / 0,52 auf drei Strecken).
2. **Gemessen und in Ordnung (nicht geändert):** Geradeausfahrt ist still; das Rutschen ohne Drift ist winzig (Mittel 0,005 bis 0,015, Höchstwert 0,072: ein eigener „Scrub“-Klang außerhalb des Drifts hätte nichts zu tun); das Quietschen der Reifen (`tyres.lua`, Sprint-3-Reifenzustand) folgt dem Rauch, also der Rutschstärke, und startet auch bei Bremspulsen nicht doppelt; Kollisionen und Rollklänge sind S4-16/S4-19.
3. **Änderung:** ein reines Modell `slide.lua` macht aus Rutschstärke (dieselbe Zahl und dieselben Schwellen wie der Reifenrauch), Boost-Stufe und Tempo **einen stetigen Pegel 0 bis 1 mit Gedächtnis**: er schwillt in 0,12 s auf, klingt in 0,16 s ab, überbrückt eine Lücke bis 0,35 s und hält die Stimme danach noch 0,4 s still am Laufen. `feedback.lua` setzt Pegel und Tonhöhe daraus, die Wetterschichten (`weather.lua`) wachsen mit demselben Pegel statt mit dem Knopf, eine nasse oder verschneite Fahrbahn nimmt dem Drift das Rubbeln.
4. **Gemessen:** 740 Prüfungen (beide Lua-Spuren), **17 von 17 Gegenproben fallen** (13 Modell/Emitter, 4 Zirp-Grenze), echte Runden und das **ganze KI-Feld** (zwölf Fahrer) auf allen fünf Strecken, Isolation der Simulation; in der echten Engine ein volles Rennen (29 Drifts, 22 Stimmen, 0 Fehler) und Fahrten bei Regen, Klar und Schnee auf allen fünf Strecken (§13, §17).
5. **Offen / nicht belegt:** **nicht gehört** (die Hörproben §14 liegen bereit); die Werte (Aufschwellzeit, Halte-Zeit, Nässeanteile) sind gewählt, nicht an Menschen gemessen (am KI-Feld auf Plateaus gelegt, §17); Rewind-Wiedergabe und Co-op nicht in der Engine geprüft. **Nachtrag §17:** das KI-Feld driftet und blockiert auf allen fünf Strecken, die Engine auch (der erste Bericht hielt Machine Reign und Frostfire Run für driftfrei: das galt nur für die einzelne KI-Runde); das Zirpen der Gegner war überladen und ist jetzt begrenzt.
6. **Freigaben:** keine nötig.
7. **Rollback:** §16.

### 12. Ausgangslage und Vorher/Nachher (echte KI-Runden, Lua-Physik, je eine Runde, echter Emitter auf dem echten Stimmendienst)

Der alte Emitter ist in `tests/audio_slide.lua` mit seiner eigenen Formel nachgebildet (`Pegel = Boden + 0,1 × Stufe, solange der Knopf unten ist`), dieselbe Runde, dieselben Bilder:

| Strecke | Drifts (Knopf gedrückt; in Klammern: davon dieselbe Drift, die innerhalb 0,35 s zurückkehrt) | Stimmen alt → neu | Pegel gegen die Stärke des echten Rutschens (Korrelation) alt → neu | größter Schritt des Pegels in einem Bild alt → neu | Pegel beim Start / beim Stopp |
|---|---:|---|---|---|---|
| Iron Chorus | 10 (0) | 10 → **7** | 0,67 → **0,87** | 0,70 → **0,039** | alt 0,40 / abgeschnitten aus 0,5 bis 0,7; **neu ≤ 0,1 / 0,000** |
| Razorline Riot | 5 (1) | 5 → **2** | 0,07 → **0,89** | 0,70 → **0,033** | wie oben |
| Cathedral of Ash | 9 (2) | 9 → **6** | 0,52 → **0,89** | 0,70 → **0,045** | wie oben |
| Machine Reign, Frostfire Run | 0 | 0 → 0 | – | – | die KI driftet dort in dieser Runde nicht |

Lesart: „Stimmen neu < Drifts“, weil eine Stimme, die noch ausklingt oder still weiterläuft (bis 1,5 s nach dem Ende), für den nächsten Drift benutzt wird (kein Neustart); die Korrelation misst den Pegel gegen **die Stärke, die das Modell für den echten Zustand des Karts verlangt** (Rutschstärke, Stufe, Tempo), der neue Pegel folgt ihr mit seinem Aufschwellen. Von den Drift-Bildern hatten **3 % / 17 % / 8 %** eine Rutschstärke unter 0,03 (das Kart rutscht kaum): der alte Klang stand dort auf vollem Pegel, der neue auf dem Schleier (Boden 0,45 × Stufenfaktor).

### 13. Das Modell (`slide.lua`) und die Verdrahtung

| Größe | Wert | Herkunft |
|---|---|---|
| Rutschstärke | `|Quergeschwindigkeit| / Tempo` (0 unter 3,5 m/s) | dieselbe Formel wie `tyres.lua` (Reifenrauch) |
| ab / voll / Schleier | 0,01 / 0,08 / 0,45 | `tyres.DRIFT_SLIP_FROM/FULL/FLOOR`, **gelesen, nicht kopiert** (ein Test pinnt die Gleichheit) |
| Stufenfaktor | 0,70 / 0,85 / 1,00 / 1,00 (Stufe 0 bis 3) | `tyres.DRIFT_TIER` |
| Tempo | nichts unter 3 m/s, voll ab 15 m/s | gewählt (die Rauchrampe 3 bis 15 m/s) |
| `HOLD` | 0,35 s | gewählt: die Lücken der KI-Runden liegen unter 0,35 s; das Ziel läuft in dieser Zeit linear auf null, kehrt der Drift zurück, ist es **derselbe** Drift |
| `UP` / `DOWN` | 0,12 s / 0,16 s | gewählt: ein Sprung des Ziels bewegt den Pegel höchstens um 13 % je Bild |
| Stufenpegel | Zeitkonstante 0,12 s | gewählt (vorher ein Sprung um 0,1 in einem Bild) |
| `LINGER` | 0,4 s | gewählt (wie bei S4-16): eine stille Schleife läuft so lange weiter, bevor sie gestoppt wird |

* **Pegel der Schleife** = `(Boden 0,4 / Metall 0,65 / Offroad und Kerb 0,25 + 0,1 × geglättete Stufe) × Modellpegel × Nässefaktor`; Tonhöhe `0,98 + 0,2 × Modellpegel` (vorher `1 + 0,06 × Stufe`, also bis 1,18: dieselbe Spitze, aber stetig). **Am oberen Ende ist nichts lauter geworden:** ein harter Drift auf Stufe 3 erreicht weiter 0,7 (Spitze der Drift-Schleife im Mitschnitt-Modell −8,0 dBFS im alten wie im neuen).
* **Nässefaktor** `1 − 0,45 × Nässe − 0,35 × Schnee`, nie unter 0,35 (die **lokale** Fahrbahn aus S4-16, §4): auf nasser Fahrbahn nimmt der Drift das Rubbeln, das nasse Zischen (`wx_tire_wet`) und das Schneegeräusch übernehmen und wachsen jetzt mit dem Modellpegel (`1 + 0,35 × Pegel` und `1 + 0,40 × Pegel`, vorher 1 oder 0 nach dem Knopf). Das Quietschen (`tyre_skid`) gibt es auf nasser Fahrbahn nicht (der Reifenzustand erzeugt dort keinen Rauch): unverändert.
* **Der Startklang** (`drift_start`) wird nicht doppelt gespielt, wenn ein Drift innerhalb von `HOLD` zurückkehrt; `drift_release` bleibt beim Loslassen sofort (er fällt mit dem Boost zusammen).
* **Zähler:** neue Zeile `AUDIO_DRIFT drifts= resumes= starts= level= tier= wet= active= loop=` (nur mit `racing.audio_debug=1`).
* **Kosten:** `feedback.step` bei einem driftenden Kart (LuaJIT `-joff`, 7 × 200 000 Schritte, abwechselnd alt/neu): **4,24 → 5,00 bis 5,18 µs**, also +0,8 bis 0,9 µs je Physikschritt (0,005 % von 16,67 ms).

### 14. Nachweise

| Nachweis | Ergebnis |
|---|---|
| `tests/audio_slide.lua`, beide Spuren (Referenz-Lua mit den echten Runden: **740 Prüfungen**; LuaJIT `-joff` ohne Runden; Stand nach dem Nachtrag §17, im ersten Bericht 712) | **Regeln:** die Zahlen sind die des Rauchs, nichts geradeaus, der Pegel wächst mit Rutschstärke, Stufe und Tempo, nichts unter 3 m/s, ein Flackern ist derselbe Drift, nach der Lücke ein neuer. **Echter Emitter auf dem echten Stimmendienst:** Geradeausfahrt 20 s (keine Stimme); Drift an/aus (eine Stimme, Start bei ≤ 0,12, Stopp erst wenn still, kein Bild über 0,1); **proportional** (Schleier < harter Drift, vier Rutschstärken geordnet); die vier Boost-Stufen geordnet; Drift im Kriechgang leise; ein Drift von 30 s (eine Stimme, Pegel auf ±0,005 stetig, Stufenschritte < 0,05); Lücke 0,1 s (eine Stimme, Einbruch unter 30 %); ein Drift nach 1,15 s benutzt die noch laufende Stimme, nach 1,9 s startet eine neue; der Startklang nicht doppelt; ein Sprung mitten im Drift (kein Schritt über 0,1, Stopp erst wenn still); Nässe 0,9 → ×0,595, Schnee 0,9 → ×0,685; Co-op. **Reifen-Audio:** sechs Bremspulse der KI-Art (höchstens zwei Quietsch-Stimmen, höchstens ein Zirpen je Puls) und ein Handbremsen-Drift von 5 s (eine Stimme). **Wetter:** der Zischpegel wächst mit dem Modellpegel (×1,35 bei vollem), der Knopf allein nichts. **Echte Runden aller fünf Strecken:** höchstens eine Stimme je Drift (Flackern zählt nicht), kein Bild über 0,1, still außerhalb eines Drifts, jeder Stopp einer stillen Schleife, der Pegel folgt der echten Rutschstärke (Korrelation ≥ 0,87), besser als die alte Formel; die Simulation (zwölf Karts, 14 s) ist mit und ohne Audio **identisch** |
| **13 Gegenproben** (jede fällt, mit der Meldung des Tests) | `HOLD` 0, Schleier 1 (keine Abhängigkeit vom Rutschen), `UP` und `DOWN` sofort, kein Tempo-Anstieg, keine Stufe, Stufenpegel als Sprung, `LINGER` 0, der Emitter wieder als Schalter auf dem Knopf, kein Nässefaktor, Startklang doppelt, Wetter nach dem Knopf, kein Zurückkehren (alle 13 gefangen; zwei Lücken im ersten Anlauf — Stufenpegel und `LINGER` — habe ich mit je einem Szenario geschlossen) |
| `tests/test_audio_slide.py` | beide Lua-Spuren, die Verdrahtung (Debug-Zeile, Aufrufe), der Hörproben-Renderer, die aufgezeichnete Engine-Fahrt |
| `./tools/validate --quick` | **grün:** 768 Python-Tests (vorher 762), alle Lua-Module; Freeze-Prüfung: nur die bekannten Ausnahmen, `game.project` nur mit der einen Zeile aus A-13, keine Gameplay-Datei |
| `tests/audio_surface_matrix.lua` (S4-16), `weather_audio.lua`, `audio.lua`, `audio_tyres.lua` | grün (der Driftpegel auf dem Kerb ist wie auf dem Boden: Schleier des Bodens); S4-16-Zeile G-10: `RESERVED` → `COVERED` |

**Echte Engine (Defold 1.14.1 Debug, Radeon 890M, Wave-Gerät; `racing.autoplay`, KI-Fahrer):**

| Lauf | Drifts | davon Rückkehr | Stimmen der Schleife | kleinster Nässefaktor | Fehlerzeilen | `voice_audit` |
|---|---:|---:|---:|---:|---:|---|
| **Volles Rennen** Iron Chorus, klar, 3 Runden, 265 s (`audio-smoke`, Mitschnitt) | **29** | 0 | **22** | 1,00 | **0** | ok |
| Iron Chorus, `heavy_rain`, 100 s | 4 | 0 | 3 | **0,55** (= 1 − 0,45 × Nässe 1,0) | 0 | ok |
| Cathedral of Ash, `heavy_rain`, 100 s | 4 | 0 | 4 | 1,00 (die lokale Fahrbahn blieb in den Zeilen trocken, Nässe 0,00) | 0 | ok |
| Iron Chorus, klar, 100 s | 8 | 0 | 7 | 1,00 | 0 | ok |
| Frostfire Run, `heavy_snow`, 100 s | 3 | 1 | 1 | **0,65** (= 1 − 0,35 × Schnee 1,0) | 0 | ok |

Das Rennen: `AUDIO PLAYBACK PASS`, 264,5 s, Spitze **−12,2 dBFS** (Endstand mit der Zirp-Grenze von §17.3; der Lauf davor −11,7), **0 übersteuerte Samples**, `stale_callbacks=0`, `stop_unconfirmed=0`, `voice_failures=0`, `denied=0/0/141/0/0` (die bekannten gedrosselten `crowd_stage`-Anfragen), Audio-Schritt im Mittel 0,232 ms (p95-Bucket 1,0 ms; frühere Einzelläufe 0,180 bis 0,214 ms und Spitzen −10,9 bis −12,4 dBFS: nicht zu trennen, die Runde der KI schwankt und der Rechner ist nicht leer). Aufgezeichnet in `tests/fixtures/slide_engine_1_14_1.json`. Die Fahrten bei Regen und Schnee sind **Zählerstände**: sie zeigen, dass das Modell dort läuft und der Nässefaktor wirkt (0,55 und 0,65 gleich der Rechnung); wie es klingt, zeigen sie nicht. Eine Aufnahme **nur** des Driftklangs gibt es nicht (im Engine-Mix liegt er unter dem Motor, `NOT MEASURED`).

### 15. Hörproben (nicht gehört, ein Modell)

**Korrektur (Nachtrag):** in der ersten Fassung dieser Dateien stand die Tonhöhe der neuen Drift-Schleife fest auf 1,0 (ein Fehler meiner Aufzeichnung: die Tonhöhe wurde in der falschen Variablen mitgeschrieben); die Dateien sind neu erzeugt, die Tonhöhe läuft jetzt wirklich von 0,99 bis 1,18. Vier Dateien: `drift-old.wav`, `drift-new.wav` (Drift-Schleife und Quietschen allein) und **`drift-old-with-engine.wav`, `drift-new-with-engine.wav`** (dasselbe unter dem Motor des Spielers, mit den Pegeln und Tonhöhen, die das Motormodul gesetzt hat: die Antwort darauf, ob der Drift über dem Motor zu hören ist). Zu den ersten zwei: 45 s (5 bis 50 s) der echten Iron-Chorus-Runde, 25 s davon im Drift, durch die **echten** Pegel- und Tonhöhen-Reihen beider Emitter gespielt (`drift_loop` und das unveränderte Quietschen `tyre_skid`), beide um **denselben** Betrag über dem Spielpegel (15 dB, die lautere Datei bei −3 dBFS): der Unterschied ist der echte. **Ein Modell, kein Spielmitschnitt**: Defold-Mischer, Motor, andere Klänge und Gruppenpegel fehlen, ein Pegel gilt je Bild mit linearer Rampe dazwischen. Die Reihen stehen in `iron_chorus_lap.csv` (`SLIDE_DUMP=build/audio-evidence-s417/iron_chorus_lap.csv`, `tests/audio_slide.lua`), der Renderer ist `tools/audio_pipeline/drift_reference.py`. Spitzen: alt −3,6 dBFS, neu −3,0 dBFS (gleich skaliert); die Spitze der Drift-Schleife allein −8,1 dBFS in beiden. Mit Motor (alle vier Dateien einer Gruppe mit einem Pegel, 11,3 dB über dem Spiel): Motor allein −7,0 dBFS, die Drift-Schleife liegt rund 4,6 dB darunter. Größter Schritt des Pegels zwischen zwei Bildern: **0,70 → 0,039**.

### 16. Risiken, offene Punkte, Befehle und Rollback

* **Nicht gehört.** Ob das Aufschwellen (0,12 s), das Ausklingen (0,16 s plus 0,35 s Halten) und der Schleier bei kleinem Rutschen gut klingen, entscheidet nur das Ohr (`NOT TESTED`). Ein Drift ohne Rutschen ist jetzt leiser (Schleier, Stufe 0: 0,32 des alten Pegels).
* **Gewählt, nicht gemessen:** `HOLD`, `UP`/`DOWN`, `LINGER`, der Tempo-Anstieg und die Nässeanteile; wie Menschen driften (Dauer, Lücken des Knopfs, Rutschstärke), ist `NOT MEASURED` (die Daten sind von der KI; für `HOLD` und `LINGER` zeigt §17 am KI-Feld, dass sie auf Plateaus liegen).
* **Der Abklang hängt am Knopf-Ende:** nach dem Loslassen läuft der Klang noch rund 0,5 s aus; der Boost-Klang (`drift_boost`) und das Loslassen (`drift_release`) kommen sofort, das ist so gewollt, aber ungehört.
* **Das Quietschen** (`tyre_skid`, Sprint-3-Reifenzustand) habe ich nicht verändert: es folgt dem Rauch, ist auf nasser Fahrbahn aus und startet bei Bremspulsen nicht doppelt (neu geprüft). Dass es im Drift fast Vollpegel (0,98 × 0,32) erreicht, ist Sprint-3-Auslegung des Rauchs und nicht Teil dieses Pakets (Pegelabgleich: S4-33).
* **Bremsen:** außer dem Zirpen beim Blockieren (`tyre_lockup`) und dem Glühen der Scheiben (`disc_sizzle`) gibt es keinen Bremsklang. Die einzelne KI blockiert in den Messrunden nie, das Feld sehr wohl (§17): das Zirpen ist deshalb am Feld und an der echten Kartphysik (harte Bremsung aus Höchsttempo) geprüft, nicht mehr nur mit Bremspulsen.
* **Rewind-Wiedergabe, Co-op:** Co-op ist im Lua-Test (zwei Modelle), nicht in der Engine geprüft. Die Wiedergabe nutzt diese Audio-Sitzung nicht, hat aber **eigene** einfachere Drift- und Flugklänge (§24.5; im Nachtrag zu S4-18 korrigiert, vorher stand hier nur „nutzt sie nicht“).
* **Kerb:** driften geht nur auf `road` (die Fahrphysik); der Kerb hat die Boden-Pegelfamilie, ein Drift dort kommt praktisch nicht vor.

```bash
.cache/ui-qa/bin/python -m unittest tests.test_audio_slide                       # beide Lua-Spuren, Hörproben-Renderer, Engine-Fahrt
printf 'SLIDE_TRACE=true\n' > /tmp/t.lua; cat tests/audio_slide.lua >> /tmp/t.lua; .cache/ui-qa/bin/python tools/validation/run_lua.py /tmp/t.lua   # die Tabelle alt/neu je Strecke
SLIDE_DUMP=... (siehe §15)                                                         # die Reihen für die Hörproben
RIFF_AUDIO_EVIDENCE=build/audio-evidence-s417-race ./tools/defold audio-smoke      # das volle Rennen mit AUDIO_DRIFT
.cache/ui-qa/bin/python tools/audio_pipeline/slide_race.py record --log build/audio-evidence-s417-race/race-music0.log --run build/audio-evidence-s417-race/race-music0.json --out tests/fixtures/slide_engine_1_14_1.json
```

**Rollback:** `git revert` der S4-17-Commits stellt den Schalter auf dem Knopf (Pegel 0,4 + 0,1 je Stufe, Abschneiden beim Loslassen) und die Wetterschichten nach dem Knopf her; Spielstände, Assets und Konfiguration sind nicht betroffen. Nur das Wetter zurück: in `weather.lua` `local drift=slide and slide.level or ...` durch `(k.drifting and 1 or 0)` ersetzen.

### 17. Nachtrag: das Feld, die Zirp-Grenze und was ich geschlossen habe (nach dem ersten Bericht; Auftrag: „wenn du was optimieren, fixen oder verbessern kannst, mach das“)

**17.1 Das ganze KI-Feld statt eines Karts** (Lua-Physik, zwölf KI-Fahrer, Headliner, Seed 731, 100 s Rennen je Strecke; die erste Messung hatte nur das einzelne KI-Kart):

| Strecke | Drift-Pressen (von Fahrern) | Blockieren | Länge einer Presse: Median (p10 / p90) | Lücken zwischen Pressen (≤ 0,35 s / ≤ 0,5 s / ≤ 1 s) |
|---|---:|---:|---|---|
| Iron Chorus | 33 (8) | 122 | 1,2 s (0,1 / 4,1) | 3 / 7 / 11 von 25 |
| Razorline Riot | 43 (8) | 132 | 0,8 s (0,1 / 2,4) | 3 / 3 / 5 von 35 |
| Cathedral of Ash | 34 (12) | 134 | 0,8 s (0,1 / 2,7) | 3 / 4 / 9 von 22 |
| Machine Reign | 59 (11) | 134 | 1,4 s (0,5 / 3,4) | 2 / 5 / 17 von 48 |
| Frostfire Run | 25 (11) | 105 | 1,1 s (0,1 / 3,6) | 2 / 4 / 5 von 14 |

Damit ist der Befund aus dem ersten Bericht **berichtigt**: Machine Reign und Frostfire Run haben Drifts (die einzelne KI-Runde driftet dort nur nicht), und die KI **blockiert** ständig (105 bis 134 Mal in 100 s im Feld; die einzelne KI nie). Jede zehnte Presse ist nur 0,1 s lang (ein Antippen): getestet (ein leises Aufblitzen, Spitze 0,15, eine Stimme, kein Schritt über 0,1).

**17.2 `HOLD` und `LINGER` liegen auf Plateaus** (dieselben Felder, nur das Modell, `HOLD` von 0 bis 1,0 s, `LINGER` von 0,4 bis 2,0 s; „Neustarts“ = eine neue Stimme innerhalb von 1 s nach dem Stopp der vorigen):

* **`HOLD`** (Stimmen bei `HOLD` 0 / 0,1 / 0,2 / **0,35** / 0,5 / 1,0): Iron Chorus 22 / 22 / 22 / **22** / 22 / 22, Razorline Riot 38 / 38 / 38 / **35** / 35 / 35 (Neustarts 4 / 4 / 4 / **1** / 1 / 2); `HOLD` 0,35 ist dort der kleinste Wert, ab dem die Stimmen nicht weiter sinken, und kostet nichts, was ein größerer nicht auch kostet. Die Zahl der „Rückkehren“ steigt mit `HOLD` (Iron Chorus 0 bis 11): ein längeres Halten würde Drifts zusammenlegen, die ein Mensch als zwei hört.
* **`LINGER`** (Stimmen / Neustarts innerhalb 1 s / still laufende Stimmensekunden bei 0,4 / 0,8 / 1,2 / 2,0 s): Razorline 35/1/14 → 35/2/27 → 34/2/40 → 32/3/65; Iron Chorus 22/2/9 → 22/2/17 → 21/1/26 → 20/1/43; Cathedral 24/1/8 → 23/0/16 → 23/0/23 → 23/0/38; Frostfire 20/0/8 → … 20/0/40. **Nur Machine Reign** (Drift-Ketten in engen Wechselkurven: 17 von 48 Lücken unter 1 s) zeigt einen Effekt: 39/10/17 → 39/12/32 → 35/8/46 → **27/2/70**. Ein Neustart ist durch die Ein- und Ausblendung kein Klick, kostet nur eine Stimmenvergabe; die Stimmensekunden vervierfachen sich dafür. **Gelassen bei 0,4 s**: vier von fünf Strecken liegen auf einem Plateau, und gehalten wird nur für das menschliche Kart (eine Stimme).

**17.3 Das Zirpen der Gegner war überladen: behoben.** Im Feld sperrten oft mehrere Karts zugleich (eine Bremszone): aus der Sicht von Kart 1 kamen **28 bis 51 Zirpen von Gegnern je 100 s und bis zu 6 bis 9 in einer einzigen Sekunde** (`tyre_lockup`, Register `max_voices` 3, Abklingzeit 0,12 s). Eine Mindestzeit je Kart hätte kaum geholfen (nur 14 bis 16 Prozent der Wiederholungen eines Karts liegen unter 1 s; die Ballungen kommen von **verschiedenen** Karts). Jetzt (`tyres.lua`, Audio): die Gegner zirpen nur, wenn sie zu den **nächsten zwei** gehören (wie ihr Quietschen: `M.OPPONENTS`), und höchstens **zwei in einer Sekunde** (`M.CHIRP_BUDGET`, `M.CHIRP_WINDOW`); das eigene Zirpen des Menschen wird nie zurückgehalten.

| Strecke (100 s Feld, Kart 1) | Zirpen der Gegner vorher → nachher | meiste Zirpen in einer Sekunde vorher → nachher |
|---|---|---|
| Iron Chorus | 14 → **7** | 6 → **3** |
| Razorline Riot | 50 → **22** | 6 → **3** |
| Cathedral of Ash | 42 → **19** | 9 → **3** |
| Machine Reign | 28 → **15** | 7 → **3** |
| Frostfire Run | 37 → **14** | 9 → **3** |

Das eigene Zirpen (7 bis 17 je 100 s) und das Quietschen (19 bis 29 Stimmen) sind unverändert; die 3 in einer Sekunde sind das eigene Zirpen plus zwei Gegner. Getestet in `tests/audio_tyres.lua` (vier Gegner sperren zugleich: die **nächsten** zwei zirpen, auch wenn sie am Ende der Liste stehen; eine zweite Welle in derselben Sekunde bekommt nichts, eine Sekunde später wieder; das eigene Zirpen bleibt) und am Feld in `tests/audio_slide.lua` (je Strecke 45 s: höchstens 3 in einer Sekunde, mindestens 20 Drift-Pressen und 150 Blockierer insgesamt). **4 von 4 Gegenproben fallen** (Budget unbegrenzt, jeder Gegner statt der nächsten, kein Ablaufen des Fensters, Budget 0).

**17.4 Echte Kartphysik, harte Bremsung** (`tests/audio_slide.lua`, `runtime.step` mit Gas 8 s, dann Vollbremsung 3 s): ein Zirpen, das Quietschen schwillt auf (über 0,7) und stirbt mit dem Tempo, danach nichts mehr von den Reifen, die Drift-Schleife startet nie. Das ersetzt den Hinweis des ersten Berichts, das Zirpen sei nur mit Bremspulsen geprüft. **Ein langer Drift** braucht eine Kurve: die echte KI-Runde auf Razorline Riot hält einen von **19,7 s**; er ist **eine Stimme** (null neue Stimmen innerhalb des Drifts, geprüft).

**17.5 Die Engine driftet auf allen fünf Strecken** (`surface_trials.py weather`, `racing.autoplay`, 100 bis 110 s, `AUDIO_DRIFT`):

| Lauf | Drifts | Stimmen | kleinster Nässefaktor | Fehlerzeilen |
|---|---:|---:|---:|---:|
| Iron Chorus klar / Regen | 8 / 4 | 7 / 3 | 1,00 / 0,55 | 0 |
| Razorline Riot klar | 8 | 6 | 1,00 | 0 |
| Cathedral of Ash Regen | 4 | 4 | 1,00 (die lokale Fahrbahn blieb trocken) | 0 |
| Machine Reign klar / Regen | 5 / 8 | 4 / 5 | 1,00 / 0,55 | 0 |
| Frostfire Run Schnee | 3 (eine Rückkehr) | 1 | 0,65 | 0 |

Damit ist das Risiko „Drifts nur in Szenarien“ geschlossen: in der Engine laufen Drifts auf allen fünf Strecken ohne Fehler und mit `voice_audit=ok`.

**17.6 Was ich offen lasse.** Das Quietschen im Drift bleibt auf seinem Sprint-3-Pegel (fast voll): ohne Gehör ändere ich einen Pegel nicht, den S4-33 mit dem Mix abgleicht; die Hörprobe mit Motor (§15) zeigt den Zusammenhang. Menschliches Driften und Bremsen bleiben `NOT MEASURED`; Co-op und die Rewind-Wiedergabe in der Engine `NOT TESTED`.

---

## S4-18 — Sprung-, Flug- & Landegeräusche

Stand: 2026-11-24, Basis `b9b3dad`. Lieferung: `game/core/audio/air.lua` (neu), Änderungen in `feedback.lua`, `contact.lua` (eine Regel statt zwei), `session.lua` (Debug-Zeile und die Gegner); Tests `tests/audio_air.lua`, `tests/test_audio_air.py`; Werkzeuge `tools/audio_pipeline/air_reference.py` und `slide_race.py record-air`. **Kein neues Asset, keine Änderung an `game.project`, an Fahrphysik, Kart, Rampen, Partikeln, Wertung oder Rennen.**

### 18. Kurzfassung

1. **Befund:** Auf den echten KI-Runden klang jede Rampe richtig: ein Absprungklang, eine Landung, eine Flugschleife (Lone-KI-Runden: 1 Sprung und 1 Landung auf vier von fünf Strecken, Aufprall 10,5 bis 11 m/s, alles `landing_heavy`; 0 Landungen ohne Sprung, 0 Landungen unter 0,3 s nach der vorigen). Vier Dinge stimmten trotzdem nicht: (a) die **Flugschleife** setzte bei 0,4 s Flug mit einem Schritt auf 0,12 ein und wurde beim Aufsetzen **aus bis zu 0,5 abgeschnitten** (größter Schritt 0,34 bis 0,50 in einem Bild); (b) der Pegel einer Landung kannte **drei Stufen** (0,5 / 0,75 / 1,0 bei 4 und 7 m/s) und **jede Rampenlandung (9 bis 16 m/s laut Zählung von Sprint 3) war gleich laut 1,0**; (c) es gab **keine Entprellung**: auf echter Kartphysik über eine schnelle Rüttelstrecke (Boden fällt alle 0,1 s um 0,8 m) macht das Kart **36 Aufsetzer in 8 s, 34 davon spielten eine Landung** (alle 0,2 s); (d) Sprünge und Landungen der **Gegner waren stumm**.
2. **Änderung:** das neue Modul `air.lua` liest für Boden, Ruhezeit und Intensität die **Zahlen des Sprint-3-Cues** (`vfx.json`, gelesen, nicht kopiert; ein Test pinnt die Gleichheit), macht den Pegel der Landung **stetig** aus dem Aufprall, hält Kontaktflattern in einer **Ruhezeit von 0,3 s und einer Episode von 0,6 s** zurück (eine schwere Landung wird nie verschluckt), lässt die Flugschleife **aufschwellen und ausklingen**, und lässt die **nächsten zwei Gegner** innerhalb von 34 m positional hören (höchstens zwei Cues je Sekunde). Die Sprint-3-Partikel und ihre Ereignisse bleiben unberührt: der Ton hört auf **dieselben** Ereignisse (`jump`, `land`).
3. **Gemessen:** 2132 Prüfungen im Referenz-Lua (2095 in der LuaJIT-Spur), darunter die **echte Kartphysik** auf einer Rüttelstrecke und an einer Rampe, echte Runden aller fünf Strecken, das KI-Feld auf zwei Strecken und die Isolation der Simulation; **15 von 15 Gegenproben fallen**; in der echten Engine ein volles Rennen (3 Absprünge, 3 Landungen, 3 Flugschleifen, 0 entprellt, 0 Fehler).
4. **Offen / nicht belegt:** **nicht gehört** (Hörproben §22); der Landepegel (die typische Rampenlandung ist jetzt 0,83 statt 1,0) und die Episode von 0,6 s sind gewählt, nicht an Menschen gemessen; die Gegner-Cues sind ungehört; Rewind-Wiedergabe und Co-op nicht in der Engine geprüft. **Nachtrag §24 (Auftrag: „soweit wie möglich optimieren“):** die Gegner werden bis 50 m gehört, nasse Fahrbahn und Schnee verändern die Landung, eine perfekte Landezone bekommt einen Akzent aus dem Bestand (GM-JMP-04 jetzt `COVERED`, ungehört), und die Rewind-Wiedergabe hat entgegen meiner ersten Aussage **eigene, einfachere Sprung- und Driftklänge** (§24.5, Freeze: nicht angefasst).
5. **Freigaben:** keine nötig. **Rollback:** §23.

### 19. Die Ereignisse, lokalisiert und priorisiert (VERIFIED, aus dem Code)

| Priorität | Ereignis / Zustand | Quelle | Verbraucher | Verwendung im Ton |
|---|---|---|---|---|
| **P1** | `jump {driver_id, ramp_id}` | `game/main/runtime.lua:262`: ein Kart erreicht das Rampenende schneller als 5 m/s (die zweite Sendestelle `controller.lua:113` feuert nie: der Sprung-Eingang ist im Spiel immer falsch) | Sprint-3-Puffs (`feedback/jumps.lua`), Telemetrie, Wertung (Rampenpunkte) | Absprungklang `jump`, Pegel nach Tempo; Gegner positional |
| **P1** | `land {driver_id, airtime, impact_speed, ramp_id}` | `game/core/kart/controller.lua:125`: **jedes** Wiederaufsetzen (Rampe, Kuppe, Kante) | Sprint-3-Puffs und -Funken, Rampenpunkte, Rewind-Erkennung | Landeklang (`landing_light/medium/heavy`), Klasse und Pegel nach `impact_speed`; Boden, Ruhezeit, Episode; Gegner positional |
| P2 | `k.grounded`, `k.airtime` | Zustand des Karts (nur lesen) | `feedback.lua` | Flugschleife `airtime` |
| P3 | `jump_landing {zone_id, quality}` | `game/core/track/landings.lua:19`: die Landung trifft eine Landezone (Iron Chorus hat keine; die anderen je eine „perfect“-Zone mit Boost 8 bis 9 und eine „clean“-Zone ohne) | Wertung, Groove, Telemetrie, Rewind | **kein Klang**: die perfect-Landung löst den Boost aus (`boost_start`, `boost_loop`), die clean-Landung gibt nur Punkte; **Entscheidung:** kein Zusatzakzent ohne Hörentscheidung (GM-JMP-04 `DEFERRED`) |
| nicht benutzt | `edge.liftoff/touchdown`, `touchdown_speed` des Audio-Adapters (S4-10) | `drive_state.lua` | – | die Bus-Ereignisse tragen dieselben Daten (`impact_speed`, `airtime`) und gelten für jedes Kart |
| nicht benutzt | `hits.derive` (Absprung/Landung aus aufgezeichneten Kartzuständen) | `feedback/hits.lua` | nur Rewind-Wiedergabe, Sprint-3-Sicht | die Wiedergabe hat keine Audio-Sitzung |

**Wo der Ton und die Partikel dieselben Zahlen haben** (`vfx.json`, von `air.lua` gelesen): Boden einer Landung (`airtime` 0,08 s **oder** `impact_speed` 2 m/s), Ruhezeit 0,3 s (Landung) und 0,5 s (Absprung), Intensität (`impact_from` 3, `impact_full` 15, `floor` 0,55; `speed_from` 8, `speed_full` 26, `floor` 0,7). Hier sind die Partikel von **S4-18 nicht verändert**.

### 20. Das Modell (`air.lua`)

* **Landung.** Boden wie die Partikel (ein Randhüpfer unter beiden Schwellen zählt nicht, `dropped`). **Sample** weiter nach der Klasse (leicht unter 4, mittel 4 bis 7, schwer ab 7 m/s: dieselbe Regel wie immer, `contact.landing_class` fragt jetzt `air.class_of`). **Pegel stetig:** unter 3 m/s ein Bruchteil des Bodens (0,55), von 3 bis 15 m/s linear von 0,55 auf 1,0, darüber 1,0 (die Zahlen des Puffs). **Ruhezeit** 0,3 s je Kart: ein zweites Aufsetzen so kurz nach dem ersten ist Kontaktflattern. **Episode** 0,6 s: Aufsetzer, die weniger als 0,6 s nach dem vorigen kommen (gehört oder nicht), sind **derselbe Rüttelabschnitt**: der erste wird gehört, der Rest nicht; **eine schwere Landung (≥ 7 m/s) wird nie von einer Episode verschluckt** (nur die Ruhezeit gilt noch).
* **Absprung.** Pegel `0,7 + 0,3 × (Tempo − 8) / 18` (die Rampen werden mit 24 bis 35 m/s genommen: 0,97 bis 1,0), Ruhezeit 0,5 s.
* **Flugschleife** (`airtime`): beginnt nach 0,4 s Flug (wie vorher), Ziel `min(0,7, Flugzeit × 0,3)` (wie vorher), der Pegel folgt mit 0,15 s (auf) und 0,06 s (ab): sie schwillt auf und klingt beim Aufsetzen in rund 13 Bildern aus, das Landegeräusch deckt sie; gestoppt wird erst, wenn sie still ist (≤ 0,01).
* **Gegner.** Die nächsten **zwei** Gegner (wie ihr Quietschen) innerhalb von 50 m des ersten Menschen (im ersten Stand 34 m, §24.2), mit Entfernungspegel `(1 − d/34)²`, Pan nach dem Hörermodell (S4-13), **0,7 × (Landung) / 0,6 × (Absprung)**, höchstens zwei Cues je Sekunde. Der Mensch und im Co-op der zweite Mensch gehören nicht dazu.
* **Zähler:** `AUDIO_AIR takeoffs= landings= dropped= debounced= flights= level= rivals heard= held= far=` (nur mit `racing.audio_debug=1`).
* **Kosten:** `feedback.step` bei Geradeausfahrt (LuaJIT `-joff`, 7 × 200 000 Schritte, abwechselnd alt/neu): **3,81 → 4,09 µs**, +0,28 µs je Physikschritt.

### 21. Nachweise

**Vorher / nachher** (gleiche Szenarien; „vorher“ ist der Stand `b9b3dad`, aus seiner Formel nachgebildet oder gemessen):

| Fall | vorher | nachher |
|---|---|---|
| Flugschleife, echte Rampe (Cathedral of Ash, Flug 1,1 s) | Einsatz bei 0,12 in einem Bild, Schnitt aus 0,34; größter Schritt **0,335** | erster Pegel 0,013, größter Schritt **0,071**, gestoppt bei ≤ 0,011 |
| Pegel einer Landung bei 3 / 5,5 / 7 / 10,5 / 13 / 15 m/s | 0,5 / 0,75 / 1,0 / 1,0 / 1,0 / 1,0 | **0,55 / 0,64 / 0,70 / 0,83 / 0,93 / 1,00** |
| Echte Rampenlandung (10,5 m/s) | 1,0 | 0,83 |
| Rüttelstrecke (Boden fällt alle 0,1 s um 0,8 m), echte Kartphysik, 8 s | 36 Aufsetzer, **34 Landungsklänge** (alle 0,2 s) | **2** (der Anfang der Strecke und die echte Rampe, die das Kart nach etwa 6 s nimmt) |
| Holpriger Boden (alle 0,5 s ein Aufsetzer), 8 s | 14 Klänge | 2 (derselbe Abschnitt, dieselbe Rampe) |
| Zweiter Absprung 0,3 s nach dem ersten | zwei Klänge | einer |
| Gegner springt 6 m neben dem Spieler | nichts | positional, 0,7 × Landung × Entfernungspegel |

**Tests.**

| Test | Inhalt |
|---|---|
| `tests/audio_air.lua` (Referenz-Lua mit echten Runden und KI-Feld: **2132 Prüfungen**; LuaJIT `-joff` ohne diese Teile: 2095) | **Regeln:** die Zahlen sind die des Sprint-3-Cues, Boden, Klasse, der Pegel nie fallend und ohne Stufe an 3, 4 und 7 m/s, Ruhezeit und Episode, schwere Landung nie verschluckt, das Modell der Flugschleife. **Echter Emitter auf dem echten Stimmendienst:** Fahren am Boden (kein Klang), eine kleine, eine mittlere und eine große Landung (drei Samples, drei Pegel), 14 Landungen von 2 bis 15 m/s (jede gehört, keine leiser als die vorige), ein Randhüpfer (nichts), schnelle Berührungen (acht in 0,7 s: **eine** Landung, danach nach einer Sekunde Ruhe wieder eine), holpriger Boden, eine schwere Landung 0,4 s nach einem Hüpfer (gehört), **drei Sprünge hintereinander** (drei Absprünge, drei Landungen in der Reihenfolge, die härtere lauter), zwei Absprünge in 0,3 s (einer), Ereignisse eines anderen Fahrers (nichts für den Spieler), die Flugschleife (Einsatz nach 0,4 s, Schritt ≤ 0,1, Stopp erst wenn still, ein Hüpfer von 0,35 s ohne Schleife). **Gegner:** vier landen zugleich (die nächsten zwei, auch wenn sie am Ende der Liste stehen), eine ferne und der Spieler nicht, das Budget, Co-op. **Echte Kartphysik:** zwei Rüttelstrecken (≥ 30 Aufsetzer, höchstens 2 Klänge) und eine echte Rampe (jedes Ereignis ein Cue, die Landung schwer bei 0,83). **Echte Runden aller fünf Strecken:** für jeden Absprung und jede Landung genau ein Cue und sonst keiner, eine Flugschleife je Flug, kein Schritt über 0,1, ohne Rampe kein Klang; **das KI-Feld** (60 s, Razorline Riot und Cathedral of Ash): die Cues des Spielers sind seine Ereignisse, die Gegner innerhalb des Budgets; die Simulation ist mit und ohne Audio **identisch** |
| **15 Gegenproben** (jede fällt) | keine Ruhezeit, keine Episode, die schwere Landung von der Episode verschluckt, kein Boden, Pegel nach Klasse (Stufen), Flugschleife sofort an, Flugschleife abgeschnitten, Flugschleife ab dem ersten Bild, jeder Gegner (99), kein Budget, Gegner aus jeder Entfernung, keine Ruhezeit beim Absprung, Landepegel immer 1, Absprungpegel immer 1, der Spieler spielt auch die Gegner-Ereignisse |
| `tests/test_audio_air.py` | beide Lua-Spuren, die Verdrahtung, die Sprint-3-Zahlen, der Hörproben-Renderer, die aufgezeichnete Engine-Fahrt |
| `./tools/validate --quick` | **grün:** 775 Python-Tests (vorher 768), alle Lua-Module; ein Sprint-3-Test (`test_vfx_jumps`: kein Wort „puff“ in den Audiodateien) schlug im ersten Lauf an einem Kommentar von mir an und ist behoben; Freeze-Prüfung: nur die bekannten Ausnahmen, keine Gameplay-Datei, `game.project` nur mit der Zeile aus A-13 |

**Echte Engine** (Defold 1.14.1 Debug, Radeon 890M, Wave-Gerät; `./tools/defold audio-smoke`, Iron Chorus, Headliner, 3 Runden, KI, 265 s): `AUDIO PLAYBACK PASS`; **3 Absprünge, 3 Landungen, 3 Flugschleifen, 0 entprellt, 0 Randhüpfer**, Gegner: 0 gehört (6 Ereignisse weiter als 34 m weg); `voice_audit=ok`, `voice_failures=0`, **0 Fehlerzeilen**; Spitze −11,7 dBFS (im Endstand nach dem Nachtrag §24 wiederholt: −12,3 dBFS, dieselben Zähler, 0 Splash, 0 Akzent, 0 Fehler), 0 übersteuerte Samples; Audio-Schritt im Mittel 0,248 ms (p95-Bucket 1,0 ms; Einzellauf, der Rechner hatte andere Last: Load-Average 3,8; frühere Läufe 0,18 bis 0,23 ms: nicht zu trennen). Aufgezeichnet in `tests/fixtures/air_engine_1_14_1.json`. Iron Chorus hat keine Landezonen.

### 22. Hörproben (nicht gehört, ein Modell)

`build/audio-evidence-s418/ramp-old.wav` / `ramp-new.wav` (ein Rampensprung der echten Runde auf Cathedral of Ash: Absprung, Flug, Landung) und `washboard-old.wav` / `washboard-new.wav` (8 s über die Rüttelstrecke), je Paar um denselben Betrag über dem Spielpegel (14 dB; die lautere Datei bei −3 dBFS), erzeugt mit `tools/audio_pipeline/air_reference.py` aus den echten Reihen (`AIR_DUMP=build/audio-evidence-s418` im Test). Ein Modell: Motor, Reifen und Mischer fehlen. Zahlen: Rampe, größter Schritt der Flugschleife 0,335 → 0,071; Rüttelstrecke 34 → 2 Klänge.

### 23. Risiken, offene Punkte, Befehle und Rollback

* **Nicht gehört.** Ob das Aufschwellen der Flugschleife und ein Landegeräusch, das für die typische Rampenlandung um 1,6 dB leiser ist als vorher, besser oder schlechter klingen, entscheidet nur das Ohr (`NOT TESTED`). Der Landepegel ist an die Zahlen des Puffs gebunden, nicht an eine Hörschwelle.
* **Gewählt, nicht gemessen:** die Episode von 0,6 s (das Doppelte der Ruhezeit; menschliches Fahren über holprigen Boden ist `NOT MEASURED`), die Zeiten der Flugschleife, die Gegner-Faktoren 0,7 und 0,6. Auf einem Rüttelabschnitt hört man nur noch den ersten Aufsetzer: ein anhaltendes Poltern wäre ein eigener Klang (kein Asset dafür).
* **Gegner-Cues ungehört** und im KI-Feld selten (60 s: 3 gehört, 7 durch Rang oder Budget gehalten, 22 zu weit); ob sie auffallen oder fehlen, ist offen.
* **Landezonen-Akzent (GM-JMP-04):** im ersten Stand nicht gebaut, im Nachtrag §24.4 mit dem vorhandenen Erfolgsklang `solo_success` für perfect-Landungen (ungehört, abschaltbar).
* **Oberfläche und Wetter:** nasse Fahrbahn und Schnee verändern die Landung seit §24.3; Metall und Staub nicht (kein Klang dafür im Bestand); die drei Samples sind sich im Pegel gleich (−12 dBFS Spitze, A-bewertet −33,9 / −33,5 / −33,3 dB).
* **Rewind-Wiedergabe, Co-op:** siehe §24.5 und §24.6 (die Wiedergabe hat **eigene** vereinfachte Klänge; Co-op: die Sitzung läuft in der Engine, ein Co-op-Sprung nicht).

```bash
.cache/ui-qa/bin/python -m unittest tests.test_audio_air                          # beide Lua-Spuren, Hörproben-Renderer, Engine-Fahrt
printf 'AIR_TRACE=true\n' > /tmp/t.lua; cat tests/audio_air.lua >> /tmp/t.lua; .cache/ui-qa/bin/python tools/validation/run_lua.py /tmp/t.lua   # die Tabellen
mkdir -p build/audio-evidence-s418; (printf 'AIR_DUMP="build/audio-evidence-s418"\nSKIP_REAL_LAP=true\n'; cat tests/audio_air.lua) > /tmp/t.lua; .cache/ui-qa/bin/python tools/validation/run_lua.py /tmp/t.lua
.cache/ui-qa/bin/python tools/audio_pipeline/air_reference.py build/audio-evidence-s418 --from 68.8 --to 72.5
RIFF_AUDIO_EVIDENCE=build/audio-evidence-s418-race ./tools/defold audio-smoke
.cache/ui-qa/bin/python tools/audio_pipeline/slide_race.py record-air --log build/audio-evidence-s418-race/race-music0.log --run build/audio-evidence-s418-race/race-music0.json --out tests/fixtures/air_engine_1_14_1.json
```

**Rollback:** `git revert` der S4-18-Commits stellt die Landung nach drei festen Stufen ohne Entprellung, die Flugschleife ohne Ein- und Ausblenden und die stummen Gegner her; Spielstände, Assets und Konfiguration sind nicht betroffen. Nur die Entprellung zurück: `M.EPISODE=0` und `M.LAND_GAP=0` in `air.lua`; nur die Gegner stumm: in `session.lua` `air=air.new(session)` entfernen.

### 24. Nachtrag: was ich nach dem ersten Bericht geschlossen habe (Auftrag: „da auch soweit wie möglich optimieren und anpassen“)

**24.1 Rüttelabschnitte kommen im echten Spiel nicht vor (Messung, kein Klang gebaut).** Das KI-Feld (zwölf Fahrer, Headliner, Seed 731, 100 s je Strecke, alle fünf Strecken) landet **105 Mal** (12 / 29 / 28 / 14 / 22; jedes Mal nach einem Rampensprung, Aufprall im Median 9,2 bis 11,0 m/s, höchstens 15,9). **Drei** Landungen ohne Rampe, alle auf Frostfire Run, alle unter dem Boden (Flug 0,02 s, Aufprall 0,5 m/s: Randhüpfer), **keine einzige** weniger als 0,6 s nach der vorigen desselben Karts. Die Entprellung greift im echten KI-Spiel also nie; die Rüttelstrecke ist ein künstlicher Test der echten Kartphysik. Ein anhaltendes Poltern bräuchte einen eigenen Klang **und** gibt es auf diesen Strecken nicht zu vertonen; wie Menschen über Kerb, Deck und Kante fahren, ist `NOT MEASURED`.

**24.2 Gegner bis 50 m.** Abstand der Gegner-Ereignisse zum ersten Kart (Absprünge und Landungen, 100 s Feld): bis 34 m 0 / 22 / 5 / 2 / 6, 34 bis 50 m 1 / 12 / 5 / 2 / 4 (die Spalten sind die Strecken in der Reihenfolge Iron Chorus, Razorline, Cathedral, Machine Reign, Frostfire), über 70 m 20 / 10 / 36 / 15 / 22. Zu den nächsten zwei innerhalb von 34 m gehören 0 / 8 / 5 / 2 / 4 Ereignisse, innerhalb von 50 m 1 / 8 / 8 / 2 / 6. Eine Landung ist lauter als ein Reifenquietschen: `M.RANGE` 34 → **50 m** (der Entfernungspegel `(1 − d/50)²` lässt die fernen sehr leise). Die meisten Ereignisse der Gegner sind weit weg: im 120-s-Lauf der Engine bei Regen wurden 4 bis 9 gehört.

**24.3 Fahrbahn unter der Landung.** Der Spieler bekommt (nur er, nicht die Gegner): **Schnee** nimmt der Landung bis zu 25 % (`snow_factor`, bei Schnee 0,9: ×0,775); **eine nasse Fahrbahn** (lokale Nässe aus S4-16 ab 0,5) und ein Aufprall ab 3 m/s fügen den Pfützenklang `wx_splash` hinzu (Pegel 0,6 × Nässe × Landepegel, Tonhöhe 0,9; eine entprellte Landung macht auch keinen Splash). Getestet: trocken nichts, nass Landung plus ein Splash, kleine Landung nass keiner, sechs Aufsetzer in 0,5 s nass: **eine** Landung und **ein** Splash. **Engine** (Regen, 120 s, `autoplay`): Iron Chorus 1 Landung / 1 Splash, Machine Reign 1 / 1, Razorline Riot 2 / 2; Frostfire Run bei Schnee 1 Landung / 0 Splash; 0 Fehler, `voice_audit=ok`.

**24.4 Akzent für eine perfekte Landezone (GM-JMP-04, ungehört).** `jump_landing {quality="perfect"}` (die Risiko-Spur: sie boostet, der Boost klingt schon) bekommt den vorhandenen Erfolgsklang `solo_success` (der Klang für das Gelingen einer Abkürzung): Pegel 0,4, **0,2 s nach dem Aufprall**, höchstens einer je Sekunde. Eine **clean**-Zone (die normale Spur: nur Punkte auf der HUD) bekommt nichts, ebenso Ereignisse eines anderen Fahrers. Abschalten: `air.ZONE_ACCENT` leer. Gewählt, nicht gehört. In den KI-Runden trifft die einzelne KI **nur clean**-Zonen (fünf Runden, vier davon mit Rampe: 0 perfect, 4 mal clean, 0 Chimes): der Akzent entsteht dort nie; in der Engine kam er bei Regen auf Iron Chorus und Razorline Riot je einmal vor. Das Zeugnis der Zahl ist also: für jede perfect-Landung genau ein Chime (Test), in einer echten Runde auf zwei Strecken gesehen.

**24.5 Die Rewind-Wiedergabe hat eigene, einfachere Klänge (Korrektur meiner ersten Aussage; im Nachtrag §25 mit Freigabe geändert).** Ich hatte geschrieben, die Wiedergabe habe keine Audio-Sitzung. Das stimmt für die **Sitzung** (`audio/session.lua` ruft die Wiedergabe nicht), aber `game/core/rewind/audio.lua` (Sprint 2, „Presentation-only remix“) spielt eigene Klänge: den Motor, eine Drift-Schleife (`drift_loop`, an und aus im Bild, Pegel 0,3), eine **Flug-Schleife `airtime` ab 0,4 s Flug (an und aus im Bild, Pegel 0,35)** und bei **jedem** Aufsetzen `landing_medium` mit 0,4, ohne Klasse, ohne Entprellung, ohne Aufprall. Das sind die Mängel, die S4-17 und S4-18 im Spiel behoben haben (Schalter statt Verlauf, Abschneiden, ein Klang für alles). **`game/core/rewind` liegt im Gameplay-Freeze** (Riff Rewind): ich habe die Datei nicht angefasst. Der Umbau wäre klein (`slide.step` und `air.landing`/`air.flight_step` an den vier Stellen), braucht aber Ihre Freigabe als benannte Ausnahme. **Der Inhaber hat die Ausnahme am 2026-11-24 freigegeben („ja gebe ich frei“): benannte Ausnahme S4-E4** (`00-scope-and-safety.md`), umgesetzt in §25. Geprüft habe ich die Wiedergabe in der Engine nicht (`NOT TESTED`); die Aussage folgt aus dem Code.

**24.6 Co-op in der Engine.** Der Co-op-Neustart der Voice-Probe (`RIFF_VOICE_PROBE=restart_coop`, `audio-smoke --mode fixture`) startet eine Co-op-Sitzung (`session_mode=coop` in allen drei Messungen): das Modul wird mit zwei Menschen gebaut, steppt und druckt `AUDIO_AIR` (drei Zeilen, alle Zähler 0: in der Probe fährt niemand); **kein Skriptfehler**. Die 92 Fehlerzeilen des Laufs sind die absichtliche Sättigung der 48 Sound-Instanzen durch die Probe (`ERROR:GAMESYS … all sounds instances are used (48)`). Ein **Sprung** im Co-op in der Engine bleibt `NOT TESTED`, im Lua-Test ist der zweite Mensch kein Gegner.

**Tests des Nachtrags:** `tests/audio_air.lua` jetzt **2148 Prüfungen** (2106 in der LuaJIT-Spur), **22 von 22 Gegenproben** fallen (die 15 von vorher plus Schnee-Dämpfung, Splash auf trockener Fahrbahn, Splash bei kleiner Landung, Akzent auch für clean, Akzent ohne Verzögerung, kein Abstand zwischen Akzenten, Splash für eine entprellte Landung).

### 25. Nachtrag: die Rewind-Wiedergabe (benannte Ausnahme S4-E4, Freigabe des Inhabers am 2026-11-24)

Der Inhaber hat auf meine Frage („Geben Sie mir dafür eine benannte Ausnahme frei?“) geantwortet: „ja gebe ich frei“. Die Ausnahme ist in `00-scope-and-safety.md` als **S4-E4** eingetragen (Freeze-Prüfung, dritte Zeile: genau diese eine Datei). Geändert ist **`game/core/rewind/audio.lua`**, und darin nur die drei Klänge aus §24.5; Motor, Boxenklang, der Cue eines Clips und das Anhalten sind unverändert, die Wiedergabe schreibt weiter nichts in die aufgezeichneten Karts.

| Klang der Wiedergabe | vorher | nachher |
|---|---|---|
| Drift-Schleife | im Bild an und aus, Pegel 0,3 × Mix (Schritt 0,216 bei Mix 0,72) | `slide.step` (die Rutschstärke des aufgezeichneten Karts: `vx`, `vz`, `yaw`, Stufe, Tempo), Pegel `0,3 × Mix × Modellpegel`, Tonhöhe 0,98 bis 1,18, schwillt auf und klingt aus, gestoppt wenn still (größter Schritt ≤ 0,03) |
| Flug-Schleife | im Bild an und aus ab 0,4 s Flug, Pegel 0,35 × Mix (Schritt 0,25) | `air.flight_step`, Pegel `Flugpegel × Mix`, schwillt auf, klingt in wenigen Bildern aus (größter Schritt ≤ 0,1), gestoppt wenn still |
| Aufsetzen | `landing_medium` mit 0,4 bei **jedem** Wiederaufsetzen | `air.landing`: eine Landung, Klasse und Pegel nach dem Aufprall (die aufgezeichneten Karts haben keine vertikale Geschwindigkeit: sie wird wie bei den Partikeln der Wiedergabe aus der Höhenänderung des Bildes davor abgeleitet), Boden, Ruhezeit und Episode wie im Rennen, Pegel `0,5 × Landepegel` (eine Rampenlandung von 11 m/s: 0,42 statt 0,4) |
| Schnitt zum nächsten Clip | Schleifen weg, Aufsetz-Zustand zurück | dazu die Modelle und die Entprellung zurück; ein Aufsetzen im ersten Bild eines Clips ist keine Landung des Clips davor |

**Nachweise.** `tests/audio_rewind.lua` (21 Prüfungen, beide Lua-Spuren, `tests/test_audio_rewind.py`): Fahren am Boden (nichts), ein Drift (schwillt auf, folgt der Rutschstärke, größter Schritt ≤ 0,03, eine Stimme, still beim Stopp, das Kart wird nicht beschrieben), drei Rutschstärken geordnet, ein Flug (beginnt nach 0,4 s, Schritt ≤ 0,1, still beim Stopp), eine Landung bei 11 m/s (schwer) und bei 3 m/s (leichter und leiser), **sechs Aufsetzer in 0,6 s: höchstens eine Landung** (die alte Wiedergabe spielte sechs), der Schnitt, die Zeitlupe und das Einblenden (kein Fehler). **7 von 7 Gegenproben fallen** (die alte Regel „jedes Aufsetzen“, der Drift als Schalter, der Drift beim Loslassen abgeschnitten, der Flug als Schalter, der Flug ab dem ersten Bild, kein Zurücksetzen beim Schnitt, die Landung ohne Aufprall). **Echte Engine** (`./tools/defold rewind-access-smoke`, 1280 × 720): Fall `natural` (die Wiedergabe der fünf Höhepunkte läuft bis zu ihrem natürlichen Ende, danach die Frage nach dem Speichern): 4 Prüfungen, 0 fehlgeschlagen, **kein Skript- oder Ressourcenfehler im Engine-Log**; Fall `followup` (zweites Rennen nach Überspringen): 13 Prüfungen, 0 fehlgeschlagen. Die Höhepunkte dieser Läufe enthalten „PERFECT LANDING“ (einen Sprung); **wie die Wiedergabe klingt, habe ich nicht gehört, und der Lauf zählt keine Klänge** (die Wiedergabe hat keine Zähler: `NOT MEASURED`).

**Risiken.** Ungehört; die Pegel der Wiedergabe sind aus den alten abgeleitet (der Faktor 0,5 der Landung so, dass die typische Rampenlandung beim alten 0,4 bleibt, der Drift wie die Rennpegel mit dem Mix der Wiedergabe). Die Wiedergabe kennt kein Wetter (die Szene hat keine lokale Fahrbahn): kein Splash, kein Schnee-Dämpfen. **Rücknahme:** `git revert` des Commits S4-E4 (die Datei war 45 Zeilen) stellt den Schalter und das eine `landing_medium` je Aufsetzen wieder her.


## S4-19 — Kollisionen & Materialkontakte

Stand: 2026-11-25, Basis `c22a094`. Lieferung: `game/core/audio/contact.lua` (neu geschrieben, die alte Schnittstelle bleibt), `game/core/audio/rivals.lua` (neu: das gemeinsame Gegner-Budget, aus `air.lua` herausgezogen), Änderungen in `feedback.lua`, `session.lua` (Debug-Zeile `AUDIO_HITS`, Recorder `AUDIO_CONTACT`), `air.lua` (benutzt `rivals.lua`); Tests `tests/audio_contact.lua`, `tests/test_audio_contact.py` (und `tests/audio.lua` an den neuen Vertrag angepasst); Werkzeuge `tools/audio_pipeline/contact_stream.py` (Ströme aus Engine-Läufen schneiden), `contact_reference.py` (Hörproben), `surface_trials.py` (`--contacts`, `--node`). **Kein neues Asset, keine Änderung an `game.project`, an Kollisionsantwort, Kart, Schaden, Wertung oder Rennen.** Die Klänge `wall_stone_hit` und `wall_ice_hit` waren seit S4-07 freigegeben und registriert, aber nicht angebunden.

### 26. Kurzfassung

1. **Befund (VERIFIED, Code und echte Engine-Ströme):** eine Berührung an der Bande ist **nicht ein Ereignis, sondern 15 bis 156**: `kart/body.script` meldet `wall_contact` für jeden Berührpunkt jedes Physik-Ticks (60 Hz), ein Druck von 1,3 bis 2,5 s ist 87 bis 156 Meldungen mit sterbendem Aufprall (8,8 → 1,2 → 0,5 → 0,2 …), die Berührungs-ID **wechselt** (wall277 → wall278), zwei Körper berühren gleichzeitig (`wall605` + `wall606` + `landmark_start_gantry_1_solid2`), und Landmarken-Körper (Kisten, Portale) senden dieselben Ereignisse. Der alte Entpreller führte die Episode **je Berührungs-ID**, spielte Klassenpegel 0,5 / 0,78 / 1,0 (drei Stufen), eine Schleife `scrape` bei **festen** 0,6, mit demselben Satz Klänge für jede Wand und jedes Kart, und die Gegner blieben stumm. Auf den fünf echten Strömen (26 Drücke, 24 davon mit einem Stoß ≥ 2 m/s) spielte die alte Regel **30 Klänge, 27 davon hörbar**; ein Druck bekam einen zweiten, **anders klingenden** Schlag (graze: 3,43 s `collision_medium`, 3,48 s `collision_light`), drei weitere gleiche wurden nur vom Cooldown des Stimmendienstes verschluckt, und auf dem Stein-Abschnitt spielte sie **zwei Schläge mitten im Schleifen** (die ID wechselte, der Aufprall war wieder ≥ 2 m/s).
2. **Änderung (`contact.lua`):** **eine Episode je Kart und Art** (Ereignisse höchstens `GAP` = 0,12 s auseinander sind ein Druck, ganz gleich welche ID), `hit` merkt nur, `step` entscheidet (die gleichzeitigen Ereignisse eines Bildes sind **ein** Kandidat: der härteste, in jeder Reihenfolge); ein Schlag ist ein **Stoß** (neue Episode, oder der Aufprall war unter 1 m/s gefallen und kommt über 2 m/s zurück: ein Abprall); **ein Schlag je `COOLDOWN` = 0,25 s** (die Zahlen der Sprint-3-Funken, aus `vfx.json` gelesen), innerhalb nur ein deutlich (1,6 ×) härterer; die **Stärke ist stetig** (Pegel 0,5 bei 2 m/s bis 1,0 ab 12 m/s und Tonhöhe 1,06 → 0,88, die drei Klassen-Samples liegen alle bei 2,3 kHz: vorher unterschied sich ein schwerer Schlag von einem leichten nur im Pegel), das **Material** wählt das Sample (`wall_style`: Stein → `wall_stone_hit`, Eis → `wall_ice_hit`, Metall/Schiene/schwer → der Klassensatz; Landmarken nach ihrem Namen), **Kart gegen Kart** ist höher (×1,14) und leichter (×0,9), die **Schleife schwillt** mit der Geschwindigkeit entlang der Wand (0,35 bei 4 m/s bis 1 ab 10 m/s) und klingt aus, **die Gegner** (die nächsten zwei, bis 50 m, positional) werden über `rivals.lua` gehört, im **selben Budget** (zwei Cues je Sekunde) wie ihre Landungen.
3. **Gemessen:** `tests/audio_contact.lua` **8163 Prüfungen** im Referenz-Lua (8156 in der LuaJIT-Spur ohne Feld), darunter fünf **echte Engine-Ströme** (4698 Ereignisse), der Abgleich **Engine-Zähler = Modell** (vier Läufe, jeder Zähler gleich), der Abgleich mit den **echten Sprint-3-Funken** (derselbe Cue-Gate auf denselben Ereignissen), die **echte Kartphysik** (`race/contact.lua`: Rammen, Sandwich, Abprall, Reiben, **ein Haufen aus zwölf Karts, 23 800 Ereignisse in 20 s**), das **KI-Feld** und die Isolation der Simulation; **12 von 12 Gegenproben fallen**; in der echten Engine ein volles Rennen (Spieler: 150 Ereignisse, 1 Schlag, 1 Schleife; Gegner: 521 Ereignisse, 2 gehört, 1 vom Budget gehalten, 5 zu weit; `AUDIO PLAYBACK PASS`).
4. **Offen / nicht belegt:** **nicht gehört** (Hörproben §30); Pegelkurve, Tonhöhe, Material-Faktoren der Schleife und der Kart-Klang sind **gewählt, nicht gemessen**. Das echte KI-Feld berührt sich unter 1 m/s (stumm); ein hörbares Kart-Kart-Ereignis, **Co-op und `hazard_hit` sind im Nachtrag §32 in der Engine gemessen** (`NOT TESTED` war der Stand des ersten Berichts); die Rewind-Wiedergabe hat **keinen** Aufprallklang (außerhalb der Ausnahme S4-E4, A-16).
5. **Freigaben:** keine nötig (kein Gameplay-Pfad, kein Asset). **Rollback:** §31.

### 27. Die Ereignisse und der Ist-Zustand (VERIFIED)

| Ereignis | Sender | Rate | Nutzlast |
|---|---|---|---|
| `wall_contact` | `kart/body.script:17` | **jeder Berührpunkt jedes Physik-Ticks** | `driver_id, kind="barrier", contact_id, impact_speed, tangent_speed, px, py, pz, nx, nz` |
| `significant_collision` `kind=barrier` | `kart/body.script:23` | mit dem ersten `wall_contact` eines Ticks, wenn die Eindringtiefe > 0 | derselbe Aufprall; der Ton lässt es **absichtlich aus** (die Wand läuft über `wall_contact`) |
| `significant_collision` `kind=kart` | `race/contact.lua:22` | **jeden Tick, solange zwei Karts überlappen, einmal für jedes** | `driver_id, other_id, contact_id="kart:i:j", impact_speed (Annäherungsgeschwindigkeit), severity` |

Nur diese zwei Ereignisse tragen Berührungen (die Kollisionsgruppe ist `wall`; **Streckenobjekte** sind dieselbe Gruppe: `landmark_<art>_<n>_body|solid<n>`, in den Strecken `landmark_press_frame`, `mouth_wall`, `bridge_mast`, `pit_nose`, `cut_crate`, `start_gantry`, `debris`, `mouth_crystal` …). `hazard_hit` ist ein eigenes Ereignis ohne Aufprall (§29.4).

**Gemessen in der echten Engine** (`surface_trials.py run … --contacts` und ein ganzes Rennen mit `RIFF_AUDIO_STATE=1`; Recorder `AUDIO_CONTACT`, eine Zeile je Ereignis; Ströme als `tests/fixtures/audio_contact_engine_*.csv`):

| Strom | Quelle | Ereignisse | Drücke (erster Aufprall, m/s) | alte Regel: Klänge / gehört | neue Regel |
|---|---|---:|---|---:|---:|
| `cathedral_cross` | Cathedral, Startgerade (Metall), 6 Anfahrten | 1111 | 2,2 4,3 7,1 2,1 4,3 7,7 | 7 / 6 | 6 |
| `cathedral_stone` | Cathedral, Knoten 61 bis 66 (Stein, dahinter Schiene) | 879 | 5,6 0,5 9,9 5,9 0,5 10,9 | 6 / 6 | **4** (2 Stein, 2 Schiene; 2 Drücke unter 2 m/s: nur Schleife) |
| `frostfire_cross` | Frostfire Run (Eis) | 1098 | 2,2 4,3 13,4 2,1 4,2 14,2 | 8 / 6 | 6 (alle Eis) |
| `iron_graze` | Iron Chorus, Streifen | 805 | 6,1 6,5 8,7 8,7 20,0 18,4 9,5 | 8 / **8** | 7 |
| `iron_race` | Iron Chorus, ganzes Rennen (3 Runden, 11 Gegner) | 805 | Spieler 8,8; Gegner 3, 4, 5: 2 / 7 / 1 Drücke | 1 / 1 | 1 |

„Alte Regel“ ist **der unveränderte Code von `HEAD` auf denselben Strömen** (`git show HEAD:game/core/audio/contact.lua`; im Test als Referenz nachgebaut und gegen diese Messung gepinnt: 7/6, 6/6, 8/6, 8/8, 1/1); „gehört“ lässt weg, was der Cooldown des Stimmendienstes (0,25 s je Sample) ohnehin verschluckt. **Ehrlich:** der Gewinn im Zählen ist auf diesen Strömen klein (27 hörbare Klänge → 24 Schläge für 24 Drücke mit Stoß; die echten Doppelschläge sind `iron_graze` 3,43/3,48 s und die zwei im Schleifen des Stein-Abschnitts); die größeren Änderungen sind die **stetige Stärke**, das **Material**, die **Schleife** und die **hörbaren Gegner**. Das echte KI-Feld berührt sich kaum: in 260 s sind alle **sechs** Kart-Meldungen (drei Berührungen) unter 1 m/s (0,60 bis 0,71), also stumm, und die Gegner pressen sich an der Bande 10 Mal (603 Ereignisse).

### 28. Das Modell

`contact.lua` (rein; nur `hit` und `step` lesen den Bus, nur `emit` spielt):

| Teil | Regel | Zahl (Quelle) |
|---|---|---|
| Klassen (Sample) | leicht ab 2, mittel ab 5, schwer ab 10 m/s | `vfx.json` `collision_wall.classes` (gelesen) |
| Episode | Ereignisse höchstens 0,12 s auseinander sind ein Druck, **egal welche ID**, je Kart und Art (Wand / Kart) | `collision_wall.gap` |
| Kandidat | `hit` merkt den härtesten Aufprall des Bildes (und seine ID); `step` entscheidet | – |
| Stoß | neue Episode, oder der Aufprall fiel unter `REARM` = 1 m/s und kommt wieder über 2 m/s | gewählt |
| Abstand | ein Schlag je 0,25 s (+ 0,01 s Spiel, weil Rennuhr und Dienstuhr sich nur auf eine Rundung gleichen) je Kart, Wand und Kart zusammen; darin nur ein ≥ 1,6 × lauterer | `collision_wall.cooldown` / gewählt |
| Stärke | Pegel `0,5 + 0,5 · smoothstep((v − 2)/10)` (0,5 bei 2, 0,6 bei 5, 0,95 bei 10, 1,0 ab 12); Tonhöhe `1,06 − 0,18 · smoothstep` (1,06 → 0,88) | gewählt; die alten Klassenpegel 0,5 / 0,78 / 1,0 liegen in der Mitte der Klassen (3,5 / 7,5 / 12 m/s) **±0,06** |
| Material | `wall_style(track, kart.track_node)`: metal / rail / heavy → `collision_*`; stone → `wall_stone_hit`; ice → `wall_ice_hit`; Landmarken nach Namen (`crystal` Eis, `debris` Stein, sonst Metall) | `track/material.lua` (gelesen, dieselbe Frage wie die Funken) |
| Kart gegen Kart | Pegel × 0,9, Tonhöhe × 1,14; mehrere Partner gleichzeitig = der härteste; ein Zusammenstoß zweier Gegner = **ein** Cue vom näheren | gewählt |
| Schleife | Pegel `0,35 + 0,65 · smoothstep((v_t − 4)/6)` des alten Pegels 0,6, Anstieg 0,05 s, Abfall 0,12 s, 0,12 s Nachlauf; Tonhöhe 0,92 → 1,08 mit der Geschwindigkeit; Stein × 0,7 / Tonhöhe × 0,82, Eis × 0,8 / × 0,96; gestoppt erst, wenn still | `wall_scrape.classes` (4 / 10 m/s) |
| Gegner | nur Gegner (`id > Menschen`), die nächsten zwei im Umkreis von 50 m des ersten Menschen, **zwei Cues je Sekunde für alles zusammen** (Landung, Absprung, Wandschlag, Kart-Kart), Pegel × 0,6 × (1 − d/50)², positional; **keine Schleife** | `rivals.lua` |

**Gleichlauf mit den Sprint-3-Funken, ohne zweiten Kontaktdetektor:** der Ton hört auf **dieselben** Bus-Ereignisse und liest dieselben Zahlen (Klassen, Ruhezeit, Abstand, Schleifen-Grenzen); `hit` wertet nur Zahlen des Ereignisses aus, `wall_style` ist ein lesender Aufruf. Die Funken starten ab 5 m/s (`sparks.kinds.collision_wall.min`), der Ton ab 2: **ein Funke hat immer seinen Schlag im selben Bild, ein Schlag ohne Funke ist ein leichter unter 5 m/s** (getestet auf allen Strömen mit dem echten `gate.accept`: 2 + 2 + 7 + 1 + 2 Funken-Cues, jeder mit seinem Schlag; jeder Wandfunken-Schleif-Cue mit laufender Schleife). Kleine Unterschiede, mit Absicht: die Funken führen die Episode je Kart **und Partner** (zwei Partner = zwei Funkenwolken), der Ton je Kart (ein Sandwich = ein Schlag).

### 29. Nachweise

**29.1 Die Prüfungen** (`tests/audio_contact.lua`, 8163 Prüfungen; in `unittest` beide Lua-Spuren, `tests/test_audio_contact.py`):
1. **Die reinen Regeln:** die Zahlen sind die der Funken (Klassen 2/5/10, Ruhezeit 0,12 s, Abstand 0,25 s, Schleife 4/10 m/s), der Pegel steigt nie und springt an keiner Klassengrenze (< 0,01 über ±0,01 m/s), die Tonhöhe fällt nie, die Landmarken-Namen (Kiste, Portal: Metall; Kristall: Eis; Schutt: Stein).
2. **Der Emitter:** ein Druck mit 90 Ereignissen, sterbendem Aufprall und dreimal wechselnder ID = **ein** Schlag zum Zeitpunkt des ersten Ereignisses; zwei oder drei Körper im selben Bild = ein Schlag mit dem härtesten (alle Reihenfolgen); ein Abprall nach 0,5 und 0,95 s = neue Schläge, nach 0,15 s = vom Abstand gehalten; ein Schlag mit 14 m/s 0,17 s nach einem Tippen mit 2,5 wird gehört (Steigerung), ein Tippen nach einem Schlag nicht; Wand und Kart im selben Bild = der härtere; ein Sandwich = ein Schlag; alle Klassengrenzen; unter 2 m/s nie (auch tausendfach gesendet); die Uhr geht zurück (Neustart) = der erste Druck des neuen Rennens wird gehört; Ereignisse ohne Daten kosten nichts.
3. **Der echte Stimmendienst und die Schleife:** ein Druck = ein Klang und **eine** Schleifenstimme, einmal gestartet und einmal gestoppt, größter Schritt ≤ 0,2 (die alte Schaltung: 0,6 in einem Bild), der erste Pegel unter einem Drittel des Ganzen, gestoppt erst bei ≤ 0,02; sieben Drücke = sieben Klänge und sieben Schleifen, nie mehr als drei Stimmen zugleich; die Schleife folgt dem Tempo (5 / 7 / 13 m/s entlang der Wand: Pegel 0,24 / 0,41 / 0,60), auf Stein und Eis dunkler und leiser; kein Schleifen unter 4 m/s; ein Streifschuss (1,2 m/s hinein, 14 m/s entlang) = kein Schlag, ein Schleifen.
4. **Die echten Ströme:** je Strom **ein Schlag je Druck, der mit einem Stoß beginnt**, nie zwei Schläge im Abstand unter 0,25 s außer einem deutlich härteren, nie mehr Schläge als die hörbaren der alten Regel; Pegel zwischen Untergrenze und 1; das Material **der Strecke** (Stein auf dem Stein-Abschnitt, Eis auf Frostfire, Metall auf der Startgeraden); **der Gleichlauf mit den echten Funken** (§28); **Engine-Zähler = Modell**: die letzte `AUDIO_HITS`-Zeile jedes Laufs (Ereignisse, Episoden, Schläge, Wand, Stein, Eis, `deduped`, `held`, Steigerungen, Schleifen-Starts) ist **gleich** den Zählern des Modells auf den ersten N Ereignissen desselben Stroms (`frostfire_cross` 556, `iron_graze` 340, `cathedral_stone` 465, `iron_race` 150: je 10 von 10 Zählern). Das ist der Beleg, dass das Modell **in der Engine (LuaJIT)** dasselbe tut wie im Test.
5. **Die Berührung der Karts im Rennen** (`race/contact.lua` mit der echten Kartantwort): ein Kart rammt ein anderes mit 15 m/s und bleibt eine Sekunde in Berührung = **ein** schwerer Schlag; ein Sandwich eine Sekunde lang, jedes zweite Bild neu angestoßen = höchstens 4 Versuche, nie ein Stapel; ein Abprall mit 4 Hz zwei Sekunden lang = höchstens neun, mindestens drei Schläge, **jeder mit einem Aufprall ≥ 2 m/s dahinter**; Berührungen 0,1 s auseinander (unter der Ruhezeit) = **ein** Schlag; ein Reiben mit 0,7 m/s zwei Sekunden lang = 120 Ereignisse, kein Klang (**kein falscher Aufprall**).
6. **Der Haufen:** zwölf Karts, alle 0,5 s neu in einen Haufen von etwa 4 × 3 m gesetzt, mit zufälligen Geschwindigkeiten, 20 s: **23 800 Kart-Ereignisse**; der Spieler hört 30 Schläge (**höchstens 2 in jeder Sekunde**), die Gegner 30 Cues (höchstens 2 je Sekunde = das Budget), **höchstens 3 Stimmen** der Kategorie `sfx` zugleich; jeder Schlag und jeder Cue hat einen Aufprall ≥ 2 m/s im selben Bild.
7. **Die Gegner:** ein Wandschlag eines Gegners 6 m neben dem Spieler = ein Klang, leiser als der eigene (Pegel × 0,6 × Entfernungsfaktor), mit Schwenk, **keine Schleifenstimme**; 60 m = nicht gehört (`far`); vier Gegner schlagen zugleich = die nächsten zwei, die anderen gezählt gehalten; zwei Landungen und ein Wandschlag in einer Sekunde = **zwei** Cues (ein Budget); die Ereignisse des Spielers und eine Berührung mit dem Spieler sind **nicht** die der Gegner; zwei Gegner stoßen zusammen = ein Klang vom näheren; Co-op: der zweite Mensch ist kein Gegner. Der **echte Rennstrom** (`iron_race`, die Drücke der Gegner 3, 4, 5 bei 10 / 20 / 30 m): ein Cue je Druck mit Stoß für die nächsten zwei (1 und 6), der dritte gehalten.
8. **Das KI-Feld** (zwölf Karts, Headliner, Seed 731, 60 s auf Razorline Riot und Cathedral of Ash, mit und ohne Ton): kein Klang ohne Aufprall ≥ 2 m/s, die Cues der Gegner im Budget, der Rennverlauf **bit-gleich** mit und ohne Ton (die Simulation ist unberührt). **Ein ganzes Headliner-Rennen** (die Länge eines Rennens bestimmt die Schwierigkeit: Headliner = **7 Runden**, 539 s, zwölf Karts, Razorline Riot, mit und ohne Ton): 28 Kart-Ereignisse (24 mit ≥ 2 m/s), der Spieler hört 2 Schläge, die Gegner 2 Cues. **Elf Runden:** das Spiel kennt höchstens 7; der Test setzt die Kopie der Strecke in der Sitzung auf 11 (`CONTACT_LAPS=11`, Razorline Riot, das ganze Feld, mit und ohne Ton): **872 s, 11 Runden, 140 Kart-Ereignisse (32 mit ≥ 2 m/s), der Spieler hört 3 Schläge (1 innerhalb eines laufenden Drucks abgefangen), die Gegner 3 Cues**, jeder Klang hat einen Aufprall ≥ 2 m/s im selben Bild, die Cues bleiben im Budget, der Rennverlauf ist mit und ohne Ton **bit-gleich** (13 min 45 s Rechenzeit, ein Kern, 8167 Prüfungen). Die Läufe von 60 s (der Standard des Tests): Razorline Riot 12 Ereignisse (alle ≥ 2 m/s, am Start) → 1 Schlag, Cathedral of Ash 84 (14 ≥ 2 m/s, alle zwischen Gegnern weit vom Spieler) → kein Klang. **Ein Fehler der ersten Fassung des Laufs, behoben:** die Schleife prüfte „Spieler fertig“ nur in der Phase `racing`; die Phase endet im Schritt des Zieleinlaufs, der Lauf drehte sich mehr als 60 Minuten im Leerlauf (sichtbar, weil jetzt jede simulierte Minute eine Fortschrittszeile druckt).
9. **Gegenproben (12 von 12 fallen):** Cooldown weg; kein Wiederaufladen nach einem verklungenen Aufprall; „letztes Ereignis statt des härtesten“; Stein ohne Sample; Schleife ohne Tempo; Gegner beide Ereignisse eines Paares; Klassenpegel statt der stetigen Kurve; **Episode je Berührungs-ID (die alte Regel)**; Landmarken als Wände; Kart-Tonhöhe weg; Gegner ohne Budget; Gegner aus jeder Entfernung.

**29.2 Die Engine** (Debug-Engine 1.14.1, Radeon 890M, die neuen Skripte frisch gebaut): `surface_trials.py run … --contacts`: Stein-Abschnitt (465 Ereignisse → 6 Episoden, 4 Schläge, davon **2 Stein**, 3 abgefangene, 2 vom Abstand gehalten, 6 Schleifen), Frostfire Run (556 → 6 Schläge, **6 Eis**, 2 gehalten), Iron-Chorus-Streifen (340 → 6 Schläge, 1 abgefangen), Iron-Chorus-Querfahrt (540 → 6 Schläge, 0 abgefangen), alle **0 Skriptfehler**; ein **ganzes Rennen** (`RIFF_AUDIO_STATE=1 ./tools/defold audio-smoke`): `AUDIO PLAYBACK PASS`; Spieler 150 Ereignisse → 1 Schlag, 1 Schleife; Gegner 521 Ereignisse → 2 Cues gehört, 1 vom Budget gehalten, 5 zu weit (`far`), 6 gehalten (Summe).

**29.3 Kosten** (LuaJIT, `-joff`, der Interpreter der Engine, 200 000 Aufrufe): `hit` **0,17 µs** je Ereignis, `step` mit laufender Schleife **0,66 µs** je Bild, ein Gegner (`hit` + `step`) 0,22 µs. Bei höchstens ~160 Ereignissen je Sekunde und Kart ist das nicht messbar neben dem Rest des Tons (die Schleifen- und Stimmenaufrufe sind die alten).

**29.4 Entscheidungen zu den zwei Sonderzeilen der Matrix:** **`hazard_hit` (GM-CON-06):** die Zeitgefahr schlägt in `ambience.lua` (`hazard_cues`) selbst zu; ein zweiter Aufprallklang am Kart wäre ein Stapel. **Kein Verbraucher, `COVERED`.** Im Nachtrag §32.2 in der Engine gemessen: drei Treffer, jeder mit dem Donner der Presse aus `ambience.lua` binnen 0,15 s, kein Kontaktereignis. **`recovery` (GM-CON-07):** ein Rücksetzen ist kein Aufprall; HUD und Rewind zeigen es; ein Signal wäre eine neue Spielerregel: **`DEFERRED`, Wiedervorlage beim Inhaber (A-14).**

**29.5 Wie sich die Arten unterscheiden** (gemessen am Ergebnis des Emitters mit den Registerklängen, dieselben Aufpralle 3 / 6 / 11 m/s, `build/audio-evidence-s419/demo.wav`): Spektralschwerpunkt Metallwand 2445 / 2263 / 2035 Hz, **Steinwand 668 / 849 / 883 Hz** (dumpf), **Eiswand 1381 / 2033 / 1450 Hz**, **Kart gegen Kart 2757 / 2579 / 2304 Hz** (12 bis 15 % heller als die Metallwand bei gleichem Aufprall); ein harter Schlag ist 17 % dunkler als ein leichter (2445 → 2035) und länger (72 → 213 ms für 95 % der Energie). **Die Varianten eines Klangs** lagen im Pegel auseinander (Eis 7 LU, Stein 3 LU bei gleicher Spitze); das ist im Nachtrag §32.3 auf eine Lautheit gebracht.

### 30. Hörproben (nicht gehört, ein Modell)

`build/audio-evidence-s419/<strom>-old.wav` / `<strom>-new.wav` für `cathedral_cross`, `cathedral_stone`, `frostfire_cross`, `iron_graze`, `iron_race` (ein ganzer Engine-Strom: Schläge zur Sekunde, an der sie geschahen, und die Schleife Bild für Bild), je Paar um denselben Betrag über dem Spielpegel (die lautere Datei bei −3 dBFS), und **`demo.wav`** (zwölf Schläge: Metallwand, Steinwand, Eiswand, Kart gegen Kart bei 3 / 6 / 11 m/s, 1,2 s auseinander), erzeugt mit `tools/audio_pipeline/contact_reference.py` aus den echten Reihen (`CONTACT_DUMP=build/audio-evidence-s419` im Test). Ein Modell: Motor, Reifen und Mischer fehlen. Zahlen: größter Schritt des Schleifenpegels zwischen zwei Bildern **0,600 → 0,136 bis 0,170**; Klänge `cathedral_stone` 6 → 4, `iron_graze` 8 → 7, `cathedral_cross` 6 → 6, `frostfire_cross` 6 → 6 (alle Eis), `iron_race` 1 → 1.

### 31. Risiken, offene Punkte, Befehle und Rollback

* **Nicht gehört.** Ob die stetige Kurve (ein leichtes Tippen 0,5 statt vorher 0,5, ein Schlag mit 8,8 m/s 0,89 statt 0,78, ab 12 m/s das Ganze), die tiefere Tonhöhe der harten Schläge, der dunklere Stein und die schwellende Schleife besser klingen, entscheidet nur das Ohr (`NOT TESTED`).
* **Gewählt, nicht gemessen:** `REARM` 1 m/s, die Steigerung 1,6, die Kart-Faktoren 0,9 / 1,14, die Schleifenfaktoren je Material, die Gegner-Faktoren 0,6 und (1 − d/50)², die Schleifen-Anstiegs- und -Abfallzeiten. Jede ist eine Zahl in `contact.lua` und ein Test, der sie festhält.
* **Kart gegen Kart ist kein eigener Klang.** Er benutzt den Klassensatz der Wand mit anderer Tonhöhe und Pegel (§29.5); ein eigenes Sample (z. B. aus dem CC0-Paket Kenney Impact Sounds: `impactSoft_*` / `impactPlate_*`) wäre ein neues Asset und braucht dein Ohr; ich habe keines gebaut (**A-15**, offen).
* **Das echte KI-Feld berührt sich nicht** (alle sechs Kart-Meldungen eines Rennens unter 1 m/s); das hörbare Kart-Kart-Ereignis, Co-op und `hazard_hit` sind im Nachtrag §32 in der Engine gemessen, aber mit **gestellten** Karts (die Orte sind skriptiert, alles andere meldet das Spiel selbst).
* **Rewind-Wiedergabe:** hat **keinen** Aufprall- und Schleifklang (die Sprint-3-Funken leiten ihre Berührungen dort selbst ab, `hits.lua` `derive`; ein Klang daran wäre eine Änderung in `game/core/rewind`, also eine weitere benannte Ausnahme: **A-16**, offen).
* **Matrixzeile GM-CON-04 ist `COVERED`** (Nachtrag §32.4): die Ledger-Tests (`test_sfx_candidates`, `test_gaf_jobs`) akzeptieren jetzt auch eine Zeile, die durch freigegebene Aufnahmen gedeckt ist; die GAF-Kandidaten bleiben als Verlauf. Ungehört bleibt sie.
* **Streckenobjekte:** Landmarken-Körper klingen nach ihrem Namen (Metall, Kristall = Eis, Schutt = Stein); ob eine Holzkiste Metall klingen darf, ist `NOT TESTED` (kein Klang dafür im Bestand).
* **Varianten-Pegel:** die sechs Wandklänge sind seit dem Nachtrag §32.3 auf eine Lautheit gebracht (Zielwert und Einzelwerte in `recorded-sources/levels.json`); die älteren `collision_*`-Dateien (Oktober) haben 1,6 bis 3,4 LU Spreizung je Klasse und sind **unverändert**.
* **Die Gegner-Cues** sind im echten Rennen selten (ein Rennen: 2 gehört, 5 zu weit).

```bash
.cache/ui-qa/bin/python -m unittest tests.test_audio_contact                       # beide Lua-Spuren, Hörproben-Renderer, Ströme
printf 'CONTACT_TRACE=true\n' > /tmp/t.lua; cat tests/audio_contact.lua >> /tmp/t.lua; .cache/ui-qa/bin/python tools/validation/run_lua.py /tmp/t.lua   # die Tabellen
(printf 'CONTACT_LAPS=11\nCONTACT_TRACK="razorline_riot"\nCONTACT_TRACE=true\n'; cat tests/audio_contact.lua) > /tmp/t.lua; .cache/ui-qa/bin/python tools/validation/run_lua.py /tmp/t.lua   # elf Runden, das ganze Feld
mkdir -p build/audio-evidence-s419; (printf 'CONTACT_DUMP="build/audio-evidence-s419"\nSKIP_REAL_LAP=true\n'; cat tests/audio_contact.lua) > /tmp/t.lua; .cache/ui-qa/bin/python tools/validation/run_lua.py /tmp/t.lua
.cache/ui-qa/bin/python tools/audio_pipeline/contact_reference.py build/audio-evidence-s419
.cache/ui-qa/bin/python tools/audio_pipeline/surface_trials.py run --out build/s419/stone --kind cross --contacts --node 58 --tracks cathedral_of_ash   # die Engine-Fahrt an einem Steinabschnitt
RIFF_AUDIO_STATE=1 RIFF_AUDIO_EVIDENCE=build/audio-evidence-s419-race ./tools/defold audio-smoke                                                      # ein ganzes Rennen mit AUDIO_CONTACT und AUDIO_HITS
.cache/ui-qa/bin/python tools/audio_pipeline/contact_stream.py cut build/audio-evidence-s419-race/race-music0.log tests/fixtures/audio_contact_engine_iron_race.csv
```

**Rollback:** `git revert` der S4-19-Commits stellt den Entpreller je Berührungs-ID, die drei Klassenpegel, die feste Schleife und die stummen Gegner her (und `air.lua` mit seinem eigenen Gegner-Budget); Spielstände, Assets und Konfiguration sind nicht betroffen. Nur das Material zurück: `M.STYLES` in `contact.lua` auf `{}` setzen (alles klingt wie Metall); nur die Gegner stumm: in `session.lua` `crash=contact.bind_rivals(session,near)` und `state.crash.step(...)` entfernen; nur die Schleife wie vorher: `M.SCRAPE_FLOOR=1`, `M.SCRAPE_UP=0.001`, `M.SCRAPE_DOWN=0.001`.

### 32. Nachtrag: die drei offenen Punkte, selbstständig geschlossen (Auftrag des Inhabers: „kannst du das selbstständig machen“)

**32.1 Ein hörbares Kart-Kart-Ereignis und Co-op in der Engine** (neue Entwicklungsprobe `game/main/contact_probe.lua`, `racing.contact_probe=karts|coop|hazard` innerhalb des hörbaren Fixture-Rennens, gestartet von `tools/audio_pipeline/contact_probe_run.py`; sie **stellt nur die Orte** der Karts, alles andere meldet das Spiel selbst: `race/contact.lua` mit der echten Kartantwort, `gimmicks.lua` für die Gefahren; nur im Entwickler-Schalter `racing.audio_state=1` schreiben `AUDIO_CONTACT`, `AUDIO_CUE`, `AUDIO_HITS2` etwas):
* **`karts`** (Razorline Riot, ein Gegner rammt den Spieler mit 6, 11 und 3 m/s): die Engine meldet 258 Kart-Ereignisse; der Spieler hört **vier** Schläge: `collision_medium` (5,8 m/s), `collision_heavy` (11,4), `collision_light` (3,4) und einen **Auffahrunfall mit 20,4 m/s**, den ein dritter Gegner (Kart 9) nur 0,1 s nach dem ersten Rammen auf den stehenden Spieler fährt; zwei Reiben mit 1,1 bis 1,7 m/s sind stumm; die Zähler der Engine (233 Ereignisse, 6 Episoden, 6 Schläge, davon 4 Kart und 2 Wand, 1 Steigerung, 0 abgefangen) sind **gleich** den Zählern des Modells auf denselben Ereignissen (Test, Strom `audio_contact_engine_karts.csv`). Die Gegner: 96 Ereignisse, 3 Cues gehört, 4 vom Budget gehalten.
* **Der Fehler, den die Engine fand:** mein erstes Modell fasste den Auffahrunfall (derselbe Spieler, ein anderer Partner, die Ereignisse des ersten Rammens hörten nicht auf) **als Teil des laufenden Drucks** auf und spielte ihn nicht; die alte Regel (Episode je ID) hatte ihn gespielt. Jetzt ist ein Aufprall innerhalb eines laufenden Drucks ein **eigener Schlag**, wenn er **das 1,6-Fache** des Schlags davor und in einer **höheren Klasse** ist (5,8 → 20,4: ja; 5,8 → 8: nein, dieselbe Klasse; 20,4 → 5,8: nein; 2,5 → 4,1: nein); derselbe Test gilt innerhalb des Abstands von 0,25 s (vorher nach Pegel, der bei 1,0 sättigt und eine schwere Folge nach einer mittleren verschluckt hätte). Vier neue Prüfungen, `escalated` zählt es.
* **`coop`** (die echte Co-op-Sitzung der Shell: zwei Menschen, das Raster wird mit „START RACE“ freigegeben, `session.mode=coop`, 0 Skriptfehler): der erste Mensch rammt mit 5,7 m/s, der **zweite mit 11,1 m/s**; jeder hört **einen** Schlag (`collision_medium` / `collision_heavy`) über **seinen** Emitter (`AUDIO_HITS` und `AUDIO_HITS2`: je 1 Ereignis, 1 Schlag); eine Berührung mit einem Menschen ist **kein** Cue der Gegner (Test mit der echten Sitzung). Ein Fehler meiner ersten Probe, behoben: der Start der Probe hatte keine zwei Spieler im Start (`launch.humans`), die Co-op-HUD meldete 706 Skriptfehler; die Probe gibt jetzt zwei Plätze an und drückt „START RACE“.
**32.2 `hazard_hit` in der Engine** (`hazard`: der Spieler steht im Wirkungsbereich der ersten Presse von Razorline Riot, `core_press_a1`, Periode 4,09 s, zehn Sekunden): drei Treffer bei 2,85 / 6,95 / 11,03 s, **zu jedem der Donner der Presse aus `ambience.lua`** (`mw_press_thud`, Pegel 1,07) binnen 0,033 bis 0,05 s nach dem Treffer, davor das Knarren der Warnung; **kein** `wall_contact`, **kein** `significant_collision`, die Zähler des Kontakttons bleiben **0**; 0 Skriptfehler. Die Entscheidung von §29.4 (kein zusätzlicher Aufprallklang) hat damit einen Engine-Beleg. (Fixture `contact_probe_engine_1_14_1.json`, Test `EngineProbe`.)
**32.3 Die Lautheit der Wandklänge.** Gemessen (ein Maß für alle: der K-gewichtete Energiegehalt der ersten 0,4 s nach ITU-R BS.1770, Null aufgefüllt, in LU; die Klang-Spitze war für alle −12 dBFS): Stein −31,3 / −34,0 / −30,7 (Spreizung 3,3), **Eis −38,3 / −34,3 / −31,3 (Spreizung 7,0)**, die drei Klassensätze der Metallwände im Mittel **−30,9**. Meine Aussage im Bericht, `wall_ice_hit_r3` und `wall_stone_hit_r1` seien bis 6 dB lauter, stammte aus dem Effektivwert des aktiven Teils und stimmt in diesem Maß nicht; in der Lautheit ist das **leise Ausreißer-Sample `wall_ice_hit_r1` (−38,3 LU, 7,4 dB unter dem Ziel)**. Gemacht: ein statischer Gewinn je Schnitt (das ist, was der freigegebene Export schon erlaubt: `peak_db` im Rezept; Schnitt, Blenden und das Hören des Inhabers bleiben), auf die gemeinsame Lautheit der Klassensätze (−30,9 LU): `wall_ice_hit` r1 +7,4 / r2 +3,4 / r3 +0,4 dB, `wall_stone_hit` r1 +0,4 / r2 +3,1 / r3 −0,2 dB (Spitzen −4,6 bis −12,2 dBFS, die Obergrenze −3 dBFS; die integrierte Lautheit der QA des Gates ist danach für die vier Dateien über 0,4 s einheitlich −30,9 LUFS, die beiden kürzeren haben dort keinen Wert). Danach liegen die Varianten einer Gruppe **unter 0,6 LU** auseinander (vorher 3,3 und 7,0). Dateien: `assets/audio/recipes.json` (nur `peak_db` von sechs Rezepten), die sechs `.wav` und `.ogg`, `manifest.json`, `vorbis-manifest.json`, `approved-assets.csv` (neue Hashes, die Spalte „processing“ nennt die Anpassung); Werkzeug `tools/audio_pipeline/level_match.py` (`measure`, `check`, `apply`) und die Daten `recorded-sources/levels.json`, vom Export des Gates gelesen (`asset_gate.recipe_for`, es bleibt wiederholbar); Test `tests/test_level_match.py`. Rücknahme: `levels.json` löschen und `peak_db` der sechs Rezepte auf −12 setzen, `./tools/audio process --only collision/wall_`. **Die Änderung ist ungehört.** Die Klassensätze `collision_*` (Oktober, nicht S4-07) haben 1,6 bis 3,4 LU Spreizung je Klasse und sind **nicht angefasst**.
**32.4 Matrixzeile GM-CON-04 ist `COVERED`.** Die beiden Ledger-Tests verlangten von jeder Kandidatenzeile des S4-07-Ledgers und jeder GAF-Voreinstellung eine Kandidatenzeile der Matrix; sie akzeptieren jetzt auch eine Zeile, die `COVERED` ist, keinen Kandidaten braucht und mindestens einen freigegebenen Klang aus `approved-assets.csv` nennt (`candidate_or_approved` in `test_sfx_candidates.py` und `test_gaf_jobs.py`). Die Matrixprüfung (`gap_matrix.py check`) bleibt grün, die GAF-Kandidaten bleiben als Verlauf im Ledger.

```bash
.cache/ui-qa/bin/python tools/audio_pipeline/contact_probe_run.py run --out build/s419f --mode karts     # coop | hazard; vorher ./tools/defold build
.cache/ui-qa/bin/python tools/audio_pipeline/level_match.py measure                                       # check | apply; danach .cache/ui-qa/bin/python tools/audio process --only collision/wall_ und tools/audio_pipeline/asset_gate.py manifest
```
