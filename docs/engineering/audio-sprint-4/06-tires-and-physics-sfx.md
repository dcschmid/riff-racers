# Sprint 4 (Audio) — Teilbereich D: Reifen, Oberflächen und Physik-SFX

Dieses Dokument wächst mit den Paketen des Teilbereichs D (S4-16 bis S4-19). Der erste Abschnitt ist **S4-16: Oberflächen- und Wetteraudio-Matrix**; die Abschnitte für Reifenrollen/Drift/Bremsen (S4-17), Sprung/Flug/Landung (S4-18) und Kollisionen (S4-19) stehen dort, wo diese Pakete sie anlegen.

Kennzeichnung: **VERIFIED** = gemessen oder an Dateien/Code belegt; `NOT MEASURED` / `NOT TESTED` nach den gemeinsamen Regeln. Gehört ist nichts: jedes „klingt“ unten ist eine Rechnung oder eine Zahl, kein Hörurteil.

---

## S4-16 — Oberflächen- und Wetteraudio-Matrix

Stand: 2026-11-24, Basis `a70c4eb`. Lieferung: `surface-audio-matrix.csv` (die Matrix), dieses Dokument, `game/core/audio/ground.lua` (neu), Änderungen in `feedback.lua`, `weather.lua`, `session.lua`.

### 1. Kurzfassung

1. **Befund:** Das Spiel kennt auf diesen fünf Strecken **sieben Böden** (Sprint-3-Klassifizierung `game/core/track/material.lua`: asphalt, pit, route, metal, kerb, deck, ground) und **sechs Straßenzustände** (HUD-Wörter DRY, DAMP, WET, SNOW, PACKED, ICE aus `game/core/weather/lines.lua`). Schotter, Sand und Gras **gibt es nicht** (`material.lua` sagt es, ein Test pinnt es). Drei Rollklänge (`surface_road/metal/offroad`) und fünf Wetterklänge decken das ab; **kein Klang war einem Zustand zugeordnet, der nicht existiert**, aber zwei Dinge waren nicht so, wie es der Auftrag verlangt: die Wetterschichten lasen nur das **globale** Wetter (nicht die Fahrbahn unter dem Kart), und der Rollklang folgte **jedem** Grenzübergang (Zittern an der Kante: 680 Klassenwechsel in 20 s; Pendeln über den Rand: 15 Stimmenstarts und 14 Stopps in 20 s).
2. **Änderung:** ein einziger Bodenkontakt-Emitter bleibt (`feedback.lua`), liest jetzt die Sprint-3-Klasse und bekommt **Mindestdauer** (0,10 s), **Nachlauf** (0,5 s) und **Rückfälle** (`ground.lua`); die Wetterschichten (`weather.lua`) lesen die **lokale Fahrbahn** (dieselben Zahlen wie Grip und HUD) und fragen die Klasse des einen Emitters. Kein neuer Klang, kein neuer Emitter, kein Eingriff in Fahrphysik, Wetter oder Rennen.
3. **Gemessen:** 261 Prüfungen im Referenz-Lua (245 in der LuaJIT-Spur der Engine), darunter alle Grenzszenarien auf der **echten** Geometrie der fünf Strecken, echte Runden auf allen fünf (der Rollpegel ist bitgleich zum alten Verhalten) und die Isolation der Simulation; **15 Gegenproben**, die alle fallen; im alten Emitter dieselben Szenarien: §6.2.
4. **In der echten Engine:** Grenzversuche mit dem echten Bullet-Kart auf allen fünf Strecken (6 Überfahrten des Fahrbahnrands je Strecke, 12 Klassenwechsel für 12 echte Wechsel, keine zusätzlichen), Wetterfahrten unter Starkregen und Schnee (lokale Fahrbahn gelesen, Rückfall bei gesperrtem Wetter), ein volles Rennen mit Mitschnitt: ohne Engine-Fehler, ohne Stimmen-Leck, §6.4.
5. **Offen / nicht belegt:** **kein Hörurteil**; Absorption eines Kerb-Streifens ist in der Engine nicht aufgetreten (Szenarien auf der echten Geometrie belegen sie); wie Menschen den Kerb befahren, ist nicht gemessen; kein eigener Eisklang (S4-26); Rewind-Wiedergabe nicht in der Engine geprüft (§8).
6. **Freigaben:** keine. `game.project` unberührt, kein neues Asset, kein globales Limit.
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

