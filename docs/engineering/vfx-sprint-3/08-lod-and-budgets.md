# Sprint 3 (Partikel-FX und lebende Strecken) — AP-19: Sichtbarkeits-LOD und Effektbudgets

Stand: 2026-11-20. Alle Zahlen stammen aus Läufen dieses Pakets (Werkzeuge in 13, Rohdaten und Bilder in `lod/`) oder tragen ihre Herkunft. Fehlendes heißt `NOT MEASURED`, `NOT TESTED`, `NOT IMPLEMENTED` oder `BLOCKED`.

## 1. Kurzfassung

* **Status PASS, mit einer wichtigen Einschränkung für die Kosten.** Gemessen wurde, was jede Effektgruppe im laufenden Spiel kostet; **keine Dekorationsgruppe belastet das Bild eindeutig.** In der engen Startaufstellung und im Blick auf die Tribüne kosten Publikum, Dekoration und Flammenmodelle **höchstens 1,3 % der Modell-Vertices und höchstens zwei Zeichenaufrufe**, und ihre CPU-Zeit liegt **unter dem Rauschen** der Messung (Rauschen: Skripte ± 0,1 bis 0,7 ms, Bildschritt ± 0,8 bis 2,6 ms). Nach der Vorgabe des Pakets („nur eindeutig belastende Dekoration“) habe ich deshalb **keine Distanzstufe aus Kostengründen gekürzt oder eingeführt.**
* **Gebaut ist stattdessen die Korrektur zweier Fehler der Sichtbarkeit** (Abnahme „kein LOD-Bug nach Sichtbarkeitswechsel“): (1) die Requisiten **sprangen** an der Grenze ihrer Reichweite (280 m mal `prop_distance`) in einem Bild aus dem Bild und wieder hinein (`go.set_scale(.001)`): jetzt schrumpfen sie über die letzten 30 m (Glättung) und wechseln ihre Größe höchstens um 4 je Sekunde (ein Stufenwechsel der Qualität oder ein AUTO-Druckschritt nimmt keinen ganzen Ring von Requisiten in einem Bild weg); (2) die Entfernungsregeln von `life.lua` und `fx.lua` maßen die Entfernung zum **ersten** Kart: im **Koop-Splitscreen** wurde die Umgebung des zweiten Spielers nach der Position des ersten beurteilt (Requisiten am zweiten Spieler versteckt, Flammen und Dampfwolken dort tot). Jetzt zählt der **nächste Menschen-Kart** (`game/core/environment/viewers.lua`); mit einem Menschen ist alles wie vorher.
* **A/B in der Engine** (derselbe Build, `racing.cap_lod_hard=1` gibt die harte Kante von vorher): **49 bis 98 von 125 Rennsekunden mit einem Sprung (Größenänderung 1,0 in einem Bild) bei der harten Kante, null mit der weichen** (größte Änderung 0,04 bis 0,09 je Bild), auf allen fünf Strecken, bei gleich vielen Wechseln (Abschnitt 8).
* **Warnsignale, Gegner, Spielerkart bleiben unberührt:** die Warnlampen (`*-beacon*`, `gate-lamp`, Gefahrenflammen, zeitgesteuerte Teile) sind **keine Klasse** und werden nie versteckt (Test für alle fünf Strecken); Karts und Fahrer haben kein LOD und bekommen keines; Bild und Modelle des Spielerkarts sind unverändert.
* **Budgets** (Abschnitt 9) sind die gemessenen Höchstwerte im engen Feld je Strecke und Gruppe, die im Code stehenden Grenzen (52 von 64 Emittern, 18 Funkenobjekte, 280 m Reichweite, 110 m Emitterreichweite) mit ihrer gemessenen Auslastung, und die Reihenfolge, in der gekürzt wird: Sie **bestätigt** die vorhandene Reihenfolge der AUTO-Druckschritte (Partikel zuerst), weil die Partikel und der CPU-Niederschlag die einzigen Gruppen mit messbarer Last sind (Frostfire Run: 7 842 bis 16 104 Partikel-Vertices vom Niederschlag allein).
* **Last der Änderung:** kein neues Objekt, keine Fabrik, kein Partikel, kein Draw-Call; `life.step` im Lua-Bench (Lua 5.4, Obergrenze) **+1 bis +7 %** (+1 bis +14 µs je Bild); im Grid-Lauf zählt die Engine **dieselben** Zeichenaufrufe und Vertices wie vorher.
* **Nicht verändert:** `game.project`, Shader, Renderpfad, Modelle und Lebensdaten, Fahrphysik, Gegner, Warnsignale, Audio, UI/HUD.

## 2. Quellen gelesen

| Quelle | Inhalt für dieses Paket |
|---|---|
| `game/core/environment/life.lua`, `fx.lua`, `crowd.lua` | die Distanzregeln der Requisiten und Emitter (Abschnitt 3) |
| `game/render/lighting.lua`, `weather_spray.lua`, `marks_pass.lua`, `quality.lua`, `quality_presets.lua` | die übrigen Stufen und die AUTO-Druckschritte |
| `game/render/world_pass.lua`, `game/core/environment/scene.lua` | Frustum-Culling der Weltmodelle, Chunks des Streckenmodells |
| `game/main/render_benchmark.lua`, `tools/vfx_baseline.py` | der Profiler-Abzug der Engine (Scope-Zeiten, Zähler) |
| `docs/engineering/vfx-sprint-3/01-vfx-audit.md` (V-03), `06-vfx-architecture.md` (AP-11), `09-performance-baseline.md` (AP-03) | Inventar, Prioritäten und Kapazität, Frame-Zeit-Baseline |

## 3. Bestand: die vorhandenen Sichtbarkeits- und Distanzstufen

| Stufe | Wo | Regel | weich? |
|---|---|---|---|
| Frustum-Culling der Modelle | `world_pass.lua` (`use_frustum=true`; der Himmel ohne), `scene.lua` (Streckenmodell in Chunks), `shadow.lua` | Defold schneidet Modelle nach ihrer Hülle; das Streckenmodell besteht aus Chunks | ja (Engine) |
| **Klassen-Requisiten** (`fire`, `deco`, `storm`, `crowd`) | `life.lua` | gezeigt innerhalb 280 m · `prop_distance` und wenn `rank ≤` Anteil der Stufe; sonst `go.set_scale(.001)`; Publikum mit `crowd_rate` (8 bis 60 Hz) | **nein bis AP-19** (ein Bild), jetzt ja |
| Emitter (Glut, Rauch, Funken) | `fx.lua` | Quellen innerhalb 110 m · `prop_distance`, nach Rang und Anteil, **höchstens 52 von 64 Emittern**, die nächsten zuerst, Wechsel alle 0,35 s, ein beendeter Effekt hält seine Emitter 7 s (die Partikel sterben aus), ein Schnitt > 60 m räumt | ja (Schwanz, Budget) |
| Lichtinseln | `lighting.lua` | die nächsten `lights` (≤ 6) je Kamera, die Priorität teilt die Entfernung, die nächste Insel blendet die letzte über 8 m ein | ja, je Betrachter (`player_slot`) |
| Gischt, Reifenqualm | `weather_spray.lua` | Dichte voll bis 34 m, null ab 78 m vom verfolgten Kart | ja |
| Reifenspuren | `marks_pass.lua` | Karte von ± 36 m um den Kart | Kante der Karte |
| Schatten | `quality_presets.lua` | `shadow_distance` 0 bis 120 m nach Stufe | je Stufe |
| AUTO-Druckschritte | `quality_presets.lua` `pressure` | 1 Partikel · 0,6, 2 Schattenreichweite · 0,7, 3 eine Lichtinsel weniger, 4 Publikumsrate · 0,5, 5 `prop_distance` · 0,75 | je Schritt |
| `lod_bias` | `quality_presets.lua` | in allen Stufen gesetzt, **von keinem Code gelesen** (V-03) | — (unverändert) |

**Wie viele Einträge zählen überhaupt zu den Klassen** (aus den echten Lebensdaten, `lod/classes.txt`):

| Strecke | Einträge | `fire` | `deco` | `storm` | `crowd` | Klassen | ohne Klasse |
|---|---|---|---|---|---|---|---|
| Iron Chorus | 113 | 64 | 2 | 0 | 11 | 77 | 36 |
| Razorline Riot | 134 | 74 | 6 | 0 | 4 | 84 | 50 |
| Cathedral | 122 | **0** | 2 | 0 | 19 | 21 | **101** |
| Thunderforge | 118 | 7 | 32 | 24 | 10 | 73 | 45 |
| Frostfire Run | 131 | 22 | 0 | 0 | 14 | 36 | 95 |

Cathedrals 34 Nave-Flammen (`flame-nave`), die 35 Fahnen und die Laternen haben **keine** Klasse: sie werden nie nach Entfernung ausgedünnt (ihre Teilchen schon, über `fx.lua`). Das ist kein Fehler (siehe 5), aber es erklärt, warum auf Cathedral der Schalter `fire=0` **keine Modelle** versteckt.

## 4. Methode