**Was es nicht gibt:** Schotter, Sand, Gras (`material.lua`: „nothing in the track data tells them from the floor“). Die drei Rollklänge sind CC0-Quellen ohne Schotter-Anspruch: `surface_road` = ein Kart-Rollgeräusch (`Karting.flac`, freesound), `surface_metal` = `rattle1.wav`, `surface_offroad` = `mechanical1.wav` (OpenGameArt, „Mechanical Sounds“). **`surface_offroad` ist also kein Schotter, sondern die Textur des Kerbs, des Schulterdecks und des Arenabodens.**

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
| G-05 | kerb | `surface_offroad` | alle fünf | COVERED |
| G-06 | deck (Schulterdeck, erhöhter Abschnitt) | `surface_offroad` | alle fünf | COVERED |
| G-07 | ground (Arenaboden) | `surface_offroad` | alle fünf | COVERED |
| G-08 | Schotter, Sand, Gras | — | **keine** | NO_STATE |
| G-09 | Kart in der Luft | — (blendet aus) | alle fünf | NO_SOUND (S4-18) |
| G-10 | Driften auf road/metal/offroad | `drift_loop` (Pegel je Boden) | alle fünf | RESERVED (S4-17) |
| C-01 | DRY | — | alle fünf | NO_SOUND |
| C-02 | DAMP/WET | `wx_tire_wet` | die vier Regenstrecken; frostfire_run nur Tauwasser | COVERED |
| C-03 | SNOW/PACKED | `wx_snow_swish` | **nur** frostfire_run | COVERED |
| C-04 | ICE (Eisfleck, Frostzonen) | `wx_snow_swish` als Rückfall | **nur** frostfire_run | RESERVED (S4-26) |
| C-05 | Pfütze | `wx_splash` (Ereignis `puddle_splash`) | iron_chorus 13, razorline_riot 18, cathedral_of_ash 20, machine_reign 14 | COVERED |
| C-06 | Aquaplaning | `wx_splash` (Ereignis `hydroplane`) | die vier mit Pfützen | COVERED |
| C-07 | Regen | `wx_rain_light`, `wx_rain_heavy` | die vier Regenstrecken | RESERVED (S4-26) |
| C-08 | Dach | Regen unter dem Dach 65 % leiser | iron_chorus, cathedral_of_ash | COVERED |
| C-09 | neben der Straße / Luft | Wetterschichten aus | alle fünf | NO_SOUND |
| E-01 | `zone_enter` kind=frost | kein Verbraucher | **nur** frostfire_run | RESERVED (S4-26) |

`RESERVED` heißt: der Zustand existiert, der heutige Klang trägt als Rückfall, und das genannte spätere Paket entscheidet über mehr (Eisklang, Regen-Gestaltung, Drift/Reifen). Ich habe dort nichts vorweggenommen.

### 4. Das Modell (`game/core/audio/ground.lua`)

* **Klasse:** `ground.CLASS` bildet die sieben Materialien auf die drei Klangklassen ab: asphalt/pit/route → `road`, metal → `metal`, kerb/deck/ground → `offroad`. Die Familie ist die der Fahrphysik (`query.surface`: Kerb, Deck und Boden nennt sie off-road); `tests/track_material.lua` pinnt dieselbe Aufteilung.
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

**Grenzversuche** (`tools/audio_pipeline/surface_trials.py run`, Fixture `tests/fixtures/surface_trials_engine_1_14_1.json`): die Kollisionssonde des Spiels setzt das echte Bullet-Kart 1,2 m innerhalb der Fahrbahnkante auf eine flache gerade Strecke, gezielt auf die Kante bei 8°, 16° und 30° und zwei Tempi (7 und 10 m/s): das Kart fährt über Kante und Kerb auf den Boden, stößt an die Bande, die Sonde setzt es zurück. Je Strecke 7 Versuche (6 Überfahrten und ein Auslaufversuch), **alle fünf Strecken: 7/7 beendet, 0 Engine-Fehler**, 22 rohe Materialwechsel, **12 Klassenwechsel** (6 Überfahrten und 6 Rückkehrer, also einer je echtem Wechsel, **keine zusätzlichen**), `starts` road 6, offroad 4, metal 0. Die Zahlen sind auf allen fünf Strecken gleich, weil die Versuche relativ zur Straßenbreite gleich gesetzt sind (fünf getrennte Läufe, getrennte Logs). **Streifversuche** (Iron Chorus, Razorline Riot; 8 flache Winkel/Gegenlenken plus Auslauf): 9/9 beendet, 0 Fehler, aber `absorbed` 0: das echte Kart streifte den Kerb nie kürzer als 0,1 s (es fährt ganz drüber oder gar nicht). **Pilotversuche** (`--kind follow`, Iron Chorus und Razorline Riot): der Fahrer-Pilot des Spiels (lenkt auf einen Punkt 9 m voraus auf einer Spur und hält das Tempo) wurde auf sechs Spuren entlang der Kante gesetzt (−0,5 m bis +0,25 m um die halbe Breite): 7/7 beendet, 0 Fehler; wo er den Kerb berührte, blieb er **1,5 s bis 3,0 s** drüber, nie kürzer. In den 67 aufgezeichneten Versuchen (35 Überfahrten, 18 Streifversuche, 14 Pilotspuren) war der kürzeste Aufenthalt neben der Straße **0,5 s**. **Das Abfangen eines Streifens unter der Mindestdauer ist daher in der Engine `NOT TESTED`**: das echte Kart und der Pilot fahren ganz über die Kante oder gar nicht; es ist durch die Szenarien auf der echten Geometrie belegt (§6.1).