* **Die Messung kommt aus dem Profiler der Engine**, nicht aus einem Modell: `racing.profile_dump=1` gibt je Abzug die Scope-Zeiten (Skripte, Modelle und Rigs, Partikel, Zeichenliste) und die Zähler (Zeichenaufrufe, Modell- und Partikel-Vertices, laufende Partikeleffekte, Spielobjekte) aus. `tools/vfx_lod_profile.py` startet je Strecke und **Arm** (eine Gruppe in **demselben Build** abgeschaltet: `racing.quality_override`, Stufe HIGH fest, dynamische Auflösung aus, unbegrenzte Bildrate, 1280×720) vier Abzüge; die Deltas gegen den Arm `base` sind die Kosten der Gruppe.
* **Neue Entwicklungsschalter** in `game/main/render_benchmark.lua` (nur Entwicklung): `racing.profile_static=1` (die ruhende Startaufstellung mit zwölf Karts, das Rennen im Countdown eingefroren: **dasselbe Bild in jedem Lauf**) und `racing.profile_at=10,14,…` (Abzüge bei festen **Rennsekunden**). Der erste Versuch, fahrende Rennen nach Wanderzeit abzuziehen, war unbrauchbar: die Zähler streuten mit der Kameraposition (Zeichenaufrufe 131 bis 257 in derselben Strecke); die Rohdaten sind als `lod/racing-wall-clock-partial.json` aufbewahrt und **nicht verwendet**.
* **Szenen:** `grid` (die enge Startaufstellung: zwölf Karts auf einem Fleck, der engste Fall), `crowd` (der Review-Start acht Knoten vor der ersten Tribüne, Kamera `high`, Feld geparkt, Kart steht). **Arme:** `no_crowd` (`crowd=0`), `no_deco` (`deco=0`), `no_fire` (`fire=0`: Flammenmodelle und Glut-Emitter), `no_storm` (`storm=0`, nur Thunderforge), `no_fx` (`smoke=0,sparks=0,particles=0`), `no_rain` (`rain=0`: der CPU-Niederschlag), `weather` (der stärkste Niederschlag der Strecke). 2 bis 3 Läufe zu je vier Abzügen, die Arme wechseln innerhalb einer Wiederholung (eine Drift des Rechners trifft alle gleich).
* **Zwei Arten von Bildern:** die Zähler der Engine wechseln zwischen zwei Bildarten (die Schatten- und Spurenpässe laufen jedes zweite Bild: 178 gegen 329 Zeichenaufrufe auf demselben Bild); **ausgewertet wird das Vollbild (Maximum)**. Die Zähler sind in der ruhenden Szene **deterministisch** (Iron Chorus: 355 Zeichenaufrufe in allen 12 Abzügen).
* **Rauschen der Zeiten** (Spanne der Mediane über alle Arme für Scopes, die kein Arm ändern sollte): Skripte 0,11 bis 0,68 ms, Modelle 0,23 bis 0,41 ms, Rig-Update 0,05 bis 0,11 ms, Zeichenliste 0,44 bis 2,35 ms, Bildschritt 0,75 bis 2,60 ms. **Ein Zeitunterschied unterhalb davon ist kein Befund;** schlüssig sind die Zähler.
* **Fremde Last:** ein Dienst des Benutzers (`llama-server`, ≈ 6 Kerne) hat den Rechner während der ganzen Messung ausgelastet (Lastmittel 12 bis 15 auf 22 Threads); der Profiler läuft in diesen Läufen mit: die absoluten Zeiten gelten **nur zum Vergleich der Arme**, nicht als Bildrate. GPU-Zeit je Gruppe: `NOT MEASURED`.

## 5. Gemessene Lasten je Effektgruppe

**Die Last, die kein Schalter abstellt (Basis, Arm `base`)**, Vollbild-Zähler und mittlere Scope-Zeiten (`lod/summary.json`):

| Szene | Strecke | Läufe/Bilder | Zeichenaufrufe | Modell-Vertices | Partikel-Vertices | Partikeleffekte | Spielobjekte | Bildschritt ms | Skripte ms | Modelle ms | Rigs ms | Partikel ms | Zeichenliste ms |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| grid | Iron Chorus | 3/12 | 355 | 7 593 795 | 1068 | 24 | 2025 | 11.4 | 0.71 | 0.90 | 0.31 | 0.47 | 4.34 |
| grid | Razorline Riot | 2/8 | 338 | 6 947 679 | 1020 | 22 | 2092 | 11.8 | 0.99 | 1.08 | 0.29 | 0.42 | 3.68 |
| grid | Cathedral | 2/8 | 329 | 2 918 166 | 678 | 7 | 2121 | 9.8 | 0.69 | 0.84 | 0.26 | 0.17 | 3.42 |
| grid | Thunderforge | 2/8 | 283 | 2 137 080 | 3006 | 3 | 1823 | 8.3 | 0.71 | 0.85 | 0.29 | 0.15 | 2.78 |
| grid | Frostfire Run | 2/8 | 266 | 1 841 733 | 7842 | 13 | 2123 | 8.2 | 0.63 | 0.57 | 0.23 | 0.36 | 3.29 |
| crowd | Iron Chorus | 2/8 | 159 | 4 599 621 | 528 | 24 | 2025 | 10.7 | 3.35 | 0.64 | 0.14 | 0.30 | 2.62 |
| crowd | Razorline Riot | 2/8 | 205 | 6 038 091 | 1950 | 13 | 2092 | 11.7 | 3.45 | 0.78 | 0.14 | 0.20 | 2.33 |
| crowd | Cathedral | 2/8 | 222 | 2 162 598 | 486 | 12 | 2121 | 11.2 | 3.04 | 0.72 | 0.16 | 0.17 | 2.54 |
| crowd | Thunderforge | 2/8 | 273 | 2 446 047 | 3012 | 3 | 1823 | 10.3 | 2.27 | 0.79 | 0.23 | 0.16 | 3.52 |
| crowd | Frostfire Run | 2/8 | 197 | 2 252 865 | 16104 | 20 | 2123 | 11.3 | 2.94 | 0.55 | 0.13 | 0.51 | 3.39 |

Auf dem Bild stehen **2,1 bis 7,6 Millionen Modell-Vertices** und 159 bis 355 Zeichenaufrufe: das ist das Streckenmodell, der Zuschauerraum und die zwölf Karts. Die zwölf Fahrer allein haben **173 871 Vertices** (92 131 Dreiecke, `assets/processed/drivers/*.glb`) und kein LOD; ihr Rig-Update kostet **0,13 bis 0,31 ms** je Bild (`RigUpdate`).

**Was jede Gruppe kostet** (Deltas der Zähler, enge Startaufstellung; ein Minus heißt: die Gruppe belegt so viel):

Je Zelle: Δ Zeichenaufrufe / Δ Modell-Vertices / Δ Partikel-Vertices / Δ Partikeleffekte gegen `base` (enge Startaufstellung):

| Strecke | Publikum aus | Dekoration aus | Feuer aus | Sturm aus | Rauch/Funken aus | Regen aus | Wetter an |
|---|---|---|---|---|---|---|---|
| Iron Chorus | +0 / +0 / -24 / +0 | +0 / +0 / -48 / +0 | -2 / -1128 / -840 / -12 | — | -1 / +0 / -654 / -12 | +0 / +0 / +18 / +0 | +10 / +34176 / +18 / +0 |
| Razorline Riot | +0 / +0 / +48 / +0 | -1 / -468 / +48 / +0 | -1 / -1020 / -792 / -12 | — | -1 / +0 / -618 / -10 | +0 / +0 / -6 / +0 | +10 / +34176 / +48 / +0 |
| Cathedral | -1 / -35760 / -6 / +0 | +0 / +0 / -12 / +0 | -2 / +0 / -618 / -5 | — | -1 / +0 / -366 / -2 | +0 / +0 / -24 / +0 | +10 / +34176 / -6 / +0 |
| Thunderforge | -1 / -24048 / -24 / +0 | -1 / -780 / +0 / +0 | +0 / +0 / +12 / +0 | +0 / +0 / +30 / +0 | +0 / +0 / +54 / +0 | -1 / +0 / -3006 / -3 | +9 / +34176 / -3006 / -3 |
| Frostfire Run | +0 / +0 / +18 / +0 | +0 / +0 / +24 / +0 | +0 / +0 / +36 / -2 | — | +0 / +0 / +30 / -8 | -1 / +0 / -7842 / -3 | +9 / +28032 / -7842 / -3 |

Gelesen:

* **Publikum, Dekoration, Flammenmodelle:** höchstens **−35 760 Modell-Vertices (Cathedral, 1,2 %)** und **−2 Zeichenaufrufe**; im Blick auf die Tribüne höchstens **−28 356 (Frostfire Run, 1,3 %)** (Razorline, Tribünenblick: +11 Zeichenaufrufe in zwei Armen, das Gegenteil der Erwartung, also Rauschen der Bildart und keine Gruppenwirkung). Ihre CPU-Zeit (Skripte, Modelle) liegt in allen Armen **unter dem Rauschen**.
* **Versteckte Requisiten kosten nichts:** `crowd=0` (alle Blöcke per `go.set_scale(.001)` versteckt) senkt die Modell-Vertices wie ein Entfernen der Blöcke (Cathedral −35 760, Thunderforge −24 048): die Engine zeichnet ein auf 0,001 verkleinertes Modell **nicht**. Ein „echtes“ Abschalten des Modells (`disable`) würde **nichts sparen**; deshalb ist es **nicht** gebaut.
* **Partikel (Umwelt, Wetter):** Glut und Rauch der Flammen (`no_fire`) kosten auf Iron Chorus **840** Partikel-Vertices und 12 Effekte, auf Razorline **792** (im Blick auf die Tribüne **1 644**), auf Cathedral 618; die CPU-Zeit der Partikel (`UpdateParticles`) sinkt dabei von 0,47 auf 0,22 ms (Iron Chorus). **Der CPU-Niederschlag** (die Rückfallkopien auf Thunderforge und Frostfire Run, wenn das Wettersystem aus ist) ist die **größte Partikellast**: **3 006** bzw. **7 842** Vertices (im Blick auf die Tribüne **16 104**), drei Effekte; mit dem Wettersystem (`weather`) fallen sie weg und die sechs GPU-Volumen kommen hinzu: **+9 bis +10 Zeichenaufrufe, +28 032 bis +34 176 Modell-Vertices**.
* **Wetter (GPU):** der Preis der GPU-Volumen in der Frame-Zeit liegt in AP-03 (Iron Chorus bei `heavy_rain`: **−19 % FPS, P99 +37 %**, die Radeon bleibt dabei unter 35 %: die Kosten fallen im Hauptthread an); die Ursache dort ist weiter `NOT INVESTIGATED`. Ein Overdraw-Maß liefert die Engine nicht: **`NOT MEASURED`**.
* **Fahrer:** kein Schalter, also keine Differenz; die Zeit ist `RigUpdate` + `RigAnimate` + die Kart-Skripte, in den Scopes zusammen unter 0,5 ms.

**Spitzen** auf der Strecke (Partikel- und Emitterzahl über volle Runden): `NOT MEASURED` in diesem Paket; AP-11 hat sie mit `tools/vfx_field_census.py` gemessen (Iron Chorus steht am Budget: 26 von 26 Effekten).

## 6. Befunde