**Rewind** (`./tools/defold rewind-access-smoke --cases followup` mit `RIFF_EXTRA_CONFIG=racing.audio_debug=1`): Rennen, Angebot der Höhepunkte, Wiedergabe, Rückkehr in die Bibliothek und ein zweites Rennen: 13 Prüfungen, 0 fehlgeschlagen, **kein Skript- oder Ressourcenfehler im Engine-Log**, 34 `AUDIO_GROUND`-Zeilen. Dass die Wetterschichten in der Wiedergabe auf das globale Wetter zurückfallen, ist dort nicht eigens beobachtet (`NOT TESTED`), der Rückfall selbst ist getestet.

**Wetterfahrten** (`surface_trials.py weather`, KI fährt, 80 s): **Iron Chorus, `heavy_rain`:** die lokale Fahrbahn wird in allen 15 Zeilen gelesen, Nässe lokal = global = 1,00 (die Voreinstellung sättigt die Straße), Zischen bis 0,88, **die KI fährt von selbst mehrfach von der Straße** (`class offroad`, das Zischen fällt auf 0,13 und 0,29), Zähler am Ende: 15 rohe Materialwechsel, 8 Klassenwechsel, `starts` 3/0/4, `voice_audit=ok`, 0 veraltete Rückrufe, 0 unbeantwortete Stopps. **Frostfire Run, `heavy_snow`:** lokale Fahrbahn in 16/16 Zeilen, Schnee 1,00/1,00, Schneegeräusch bis 0,89, Nässe 0, die KI nimmt die Metallroute (`starts` 2/2/0: `surface_metal` startet zweimal). **Frostfire Run, `packed_road`:** lokale Fahrbahn in **0**/15 Zeilen gelesen (die Voreinstellung sperrt den Straßenzustand: der dokumentierte Rückfall auf das globale Wetter), Schneegeräusch bis 0,88. Alle drei ohne Fehlerzeile.

**Volles Rennen** (`./tools/defold audio-smoke`, Iron Chorus, Headliner, 3 Runden, KI, 265 s, Wave-Gerät): `AUDIO PLAYBACK PASS`; Spitze −12,6 dBFS, **0 übersteuerte Samples**; im Mitschnitt keine Stille über 10 ms während des Rennens (zwei Stillen von 1,2 s und 2,2 s liegen in den ersten 3,8 s, dem Engine-Start vor dem Rennen); `AUDIO_GROUND` am Ende: `changes=1` (am Ende des Mitschnitts steht das Kart auf dem Boden, `class=offroad`; die Ursache habe ich nicht untersucht), `starts` 4/0/0; `voice_audit=ok`, `stale_callbacks=0`, `stop_unconfirmed=0`, `voice_failures=0`, `denied=0/0/141/0/0` (die bekannten gedrosselten `crowd_stage`-Anfragen), **0 Fehlerzeilen** im Engine-Log; Audio-Schritt im Mittel 0,202 ms (p95-Bucket 1,0 ms in diesem **einen** Lauf; S4-15: 0,182 ms und p95 0,5 ms; wiederholt habe ich das nicht: die Streuung früherer Einzelläufe war 0,143 bis 0,226 ms). Das Build-Protokoll des Wrappers zeigt viele Hinweise „Invalid non-ASCII character“: das sind Meldungen der Skript-Kompilierung für vorhandene Dateien mit Umlauten (`driver_bios.lua`, UI-Texte), nicht aus den Dateien dieses Pakets (keine Nicht-ASCII-Zeichen darin) und nicht aus dem Engine-Log (0 Treffer). Sie stehen schon in den `audio-smoke`-Protokollen von S4-10 (671 und 1257 Zeilen), also vor diesem Paket.