| ID | Befund | Beleg |
|---|---|---|
| L-01 | **Harte Kante der Requisiten:** an der Reichweite (280 m · `prop_distance`: 168 m bei PERFORMANCE) verschwand ein Requisit in **einem Bild**; ein AUTO-Druckschritt 5 (`prop_distance` · 0,75) nimmt den ganzen Ring zwischen 210 und 280 m (HIGH) gleichzeitig weg | Quelltext `life.lua`; A/B in 8 |
| L-02 | **Koop:** `life.lua`, `fx.lua` beurteilen die Entfernung nach **Kart 1** (`session.karts[session.devcap_target or 1]`); die Umgebung des zweiten Spielers hing von der Position des ersten ab. Weitere Leser derselben Annahme, **nicht geändert**: die CPU-Regenkopien (`fx.lua weather`), die Staubwolke des Fallblocks (dreht zum Kart 1) | Quelltext; Lua-Test 8 |
| L-03 | **Cathedrals Flammen sind keine Klasse** (`flame-nave` fehlt in `FIRE`): kein Entfernungsrand, keine Ausdünnung; ihre Teilchen laufen über `fx.lua`. Die Last ist klein (Cathedral: 618 Partikel-Vertices, CPU unter dem Rauschen): **nicht geändert** | Abschnitt 3 und 5 |
| L-04 | `lod_bias` hat keinen Leser (V-03); **nicht geändert**: es würde das Steam-Deck-Preset vorwegnehmen und ist nicht belastend | `git grep lod_bias` |
| L-05 | Das **Verstecken per Verkleinern spart** (die Engine zeichnet das Modell nicht); ein `disable` ist unnötig | Abschnitt 5 |
| L-06 | **Keine Dekorationsgruppe belastet eindeutig** (≤ 1,3 % der Vertices, ≤ 1 Zeichenaufruf, CPU im Rauschen) | Abschnitt 5 |
| L-07 | Eine Boxencrew (`*-pit-crew-*`) ist Klasse `deco` und wird auf niedrigen Stufen ausgedünnt (Anteil 0,3 bis 0,6); sie steht nahe an der Boxengasse und verdeckt nichts; das Verhalten ist **unverändert** | `life.lua DECO` |

## 7. Entscheidung: was gebaut wird und was nicht

| Möglichkeit | Entscheidung | Grund |
|---|---|---|
| Weiche Kante für Klassen-Requisiten (30 m Band, Glättung) und Ratenbegrenzung (4 je Sekunde) | **gebaut** | L-01; keine harte Kante, kein Ring, der in einem Bild verschwindet; ein Schnitt (Respawn, Wiedergabe) lässt die Requisiten in einer Viertelsekunde einwachsen |
| Entfernung zum **nächsten Menschen-Kart** (`viewers.lua`) in `life.lua` und `fx.lua` | **gebaut** | L-02; mit einem Menschen identisch zu vorher (Test: jedes Klassen-Requisit aller fünf Strecken am Start verhält sich bis auf das Band wie die alte Regel) |
| Entwicklungsschalter `racing.cap_lod_hard=1`, `racing.cap_lod=1` (Sonde `CAPLOD`) | **gebaut** | A/B der Entscheidung im selben Build (8) |
| Weitere Distanzstufen aus Kostengründen (Aktualisierungsrate ferner Requisiten, Ausdünnung von Cathedrals Flammen, `disable` versteckter Modelle) | **nein** | L-03, L-05, L-06: keine Last, die es rechtfertigt; „nur eindeutig belastende Dekoration“ |
| `lod_bias` mit Leben füllen | **nein** | L-04 |
| LOD für Karts und Fahrer | **nein** | Gegner und Spielerkart müssen voll lesbar bleiben; Fahrer 174 k Vertices, Rig 0,13 bis 0,31 ms |
| Warnlampen, Gefahrenteile | **nein** | sie sind keine Klasse; Test 7 für alle fünf Strecken |
| Regen-Kopien und Staubwolke für den zweiten Spieler | **nein, offen** | Koop in der Engine `NOT TESTED`; die Wirkung ist klein |
| Steam-Deck-Preset | **nein** | ausdrücklich nicht vorwegnehmen |

## 8. A/B-Messungen der Entscheidung (Engine, volle Rennen)

**Methode:** dasselbe Rennen (Saat 731, zwölf Karts, Autoplay, 125 s, 1280×720, Vulkan, Radeon 890M), **zweimal in demselben Build**: „weich“ (so wie gebaut) und „hart“ (`racing.cap_lod_hard=1`: Band 1 mm, Rate unbegrenzt, also die Kante von vorher); die Sonde `CAPLOD` (`racing.cap_lod=1`, `tools/vfx_lod_probe.py`) schreibt je Rennsekunde, wie viele Klassen-Requisiten voll, im Band und versteckt sind, die **größte Größenänderung eines Requisits von einem Bild zum nächsten** (1,0 = ein Sprung von versteckt auf voll) und wie oft ein Requisit zwischen versteckt und gezeigt wechselte.

| Strecke | Klassen-Requisiten | Wechsel versteckt ↔ gezeigt | Sekunden mit einem Sprung (≥ 0,5) hart / weich | größte Änderung eines Requisits in einem Bild hart / weich | Spitze im Band |
|---|---|---|---|---|---|
| Iron Chorus | 77 | 426 / 429 | **98** / **0** von 125 | **1.00** / **0.073** | 18 Requisiten |
| Razorline Riot | 84 | 242 / 244 | **80** / **0** von 125 | **1.00** / **0.090** | 14 Requisiten |
| Cathedral | 21 | 89 / 86 | **56** / **0** von 125 | **1.00** / **0.046** | 5 Requisiten |
| Thunderforge | 73 | 193 / 183 | **80** / **0** von 125 | **1.00** / **0.063** | 8 Requisiten |
| Frostfire Run | 36 | 80 / 96 | **49** / **0** von 125 | **1.00** / **0.042** | 9 Requisiten |

Gelesen: mit der **harten** Kante hat jede Strecke in **49 bis 98 von 125 Rennsekunden** mindestens einen Sprung (ein Requisit verschwindet oder erscheint in einem Bild, Änderung 1,0); mit der **weichen** Kante in **keiner** Sekunde: die größte Änderung in einem Bild ist **0,04 bis 0,09** (die Rate von 4 je Sekunde, bei 45 Bildern je Sekunde 0,09, dazu die Schwelle 0,02 zum Verstecken). Die Zahl der Wechsel zwischen versteckt und gezeigt ist **gleich** (426 gegen 429 auf Iron Chorus): dieselben Requisiten kommen und gehen, nur nicht mehr in einem Bild. Bis zu 18 Requisiten gleichzeitig stehen im Band (Iron Chorus). Rohdaten: `lod/lod-probe-ab.json`.

## 9. Budgets und Prioritäten

**Budgets: die gemessenen Höchstwerte im engen Feld und die Grenzen im Code.** Keine Zielbildrate lag vor; ein Budget ist hier die **gemessene Obergrenze der Gruppe** (eine Änderung, die sie um mehr als 10 % hebt, ist zu begründen) und die Grenze, die der Code schon durchsetzt.

| Größe | gemessen (Maximum, eng) | Grenze im Code | Auslastung |
|---|---|---|---|
| Emitter der Umwelt (`fx.lua`) | 3 bis 24 laufende Partikeleffekte im Grid (`rmtp_ParticleFx`; Iron Chorus 24, bei zwei Emittern je Effekt ≤ 48) | **52 von 64** (`EMITTER_BUDGET`), 12 für den Startrauch, bis zu 4 Staub | Iron Chorus bis **48 von 52** im Grid (AP-11: 26 von 26 Effekten im Rennen = voll) |
| Partikel-Vertices je Vollbild | 678 (Cathedral) bis 1 950 (Razorline); **3 006 (Thunderforge) und 7 842 bis 16 104 (Frostfire Run) durch den CPU-Niederschlag** | keine | Niederschlag ist die größte Gruppe |
| Modell-Vertices je Vollbild | 1,84 bis 7,59 Mio (Streckenmodell, Tribünen, Karts) | keine | Publikum + Dekoration + Flammenmodelle ≤ 1,3 % |
| Zeichenaufrufe je Vollbild | 159 bis 355 | `model.max_count` 400 Komponenten (Capacity-Gate: höchster Wert 77,5 %) | die Gruppen ≤ 2 |
| Funkenobjekte, GPU-Wetterfelder | 18 (Pool), 6 Volumen (+ 9 bis 10 Zeichenaufrufe) | Pool 18, `rain`-Anteil | unverändert |
| Requisiten der Klassen | 21 bis 84 je Strecke | Reichweite 280 m · `prop_distance`, Anteil `crowd/deco/fire/storm` | jetzt weich (30 m Band) |
| CPU von `life.step` (Lua 5.4, Obergrenze) | 114 bis 265 µs je Bild (Tabelle in 11) | — | im Rauschen gegen vorher |

**Prioritäten: was zuerst gekürzt wird, begründet durch die Messung.**

| Rang | Gruppe | Kosten (gemessen) | Mechanismus (vorhanden, unverändert) |
|---|---|---|---|
| 1 | Partikel: CPU-Niederschlag, Glut, Rauch, Funken | die **einzige** Gruppe mit messbarer Last (bis 16 104 Partikel-Vertices; Glut 840 bis 1 644) | AUTO-Druckschritt 1 (× 0,6), `rain`-, `smoke`-, `fire`-, `sparks`-Anteile der Stufen |
| 2 | Schattenreichweite, eine Lichtinsel | `NOT MEASURED` in diesem Paket | Druckschritte 2 und 3 |
| 3 | Publikumsrate | CPU im Rauschen | Druckschritt 4 (× 0,5) |
| 4 | ferne Requisiten (Reichweite) | ≤ 1,3 % der Vertices | Druckschritt 5 (× 0,75), jetzt weich |
| — | **nie gekürzt** | | der Spielerkart, die Gegner und alle zwölf Fahrer, Warnlampen und Gefahrenteile, Boxengasse, Sprünge und Abkürzungen: sie haben **kein** LOD; die Lichtinsel nahe am Kart behält Vorrang (Priorität teilt die Entfernung) |

Die vorhandene Reihenfolge (Partikel zuerst, ferne Requisiten zuletzt) **stimmt mit den Messungen überein**: wo die Last liegt (Partikel), greift der erste Schritt; wo fast keine liegt (Requisiten), der letzte.

## 10. Tests