### 7. Neue Zähler und Werkzeuge

* `AUDIO_DEBUG` bleibt, neu die Zeile `AUDIO_GROUND class= material= raw= absorbed= changes= starts=road/metal/offroad wet=lokal/global snow=lokal/global local_road= hiss= swish=` (nur lesend, nur mit `racing.audio_debug=1`).
* `tools/audio_pipeline/surface_matrix.py` (`write`, `check`, `facts`), `tools/audio_pipeline/surface_trials.py` (`run --kind cross|graze`, `weather`, `judge`).

### 8. Risiken und offene Punkte

* **Nicht gehört.** Der Pegel des Rollklangs ist bitgleich zum alten Verhalten, solange das Kart auf einem Boden bleibt; hörbar ändert sich nur das Verhalten an Grenzen (Streifen unhörbar, keine Neustarts) und die Wetterschichten dort, wo die lokale Fahrbahn vom globalen Wert abweicht (Dach, Rennlinie, Eisfleck). Ob das gut klingt, entscheidet nur das Ohr: `NOT TESTED`.
* **`DWELL` und `LINGER` sind gewählt, nicht an Menschen gemessen.** Wie Menschen den Kerb befahren, ist `NOT MEASURED`.
* **Der Kerb klingt wie der Boden** (`surface_offroad`): es gibt keinen Kerb-Klang und kein Asset dafür; der Kerb ist 0,45 m breit, ein längeres Fahren auf ihm ist das Rumpeln der Offroad-Textur. Ein eigener Kerb-Klang wäre ein neues Asset und nicht Teil dieses Pakets.
* **Eis:** `ICE` und die drei Frostzonen von Frostfire Run haben **keinen eigenen Klang** (der Schneeklang trägt, ein Eisfleck zählt wie Schnee); `zone_enter` hat keinen Verbraucher. Das gehört nach S4-26 (GM-DRF-08).
* **Rewind-Wiedergabe:** `playback.lua` setzt `scene.surface=nil`; fehlt die lokale Oberfläche, lesen die Wetterschichten das globale Wetter (der Rückfall ist getestet). Ob und wie die Audio-Sitzung in der Wiedergabe läuft, habe ich in der Engine nicht geprüft (`NOT TESTED`).
* **Co-op:** das Wetter-Audio folgt weiter dem ersten Kart (unverändert); jede menschliche Kart-Seite hat ihren eigenen Boden-Zustand (`state.feedback`, `state.feedback2`).
* **Gegner** haben keinen Bodenklang (unverändert); ihre Reifen sind S4-17.
* **Abschnittsgrenzen des Wetters:** `lines.state` blendet zwischen Rennlinie und Rand, nicht zwischen Abschnitten; die Stufe an einer Grenze fängt die Glättung von 0,5 s ab (getestet).
* **Kosten:** +1,1 µs je Schritt (Mikro-Benchmark); die Rennmessung ist ein Einzellauf (siehe §6.4). **Die abwechselnde A/B-Serie des Rennens ist vorbereitet, aber nicht gelaufen** (`NOT MEASURED`): das Messwerkzeug startet nur bei entsperrtem Bildschirm und ruhigem Rechner (ein gesperrter Bildschirm drosselt das eingebettete Fenster auf 1 fps und macht jede Zeit ungültig), und der Bildschirm war über 40 Minuten gesperrt. Beide Stände sind gebaut (`build/s416-cost/old` = `a70c4eb`, `build/s416-cost/new` = `a9a34ad`, je rund 190 MB, nicht im Repository). Wiederholung, wenn der Bildschirm entsperrt ist und niemand am Rechner arbeitet (rund 25 Minuten): `.cache/ui-qa/bin/python tools/audio_pipeline/race_cost.py run --old build/s416-cost/old/game.projectc --new build/s416-cost/new/game.projectc --out build/s416-cost/series --reps 4`.
* **Keine Freigabe nötig:** `game.project` unberührt, kein neues Asset (`max_sound_data` unverändert), kein globales Limit, keine Gameplay-Datei.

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