`tests/vfx_lod.lua` (reine Lua-Logik gegen das **echte** `life.step`, die **echten** Einträge aller fünf Strecken und den **echten** `fx`-Code): **PASS, 274 Prüfungen (0,3 s)**; `tests/test_vfx_lod.py`: 6 Wächter. 14 absichtliche Fehler (harte Kante, keine Ratenbegrenzung, nur Kart 1 als Betrachter, Neustart behält die Größe, erstes Bild von 1 aus, `fx` ohne zweiten Betrachter, Schwelle zu hoch, Band nicht zurückgesetzt, Leuchtfeuer als Klasse, Jubeln nach Kart 1, Liste nicht gekürzt, Aufnahmeziel ignoriert, Entfernung ohne z, Einzelpfad ohne zweiten Spieler): **alle gefangen** (zwei überlebten zuerst und führten zu Tests für native Requisiten im Band und für das Jubeln nach dem nächsten Betrachter).

| Abschnitt | Prüft |
|---|---|
| 1 Betrachter | ein Mensch = genau Kart 1 (also jede Entfernung wie vorher); Koop = beide; ein Aufnahmeziel = nur dieses Kart; ohne Menschen Kart 1; die Liste wird weiterverwendet |
| 2 Reichweite, Band | Publikum, Flammen, Dekoration: innen volle Größe, 400 m weit versteckt wie vorher, **15 m innerhalb der Kante halbe Größe**; 2b: ein Requisit mit **nativer** Animation (setzt seine Größe nie selbst) wird im Band vom LOD gesetzt und kehrt zur eigenen Größe zurück |
| 3 kein Sprung | ein Kart fährt mit 60 m/s hinaus und zurück: **kein Bild ändert die Größe um mehr als die Rate (4 je Sekunde)**; am Ende voll |
| 4 Stufenwechsel | ein Wechsel auf PERFORMANCE (168 m) nimmt das Requisit **in etwa einer Viertelsekunde** weg, nicht in einem Bild; zurück wächst es auf die eigene Größe |
| 5 Wiedereintritt und Zittern | ein Kart am Rand der Reichweite, ± 0,5 m zitternd: **höchstens zwei Wechsel in 600 Bildern** (die alte Regel wechselte in jedem Bild) und nie mehr als ein paar Prozent je Bild; ein Schnitt: das Requisit wächst in einer Viertelsekunde ein und endet auf seiner Größe; ein Neustart nimmt die Entfernung, wie sie ist |
| 6 enge Felder, ein Mensch | für **jedes** Klassen-Requisit aller fünf Strecken am Startgitter versteckt oder zeigt die neue Regel **genau** wie die alte, außer im 30-m-Band; innen volle Größe |
| 7 Warnsignale | Warnlampen, Leuchtfeuer, Torlampen und zeitgesteuerte Gefahrenteile aller fünf Strecken: **keine Klasse, nie versteckt, nie verkleinert**, auch wenn der Betrachter weit weg ist |
| 8 Koop, enges Feld | ein Requisit 30 m vom zweiten Spieler (900 m vom ersten) ist **gezeigt**, mit einem Menschen versteckt; zwölf KI-Karts dicht daneben zeigen es **nicht** (nur Menschen sind Kameras); 8b: ein Publikumsblock, der beim Vorbeifahren höher springt, antwortet dem **nächsten** Menschen-Kart |
| 9 `fx.lua` | im Koop spielen die Flammen am zweiten Spieler, mit einem Menschen am entfernten nicht; zwei Spieler auf demselben Fleck = genau die Effekte eines Spielers; auf der dichtesten Strecke mit zwei weit entfernten Spielern bleiben die Emitter **≤ 52** |
| 10 Schalter | `racing.cap_lod_hard=1` gibt die harte Kante von vorher; in einer Auslieferung ist er unwirksam |
| Wächter (Python) | `viewers.lua` liest nur; `life.lua`/`fx.lua` nennen Kart 1 nicht mehr von Hand (außer CPU-Regen und Ersatz einer leeren Liste); `factory.create` in `life.lua` bleibt 3; die Zahlen 30, 4, 0,02 und die Glättung; **kein Warnwort** (Leuchtfeuer, Lampe, Strahl, Gefahr, Presse, Schranke, Glocke) in den Klassen; die Schalter des Profilabzugs sind Entwicklung |

**Gesamtlauf:** `./tools/defold build` 0 Fehler; `./tools/defold smoke`: `RUNTIME PASS` (fünf Fahrer, Bullet-Rampen, drei gültige Runden; Xvfb, also **kein** GPU-Leistungstest); `./tools/validate`: **PASS** in 548 s (137 Lua-Module, 493 Lua-Dateien, 497 Python-Tests, `vfx_lod PASS: 274 checks` als 129. Modul).

## 11. Last

| Größe | Wert | Herkunft |
|---|---|---|
| neue Objekte, Fabriken, Partikel, Draw-Calls | **0** | `factory.create` in `life.lua` bleibt 3; im Grid-Lauf zählt die Engine dieselben Zeichenaufrufe und Vertices wie vorher (Grid, alle fünf Strecken: Zeichenaufrufe 266 bis 355, Modell-Vertices und Spielobjekte **gleich**; Partikel-Vertices ±6 bis ±48 durch das Zufallsrauschen der Emission) |
| `life.step`, alle Einträge der Strecke, Lua 5.4 (Obergrenze) | vorher / nachher in µs je Bild (Median von 4 Wechseln): Tabelle unten | `tools/vfx_lod_bench.lua`, auf einem durch einen fremden Dienst ausgelasteten Rechner (Streuung ≈ ± 10 %) |
| Bildzeit, GPU-Zeit, Speicher | `NOT MEASURED` | keine Änderung am Renderpfad, kein neues Objekt |

| Strecke | Einträge / Klassen | vorher µs | nachher µs | Änderung |
|---|---|---:|---:|---:|
| Iron Chorus | 113 / 77 | 208 | 222 | +7 % |
| Razorline Riot | 134 / 84 | 179 | 188 | +5 % |
| Cathedral | 122 / 21 | 200 | 208 | +4 % |
| Thunderforge | 118 / 73 | 113 | 122 | +8 % |
| Frostfire Run | 131 / 36 | 147 | 148 | +1 % |

Die weiche Kante kostet **+1 bis +7 % von `life.step`** (+1 bis +14 µs je Bild in Lua 5.4, ein Hundertstel einer Millisekunde; die Obergrenze für LuaJIT): Glättungszustand und eine Wurzel je Requisit im Band, bei einem Menschen die Entfernung ohne Aufruf.

## 12. Grenzen und offene Entscheidungen

* **Der Koop wurde nicht in der Engine geprüft** (`NOT TESTED`): der Splitscreen braucht zwei Eingabegeräte; die Korrektur ist im Lua-Test belegt, mit einem Menschen identisch zu vorher (Test 6) und in der Engine mit einem Menschen gelaufen (A/B, Grid). Offene, **nicht geänderte** Leser von Kart 1: die CPU-Regenkopien und die Staubwolke fallender Blöcke.
* **Keine Zahl für GPU-Zeit und Overdraw je Gruppe** (`NOT MEASURED`): die Engine liefert keinen Overdraw-Zähler, und die Zeitvergleiche der Arme liegen im Rauschen eines ausgelasteten Rechners.
* **Auflösung:** die Profilläufe liefen in **1280×720**; **1280×800** wurde in diesem Paket nicht gemessen (`NOT MEASURED`): die Zähler sind von der Auflösung unabhängig, die Zeiten nicht. Die A/B-Läufe der Sprünge (8) sind von der Auflösung unabhängig (sie zählen Größen, keine Zeit).
* **Zeiten sind nur zum Vergleich** (Profiler an, fremde Last, Debug-Engine); die Zähler sind belastbar.
* **Spitzen über volle Runden** und **fahrende Felder** (`profile_at`, Szene `pack` des Werkzeugs) wurden in diesem Paket **nicht** gemessen (`NOT MEASURED`); AP-11 hat die Spitzen der Emitter und Funken.
* **Cathedrals unklassierte Flammen und Fahnen** (101 Einträge) laufen ohne Entfernungsstufe; ihre Last liegt im Rauschen; eine Klasse dafür würde sie auf niedrigen Stufen ausdünnen und ist eine Entscheidung des Auftraggebers.
* **Das Band von 30 m und die Rate 4 je Sekunde** sind Entwurfszahlen (eine Zeile je Zahl, `LOD_BAND`, `LOD_RATE` in `life.lua`), kein Messwert; belegt ist, dass sie keinen Sprung lassen (8).

## 13. Dateien, Befehle, Rollback

| Datei | Art |
|---|---|
| `game/core/environment/viewers.lua` | neu: die Betrachter (Menschen-Karts) und die Entfernung zum nächsten |
| `game/core/environment/life.lua`, `fx.lua` | geändert: nächster Betrachter, weiche Kante, Ratenbegrenzung, Schalter `cap_lod_hard`, Haken `lod_probe` |
| `game/main/render_benchmark.lua`, `game/main/devcap.lua` | geändert (nur Entwicklung): `racing.profile_static`, `racing.profile_at`, Sonde `CAPLOD` |
| `tests/vfx_lod.lua`, `tests/test_vfx_lod.py` | neu (129. Lua-Modul); `tests/test_validate_suite.py`, `tools/validation/lua_modules.py` angepasst |
| `tools/vfx_lod_profile.py`, `tools/vfx_lod_probe.py`, `tools/vfx_lod_bench.lua` | neu: Profilarme, Auswertung der Sonde, CPU-Bench |
| `docs/engineering/vfx-sprint-3/08-lod-and-budgets.md`, `lod/` | neu: dieses Dokument, Rohdaten |

```
python3 tools/vfx_lod_profile.py run --out DIR --scene grid|crowd|pack [--tracks a,b] [--arms base,no_crowd,...] [--reps 3] [--resume]
python3 tools/vfx_lod_profile.py report --out DIR [--json FILE]
python3 tools/vfx_razor_look.py run --out DIR --label e --track <strecke> --plan "t:125" --extra racing.cap_lod=1 [racing.cap_lod_hard=1]
python3 tools/vfx_lod_probe.py DIR
python3 tools/validation/run_lua.py tools/vfx_lod_bench.lua [BILDER]        # in zwei Bäumen (vorher: git archive) vergleichen
python3 tools/validation/run_lua.py tests/vfx_lod.lua
```

**Rollback.** `git revert` der Commits dieses Pakets (Code, Tests, Werkzeuge, Dokumentation getrennt). Ohne Zurücknehmen: `racing.cap_lod_hard=1` (nur Entwicklung) gibt die harte Kante von vorher; mit einem Menschen ist der Rest identisch zu vorher.
