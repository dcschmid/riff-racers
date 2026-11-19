# Sprint 3 — Fahrdynamik-Effekte

Stand: 2026-11-19. Dieses Dokument wächst mit den Paketen der Phase C. Bisher: **Drift (AP-07)**, **Oberflächen und Reifenpartikel (AP-08)**, **Kollisions- und Metallfunken (AP-09)**, **Sprung, Flug und Landung (AP-10)**. Boost folgt in einem eigenen Abschnitt (AP-11 ff.).
Nichts hier verändert Fahrphysik, Driftmechanik, KI, Boxenstrategie, Wetter, Rewind oder Audio; die Effekte lesen den Kartzustand und schreiben nichts zurück (Test: `tests/test_vfx_events.py`, „Effektmodule schreiben nie ins Rennen“).

# Drift (AP-07)

## 1. Ergebnis in Kürze

* Der Driftqualm war ein **Schalter**: ab dem ersten Driftbild stand eine gleichbleibende Wolke (85 % der Tempo-Stärke), und der Shader blendete die **ganze Rauchspur auf einmal** ein, rund 29 m hinter dem Kart schon nach 0,1 s. Beim Loslassen verschwand sie ebenso hart.
* Jetzt folgt der Qualm dem **Querrutschen** des Karts und der **Boost-Stufe**, beginnt als dünner Schleier an den Hinterrädern, wächst über etwa 0,4 s und läuft nach dem Loslassen über rund 0,5 s hinter dem Kart aus. Ab Stufe 2 ist er genau so dicht wie vorher, **nie dichter** (Gegner und Strecke werden nicht stärker verdeckt).
* Gemessen an 40 Drift-Anfängen und 64 Drift-Enden echter KI-Rennen: größte Dichteänderung pro Bild **−83 % (Start) und −77 % (Ende)**, Spurlänge 0,1 s nach dem Start **29 m → 0,5 m**, Restdichte 0,5 s nach dem Ende **1 % → 60 %** (Abschnitt 6).
* Engine-Bilder von einem echten Rennen (gleiche Rennzeit im HUD) liegen bei: `drift/drift-before-after-start.jpg`, `drift/drift-before-after-end.jpg`.
* Skalierung auf zwölf Fahrer: die **Gesamtdichte aller Wolken sinkt** (Mittel −15 bis −26 %), die CPU-Kosten steigen im schlechtesten Fall auf 53 µs je Bild (Lua 5.4; 0,3 % des 60-Hz-Budgets) (Abschnitt 8).
* Nicht angefasst: Drift-Physik, Driftereignisse, Funken (`feedback/effects.lua`), Reifenspuren, Gischt, Bremsqualm-Logik.

## 2. Ist-Befund: welche Signale es wirklich gibt

Spieler und KI fahren über **denselben Controller** (`game/core/kart/controller.lua`, Schritt in `game/main/runtime.lua`); die KI liefert nur andere Eingaben (`ai_driver.step` → `controls`, `game/main/runtime.lua:192`; die Driftentscheidung `ai.drift` in `game/core/ai/driver.lua:74,189`), die in dasselbe `controller.step` gehen (`runtime.lua:239`). `game/core/racers/view.lua:279` ruft `tyres.step` für **jedes** Kart jedes Bild auf. Es gibt keinen Spieler-Sonderweg.

| Signal | Feld / Ereignis | Quelle | Spieler | KI | Replay (Riff Rewind) | Genutzt |
|---|---|---|:-:|:-:|:-:|---|
| Drift aktiv | `k.drifting` | `controller.lua:38-40,60` (Taste, am Boden, Straße, > 8 m/s, Lenkung > 0,18) | ja | ja | ja (`snapshot.lua:11`) | ja |
| Boost-Stufe | `k.drift_tier` 0..3 | `controller.lua:54-58` (Schwellen 0,65 / 1,5 / 2,5 s Ladung) | ja | ja | ja (`snapshot.lua:15`) | ja |
| Ladung | `k.charge` | `controller.lua:53` | ja | ja | nein | nein (die Stufe genügt) |
| Auslaufzeit | `k.drift_exit` | `controller.lua:50,62` (0,22 s erhöhter Grip nach dem Loslassen) | ja | ja | nein | nein (der Schlupf bricht danach schon nach 0,05 s zusammen, Abschnitt 4) |
| Tempo, Richtung | `k.speed`, `k.vx`, `k.vz`, `k.yaw` | Controller | ja | ja | ja | ja |
| Gripverlust / Querrutschen | **abgeleitet**: `|vx·cos(yaw) − vz·sin(yaw)| / speed` | kein eigenes Feld | ja | ja | ja | ja |
| Boden, Untergrund | `k.grounded`, `k.surface`, `tyres.dry(session)` | Controller, Wetter | ja | ja | ja | ja (kein Qualm in der Luft, auf Gras, nass: unverändert) |
| Bus-Ereignisse | `drift_start` (`controller.lua:56`), `drift_charge` (:57), `drift_boost` (:48) | Rennbus | ja | ja | **nein** (leerer Bus, `06-vfx-architecture.md` §1) | **nein** |

**Entscheidung: der Qualm hört auf keine Ereignisse.** Er liest nur Zustand. Damit gibt es **keinen doppelten Trigger** (der Bus kennt `drift_start` bis 0,117 s Abstand zum Flackern, `06-vfx-architecture.md` §3), und er funktioniert im Replay. Die AP-06-Profile `drift_start/_charge/_boost` bleiben für Funken, Töne und spätere Pakete.

## 3. Ist-Befund: was der Qualm vorher tat

Alter Stand `cd2cbc5` (`game/core/racers/tyres.lua:64-72`, `game/render/wx_smoke.vp`):

| Nr | Befund | Beleg |
|---|---|---|
| D-1 | Handbremse = Schalter: Ziel `amount × 0,85`, unabhängig von Querrutschen und Stufe | `tyres.lua:70` |
| D-2 | Anstieg mit 14/s: ein Bild fügt bis zu 20 % der vollen Stärke hinzu | Rechnung: `0,85 × min(1, 14 / 60)` = 0,20 je Bild (`SMOKE_ON`) |
| D-3 | Der Shader entscheidet über das Dasein eines Qualmstücks am **jetzigen** Wert: steigt der Wert, erscheinen die Stücke **entlang der ganzen Spur** (Alter bis 1,7 s, 0,8 × Tempo hinter dem Rad) auf einmal | `wx_smoke.vp` (`exist` aus `power`) |
| D-4 | Beim Loslassen dasselbe rückwärts: die Spur verschwindet in ≈ 0,2 s | Simulation, Abschnitt 6 |
| D-5 | Kein Halten: flackert der Drift (14 von 182 Drifts starten < 0,5 s nach einem Ende neu), flackert der Qualm mit | Zensus, Abschnitt 4 |
| D-6 | `tyre_smoke.sample` setzt den Qualm in der Luft sofort auf 0 | `tyre_smoke.lua` (alter `sample`) |

D-3 ist die Hauptursache des „harten Pop-ins“: Er ist in der Geometrie des GPU-Feldes angelegt (die Position eines Stücks folgt aus Alter und aktueller Kartlage, nicht aus einem Verlauf), nicht in den Parametern.

## 4. Messung: wie echte Drifts aussehen

`tools/vfx_drift_census.lua` (analytischer Rennaufbau, zwölf KI-Karts, Headliner, Seed 731, 100 s je Strecke). **182 Drifts** auf fünf Strecken:

| Strecke | Drifts | Dauer Median | größter Schlupf im Drift (Median) | Stufe 3 erreicht | Neustart < 0,5 s |
|---|---:|---:|---:|---:|---:|
| Iron Chorus | 30 | 1,25 s | 0,14 | 10 | 3 |
| Razorline Riot | 40 | 0,82 s | 0,11 | 5 | 3 |
| Into the Cathedral | 32 | 1,50 s | 0,13 | 6 | 4 |
| Thunderforge | 57 | 1,48 s | 0,11 | 16 | 2 |
| Frostfire Run | 23 | 1,23 s | 0,10 | 5 | 2 |
| **alle** | **182** | 0,8 bis 1,5 s | 0,10 bis 0,14 | **42** | **14** |

Schlupf (Quer-Tempo ÷ Tempo), Mittel über die fünf Strecken: **+0,00 s: 0,03 · +0,05 s: 0,05 · +0,1 s: 0,06 bis 0,08 · +0,3 s: 0,08 bis 0,11 · +0,8 s: 0,11 bis 0,17**. Nach dem Loslassen: **−0,1 s: 0,07 bis 0,10 → +0,05 s: 0,013 bis 0,018 → +0,1 s: 0,008 bis 0,012**. Anfangstempo im Median 25 m/s (Minimum 14,7). Höchste erreichte Stufe: 0 in 55, 1 in 50, 2 in 35, 3 in 42 Drifts. Ein Zehntel der Drifts bleibt unter 0,04 bis 0,07 Schlupf (je nach Strecke), die Hälfte erreicht 0,10 bis 0,14.

Folgen für den Entwurf: (a) Der Schlupf wächst über etwa 0,8 s, ein Qualm, der dem Schlupf folgt, beginnt von selbst sanft. (b) Er bricht nach dem Loslassen innerhalb von 0,05 s zusammen, **nur** am Schlupf gemessen würde der Qualm also genauso hart enden: das Auslaufen muss aus dem Verlauf kommen (Abschnitt 5). (c) Die Skala muss bei 0,08 voll sein, nicht bei 0,12; mit 0,12 war der Qualm bei einem Drift mit kleinem Schlupf auf den Engine-Bildern kaum zu sehen (erster Versuch, verworfen).

## 5. Umsetzung

### Signalfluss

```
Controller (Spieler und KI)  →  tyres.step (view.lua, je Bild, je Kart)  →  session.tyres[i]
     k.drifting, k.drift_tier,        Hüllkurve  drift_smoke / brake_rear / smoke_front        │
     vx, vz, yaw, speed, grounded     Verlauf    trail_front[1..8], trail_rear[1..8]           ▼
                                                                         render/tyre_smoke.lua
                                                                         (48 Vektoren wx_hist) → wx_smoke.vp
```

* **`game/core/racers/tyres.lua`** (reine Lua-Funktionen, getestet): zwei Hüllkurven für die Hinterachse, die Bremse (wie vorher) und der Drift (neu); der Renderer sieht die dickere. Dazu der **Verlauf**: ein Ring der letzten 1,75 s (ein Eintrag je 1/40 s, 72 Einträge), aus dem acht Werte im Abstand von 0,25 s an den Renderer gehen. Ein Kart ohne Qualm kostet einen Vergleich.
* **`game/render/tyre_smoke.lua`** kopiert den Verlauf von zwölf Karts in 48 wiederverwendete Vektoren (Vorderachse 0 bis 3 und 4 bis 7, Hinterachse ebenso). Der Verlauf läuft in der Luft weiter (bereits ausgestoßene Stücke bleiben), der eines Zielfahrers wird verworfen. Ein Kart zählt als aktiv, solange sein Verlauf sichtbar ist, nicht nur sein Jetzt-Wert.
* **`game/render/wx_smoke.vp`**: ein Stück existiert mit dem Qualm, den sein Rad **bei der Emission** (jetzt − Alter) hatte, nicht mit dem von jetzt. Der Wert wird aus dem Verlauf des Karts bei `Alter / 0,25 s` linear gelesen. Sonst unverändert (Geometrie, Größen, Alpha, Dunst).
* **`game/render/wx_smoke.material`**: eine neue Konstante `wx_hist[48]` (`tests/test_weather_assets.py` prüft, dass Shader und Material übereinstimmen). Kein neues Asset, keine neue Textur, kein neues Material, **`game.project` unberührt**.

### Parameter (`game/core/racers/tyres.lua`, oben im Kopf)

| Konstante | Wert | Wirkung |
|---|---|---|
| `DRIFT_SLIP_FROM` / `DRIFT_SLIP_FULL` | 0,01 / 0,08 | Schlupf, ab dem der Qualm wächst, und bei dem er voll ist (geglättet) |
| `DRIFT_FLOOR` | 0,45 | Anteil des Qualms ohne Schlupf (der gesperrte Hinterradsatz macht einen Schleier schon am Anfang) |
| `DRIFT_TIER` | 0,7 / 0,85 / 1 / 1 | Verstärkung je Stufe 0..3; ab Stufe 2 gleich dem alten Wert |
| `HAND_SMOKE` | 0,85 | **unverändert**: Höchstwert, nie dichter als vorher |
| `DRIFT_ON` / `DRIFT_OFF` | 5 / 3,5 je s | Anstieg über ≈ 0,4 s, Abnahme über ≈ 0,3 s, zeitbasiert (`1 − e^(−rate·dt)`), nicht bildbasiert |
| `HAND_HOLD` | 0,15 s | ein Drift, der kurz aus- und wieder anspringt, behält seinen Qualm |
| `TRAIL_N` / `TRAIL_STEP` | 8 / 0,25 s | Verlauf bis 1,75 s (ein Stück lebt höchstens 1,7 s) |
| `JUMP` | 7 m | springt ein Kart weiter in einem Schritt (Respawn, Replay-Schnitt), wird der Verlauf gelöscht |

Unverändert und getestet: kein Qualm unter 3 m/s, in der Luft, auf Gras, auf nasser oder verschneiter Straße (dort übernimmt die Gischt); Bremse und Sperren (`LOCK_*`, `SMOKE_ON/OFF`, Hitze) bleiben in jedem vorhandenen Testfall gleich.

### Nebenwirkung, offen genannt

Der Bremsqualm teilt Hinterachse, Vorderachse und Shader. Er bekommt denselben Verlauf, also **denselben weichen Anfang und Auslauf** (die Dichte im Stand der Sperre ist unverändert, durch die vorhandenen Tests belegt). Ein Bildvergleich der Bremse ist **NOT TESTED** (gehört zu AP-08). In beiden Engine-Aufnahmen steht nach dem Drift-Ende bei +1,0 s ein Bremsqualm (die KI bremst vor der Kurve); er sieht in alt und neu ähnlich aus.

## 6. Vorher / Nachher

### Bilder (Engine, echtes Rennen)

Razorline Riot, Seed 731, zwölf KI-Karts, Kamera `rear34` am Kart 12, Vulkan auf AMD Radeon 890M (`INFO:GRAPHICS: Vulkan device selected: AMD Radeon 890M Graphics (RADV STRIX1)`), 1280×720, 60 fps `x11grab`. Beide Läufe fahren **dasselbe Rennen** (die Zahl der Drift-Anfänge stimmt für alle zwölf Karts überein, die von Kart 12 liegen in beiden Läufen bei 21,40 / 22,42 / 39,62 / 61,52 s); die Bilder sind über das Drift-Ereignis (`CAPEV drift_start`, Wanduhr) und einen Kameraschnitt im Video auf ein bis zwei Bilder genau ausgerichtet, die Rennzeit im HUD ist identisch.

* `drift/drift-before-after-start.jpg`: Drift von Kart 12 bei 22,42 s, +0,05 / +0,15 / +0,3 / +0,8 s. **Alt** (links): schon bei +0,05 s steht eine dichte Spur beidseitig des Karts, bei +0,15 s die volle Wolke. **Neu** (rechts): bei +0,05 s kaum ein Schleier an den Rädern, bei +0,3 s ein erster Ballen, bei +0,8 s eine sichtbare, wachsende Wolke.
* `drift/drift-before-after-end.jpg`: dasselbe Ende. Bei +0,0 s sind beide Bilder praktisch gleich dicht (Plateau = alter Wert); bei +0,3 s ist der alte Qualm **vollständig weg**, der neue läuft noch als schwacher Schleier aus. Bei +0,6 s und +1,0 s zeigen beide Bremsqualm (die KI bremst nach dem Boost), der Vergleich dort ist nicht aussagekräftig.
* Grenze: der zweite Drift (39,62 s) liegt in einer Kurve, in der die Kamera am Außenrand steht; er ist als Bild nicht aussagekräftig und nicht beigelegt.

### Zahlen (Simulation des Shaders auf echten Drifts)

`tools/vfx_drift_sim.lua`: dieselben Kartzustände gehen durch die alte Tyre-Logik (Commit `cd2cbc5`) und durch die jetzige; das Vertex-Programm von `wx_smoke.vp` (Alter, Existenzschwelle, Alpha) wird auf der CPU für die Hinterräder jedes Karts nachgerechnet (2 Räder × 40 Stücke). **W** = Summe der Alpha-Werte aller Stücke (die Dichte der Wolke), **Reichweite** = Entfernung des am weitesten entfernten sichtbaren Stücks hinter dem Rad. Der Shader selbst läuft dabei **nicht**; die Engine-Bilder oben sind der Gegenbeleg. 5 Strecken × 100 s, 12 Karts.

Start (40 Drifts ≥ 1,4 s mit sauberem Start, ohne Bremsqualm davor):

| Maß | alt | neu |
|---|---:|---:|
| größte Änderung von W in einem Bild, erste 0,6 s | 2,73 | 0,48 (**−83 %**) |
| W bei +0,1 s als Anteil von W bei +1,2 s | 76 % | 1,3 % |
| Reichweite der Spur bei +0,1 s | 28,8 m | 0,5 m |

Ende (64 Drifts ≥ 0,8 s, nach denen eine Sekunde lang weder Drift noch Bremssperre folgt):

| Maß | alt | neu |
|---|---:|---:|
| größte Änderung von W in einem Bild, erste 1,0 s | 2,44 | 0,57 (**−77 %**) |
| W bei +0,2 s als Anteil von W beim Ende | 18 % | 92 % |
| W bei +0,5 s als Anteil von W beim Ende | 1 % | 60 % |

Die Dichte ist im Mittel kleiner als vorher (W bei +1,2 s: 17,8 → 10,1), weil Drifts der Stufe 0 und 1 und mit wenig Schlupf dünner sind. **Ab Stufe 2 und Schlupf ≥ 0,08 ist sie genau der alte Wert** (Test `racers_tyres.lua`: „tier 2 with a real slide smokes as thick as the hand brake always did“).

## 7. Testfälle: Start, Ende, Stillstand, Restart

Alle in `tests/racers_tyres.lua` (reine Lua-Funktionen, Teil von `./tools/validate`), Ergebnis **PASS**:

| Fall | Prüft |
|---|---|
| Start | die ersten 50 ms < 0,12; nach 0,2 s dicker, aber < 0,35; nach 0,8 s > 0,45; nie dünner, solange der Drift aufbaut; kein Bild fügt mehr als 3 % der vollen Stärke hinzu (alt 20 %); nie über `HAND_SMOKE` |
| Stufe und Schlupf | Stufe 3 > 1,3 × Stufe 0; kein Schlupf = nur der Schleier (0,35 bis 0,55 des vollen Werts); Stufe 2 mit Schlupf 0,08 = **exakt der alte Wert** |
| Ende | nach dem Loslassen nur abnehmend; nach 0,1 s > 60 % übrig, nach 0,5 s 10 bis 50 %, nach 1,5 s < 3 %; kein Bild nimmt mehr als 5 % weg (alt 7 %) |
| Flackern | eine 0,1-s-Lücke senkt den Qualm um höchstens ein Fünftel |
| Stillstand | bei 0, 1,5 und 3,4 m/s mit gesetzten Drift-Flags: Qualm 0, Verlauf 0 |
| Luft, Gras, nass | Qualm 0 |
| Verlauf | Muster `n × 0,25 s zurück` stimmt auf ein Bild genau mit dem Qualm von damals überein; nach 1,75 s ohne Qualm ist der Verlauf leer; gleiche Werte bei 30, 60 und 144 Bildern pro Sekunde |
| Respawn, Restart | ein Sprung > 7 m und `tyres.reset` löschen Qualm und Verlauf; danach zieht nichts hinter dem Kart her |
| Zwölf Karts | sechs driften, sechs rollen: nur die sechs qualmen, die anderen kosten nichts |

Dazu die alten Fälle (Sperren, Haltezeit, Hysterese, Hitze, Glühen, Abkühlen, nass, Gras, Rückwärts) **unverändert**. Ergänzend: `tests/racers_view.lua` (Anbindung an den Renderer, Pause, Restart) und `tests/test_weather_assets.py` (Shader ↔ Material).

## 8. Skalierung mit zwölf Fahrern

Aus denselben 5 × 100 s Rennen (zwölf KI-Karts), Hinterräder:

| Strecke | Karts mit Qualm, alt (Mittel / p95 / max) | Karts mit Qualm im Verlauf, neu | Gesamt-W alt (Mittel / p95 / max) | Gesamt-W neu |
|---|---|---|---|---|
| Iron Chorus | 2,0 / 6 / 9 | 3,7 / 9 / 12 | 19,1 / 68,1 / 102,9 | 16,2 / 55,6 / 73,5 |
| Razorline Riot | 2,1 / 5 / 8 | 4,1 / 9 / 11 | 18,2 / 53,3 / 92,1 | 13,8 / 36,9 / 66,0 |
| Into the Cathedral | 2,1 / 6 / 10 | 3,9 / 9 / 12 | 18,9 / 68,0 / 114,7 | 14,6 / 45,5 / 74,1 |
| Thunderforge | 2,6 / 7 / 10 | 4,2 / 9 / 12 | 27,0 / 87,8 / 118,9 | 20,1 / 60,4 / 80,1 |
| Frostfire Run | 1,7 / 6 / 9 | 3,1 / 10 / 12 | 14,7 / 56,1 / 85,1 | 12,3 / 42,0 / 74,3 |

* **Kartanzahl**: durch den Auslauf haben im Mittel 1,6 bis 1,9 × so viele Karts gleichzeitig sichtbaren Qualm (alle zwölf im Höchstfall; vorher waren es höchstens 8 bis 10). Das kostet im Shader nichts: die 1 920 Vierecke werden ohnehin jedes Bild verarbeitet, ein Kart ohne Qualm lässt seine Vierecke zusammenfallen.
* **Füllrate** (die Summe der Alpha-Werte ist das Maß dessen, was die GPU mischen muss): **Mittel −15 bis −26 %, p95 −18 bis −33 %, Maximum −13 bis −35 %** gegenüber vorher. Die zwölf Wolken zusammen sind also nie dichter als vorher.
* **CPU** (`tools/vfx_drift_bench.lua`, Lua 5.4 des Testläufers, **nicht** LuaJIT des Spiels: Obergrenze), zwölf Karts je Bild:

  | Zustand | alt | neu |
  |---|---:|---:|
  | alle rollen | 13,5 µs | 17,7 µs (1,3×) |
  | sechs driften (Stufe 2) | 13,8 µs | 36,3 µs |
  | zwölf driften (Stufe 3) | 13,0 µs | 52,8 µs (4,1×) |
  | zwölf, Taste 1 s an / 1 s aus (Verlauf nie leer) | 13,2 µs | 51,9 µs |

  Schlechtester Fall 53 µs von 16 667 µs (**0,3 %**).
* **Bildrate in der Engine** (zwei Aufnahmen à 100 s, 12 Karts, 1280×720, Vulkan auf der Radeon 890M): alt und neu je **6 000 von 6 000 Bildern einzigartig, 0 Duplikate, größte Lücke 16,67 ms** (`dev_lib.media.verify`). Das zeigt, dass es in diesem Rennen keinen Einbruch unter 60 fps gab, **nicht** wie viel Luft darüber bleibt.
* **GPU-Zeit in ms**: `NOT MEASURED`. Die Änderung am Shader ist ein Verlaufszugriff (zwei Vektor-Lesezugriffe, eine Mischung) je Eckpunkt der 7 680 Eckpunkte; eine Messung der GPU-Auslastung mit und ohne ist nicht durchgeführt.

## 9. Grenzen, nicht geprüft, Übergabe

* **OpenGL-Pfad**: das Shader-Programm wurde mit dem gepinnten `bob.jar` beider Backends gebaut (Build ohne Fehler), zur Laufzeit nur mit **Vulkan** gesehen. OpenGL: `NOT TESTED`.
* **Koop-Splitscreen** (zwei Ansichten zeichnen das Feld doppelt, `fade` je Ansicht): `NOT TESTED`; der Verlauf ist kartweit, nicht ansichtsweit.
* **Riff-Rewind-Wiedergabe**: die Wiedergabe füttert `tyres.step` mit Kartzuständen samt `drift_tier` (`snapshot.lua:45`); in der Engine `NOT TESTED` (Fokus-Sprünge sind durch `JUMP` abgesichert, getestet nur in Lua).
* **Eine Strecke, ein Kart** als Engine-Bild (Razorline Riot, Kart 12, `rear34`). Die anderen vier Strecken sind nur in der Simulation belegt.
* **Funken** (`game/core/feedback/effects.lua`, M-01) bleiben unverändert: sie tragen die Stufenfarbe, ein Signal des Spiels, und werden nicht abgeschwächt. Ein sanfterer Funkenstart ist keine Frage des Qualms und wäre eine eigene Entscheidung.
* **Reduzierte Darstellung** (`accessibility.reduced_*`) ändert den Qualm nicht (er blinkt nicht, bewegt keine Kamera); der Schalter `particles` der Qualitätsstufe skaliert die Dichte wie bisher (`cfg.x`).
* Übergabe an **AP-08** (Bremsen und Sperren): derselbe Verlauf gilt dort schon; die Hüllkurve `brake_rear`/`smoke_front` ist dort der Ansatzpunkt, ihre Konstanten sind im Kopf von `tyres.lua`.

## 10. Dateien und Befehle

Geändert: `game/content/foundation/vfx.json` und das daraus erzeugte `vfx.lua` (Abschnitt `dust`), `game/core/racers/tyres.lua`, `game/core/racers/view.lua`, `tools/validation/lua_modules.py` (Modul `track_material`), `game/render/tyre_smoke.lua`, `game/render/wx_smoke.vp`, `game/render/wx_smoke.material`, `game/main/devcap.lua` (nur Entwickler-Protokoll: `drift_start` in der Ereignisliste), `tests/racers_tyres.lua`, `docs/tyre-smoke-and-brakes.md`.
Neu: `tools/vfx_drift_census.lua`, `tools/vfx_drift_sim.lua`, `tools/vfx_drift_bench.lua`, `tools/vfx_drift_capture.py`, dieses Dokument, `drift/`.

```
python3 tools/validation/run_lua.py tests/racers_tyres.lua                      # Testfälle (Abschnitt 7)
python3 tools/validation/run_lua.py tools/vfx_drift_census.lua 100 razorline_riot # echte Drifts (Abschnitt 4)
python3 tools/validation/run_lua.py tools/vfx_drift_sim.lua 100 razorline_riot   # Simulation alt/neu (Basis cd2cbc5, 3. Argument: anderer Stand)
python3 tools/validation/run_lua.py tools/vfx_drift_bench.lua                    # CPU-Kosten, zwölf Karts
tools/vfx_drift_capture.py capture --label new --out DIR --track razorline_riot --seconds 100 --kart 12 --episodes 2
tools/vfx_drift_capture.py sheet --old DIR_OLD --new DIR_NEW --out FILE.jpg --episode 1 --rows start:0.15,start:0.8
```

Für die alte Aufnahme wurden die vier Dateien `tyres.lua`, `tyre_smoke.lua`, `wx_smoke.vp`, `wx_smoke.material` auf `cd2cbc5` zurückgesetzt, gebaut, aufgenommen und wieder auf den neuen Stand gebracht; `devcap.lua` blieb in beiden Läufen gleich.


# Oberflächen und Reifenpartikel (AP-08)

## 1. Ergebnis in Kürze

* **Was das Spiel an Oberflächen wirklich unterscheidet, ist wenig:** `road` und `offroad` (`game/core/track/query.lua:105`), dazu Wetterzahlen (Nässe, Schnee, gepackter Schnee, Matsch als Mischung, Pfützentiefe) und ob das Kart am Boden ist. Gras, Kies, Kerb, Sand oder Metall sind **nicht unterscheidbar** (Abschnitt 2). Es wurden keine Bodenmaterialien erfunden.
* **Drei belegte Lücken, drei Änderungen** (Abschnitt 3 und 4):
  1. **Neben der Straße geschah nichts.** Jetzt wirft ein Kart auf dem **Boden** neben der Fahrbahn Staub in der Farbe des Bodens dieser Strecke (aus demselben GPU-Feld wie der Reifenqualm, ohne zusätzlichen Zeichenaufruf). Wie viel Staub ein Ort wirft, sagt die **Materialkennung** (Abschnitt 3a): der Boden voll, das Schulterdeck erhöhter Läufe einen leichten Schotterstaub, der Kerb, der Asphalt, die Boxengasse und die Abkürzungen keinen.
  2. **Die Gischt (nass, Schnee) hatte an jeder Kontaktgrenze denselben harten Pop-in wie vorher der Qualm.** Bei Landungen ändert sich die Wolke im alten Verfahren um bis zu 27 Dichte-Einheiten je Bild (Spur 16 m lang schon 0,1 s nach der Landung, mitten in der Luft angelegt), jetzt um 2,6 (**−91 %**), Spur 2 m. Absprung und Straßenrand −95 %.
  3. **Spurpunkte standen auf der Bodenhöhe von jetzt**, nicht auf der, auf der sie entstanden: auf Hängen und Rampen bis 1 bis 2 m daneben (Abschnitt 3). Qualm, Staub und Gischt stehen jetzt auf der Bodenhöhe ihres Entstehungsmoments.
* **Materialkennung (Nachtrag auf Wunsch des Auftraggebers):** `game/core/track/material.lua` benennt je Kart `asphalt`, `pit`, `route`, `metal`, `kerb`, `deck` oder `ground` aus den Regeln, die die Strecken-Builder schon anwenden. Sie ist **nur lesend und neu**: `query.surface` (was die Fahrphysik liest) ist unverändert. **Gras, Kies und Sand gibt es in diesen Strecken nicht** (Abschnitt 3a), sie sind deshalb keine Klassen.
* Engine-Bilder von echten Rennen (Gegner im Bild) liegen bei: Staub je Material, Nass- und Schnee-Landung, trockene Bremse, Gischt im Dauerlauf (`surface/*.jpg`).
* Skalierung auf zwölf Fahrer: CPU im schlechtesten Fall **≈ 100 µs je Bild in Lua 5.4** (0,6 % des 60-Hz-Budgets), kein neuer Zeichenaufruf, Füllrate im Dauerlauf unverändert (Abschnitt 7).
* Nicht angefasst: Reifenphysik, Wetter, Verschleiß, Grip, Straßenzustand, Reifenspuren, Pfützen-Spritzer, Drift- und Sperrlogik, Funken.

## 2. Ist-Befund: welche Oberflächen-Signale es wirklich gibt

| Signal | Quelle | Werte | unterscheidbar? |
|---|---|---|---|
| Untergrund | `k.surface` = `env.surface(x, z, y)`; `game/core/track/query.lua:105-123` (`road` = Fahrbahnbreite, Abkürzungsdecks und Boxengasse, sonst `offroad`) | **`"road"`, `"offroad"`** | **zwei Werte.** Was neben der Straße liegt (Gras, Kies, Beton, Kerb), ist im Kartzustand **nicht** erkennbar |
| Geometrieebenen der Strecke | `game/worlds/metal/*/track.json`: `palette.asphalt`, `curb_a/b`, `kerb_a/b`, `ground`, `deck` | nur **Farben** des Modells, keine Flächen | das Spiel hat **keine** Polylinien für Kerb oder Kies. Der Kerb ist ein Band entlang der Straßenkante (`tools/blender/build.py road_edges`), das Schulterdeck liegt unter den Schultern erhöhter Läufe (`tools/asset_import/track_geometry.py deck_geometry`): beides folgt aus **Breite, Schulter und Höhe der Straßenpunkte**, die das Spiel hat. Daraus entsteht die Materialkennung (Abschnitt 3a) |
| Metall | nur Audio: `game/core/audio/feedback.lua:68-71` (Routen-Kennung `metal_routes` der Welt) | Zustand des Tons, nicht des Karts | kein Kartfeld: gehört zu AP-09 (Funken), nicht zu Reifenpartikeln |
| Kontakt | `k.grounded`, `k.airtime`, `k.ride` (`controller.lua`); Riff-Rewind: `snapshot.lua:13,21` | bool, s, m | ja |
| Nässe | `session.weather.road_wetness` 0..1 (`weather/manager.lua:17-19`, Fortschreibung `weather/surface.lua`) | global | ja |
| Schnee | `snow_amount`, `snow_packed` 0..1; Matsch = Mischung aus beidem (`slush_of`, `render/weather_spray.lua`) | global | ja (Pulver, gepackt, Matsch) |
| Lokale Straße unter dem Kart | `k.road_local` (`runtime.lua:220`: Dach, Ideallinie, Randband; `weather/lines.lua:144,158`); in der Wiedergabe `snapshot.lua:16,55` | Wetterzahlen des Streifens | ja, gelesen **nur** von den Reifenspuren (siehe unten) |
| Pfütze | `session.puddle_state[i].depth`; Ereignisse `puddle_splash`, `hydroplane` | 0..1 | ja |
| Reifenzustand | `session.tyres[i]` (`lock_*`, `smoke_*`, `hard`, `hand`), `k.tyres.compound` | | ja |
| Überdachung | `weather/shelter.lua` (nur Iron Chorus: 46×18 m, Into the Cathedral: 112×40 m) | Faktor 0..1 | ja |

**Nicht-Befund, gemessen:** Die Gischt liest die globale Wetterzahl, die Reifenspuren die lokale (`k.road_local`). In vier 100-s-Rennen mit zwölf KI-Karts in Starkregen (Iron Chorus, Razorline Riot, Thunderforge) und Schnee (Frostfire Run) war die Gischtstärke mit beiden Zahlen **identisch** (|Differenz| > 0,15 in 0,0 % der Kart-Zeitpunkte; `tools/vfx_weather_local_census.lua`). Unterschiede unter einem Dach oder zwischen Ideallinie und Rand wurden **nicht** gemessen (Into the Cathedral lässt Regen nicht zu, die Wetterstufe fiel auf bewölkt zurück). Deshalb **keine Änderung**; der Bruch ist offen (Abschnitt 8).

## 3. Ist-Befund: was vorher falsch lief

| Nr | Befund | Beleg |
|---|---|---|
| S-1 | **Offroad ohne jeden Effekt.** Gischt: `power()` gibt neben der Straße 0 zurück (`weather_spray.lua`), Reifenspuren: `decide()` gibt nil, Reifenqualm: Sperren und Drift brauchen `surface == "road"`. Ein Kart neben der Fahrbahn wirft nichts | Quelltext, Bild `surface-material-ground.jpg` (links) |
| S-2 | **Gischt: harter Pop-in an Kontaktgrenzen.** `wx_spray.vp` entscheidet das Dasein eines Stücks am Wert von jetzt (derselbe Aufbau wie vorher der Qualm, AP-07 D-3): ändert sich die Stärke schlagartig (Landung 0 → voll, Absprung voll → 0, Straßenrand), erscheint oder verschwindet die Wolke **entlang des ganzen Pfades auf einmal**, nach einer Landung also auch dort, wo das Kart in der Luft war | Zahlen unten, Bilder `surface-wet-landing.jpg`, `surface-snow-landing.jpg` |
| S-3 | **Spurhöhe**: ein Stück steht auf `ground now` (`p.y = max(p.y, ka.y + .03)`), nicht auf der Bodenhöhe seines Entstehens. Auf einer Steigung hängt die Spur hinter dem Kart in der Luft, im Gefälle steckt sie im Boden | Zahlen unten |
| S-4 | **Spurverlauf waagerecht**: die Spur ist die gerade Rückverlängerung der Geschwindigkeit von jetzt, nicht der echte Weg | Zahlen unten (nicht geändert) |

Gemessen mit `tools/vfx_surface_census.lua` (analytischer Rennaufbau, zwölf KI-Karts, 4 Läufe à 100 s: Razorline Riot, Iron Chorus, Thunderforge im Starkregen, Frostfire Run im Schnee; das Vertex-Programm von `wx_spray.vp` wird auf der CPU nachgerechnet, **W** = Summe der Alpha-Werte der Stücke, `now` = wie das Spiel vorher rechnete, `emit` = mit der Stärke des Entstehungsmoments):

| Kontaktkante | n | größte Änderung von W je Bild, 0,5 s danach: `now` | `emit` | Reichweite der Spur 0,1 s danach: `now` | `emit` |
|---|---:|---:|---:|---:|---:|
| Landung (≥ 0,15 s Flug) | 72 | 27,3 | 2,6 (**−91 %**) | 15,9 m | 2,1 m |
| Absprung | 74 | 27,9 | 1,4 (−95 %) | Wolke weg | bleibt hinter dem Kart |
| Straßenrand verlassen | 22 | 31,9 | 1,7 (−95 %) | Wolke weg | bleibt hinter dem Kart |
| Drift beginnt | 138 | 3,8 | 1,8 (−52 %) | 15,7 m | 15,4 m |
| Drift endet | 135 | 3,6 | 1,8 (−51 %) | 15,9 m | 15,9 m |

Spurpunkte gegen den echten Weg des Karts (Gischt werfende Karts, > 10 m/s, Spanne über die vier Läufe): **Höhe** (Bodenhöhe jetzt gegen damals) bei Alter 0,5 s: Median 0 bis 0,2 m, **p90 0,5 bis 1,1 m**, p99 1,3 bis 2,0 m, Maximum 5,0 bis 6,5 m; bei 1,0 s: **p90 1,2 bis 2,1 m**, p99 2,6 bis 4,2 m, Maximum 5,7 bis 8,4 m. **Waagerecht** bei 0,5 s: Median 0,2 bis 0,4 m, p90 0,7 bis 0,9 m, Maximum 4,3 bis 4,9 m; bei 1,0 s: p90 3,2 bis 4,0 m, Maximum 9,8 bis 13,2 m.

## 3a. Materialkennung: was unter dem Kart liegt (`game/core/track/material.lua`)

Der Auftraggeber hat die Freigabe für die Materialkennung gegeben („Mach das bitte auch“). Sie ist **additiv**: `query.surface` (`road`/`offroad`, was Fahrphysik, KI, Telemetrie, Schaden und Audio lesen) bleibt unverändert, `material.lua` wird nur von Effekten gelesen und schreibt nichts (Test `tests/track_material.lua`: dasselbe Zwölf-Fahrer-Rennen, Seed 731, 14 s, ist mit und ohne Abfrage in jedem Kart und jedem Schritt **identisch**; `tests/test_track_material.py`: `query.lua` enthält kein `material`).

**Es wird nichts erfunden:** jede Klasse ist eine Regel, die die Strecken-Builder schon anwenden, mit deren Zahlen.

| Klasse | Regel | Beleg |
|---|---|---|
| `asphalt` | `surface == "road"`, nicht Boxengasse, keine Abkürzung | `query.surface` |
| `pit` | Straße, außerhalb der Rennstraße, innerhalb der Boxengasse | `game/core/track/pitlane.lua` `contains` |
| `route` | auf einer Abkürzung (`session.routes[i].active`) | `game/core/track/routes.lua` |
| `metal` | Abkürzung, die die Audio-Welt als `metal_routes` führt (`catwalk_cut`, `furnace_cut`, `maintenance_cut`, `hellfire_leap`) | `game/content/audio/worlds/*.json`, gleiche Regel wie `game/core/audio/feedback.lua:71` |
| `kerb` | offroad, höchstens 0,525 m jenseits der Straßenkante (Breite/2 bis Breite/2 + 0,525) | das Kerbband ist bei +0,075 bis +0,525 gebaut: `tools/blender/build.py road_edges`, im Test per Quelltext festgenagelt |
| `deck` | offroad, jenseits des Kerbs, auf einem **erhöhten** Lauf (Punkt oder Nachbarpunkt hat eine Höhe ≠ 0) | `track_geometry.py deck_geometry` (Deck unter den Schultern erhöhter Läufe); wirft einen **leichten** Staub (Entscheidung unten) |
| `ground` | offroad, jenseits des Kerbs, auf einem flachen Lauf; und alles ohne Streckenposition | Arena-Boden, **eine Farbe je Strecke** (`palette.ground`) |

**Keine Klassen: Gras, Kies, Sand, Beton, Schlamm.** In den Streckendaten gibt es dafür **keinen** Namen und keinen Unterschied; der Boden einer Strecke hat eine Farbe (`tests/test_track_material.py` schlägt an, sobald ein Schlüssel wie `gravel`, `sand`, `grass`, `dirt`, `mud` in `track.json` oder `palette` auftaucht, dann braucht `material.lua` eine Klasse dafür). Auf Frostfire Run ist der Boden der Schnee der Strecke (`palette.ground` bläulich); der Staub dort ist die angehobene Bodenfarbe und liest sich als Pulverwolke (Entscheidung 2).

Verteilung der Prüfpunkte (alle drei Punkte je Straßenknoten, 11 Querlagen, siehe Test; **Punkte, keine Meter**):

| Strecke | asphalt | kerb | deck | ground | Metall-Abkürzungen |
|---|---:|---:|---:|---:|---:|
| Iron Chorus | 417 | 446 | 160 | 328 | 0 |
| Razorline Riot | 394 | 474 | 140 | 352 | 1 |
| Into the Cathedral | 434 | 490 | 464 | 59 | 0 |
| Thunderforge | 317 | 345 | 304 | 68 | 2 |
| Frostfire Run | 391 | 423 | 395 | 55 | 1 |

**Entscheidung 1: das Schulterdeck wirft einen leichten Staub (45 % des Bodens).** Auf Into the Cathedral, Thunderforge und Frostfire Run besteht fast alles Befahrbare neben dem Kerb aus dem Schulterdeck erhöhter Läufe (Tabelle). Wäre das Deck „hart = kein Staub“, wäre das Verlassen der Straße auf diesen drei Strecken **stumm**: kein Hinweis außer dem Zähler „OFF TRACK“. Ein Deck ist eine Platte, aber ein Kart schleudert auf ihr Schotter und Dreck vom Rand auf, und der Auftraggeber hat die Wahl der Wirkung mir überlassen. Deshalb gilt: **Boden 100 %, Deck 45 %, Kerb, Asphalt, Boxengasse, Abkürzung 0 %**. Der Wert steht als Daten in `game/content/foundation/vfx.json` (`dust.share`), nicht im Code. Das Deck ist **bewusst dünner**: ein leiser Hinweis, keine Wolke, die die Strecke verdeckt (Gegner, Kerb und Warnsignale bleiben lesbar; auf den Bildern ist er ein schwacher Schleier hinter den Hinterrädern).

**Entscheidung 2: die Staubfarbe.** Die Farbe des Bodens der Strecke, angehoben: `dust = palette.ground × 0,5 + 0,42` (`dust.blend`, `dust.lift` in `vfx.json`; zusammen mit `dust.share` die einzigen **Wahlen** dieses Teils, alles andere sind Regeln der Builder). Daraus: Iron Chorus (0,67 / 0,59 / 0,55), Razorline Riot (0,49 / 0,46 / 0,48), Into the Cathedral (0,48 / 0,48 / 0,51), Thunderforge (0,47 / 0,47 / 0,48), Frostfire Run (0,57 / 0,60 / 0,66). **Frostfire Run braucht keine Ausnahme:** sein Boden ist heller Schnee, und die angehobene Bodenfarbe liest sich dort als helle Pulverwolke (Bild in Abschnitt 5); zwei dunklere Farben, (0,14 / 0,15 / 0,24) und (0,30 / 0,32 / 0,42), wurden probiert und sahen wie Dreck auf Schnee aus: verworfen. Meine erste Frostfire-Probe stand auf dem **Kerb** (die Straße ist dort breiter als die gewählte Querlage von 15,9 m) und zeigte deshalb nach der Regel keinen Staub; daraus hatte ich fälschlich „Farbe unsichtbar“ geschlossen. Die Probe liegt jetzt auf dem Boden (17,5 m).

Kosten: `material.of` für zwölf Karts auf Iron Chorus **2,3 µs je Bild** (Lua 5.4).

## 4. Umsetzung

Gemeinsamer Baustein: **`game/core/racers/trail.lua`** (reine Lua-Funktionen, getestet) hält die letzten 1,75 s eines Werts (acht Stützstellen im Abstand von 0,25 s, ein Ringpuffer mit 1/40 s Auflösung, zeitbasiert, bildratenunabhängig). Das ist der Verlauf aus AP-07, nur herausgelöst, damit Qualm, Staub, Gischt und Bodenhöhe ihn **teilen** statt zu verdoppeln. Ein Verlauf ohne Inhalt kostet einen Vergleich; `trail.new(true)` ist die Form für einen Wert, der nie „nichts“ ist (Bodenhöhe: gefüllt mit dem ersten Wert).

| Wirkung | Datei | Änderung |
|---|---|---|
| Staub | `game/core/racers/tyres.lua` | Hüllkurve `dust` (Material `ground`, trocken `tyres.dry ≥ 0,5`, am Boden, vorwärts, > 4 m/s, bis 16 m/s voll, bis 35 % mehr bei Querrutschen, Höchstwert 0,8), Anstieg 4,5/s, Abfall 3,5/s; eigener Verlauf `trail_dust`. `tyres.step(t, k, dt, dry, material)`: ohne Material (Wiedergabe ohne Strecke) gilt `offroad` als Boden, der ehrliche Vorgabewert |
| Material | `game/core/track/material.lua` (neu), `game/core/racers/view.lua` | `material.of` je Kart und Bild (`view.lua` ruft es vor `tyres.step` auf, legt es in `session.tyres[i].material` für spätere Verbraucher); `dust_color` je Strecke |
| Bodenhöhe | `tyres.lua` | Verlauf `trail_ground` der Höhe unter dem Kart (`k.y − k.ride`); ein Sprung des Karts > 7 m, `tyres.reset` und ein neues Kart löschen ihn |
| Qualm und Staub zeichnen | `game/render/tyre_smoke.lua`, `wx_smoke.vp`, `wx_smoke.fp`, `wx_smoke.material` | neue Konstanten `wx_dust[24]`, `wx_gy[24]`, Fragmentkonstante `wx_dust_tint` (Vorgabe sandfarben 0,74 / 0,63 / 0,48; `tyre_smoke.lua` setzt sie je Strecke aus `material.dust_color`, Verstärkung 0,85); ein Stück ist Qualm **oder** Staub, je nachdem, was das Rad bei der Emission warf (`dshare`); Staub steigt weniger, ist 25 % größer und 20 % durchsichtiger; Stücke stehen auf der Bodenhöhe ihres Moments |
| Gischt | `game/render/weather_spray.lua`, `wx_spray.vp`, `wx_spray.material` | je Kart ein Verlauf der Gischtstärke (`wx_hist_s[24]`) und die Bodenhöhe aus dem Reifenzustand (`wx_gy_s[24]`, ohne Reifenzustand die Höhe von jetzt); `sample` zeichnet die Uhr des Wetters mit (Pause: steht, neue Strecke/Neustart: Uhr zurück = löschen, Wetter aus: löschen, Sprung des Karts > 7 m: löschen); das Programm liest die Stärke und die Höhe bei `Alter / 0,25 s` |

Die Gischt-Formel selbst (`power()`: Tempo, Nässe, Schnee, Drift, Querrutschen, Pfütze, Matsch) ist **unverändert** und jetzt als `M.power` exportiert (Test und Werkzeug rufen dieselbe Funktion). `game.project` ist unberührt; es gibt kein neues Asset, keine neue Textur und kein neues Material, **keinen zusätzlichen Zeichenaufruf** (Staub nutzt die 1 920 Vierecke des Qualms).

### Zuordnung Oberfläche → Effekt

| Zustand | Erkennung | Effekt | Stand |
|---|---|---|---|
| Straße, trocken, Sperren / Handbremse | `surface == "road"`, `tyres.dry`, `session.tyres[i].smoke_*` | grauer Reifenqualm (`wx_smoke`), Verlauf (AP-07) | unverändert in der Dichte |
| Straße, trocken, Abrieb | `weather_marks` Art 0 | schwarze Gummispuren | unverändert |
| Straße nass | `road_wetness` | Wassergischt (`wx_spray`), Spuren Art 1 | Gischt jetzt mit Verlauf und Bodenhöhe |
| Pfütze | `puddle_state[i].depth`, Ereignisse `puddle_splash`, `hydroplane` | Spritzer (`wx_burst`) | unverändert |
| Straße Schnee, gepackt, Matsch | `snow_amount`, `snow_packed`, `slush_of` | Pulver / Matsch (`wx_spray`), Spuren Art 2 | wie nass |
| **Boden neben der Straße, trocken** | Material `ground`, am Boden, > 4 m/s | **Staub in der Farbe des Bodens der Strecke** (`wx_smoke`) | **neu** |
| Kerb | Material `kerb` | kein Staub (schmales, hartes Band, 0,45 m) | **neu** |
| Schulterdeck erhöhter Läufe | Material `deck` | **leichter Staub, 45 % des Bodens** (`vfx.json dust.share`), gleiche Farbe | **neu** |
| Asphalt, Boxengasse, Abkürzung | Materialien `asphalt`, `pit`, `route` | nur Qualm, Gischt, Spuren wie bisher | unverändert |
| Metall-Abkürzung | Material `metal` | **noch kein eigener Effekt**; die Kennung liegt in `session.tyres[i].material` bereit (Funken: AP-09) | Kennung da, Effekt `NOT IMPLEMENTED` |
| Offroad, nass oder Schnee | | nichts (das Spiel hat keinen Matsch, eine Schneewehe ist kein Staub) | ehrlicher Default |
| Luft | `grounded == false` | nichts Neues; die Wolke läuft hinter dem Kart aus | jetzt ohne Abbruch |
| Gras, Kies, Sand, Beton, Schlamm | **gibt es in den Strecken nicht** (Abschnitt 3a) | keine Effekte, nichts erfunden | keine Klassen |

## 5. Vorher / Nachher (Engine, echte Rennen)

Vulkan auf AMD Radeon 890M (`INFO:GRAPHICS: Vulkan device selected: AMD Radeon 890M Graphics (RADV STRIX1)`, in allen zwölf Aufnahmen), 1280×720, 60 fps `x11grab`, Seed 731. Verfahren und Ausrichtung wie in Abschnitt 6 von AP-07 (Wanduhr der `CAPEV`-Ereignisse und ein Kameraschnitt, ein bis zwei Bilder genau; die Rennzeit im HUD ist in jedem Bildpaar gleich). Werkzeug: `tools/vfx_surface_capture.py`. Alt = Stand `9093a1c` (Commit vor AP-08), neu = Arbeitsbaum.

* **Material, drei Proben** (Kart 1 allein auf einer Geraden, `racing.review_lane` setzt die Querlage, 22 m/s, Seed 731, HUD „OFF TRACK“). „Alt“ ist hier der Stand `4159aea` (der erste Staub, **für jedes** Offroad-Kart ein sandfarbener), „neu“ die Materialkennung:
  * **`surface/surface-material-deck.jpg`** (Iron Chorus, erhöhter Lauf, Knoten 156, 9,4 m von der Mittellinie, also auf dem Schulterdeck): „Vorher“ ist hier der Stand `3cb2d45` (Deck = keine Wirkung), „jetzt“ der leichte Staub: ein schwacher grauer Schleier hinter den Hinterrädern. (Das Bild, das in der ersten Fassung dieses Abschnitts als „Boden neben der Fahrbahn“ stand, zeigte tatsächlich das Deck; der Stand `4159aea` warf dort noch eine braune Wolke.)
  * **`surface/surface-material-ground.jpg`** (Iron Chorus, flacher Lauf, Knoten 362, 11 m von der Mittellinie, 2 m jenseits der Straßenkante, 2 m vor dem Zaun): beide haben Staub; alt warm-braun, neu in der Farbe des Bodens (hellere, grauere Wolke).
  * **`surface/surface-material-frostfire.jpg`** (Frostfire Run, flacher Lauf, Knoten 327, Querlage 17,5 m, 56 km/h, Boden = Schnee der Strecke; Ausschnitt hinter dem Kart bei 1,8 s, drei Farben): A die angehobene Bodenfarbe (0,57 / 0,60 / 0,66), B dunkles Schiefer-Blau, C Grau-Blau. **A** liest sich als helle Pulverwolke hinter dem linken Rad und passt zu einem Schneeboden; B und C sehen wie Dreck auf Schnee aus. Gewählt ist A (die Grundregel, keine Ausnahme).
  * **`surface/surface-material-cathedral.jpg`** (Into the Cathedral, erhöhter Lauf, Knoten 1, 13,2 m, Schulterdeck, 56 km/h, nur „jetzt“): ein schwacher heller Schleier hinter den Hinterrädern, die leichte Deck-Wirkung auf einem dunklen Boden.
* **`surface/surface-wet-landing.jpg`** (Razorline Riot, `wet_road`, zwölf KI-Karts, Kamera auf Kart 2, Landung bei 7,38 s nach 1,0 s Flug, ein Gegner daneben): alt liegt **bei +0,0 und +0,1 s schon eine dichte Gischtspur auf der Straße**, neu beginnt sie an den Rädern (+0,1 s Schleier, +0,25 s Fahne) und gleicht sich bis +0,5 s dem Dauerzustand an.
* **`surface/surface-snow-landing.jpg`** (Frostfire Run, `snow_road`, zwölf KI-Karts, Kamera auf Kart 10, Landung bei 54,65 s nach 1,45 s Flug): alt eine Pulverwolke im Bild schon in der Landung (hinter einem Kart, das eben noch in der Luft war), neu sauber, die Fahne baut sich auf.
* **`surface/surface-wet-steady.jpg`**, **`surface-snow-steady.jpg`**: Dauerzustand auf der Geraden (22 m/s): gleiche Dichte alt und neu (im Dauerzustand ist der Verlauf der Wert von jetzt: Test in `weather_gpu.lua`, alle acht Stützstellen gleich der Stärke von jetzt und die Bodenhöhe gleich der Höhe unter dem Kart bei einem Kart auf 12,3 m).
* **`surface/surface-dry-brake.jpg`**: trockene Straße, harte Bremse bei 5 bis 6,5 s: der graue Reifenqualm ist in alt und neu da; Unterschiede nur in Anfang und Auslauf. (Das schließt den in AP-07 offenen Bremsqualm-Bildvergleich im Rahmen dieser einen Bremsung.)
* Die Einzelbilder im Schnee schwanken von Lauf zu Lauf in der Pulverdichte, weil die Stücke zufällige Phasen haben; die Aussage tragen die Zahlen in Abschnitt 3 und das Steady-State-Beispiel.

## 6. Testfälle: trocken, nass, Schnee, Gegner, Neustart

| Fall | Prüfung | Ergebnis |
|---|---|---|
| Staub: Aufbau und Ende | Kart bei 20 m/s neben der Straße: Staub 0,45 bis 0,8, **kein** Qualm, kein Sperren; Anstieg ≤ 8 % der Stärke je Bild (der alte Qualm 25 %); zurück auf der Straße sinkt er binnen 1 s auf < 5 %, ≤ 5 % je Bild | `tests/racers_tyres.lua` **PASS** |
| Staub: keiner, wo keiner sein darf | bei 3,5 und 0 m/s, in der Luft, auf der Straße, rückwärts, bei Nässe oder Schnee (`dry` 0,2): Staub 0 und Verlauf 0 | PASS |
| Staub je Material | `tyres.step(..., material)`: `ground` voll, `deck` 45 % (leichter Staub), `kerb`, `asphalt`, `pit`, `metal`, `route` nicht; ein Material `ground` gilt auch, wenn `surface` `road` sagt; ohne Material gilt der Vorgabewert | `tests/racers_tyres.lua` PASS |
| Material in der Ansicht | Kart neben einem flachen Lauf: Material `ground`, Staub > 0,3; auf dem Kerb: `kerb`, 0; auf dem Deck eines erhöhten Laufs: `deck`, Staub > 0 und < 60 % des Bodens | `tests/racers_view.lua` PASS |
| Materialkennung auf allen fünf Strecken | 18 959 Prüfungen: jeder Ort hat ein Material; die Familie (Straße / Offroad) folgt immer `query.surface`; Kerb-, Deck-, Boden-Bänder gleich den Builder-Zahlen; flache Segmente nie Deck; Boxengasse, Abkürzungen, Metall-Zahl je Welt (0/1/0/2/1, mit der Überlagerung geladen wie im Spiel); Staubfarbe heller als der Boden und ≤ 1; **das Kart wird nie verändert** | `tests/track_material.lua` PASS |
| Entkopplung | dasselbe Rennen (12 Karts, Seed 731, 14 s) mit und ohne Abfrage des Materials in jedem Schritt: Summe der Kartzustände identisch | PASS |
| Quelltext-Wächter | Kerbband +0,525 und Deckregel stehen wörtlich in den Buildern; `query.lua` enthält kein `material`; keine Namen wie `gravel`/`sand`/`grass`/`mud` in den Streckendaten; jede Strecke hat `palette.ground` | `tests/test_track_material.py` PASS (6) |
| Staub: Querrutschen | rutschendes Kart wirft mehr (≥ 1,15 ×), nie über `DUST_PEAK` | PASS |
| Staub: Respawn, Restart | Sprung > 7 m löscht Staub und Verlauf; `tyres.reset` ebenso | PASS |
| Bodenhöhe | Stützstelle n = Höhe vor n × 0,25 s (Rampe 1 m/s) auf 4 cm; Stützstelle 0 = jetzt; erster Wert füllt die ganze Vergangenheit; `reset` vergisst | PASS |
| Gischt: Landung | nach 1 s in der Luft: Verlauf leer; nach der Landung zählt nur die Stärke von jetzt, die 0,5 s davor sind 0 | `tests/weather_gpu.lua` **PASS** (727 Prüfungen) |
| Gischt: Absprung, Straßenrand | der Verlauf von vor dem Ereignis bleibt (± 0,05), die Stärke von jetzt ist 0 | PASS |
| Gischt: Pause, Neustart, Respawn, Wetter aus | angehaltene Uhr ändert nichts; Rücklauf der Uhr, `reset`, Sprung > 7 m, `enabled = false` löschen | PASS |
| Gischt: Bodenhöhe | ohne Reifenzustand die Höhe von jetzt, mit ihm sein Verlauf; die Puffer tragen `wx_hist_s` und `wx_gy_s` | PASS |
| Gischt: zwölf Karts | sechs sprühen, sechs rollen: nur sechs haben einen Verlauf | PASS |
| Bestand | alle AP-07-Fälle in `racers_tyres.lua`, `racers_view.lua`, `test_weather_assets.py` (Shader ↔ Material: `wx_dust`, `wx_gy`, `wx_dust_tint`, `wx_hist_s`, `wx_gy_s`) | PASS |
| Gegner | alle Engine-Aufnahmen von Landungen (Nass, Schnee) sind das volle Feld aus zwölf KI-Karts mit einem Gegner im Bild | Bilder |
| Neustart, Streckenwechsel in der Engine | `tools/vfx_lifecycle_run.py` (echte Pause → Retry → Ja, Pause → Streckenwahl) auf Iron Chorus und Frostfire Run mit den neuen Shadern | **PASS**: Start → Drift → Pause → 2 × Neustart → Streckenwechsel auf Iron Chorus und Frostfire Run, 73 Zählerzeilen, 0 Fehler, 0 Log-Probleme, Szenenzähler nach jedem Neustart gleich; das Standbild nach dem zweiten Neustart auf Frostfire Run zeigt vier Karts ohne Rest von Qualm oder Gischt |
| Neustart, Staub/Gischt als Bild | `NOT TESTED` (nur die Zustände sind per Lua getestet) | `NOT TESTED` |

## 7. Skalierung mit zwölf Fahrern

* **CPU** (`tools/vfx_surface_bench.lua`, Lua 5.4 des Testläufers, nicht LuaJIT: Obergrenze), zwölf Karts je Bild, Stand `9093a1c` gegen Arbeitsbaum:

  | Zustand | vorher | jetzt |
  |---|---:|---:|
  | `tyres.step`, alle rollen auf der Straße | 17,6 µs | 38,5 µs (2,2 ×) |
  | `tyres.step`, alle neben der Straße (Staub) | 17,2 µs | 59,7 µs (3,5 ×) |
  | `tyres.step`, sechs driften | 36,4 µs | 49,9 µs (1,4 ×) |
  | `spray.sample`, trockene Straße | 1,0 µs | 8,0 µs |
  | `spray.sample`, nass, alle zwölf sprühen | 13,2 µs | 35,6 µs (2,7 ×) |
  | `spray.sample`, Schnee, alle zwölf sprühen | 17,1 µs | 39,9 µs (2,3 ×) |
  | `material.of`, zwölf Karts (Iron Chorus) | – | 2,3 µs |

  Die Materialkennung selbst ändert `tyres.step` und `spray.sample` nicht messbar (Verhältnis 1,00 bis 1,02 gegen den Stand `4159aea`).

  Schlechtester Fall zusammen (Staub plus Gischt) etwa **100 µs von 16 667 µs (0,6 %)**. Der Zuwachs kommt von den zusätzlichen Verläufen (Bodenhöhe läuft immer mit, damit die Höhe im ersten Bild einer Wolke stimmt).
* **GPU/Speicher**: ein Zeichenaufruf mehr als vorher gibt es nicht (Staub teilt die Vierecke des Qualms, Gischt ändert nur ihr Programm). Neue Shader-Konstanten: Qualm `wx_dust[24]`, `wx_gy[24]` (zusammen 48 Vektoren, 768 B), Gischt `wx_hist_s[24]`, `wx_gy_s[24]` (768 B). GPU-Zeit in ms: **`NOT MEASURED`**.
* **Bildrate in der Engine** (vier Aufnahmen à 90 s mit zwölf Karts, 1280×720, Vulkan auf der Radeon 890M): Nass-Feld und Schnee-Feld, je alt und neu: **5 400 von 5 400 Bildern einzigartig, 0 Duplikate, größte Lücke 16,67 ms** (`dev_lib.media.verify`). Das zeigt, dass es in diesen Rennen keinen Einbruch unter 60 fps gab, **nicht** wie viel Luft darüber bleibt.
* Füllrate: im Dauerlauf unverändert (Verlauf = Wert von jetzt); an den Kontaktkanten **kleiner** (Wolke entsteht an den Rädern statt entlang des Pfades, Abschnitt 3).

## 8. Grenzen, Integrationsbedarf, Übergabe

* **Gelöst, soweit die Daten reichen:** Kerb, Schulterdeck, Boden, Boxengasse, Abkürzung und Metall sind unterscheidbar (Abschnitt 3a), ohne `query.surface` anzufassen. **Gras, Kies, Sand und Beton gibt es in diesen Strecken nicht** (kein Name, kein Unterschied in den Daten); ein neues Material bräuchte neue Streckendaten (Strecken-Pipeline, Sprint 1) und eine Klasse in `material.lua`; der Wächter-Test meldet es.
* **Offen:** der Staub ist überall ein leiser Hinweis (Höchstwert 0,8, Deck 45 % davon). Stärke (`dust.share`, `DUST_PEAK`) und Farbe (`dust.blend`, `dust.lift`) sind Daten bzw. Konstanten und in einer Zeile änderbar; ob er kräftiger sein soll, ist eine Geschmacksfrage am Bild, nicht an den Zahlen. Das Metall-Material hat noch keinen Verbraucher (AP-09).
* **Offen (S-4):** die waagerechte Spur ist weiterhin die gerade Rückverlängerung der Geschwindigkeit von jetzt (Fehler bei Alter 0,5 s: p90 0,7 bis 0,9 m; bei 1,0 s: p90 3,2 bis 4,0 m). Ein Kart, das **anhält**, zieht seine Wolke auf sich zusammen (zu sehen im dritten Bildpaar von `surface-dust.jpg`: ein Staubschleier um das stehende Kart). Abhilfe wäre ein Verlauf der Weltposition (acht Vektoren je Kart, in beiden Shadern); gemessen, nicht gebaut.
* **Offen:** Gischt liest die globale Wetterzahl, die Reifenspuren die lokale (`k.road_local`). Gemessen kein Unterschied im Starkregen; unter Dach und zwischen Ideallinie und Rand `NOT MEASURED`.
* **`NOT TESTED`:** OpenGL (nur gebaut), Koop-Splitscreen, Riff-Rewind-Wiedergabe in der Engine (die Wiedergabe stellt `surface` und `road_local` aus dem Snapshot her, `snapshot.lua:21,55`), die Welten außer Metal (nicht Teil des Sprints), Staub- und Gischt-Bild nach einem Neustart.
* **Ehrlicher Default:** Staub ist trocken (Farbe: Boden der Strecke, ohne Streckendaten sandfarben); auf nassem oder verschneitem Boden neben der Straße gibt es **keinen** Effekt (Gischt und Pulver sind auf die Fahrbahn begrenzt, das Spiel kennt dort kein Material). Das ist eine Entscheidung für „kein erfundenes Material“, kein Fehler.
* Übergabe: AP-09 (Funken, Kollisionen, Metall) liest `session.tyres[i].material` (`metal`, `kerb`, `deck`, `ground` ...) oder ruft `material.of` selbst; die Hüllkurven und Verläufe in `tyres.lua` sind der Ansatzpunkt, der Verlauf ist `game/core/racers/trail.lua`.

## 9. Dateien und Befehle

Geändert: `game/core/racers/tyres.lua`, `game/render/tyre_smoke.lua`, `wx_smoke.vp`, `wx_smoke.fp`, `wx_smoke.material`, `game/render/weather_spray.lua`, `wx_spray.vp`, `wx_spray.material`, `tests/racers_tyres.lua`, `tests/weather_gpu.lua`, `docs/tyre-smoke-and-brakes.md`, `docs/engineering/vfx-sprint-3/10-regression-tests.md`.
Neu: `game/core/racers/trail.lua`, `game/core/track/material.lua`, `tests/track_material.lua`, `tests/test_track_material.py`, `tools/vfx_surface_census.lua`, `tools/vfx_weather_local_census.lua`, `tools/vfx_surface_bench.lua`, `tools/vfx_surface_capture.py`, `surface/`.

```
python3 tools/validation/run_lua.py tests/racers_tyres.lua                                  # Staub, Bodenhöhe, Qualm (AP-07)
tools/validation/lua_suite.py (Modul weather_gpu)                                          # Gischt-Verlauf, Wetter-GPU
python3 tools/validation/run_lua.py tools/vfx_surface_census.lua 100 heavy_rain razorline_riot   # Kontaktkanten, Spurfehler (Schnee nur auf frostfire_run)
python3 tools/validation/run_lua.py tools/vfx_surface_bench.lua HEAD                        # CPU, zwölf Karts (Basis = Commit davor)
tools/vfx_surface_capture.py list | capture --scenario dust --label new --out DIR | sheet --scenario dust --old DIR_OLD --new DIR_NEW --out F.jpg
```

Für die alten Aufnahmen wurden die acht Dateien (`tyres.lua`, `tyre_smoke.lua`, `wx_smoke.*`, `weather_spray.lua`, `wx_spray.*`) auf `9093a1c` zurückgesetzt, gebaut, aufgenommen und aus einer Sicherung byte-genau wiederhergestellt (`cmp`), danach neu gebaut.

# Kollisions- und Metallfunken (AP-09)

## 1. Ergebnis in Kürze

* **Funken nur bei belegten Ereignissen:** Kart gegen Kart (`significant_collision` kind `kart`), Kart gegen die Bande (`significant_collision` kind `barrier`), Schleifen an der Bande (`wall_contact`) und die **härtesten** Landungen (`land`). Jedes Ereignis wird in der Engine tatsächlich gesendet (Quelltext-Wächter `tests/test_vfx_sparks.py`). Kein neues Ereignis, keine neue Datenquelle.
* **Kleinkontakte werden vorher abgefangen:** unter 5 m/s Annäherung (Kart und Bande), 4 m/s Tangentialtempo (Schleifen) und 12 m/s Aufsetztempo (Landung) kommt gar keine Anfrage am Gate an. Ein **Überholen** berührt nichts und erzeugt nichts, ein Kart im Ziel nimmt an keinem Kontakt mehr teil.
* **Ort und Richtung aus belegten Daten:** Kart gegen Kart am Mittelpunkt der beiden Karts, in der Gleitrichtung der beiden Oberflächen; Bande an der Wandfläche, die die Streckenbauer bei Breite/2 + Schulter stellen, entlang der Fahrbahn in Fahrtrichtung; Landung an den Hinterrädern, seitlich. Wo es keine Bande gibt (Routen- und Boxenwände), gilt der **ehrliche Rückfall**: der Ort des Karts, in Fahrtrichtung.
* **Metall:** auf einer Metall-Abkürzung (`material == "metal"`, AP-08) senkt sich die Landeschwelle von 12 auf 9 m/s und die Funken sind **weiß-blau**, **auch dort, wo das Kart die Wand trifft** (Wandtreffer auf der Metall-Abkürzung). Sonst wirft die Metallbande die üblichen warmen Funken.
* **Nachtrag (vom Auftraggeber freigegeben und mir überlassen):** (1) das Bullet-Skript `body.script` sendet jetzt **Kontaktpunkt und Normale** mit den Wandereignissen (nur zusätzliche Felder, die Kollisionsantwort ist unverändert); (2) die Bande hat ein **Material**: Metall, Schiene und schwere Bande werfen Funken, **Stein** (Cathedral) und **Eis** (Frostfire Run) **Splitter in der Farbe der Wand**; (3) in der **Riff-Rewind-Wiedergabe** werden dieselben Kontakte aus den aufgezeichneten Kartzuständen abgeleitet (Landung, Kart-Kontakt, Wandtreffer).
* **Aussehen überarbeitet (Auftraggeber: „mach was Schönes“):** ein Funke ist jetzt ein **glühender Strich**, kein gleichförmiger Stab: er startet **weißglühend** (heller als seine Farbe), geht in seine Farbe über und **kühlt zu einer Glut** (warm: dunkles Orange, Metall: Blau), er **streckt sich mit seinem Tempo** und schrumpft am Ende. Splitter von Stein und Eis sind **flache Brocken**, die **taumeln** (Drehung um die Querachse, 7 bis 16 rad/s), jeder in **eigener Tönung**, ein Teil in der **Zweitfarbe der Wand** (Stein: dunkler Stein, Eis: Reif-Weiß). Alles ist **Daten** (`vfx.json sparks.look`, `sparks.debris`, `walls.styles.*.accent`), **dasselbe Modell, dasselbe Material, derselbe Pool**: nur Skalierung, Tönung und Drehung je Bild.
* **Die zuvor offenen Punkte sind geschlossen** (Abschnitt 8): die Wand auf Razorline Riot und Thunderforge im Bild, Co-op-Splitscreen, OpenGL, die abgeleiteten Funken der Riff-Rewind-Wiedergabe **in der Engine**, ein Kontakt mit mehr als zwei Karts (Test), Wände ohne Straßenrand (echter Kontaktpunkt) und die GPU-Zeit (gemessen: **nicht von Rauschen unterscheidbar**).
* **Kein neues Modellobjekt, kein neues Asset, `game.project` unberührt:** die Funken benutzen den vorhandenen **Pool aus 18 Funkenobjekten**. Modell-Komponenten sind die engste Kapazität (Frostfire Run 310 von 400, `01-repository-guardrails.md`); der Zähler bleibt gleich.
* **Kollision, Schaden und Regeln unverändert:** der Funkenbaustein liest Ereignisse und Kartzustand und schreibt nichts zurück; ein Zwölf-Fahrer-Rennen ist mit und ohne ihn **identisch** (Abschnitt 6).

## 2. Ist-Befund: welche Kollisionsdaten es wirklich gibt

| Quelle | Ereignis, Nutzlast | Wo gesendet | Kontaktposition? | Härte? |
|---|---|---|---|---|
| Kart gegen Kart | `significant_collision` `{driver_id, other_id, kind="kart", contact_id, impact_speed, severity}`, **jeden Physiktick, je Kart** | `game/core/race/contact.lua` | nicht im Ereignis; aus den zwei Kartpositionen | `impact_speed` = Annäherungstempo |
| Kart gegen Bande | `significant_collision` `{driver_id, kind="barrier", impact_speed, severity}` (nur bei Eindringtiefe > 0) und `wall_contact` `{driver_id, kind="barrier", contact_id, impact_speed, tangent_speed}` (je Bullet-Kontaktantwort, mehrfach je Bild) | `game/core/kart/body.script` (Bullet) | **nicht im Ereignis**, keine Normale | `impact_speed`, `tangent_speed` |
| Landung | `land` `{driver_id, airtime, impact_speed, ramp_id}`, bei **jedem** Wiederaufsetzen | `game/core/kart/controller.lua` | Kartposition | `impact_speed` = **senkrechtes** Tempo |
| Material | `session.tyres[i].material` (AP-08) | `game/core/racers/view.lua` | Kart | `metal`, `kerb`, ... |
| Boden-Aufsetzer (Kart ohne Rampe) | `land` mit `airtime < 0,08 s` | wie oben | | unter dem Hörschwellenwert |

**Erst nicht vorhanden, jetzt ergänzt:** das Bullet-Skript sendete weder Kontaktpunkt noch Normale. Mit der Freigabe des Auftraggebers trägt `game/core/kart/body.script` jetzt `px, py, pz` (`message.position`) und `nx, nz` (`message.normal`, von der Wand zum Kart) auf **beiden** Wandereignissen. Es sind **nur zusätzliche Felder**: die Zeilen der Kollisionsantwort (Eindringtiefe, Korrektur, `controller.contact`, Positionssetzung) stehen unverändert, die neuen Werte werden nirgends außer in der Nutzlast gelesen (Test `tests/test_vfx_sparks.py` hält das fest), und ein fehlendes `position` kann die Antwort nicht stören (`message.position or kart`).

**Gemessen in der Engine:** Bullet meldet den Punkt **in der Dicke der Bande** (etwa die Mittellinie der 0,5 m dicken Barriere, 0,25 m hinter ihrer Fläche; Iron Chorus: Kontakt bei x = 13,0, Wandfläche bei 12,75). Die Funken würden dort im Stein beginnen. Deshalb wird der Startpunkt auf die Wandseite des Karts begrenzt (höchstens ein Kartradius von der Mitte entlang der Normale, eine Handbreit heraus). Ohne die neuen Felder (ältere Ereignisse, Tests) gilt die **Ableitung aus der Streckengeometrie**: die Wand steht bei Breite/2 + Schulter (`tools/asset_import/track_geometry.py geometry()`), 0,5 m dick; liegt das Kart näher als 2,2 m an dieser Linie, ist der Kontaktpunkt die Wandfläche auf seiner Seite (`material.wall_hit`), sonst der Ort des Karts.

**Gemessen** (`tools/vfx_sparks_census.lua`, 5 Strecken × 100 s, zwölf KI-Karts, analytischer Rennaufbau; **Banden gibt es dort nicht**, Bandenfunken sind darin `NOT MEASURED`, nur im Engine-Lauf belegt): 

| Strecke | Kart-Kontakte (Episoden) | davon ≥ 5 m/s | Landungen | Funken-Anfragen | davon Kart / Landung (je Hinterrad) | Spitze lebender Funken | abgewiesen: klein / fern / doppelt |
|---|---:|---:|---:|---:|---|---:|---|
| Iron Chorus | 6 | 5 | 12 | 1 | 1 / 0 | 7 | 31 / 11 / 1 |
| Razorline Riot | 6 | 4 | 29 | 17 | 3 / 14 | 18 | 25 / 3 / 3 |
| Into the Cathedral | 9 | 7 | 28 | 7 | 3 / 4 | 18 | 106 / 10 / 3 |
| Thunderforge | 4 | 3 | 14 | 5 | 3 / 2 | 18 | 14 / 3 / 3 |
| Frostfire Run | 4 | 3 | 19 | 14 | 2 / 12 | 18 | 20 / 6 / 2 |

(100 s Rennzeit, zwölf KI-Karts, Seed 731; „fern“: mehr als 60 m vom verfolgten Kart; „doppelt“: derselbe Kontakt im Ruhefenster des Gates.) Die Anfragen sind **selten**: ein bis drei Kart-Kontakte und null bis sieben Landungen im Bild je 100 s. Kontakt-Annäherungstempo im Median 5,5 bis 10,8 m/s, p90 8,6 bis 18,1 m/s.

**Landungen:** `impact_speed` ist das senkrechte Tempo; jede gebaute Rampe landet mit 8,9 bis 14,9 m/s (Median 9,2 auf Razorline Riot, 10,8 auf Frostfire Run). Für das Audio sind das alle „heavy“. Funken für **jede** Rampenlandung wären Dauerfeuer (22 von 29 Landungen auf Razorline Riot in 100 s liegen im Bild); deshalb nur **ab 12 m/s** (etwa das härteste Viertel bis Fünftel), auf einer Metall-Abkürzung ab 9 m/s.

## 3. Auslöser und Rückfälle

| Fall | Auslöser | Schwelle (`vfx.json sparks.kinds`) | Wirkung | Rückfall / Filter |
|---|---|---|---|---|
| Kart gegen Kart | `significant_collision`, kind `kart` | `impact_speed` ≥ 5 | Funkengarbe am Mittelpunkt, 7 bis 10 Funken | unter 5: keine Anfrage; ein Berührungspaar ist **eine** Episode (Gate-Schlüssel `pair`, Ruhezeit 0,12 s, Abstand 0,25 s); der Kart weit weg vom verfolgten Kart (> 60 m): nichts; Kart im Ziel: kein Kontakt |
| Wand, hart | `significant_collision`, kind `barrier` | `impact_speed` ≥ 5 | bis 12 Funken (Metall, Schiene, schwere Bande) oder bis 10 Splitter (Stein, Eis) am Kontaktpunkt, längs der Wand | kein Kontaktfeld: Ableitung aus der Geometrie; kein Wandpunkt in 2,2 m: Ort des Karts |
| Wand, Schleifen | `wall_contact`, kind `barrier` | `tangent_speed` ≥ 4 | bis 8 Funken, Abstand 0,12 s | wie oben; Gate-Schlüssel `driver` |
| Harte Landung | `land` | `impact_speed` ≥ 12 (Metall: ≥ 9) | je Hinterrad eine Garbe, zusammen 12 Funken; **Metall weiß-blau** | `airtime` < 0,08 s und < 2 m/s: Gate-Untergrenze; Kleinhüpfer unter der Schwelle: nichts |
| Überholen | – | – | **nichts** (keine Berührung, kein Ereignis) | – |
| Wiederholungen | Bullet sendet mehrfach je Bild | – | eine Garbe | Gate: `duplicate`, `cooldown` |
| Qualitätsstufe | `quality.current().sparks` | 0 bis 1,25 | Gate-Budget und Anzahl der Funken skaliert | 0: keine |
| Reduzierte Darstellung | `accessibility.reduced_flashing` | – | Intensität ×0,4, damit 4 bis 5 Funken statt 12 | – |
| Riff-Rewind-Wiedergabe | leerer Bus (`06-vfx-architecture.md` §1), also **abgeleitet** aus den aufgezeichneten Kartzuständen: Landung (senkrechtes Tempo des Bildes davor), zwei Karts mit sich berührenden Kreisen und Annäherung (Tempo **vor** der Kollisionsantwort), Wandtreffer (Kart an der Wand, verlorenes Tempo zur Wand, Tangentialtempo) | dieselben Schwellen | dieselben Garben | ein Sprung über 7 m zwischen zwei Bildern (Schnitt, Neustart des Karts) und ein stehendes Bild (dt = 0) sind kein Kontakt; nur Karts nahe dem verfolgten Kart |

## 4. Umsetzung

| Datei | Änderung |
|---|---|
| `game/core/feedback/hits.lua` (neu) | der Verbraucher des Cue-Gates aus AP-06: drei Hörer am Rennbus (je Bus einer, Schutz in `effects.bind`), Schwelle, Entfernung zum verfolgten Kart, Gate, Ort und Richtung, Anfrage an `effects.burst`. Schreibt nichts zurück (kein Ereignis, kein Kartfeld). Die Anfrage trägt jetzt auch `cool` (Glutfarbe) und für Splitter `accent`/`accent_share`; `derive` für die Wiedergabe |
| `game/core/feedback/effects.lua` (Aussehen) | `advance` zeichnet je Bild: **Funke** = Strich längs der Flugrichtung, Länge `size * clamp(base + per_speed * Tempo, base, max)`, Breite `size * width`, Tönung weißglühend (Kern = Farbe zu `core_mix` zu Weiß, mal `glow`) bis `hot_until` des Lebens, dann Farbe, dann Glut (`cooling`, quadratisch); **Splitter** = Brocken (`width`/`length` des Netzes), Drehung `quat_rotation_y(Flugrichtung) * quat_rotation_x(Phase + Drehrate * Zeit)`, Tönung je Stück `shade`, ein Teil `accent`. Je Pool-Eintrag zwei vorbereitete Vektoren (Tönung, Maßstab): **keine Tabelle je Bild** |
| `game/main/devcap.lua`, `game/main/bootstrap.script` (nur Entwicklung) | `racing.spark_load=sparks\|chips`: hält den Pool für die Kostenmessung voll (nur `effects.burst`, schreibt nichts ins Rennen; Wächter in `tests/test_vfx_sparks.py`) |
| `game/core/feedback/effects.lua` | `M.burst(state, request)`: eine Garbe aus dem **vorhandenen** Pool; ballistische Funken (Schwerkraft 14 m/s², Lebensdauer 0,22 bis 0,45 s, kürzer bei leichten Treffern), der Stab (0,54 m lang) liegt **längs seiner Flugrichtung**, ein Funken ist weg, wenn er den Boden erreicht, von dem er flog; eigener Zufallsgenerator mit festem Samen (nie die Zufallszahlen des Rennens). Ein Funken nimmt zuerst einen freien Eintrag, dann einen Drift-/Boost-Funken, dann den kürzesten Rest eines Kontaktfunkens. **Drift- und Boost-Funken überschreiben keinen lebenden Kontaktfunken mehr** (`M.spawn`): Signal vor Dekoration |
| `game/core/track/material.lua` | `wall_style` (die Cathedral nennt ihre Abschnitte `stone`, `rail`, `heavy`; sonst Metall-Bausatz) und `wall_hit` (Kontaktpunkt auf der Wandfläche aus der Geometrie, Richtung längs der Fahrbahn in Fahrtrichtung) |
| `game/content/foundation/vfx.json`, `vfx.lua` | Abschnitt `sparks`: Schwellen, Anzahl, Tempo, Lebensdauer, Schwerkraft, Größe, Farben (Wahlen, mit Anmerkung) |
| `game/main/devcap.lua` | **nur Entwicklerprotokoll** (`racing.cap_log`): je Funkenanfrage eine Zeile `CAPSPARK`, damit Bilder zum echten Zeitpunkt geschnitten werden können |
| `tests/vfx_sparks.lua`, `tests/test_vfx_sparks.py`, `tests/vfx_events.lua` (Hörerzählung angepasst) | Abschnitt 6 |
| `tools/vfx_sparks_census.lua`, `tools/vfx_surface_capture.py` (Funken-Szenarien, Zwei-Punkt-Kalibrierung), `tools/vfx_surface_bench.lua` | Abschnitt 5 und 7 |

**Beleg, dass die Kollisionen unverändert sind:** (1) die Zeilen der Antwort in `body.script` sind wörtlich dieselben (Test), die neuen Werte stehen nur in der Nutzlast; (2) die **echte Bullet-Kollisionsprobe** (`./tools/defold collision-probe`: jede Bande, jedes Hindernis, jede Rampe wird mit 24 bis 36 m/s angefahren, nichts darf durchfahren werden) lief **nach** der Änderung **PASS auf allen fünf Strecken**: Iron Chorus 391, Razorline Riot 327, Thunderforge 365, Cathedral 449 und Frostfire Run 402 Versuche (0 Durchfahrten, 0 Ausreißer). Auf Cathedral und Frostfire Run brach die Probe beim Standardlimit von 900 s ab (`FAIL: exceeded 900s`, kein Kollisionsfehler: die Zahlen oben standen schon da); mit `--timeout 2400` direkt aufgerufen lief sie in 17 und 15 Minuten durch; (3) der Smoke-Test (fünf Fahrer, drei Runden, echte Banden) und ein Zwölf-Fahrer-Rennen mit und ohne Funkenhörer sind identisch bzw. PASS.

Spawnregeln gegen „schwebende oder falsch verdeckte“ Funken: Wandfunken beginnen (ohne Kontaktdaten) **0,2 m auf der Fahrbahnseite der Wandfläche** und erben nur das Tempo **längs** der Wand (eine erste Fassung erbte das volle Tempo, die Funken flogen **in** die Bande und waren hinter ihr unsichtbar: im Engine-Bild gefunden); Garben zwischen zwei Karts beginnen **über den beiden Karosserien** (0,6 m), Landungsfunken am Boden hinter dem Rad, seitlich aus dem Kart heraus (nicht im Rumpf).

## 5. Bild- und Zahlenbelege

Vulkan auf AMD Radeon 890M, 1280×720, 60 fps `x11grab`, Seed 731, Ausrichtung über `CAPSPARK` (Wanduhr des Funkens) und Kameraschnitte (zwei Kalibrierschnitte bei langen Aufnahmen). Werkzeug: `tools/vfx_surface_capture.py capture --scenario spark_wall|spark_graze|spark_field`.

* **`sparks/spark-wall-hit.jpg`**: Iron Chorus, flacher Lauf, Kart 1 allein steuert bei 22 m/s in die Bande (HUD „OFF TRACK“, das Kart steht danach). `CAPSPARK`: `wall_scrape` (5 Funken) und `collision_wall` (12) bei 1,93 s. Die Funken beginnen an der Wandfläche, laufen **längs der Bande in Fahrtrichtung** (gelbe Striche vor dem Kart, +0,08 und +0,2 s) und sind bei +0,4 s weg.
* **`sparks/spark-wall-hit.jpg`** (neu aufgenommen mit dem überarbeiteten Aussehen), **`spark-wall-razorline.jpg`**, **`spark-wall-thunderforge.jpg`**: das Kart steuert bei 22 m/s allein in die Metallbande (Iron Chorus Knoten 362, Razorline Riot 366, Thunderforge 261). `CAPSPARK` jeweils `wall_scrape` und `collision_wall` mit echtem Kontaktpunkt. **Weißglühende Striche** laufen längs der Bande in Fahrtrichtung, kühlen zu orangefarbener Glut und sind nach etwa 0,4 s weg.
* **`sparks/spark-wall-stone-chips.jpg`**: Into the Cathedral, Steinabschnitt (Knoten 98 bis 147), Kart 1 steuert bei 22 m/s in die Bande: **braun-graue Brocken** (`debris: true`, keine Funken) fliegen längs der Bande und fallen; auf dem dunklen Stein heben sie sich ab. Die Tönung ist absichtlich dunkel gewählt: das Modellmaterial **hellt jede Tönung etwa zweifach auf** (die erste Fassung, Stein (0,70 / 0,62 / 0,50), war im Bild **weißes Aufblitzen**, kein Stein).
* **`sparks/spark-wall-ice-chips.jpg`**: Frostfire Run, Kart 1 allein in die Bande: **blaue Eisbrocken** mit einigen Reif-Weißen. Auf dem hellen Schnee bleibt der Kontrast **gering** (blau auf hellem Violett), deutlich nur am dunklen Zaun.
* **`sparks/spark-wall-opengl.jpg`**: dasselbe wie `spark-wall-hit.jpg` mit `--graphics-adapter=opengl` (Engine meldet `ADAPTER_FAMILY_OPENGL`, API 4.6): **gleiches Bild** (Strich, Glut). Welche GPU diesen Weg zeichnet, steht **nicht** im Protokoll (`NOT VERIFIED`: kein Renderer-Name), Software-Rasterung ist nicht ausgeschlossen.
* **`sparks/spark-wall-coop.jpg`**: lokales Co-op (Splitscreen, zwei Menschen), Kart 1 in der oberen Hälfte, Ausschnitt: dieselben Funken an der Bande; die untere Hälfte (Kart 2, im Ziel) zeigt keine. Der Kameraschnitt der Aufnahme ist im Splitscreen nicht zu erkennen, die Zeit ist deshalb mit der **typischen Aufnahmeverzögerung (−0,115 s)** angenommen (`ASSUMED`, im JSON vermerkt), das Bild trifft die Funken trotzdem.
* **`sparks/spark-rewind-landing.jpg`**: **Riff-Rewind-Wiedergabe in der Engine** (Razorline Riot, Einrunden-Rennen mit dem Experten-Bot, sechs echte aufgezeichnete Höhepunkte, Wiedergabe „SHORTCUT SURPRISE“ der Metall-Abkürzung): `tools/vfx_rewind_capture.py`. Das Protokoll (`CAPSPARK`) zeigt nach `REWIND_NATIVE start` genau **zwei abgeleitete Landungsgarben** bei x = 438,3 / 437,0, z = 138,1 / 138,3, im Rennen waren es **dieselben zwei** bei 438,4 / 437,1, z = 138,7 / 138,9 (Zeit 49,6 s, Kart 1, je Hinterrad 6 Funken). Im Bild stehen **helle Striche an den Hinterrädern** neben dem Kart, die Kamera schneidet danach auf die Strecke weiter.
* **Falschmeldung, in der Engine gefunden:** die erste Wiedergabe zeigte **vier** abgeleitete Garben, davon zwei „Wandschleifen“ (x = 442 / 445) **auf der Abkürzung 31 m neben der Straße**: die Ableitung hielt jedes Kart **jenseits** der Wandlinie für ein Kart an der Wand. Behoben (Berührung nur im Band ± Kartradius um die Wandfläche, Schleifen nur wenn das Tempo zur Wand weg ist), mit zwei neuen Tests; der zweite Lauf zeigt nur noch die zwei Landungen. Die Ableitung kennt die **Metall-Abkürzung nicht** (der Aufnahmezustand hat kein Routenfeld): die abgeleiteten Landungen sind **warm**, die echten waren **weiß-blau** (`metal: true`).
* **`sparks/spark-wall-graze.jpg`**: derselbe Ort, flacherer Einlauf (`spark_graze`, Anfangsquerlage 8 m, kurze Lenkung): kleine Garbe am Kartbug, das Kart wird an der Bande langsam bis zum Stillstand.
* **`sparks/spark-kart-contact.jpg`**: Razorline Riot, zwölf KI-Karts, Kamera auf Kart 7, Berührung zweier Karts bei 11,07 s (`collision_kart`, 7 Funken, Intensität 0,7): **orange Striche über den beiden Karosserien** bei +0,10 s, danach verteilt; der Reifenqualm der Karts bleibt davon getrennt.
* **`sparks/spark-hard-landing.jpg`**: Razorline Riot, Kamera auf Kart 1, harte Landung der Rampe bei 7,6 s (`landing`, je Hinterrad 6 Funken): **orange Funken seitlich der Hinterräder**, nach etwa 0,3 s weg. Die blauen stehenden Stäbe sind die bestehenden Boost- und Landungsfunken des eigenen Karts.
* **`sparks/spark-metal-landing.jpg`**: dieselbe Strecke, Landung auf der Metall-Abkürzung `catwalk_cut` bei 53,58 s (`metal: true`): **weiß-blaue Funken** hinter und neben dem Kart (+0,10 bis +0,50 s), daneben die orangen Stäbe des bestehenden Landungsfeedbacks.
* **Harmloser Kontakt, Überholen, Massenstart:** als Bild gibt es dafür nichts zu zeigen, weil nichts entsteht; belegt durch die Zählung oben (31, 25, 106, 14, 20 abgewiesene kleine Ereignisse) und den Test (3 m/s und ein Überholen: keine Anfrage).
* Grenze der Bilder: die Funken sind klein (Abschnitt 8); die Bildzeit ist über `CAPSPARK` und Kameraschnitte auf etwa 0,1 s ausgerichtet (die Landungsbilder der langen Aufnahme brauchten eine Zeitkorrektur von 0,6 s, im Bild an der HUD-Zeit abgelesen).

## 6. Testfälle

`tests/vfx_sparks.lua` (reine Lua-Logik mit nachgebauter Engine-API, gegen die **echten** Quellen: den Kontaktauflöser `race/contact.lua`, die echten Strecken, den echten Pool-Code), **PASS**, 1 587 Prüfungen:

| Fall | Prüft |
|---|---|
| Daten | jeder Funkentyp hat ein Gate-Profil; Schwellen liegen auf dem Raster des Audios (5 m/s = `medium`); Landeschwelle 12 m/s liegt über dem Audio-`heavy`; Farben im Bereich |
| Wandstil, Wandpunkt (fünf Strecken, alle Knoten im Abstand 17, beide Seiten) | der Punkt liegt **auf der Wandfläche** (Querkoordinate auf 1e-6), die Richtung ist ein Einheitsvektor in Fahrtrichtung und dreht sich mit ihr, ein Kart in der Straßenmitte hat **keinen** Wandpunkt; Cathedral: `stone` auf 24 bis 63, `rail` auf 64 bis 97, `heavy` überstimmt, sonst Metall |
| Kart gegen Kart (echter Auflöser, 40 Ticks Überlappung) | **eine** Garbe je Episode (nicht eine je Tick), am Mittelpunkt, in Gleitrichtung, in Karthöhe; Berührung mit 3 m/s: **nichts**; ein **Überholen** nebeneinander (24 gegen 22 m/s, 120 Ticks): **nichts**; ein Kart im Ziel: nichts; ein Kontakt 100 m vom verfolgten Kart: nichts, Grund `far` |
| Wand (aus der Geometrie) | harter Treffer: eine Garbe, 0,2 m auf der Straßenseite der Wandfläche, längs der Wand, **kein Tempo in die Wand**, etwas von der Wand weg; fünf Wiederholungen: eine Garbe; später ein neuer, härterer Treffer: neue, nicht kleinere Garbe; harmlose Berührung (3 m/s, Tangential 2 m/s): nichts; Schleifen ab 4 m/s: kleine Garbe, Wiederholungen gefaltet, nach der Ruhezeit ein stärkeres Schleifen; Rückfall ohne Wand in 2,2 m |
| Wand mit echtem Kontakt | Start auf der Kartseite des Kontaktpunkts, einen Radius von der Mitte, eine Handbreit heraus; auch bei einem Punkt **in** der Wand; Gegenseite: von der Wand weg; Rückwärtsschleifen: in Fahrtrichtung; kein Tempo in die Wand; harmloser echter Kontakt (3 m/s): nichts; Kart auf einer Metall-Abkürzung: weiß-blau |
| Wandmaterial | Stein (Cathedral 24 bis 63): Splitter in Steinfarbe, **keine** Funken; Schiene, schwer, Metall: warme Funken; Frostfire Run: Eissplitter, auch auf einer Metall-Abkürzung bleiben es Eissplitter; Splitter sind weniger, langsamer, schwerer und kleiner als Funken, im Pool mit eigener Schwerkraft, Lebensdauer, Größe und Farbe |
| Landung | 13 m/s: je Hinterrad eine Garbe hinter der Mitte, am Rad, am Boden, warme Farbe, zusammen höchstens 12; 10 m/s ohne Metall: nichts; Kleinhüpfer und weiche Landung: nichts; Metall mit 10 m/s: Funken, weiß-blau; Metall mit 5 m/s: nichts; zwei gleichzeitige `land`: eine Landung |
| Qualität, reduzierte Darstellung | volle Garbe bei einem harten Treffer; Stufe ohne Funken: keine; reduzierte Blitze: ≤ 5 Funken |
| Pool | eine Garbe legt **kein neues Objekt** an; zehn Funken für eine Garbe von zehn; kurze Lebensdauer; freie Einträge zuerst; voller Pool bleibt bei 18; Funken bewegen sich, **liegen längs der Flugrichtung**, nie unter dem Boden, nach einer Sekunde alle weg und unter die Welt geparkt; Drift-Funken unverändert (steigend, aufrecht); **Drift-Funken überschreiben keinen Kontaktfunken**, ein Pool voller Kontaktfunken bleibt ihrer; deterministisch; Qualität 0,5 halbiert die Garbe |
| Pause, Neustart, Wiedergabe-Bus | Pause hält die Funken an; Neustart leert alle Funken, die erste Garbe des neuen Rennens funkt sofort (kein Rest des Abstands); Wiedergabe-Bus: ein Hörersatz je Bus |
| **Wiedergabe: abgeleitete Kontakte** | harte Landung (13 m/s): je Hinterrad eine Garbe; weiche (4 m/s): nichts; Schnitt und stehendes Bild: nichts; Wandtreffer (Tempo zur Wand in einem Bild verloren): Garbe an der Wand; ein Kart, das eine Körperbreite an der Wand entlangfährt: nichts; zwei Karts mit 9 m/s Annäherung: **eine** Garbe für die ganze Berührung, mit gleichem Tempo nebeneinander: nichts; Kontakt 100 m vom verfolgten Kart: nichts; durch `effects.bind`/`effects.step` bis in den Pool; ein Schnitt (`bind`) vergisst das Bild davor |
| **Wiedergabe gegen Live** | dasselbe Zwölf-Fahrer-Rennen (60 s, Seed 731) live und aus den aufgezeichneten Zuständen abgeleitet: **gleiche Zahl harter Landungen (6 : 6)** und Kart-Kontakte (1 : 1) |
| **Aussehen** | Funke: weißglühend zu Beginn (Grün-/Blaukanal über der Farbe), am Ende der heißen Phase seine Farbe, am Ende Glut (dunkles Orange), danach nur noch dunkler; ein schnellerer Funke ist ein **längerer** Strich, nie länger als `stretch.max`; Splitter: flach (breiter als lang), taumelt genau mit seiner Drehrate (`tumble`), eigene Tönung im Bereich `shade`, `accent_share` 1: alle in der Zweitfarbe, 0: keiner; die Anfrage trägt die Glutfarbe (warm/Metall), Splitter kühlen nicht |
| **Wand ohne Straßenrand, mehr als zwei Karts** | Kontakt 2,4 m neben dem Kart ohne Straßenwand: Start auf der Kontaktseite; ohne Kontaktdaten der Ort des Karts wie bisher; Pile-up von vier Karts durch den echten Auflöser: genau drei Garben (je Paar eine), höchstens 18 lebende, kein neues Objekt |
| **Wiedergabe: Falschmeldungen** | ein Kart 22 m **jenseits** der Wandlinie (Abkürzung): kein Wandkontakt; ein Kart, das das Wandband mit 15 m/s **quert** (Abkürzungseinfahrt): kein Schleifen (beide Fälle in der Engine als Falschmeldung gefunden) |
| **Entkopplung** | dasselbe 14-s-Rennen mit zwölf Karts (Seed 731) mit und ohne die Funkenhörer: **die Summe der Kartzustände ist identisch**, die Kontaktdaten sind dieselben |

`tests/test_vfx_sparks.py` (8): die drei gehörten Ereignisse haben je eine Sendestelle; jeder Typ hat Profil und Schwelle; **nur `effects.new` erzeugt Objekte** (ein `factory.create`, Pool 18) und `hits.lua` keines; kein `math.random` in `hits`, `effects`, `gate`, `material`; **kein Spielmodul der Simulation** (kart, race, ai, pit, weather, rewind, track) bindet `core.feedback` ein; die Wandregel steht wörtlich in den Streckenbauern.
Dazu `tests/vfx_events.lua` (Hörerzählung: `land` 2, `significant_collision` und `wall_contact` je 1 je Bus, auch nach mehrfachem Binden), `tests/track_material.lua`, `tests/test_validate_suite.py` (118 Lua-Module).

## 7. Skalierung mit zwölf Fahrern, Kosten

* **Massenstart:** in den ersten 10 s eines zwölfköpfigen Starts sind es 7 Funkenanfragen (Razorline Riot, Rampe nahe dem Start).
* **Pool:** nie mehr als 18 lebende Funken, auch wenn mehrere Garben zusammenfallen (Spitzenwert in der Zählung: 18 = der Pool voll, danach nimmt eine neue Garbe die ältesten). **Kein zusätzliches Objekt.**
* **CPU** (`tools/vfx_surface_bench.lua`, Lua 5.4 des Testläufers, **nicht** LuaJIT: Obergrenze): zwölf harmlose Berührungsereignisse je Bild (alle unter jeder Schwelle) **9 µs**; eine Garbe aus zwölf Funken **36 µs** (einmal je Treffer); die Bewegung eines vollen Pools **44 µs je Bild** (18 Funken mit Position, Drehung und Maßstab; in der Engine kommen die `go.*`-Aufrufe dazu, nicht gemessen). Zusammen im ungünstigsten Fall unter 0,5 % des 60-Hz-Budgets.
* **Bildrate in der Engine:** Aufnahmen à 90 s (Landungen) und à 12 s (Wand) mit zwölf Karts, 1280×720, Vulkan auf der Radeon 890M: **5 400 von 5 400 (bzw. 720 von 720) Bildern einzigartig, 0 Duplikate, größte Lücke 16,67 ms** (`dev_lib.media.verify`). Das zeigt, dass es in diesen Rennen keinen Einbruch unter 60 fps gab, **nicht** wie viel Luft darüber bleibt. **GPU-Zeit (gemessen):** `tools/vfx_spark_cost.py`, dasselbe Rennen (Iron Chorus, Seed 731, KI fährt, zwölf Karts, Vulkan, Radeon 890M, kein Bildratenlimit im verschachtelten Fenster), je Variante drei Läufe zu 45 s nach 12 s Einlauf, abwechselnd; GPU-Zeit aus der amdgpu-DRM-Statistik **des Engine-Prozesses** (`drm-engine-gfx`), Bildzeiten aus dem Spiel (`RR_PERF`). Variante `sparks`/`chips` hält den Pool **dauernd voll** (6 Funken oder Splitter alle 0,1 s am Kart, `racing.spark_load`; im Bild belegt: `sparks/spark-cost-load.jpg`), das ist deutlich mehr als jedes echte Rennen (1 bis 17 Garben in 100 s).

| Variante | GPU ms/Bild (Läufe) | Bildzeit p50 ms | Bildzeit p99 ms | CPU Hauptfaden (Kerne) |
|---|---|---|---|---|
| ohne Funken | 2,956 / 2,819 / 2,846 (Median 2,846) | 9,54 / 10,11 / 10,31 | 17,4 / 19,1 / 18,4 | 0,960 / 0,966 / 0,967 |
| Pool voll Funken | 2,692 / 2,855 (Median 2,774) | 10,78 / 10,32 | 19,4 / 19,8 | 0,967 / 0,964 |
| Pool voll Splitter | 2,820 / 2,746 / 2,764 (Median 2,764) | 10,08 / 11,06 / 9,75 | 19,3 / 19,6 / 19,8 | 0,965 / 0,967 / 0,962 |

**Ergebnis: kein messbarer Unterschied.** Die Läufe **ohne** Funken schwanken um 0,14 ms GPU und 0,8 ms Bildzeit, die Unterschiede zwischen den Varianten (−0,07 und −0,08 ms GPU) liegen darin; die Bildzeit-p99 ist mit Pool eher 1 ms höher (19,3 bis 19,8 gegen 17,4 bis 19,1), das ist mit drei Läufen **nicht** von Rauschen zu trennen. Der Pool zeichnet höchstens 18 kleine Modelle, das Ergebnis ist plausibel, mehr sagt die Messung nicht. Ein vierter Lauf der Variante `sparks` lief mit **1 fps** (Bildschirmsperre des Desktops drosselt das verschachtelte Fenster, bekannt) und ist **verworfen** (Rohdaten in `sparks/spark-cost.json`). Die GPU-Zeit ist ein Wert dieser Radeon 890M im verschachtelten Fenster, **nicht** auf andere Hardware übertragbar.

## 8. Grenzen, Integrationsbedarf, Übergabe

* **Kontaktpunkt der Bande:** Bullet meldet ihn **in der Dicke der Wand** (gemessen: 0,25 m hinter der Wandfläche), nicht an der Kartfläche; der Startpunkt wird deshalb auf die Kartseite begrenzt. Eine genaue Wandfläche je Position gibt Bullet nicht her.
* **Größe:** die Funken sind Striche von bis zu 2,5 m Länge bei schneller Flugbahn (`sparks.look.stretch`), 0,2 bis 0,45 s lang; aus einigem Abstand bleibt es ein Aufblitzen, keine Wolke. Das ist Absicht (nichts verdeckt Gegner, Kerb oder Warnsignale); größer oder mehr über `sparks.size`, `look.stretch`, `max_count`.
* **Wandmaterial auf Frostfire Run, entschieden:** die Daten nennen dort denselben „metal-barrier“-Bausatz wie auf den anderen Strecken, das Modell (`ff-barrier-a/b.glb`) besteht aber aus Schneeblöcken (Scheitelfarben: Schneeweiß, Eisblau, Braun, dunkles Blaugrau, orange Tafeln), im Bild stehen Schneeblöcke und Holzzäune, kein Stahl. Die Bande dort ist **Eis/Schnee**: sie wirft **Eissplitter** (blau, (0,30 / 0,62 / 1,0)), keine Funken (`vfx.json sparks.walls.tracks`). Das ist eine Entwurfsentscheidung nach dem Modell, kein Messwert; sie lässt sich in einer Zeile ändern.
* **Splitter, Grenzen:** auf **Frostfire Run** ist der Kontrast gering (blaue Brocken auf hellem Schnee, deutlich nur vor dem Zaun); die **Farben sind Entwurfswerte**, das Modell **hellt jede Tönung etwa zweifach auf** (die Stein-Tönung musste deshalb auf (0,24 / 0,21 / 0,18) gesenkt werden, um im Bild Stein zu sein). Holz (Zaun auf Frostfire Run) hat keinen eigenen Splitter.
* **Wände ohne Straßenrand (Box, Abkürzung, Rampenwange):** der **echte Kontaktpunkt** gilt überall, wo `body.script` einen sendet (Test `4b`: ein Kontakt 2,4 m neben dem Kart, ohne Straßenwand in 2,2 m, beginnt auf der Kontaktseite des Karts); das **Material** ist das der Streckenzeile des Knotens (Stil der Zone oder der Strecke), also auf Frostfire Run auch dort Eis, auf der Cathedral je nach Zone. **In der Engine nicht aufgenommen** (`NOT TESTED`: kein Szenario fährt gegen eine Boxen- oder Routenwand).
* **Kontakt mit mehr als zwei Karts:** getestet im Pile-up von **vier** Karts durch den echten Kontaktlöser (Test `4c`: je Paar eine Garbe, genau drei Garben, Pool 18 von 18, **kein neues Objekt**); in der Engine mit zwölf KI-Karts zeigt `spark_field` Kontakte im Feld (Abschnitt 5). Ein gezieltes Vier-Kart-Bild gibt es **nicht**.
* **Riff-Rewind-Wiedergabe:** die abgeleiteten Funken laufen in der Engine (Abschnitt 5, `tools/vfx_rewind_capture.py`); **abgeleitete Landungen sind nie weiß-blau** (kein Routenfeld im Aufnahmezustand), und in der einen aufgenommenen Wiedergabe kam **kein abgeleiteter Wand- oder Kart-Kontakt** vor (Landung: ja; der eine echte Wandtreffer des Karts 1 lag bei 82,33 s, der letzte Ausschnitt beginnt bei etwa 84 s). Wand- und Kart-Ableitung sind in der Engine **`NOT TESTED`**, durch die Tests gegen aufgezeichnete Zustände und den Vergleich mit den echten Ereignissen belegt.
* **`NOT TESTED`:** welche GPU den OpenGL-Weg zeichnet (Abschnitt 5), Split-Screen mit einem Kontakt der zweiten Person (nur Kart 1 aufgenommen), Frostfire Run bei Schneefall (die Aufnahmen sind trocken).
* Die bestehenden Landungsfunken (sechs aufrechte Stäbe, `effects.lua`) bleiben als „Rückmeldung“ des eigenen Karts erhalten; die harten Landungen bekommen **zusätzlich** die Kontaktfunken.
* Übergabe: AP-10 (Sprung, Flug, Landung) nutzt dieselben `land`-Daten; die Schwelle 12 m/s ist dort die Grenze für „Aufsetzer“.

## 9. Dateien und Befehle

```
python3 tools/validation/run_lua.py tests/vfx_sparks.lua           # (mit dem Prelude des Suite-Läufers; ./tools/validate führt es)
python3 tools/validation/run_lua.py tools/vfx_sparks_census.lua 100 razorline_riot
python3 tools/validation/run_lua.py tools/vfx_surface_bench.lua HEAD
tools/vfx_surface_capture.py capture --scenario spark_wall|spark_razor|spark_forge|spark_stone|spark_ice|spark_coop|spark_graze|spark_field --label new --out DIR [--kart N] [--backend vulkan|opengl] [--latency S]
tools/vfx_rewind_capture.py run --track razorline_riot --out DIR [--backend vulkan|opengl]     # Riff Rewind playback in the real engine: live vs derived sparks, filmed
tools/vfx_spark_cost.py run --out DIR [--repeats 3] [--seconds 45]                             # GPU/CPU/frame time with the pool kept full (racing.spark_load)
```


# Sprung, Flug und Landung (AP-10)

## 1. Ergebnis in Kürze

* **Es gibt zwei Sprungereignisse und ein Landeereignis, alle echt:** `jump` (nur Rampen, `game/main/runtime.lua`), `land` (jedes Wiederaufsetzen, `game/core/kart/controller.lua`) und `jump_landing` (Landezone, `game/core/track/landings.lua`). Das Ereignis `jump` der Kartsteuerung selbst wird **nie** gesendet (die Sprungtaste ist im Spiel immer falsch, `vfx.json` Anmerkung zu `jump_takeoff`).
* **Die geplanten „zwei Sprünge je Strecke“ gibt es so nicht:** die Strecken haben **16 Rampen**, aber nur **zehn Sprungstellen**: Iron Chorus **eine** (zwei Spuren), Razorline Riot zwei, Into the Cathedral drei, Thunderforge zwei, Frostfire Run zwei (Abschnitt 2). Nichts wurde dazugedichtet.
* **Neu (Landung, vorher gab es auf trockenem Asphalt gar keinen Bodenkontakt):** ein **Staubpuff aus den vier Rädern**, in der Farbe des Reifenqualms auf hartem Boden (Asphalt, Boxengasse, Abkürzung, Kerb), in der Staubfarbe der Strecke auf dem Boden neben der Straße (auf dem Schulterdeck leichter), **keiner** auf einer Metall-Abkürzung (dort sind die Funken aus AP-09 der Kontakt) und **keiner** auf nasser oder verschneiter Straße (dort ist die Gischt aus AP-08 der Kontakt). Die Stärke folgt dem **senkrechten Aufprall** (`impact_speed`): 3 m/s nichts, bis 15 m/s linear zum vollen Wert; die normale Spur (9 bis 12 m/s) bekommt weniger als die Risiko-Spur (12,5 bis 16 m/s).
* **Neu (Absprung):** ein kurzer **Tritt** aus den Rädern an der Rampenkante (0,2 s nach dem Verlassen des Bodens), Stärke aus dem Tempo (24 bis 25 m/s an allen Rampen).
* **Flug: nichts.** Ein Kart in der Luft wirft nichts; die Puff-Hüllkurve wird nach dem Absprung-Halt in 0,1 s abgeschnitten (`tyres.PUFF_AIR_OFF`), sonst bliebe sie hängen. Die Landefunken (AP-09) und die stehenden Funken des eigenen Karts (Rückmeldung, `effects.lua`) bleiben **unverändert**.
* **Flugbahn und Zeiten unverändert, in der echten Engine belegt:** in sechs kontrollierten Sprüngen (fünf Strecken) und einem 90-s-Rennen mit zwölf Karts (48 Ereignisse) sind Zeitpunkt, Flugzeit, Aufprallgeschwindigkeit und Rampe von `jump` und `land` **vorher und nachher Wert für Wert gleich** (Abschnitt 5).
* **Kein neues Modellobjekt, kein neues Asset, kein neues Material, `game.project` unberührt:** der Puff ist **dasselbe GPU-Qualmfeld** (`wx_smoke`, 1 920 Vierecke) wie der Reifenqualm; geändert wurden nur der Zustand der Reifen (eigene Hüllkurven), ein Zeilenpaar im Renderer-Hook und ein neuer Verbraucher des Cue-Gates.
* **Der Ton hört den Puff nicht:** das Reifenquietschen liest `smoke_front`/`smoke_rear` (`game/core/audio/tyres.lua`); der Puff hat **eigene** Hüllkurven (`puff_front`, `puff_rear`, `puff_dust`), ein Quelltext-Wächter prüft, dass nichts unter `game/core/audio` das Wort kennt.

## 2. Ist-Befund: Ereignisse, Sprungstellen je Strecke, bestehende Wirkung

### Ereignisse

| Ereignis | Nutzlast | Gesendet von | Gehört von (vor AP-10) |
|---|---|---|---|
| `jump` | `{driver_id, ramp_id}` | `game/main/runtime.lua`: ein Kart am Ende einer Rampe (Vorwärtsstück ± 1 m um die halbe Länge, Höhe über 45 % der Rampe), schneller als 5 m/s, dann `vy = ramp.impulse` | Ton (`feedback.lua`), Wertung (`scoring/events.lua`, nur mit `ramp_id`), Telemetrie, Probe-Werkzeuge |
| `land` | `{driver_id, airtime, impact_speed, ramp_id}` | `game/core/kart/controller.lua`, bei **jedem** Wiederaufsetzen; `impact_speed` = senkrechtes Tempo (`-vy`), `ramp_id` = die Rampe des Absprungs (oder `nil`) | Ton, Wertung, Schaden (`pit/damage.lua`), Groove, Telemetrie, Riff Rewind (`detect.lua`), die stehenden Funken des Karts (`effects.lua`), die Landefunken (AP-09) |
| `jump_landing` | `{driver_id, ramp_id, zone_id, quality}` | `game/core/track/landings.lua`: `land` einer Rampe **innerhalb** einer Landezone; `quality` `perfect` (Risiko-Spur, `boost_strength` 8 bis 9) oder `clean` | Groove, Wertung, Riff Rewind, Telemetrie |

Der Absprung trägt **keine** Position, keine Rampenhöhe und kein Material; als „Kontaktinformation“ gibt es das Kart (Position, Geschwindigkeit, Tempo) und das Material unter ihm (`session.tyres[i].material`, AP-08). Das reicht für einen Tritt aus den Rädern, nicht für einen Ort an der Rampenkante: der Ort ist der des Karts beim Verlassen des Bodens.

### Die Sprungstellen (aus den Streckendaten, `tools/vfx_jump_census.lua`)

| Strecke | Rampe | Ort (x / z, m) | Impuls | Spur (Versatz) | Landezone | Anmerkung |
|---|---|---|---|---|---|---|
| Iron Chorus | `speaker_normal` / `speaker_risk` | 134 / −24 | 8,0 / 10,8 | −5,0 / +6,5 | `clean` / `perfect` | **eine** Sprungstelle, zwei Spuren |
| Razorline Riot | `kicker_normal` / `kicker_risk` | 0 / 119 | 7,0 / 9,5 | −5,0 / +4,9 | `clean` / `perfect` | Start-/Zielgerade |
| | `cut_kicker` | 442 / 171 | 9,0 | Mitte | keine | auf der Abkürzung (Metall-Abkürzung `catwalk_cut`) |
| Into the Cathedral | `gap_normal` / `gap_risk` | 317 / 317 | 7,8 / 10,8 | −5,0 / +5,5 | `clean` / `perfect` | |
| | `bell_normal` / `bell_risk` | 324 / 73 | 8,0 / 11,2 | +5,0 / −5,5 | `clean` / `perfect` | |
| | `gallery_kicker` | 214 / 239 | 9,2 | Mitte | keine | Abkürzung |
| Thunderforge | `hammer_normal` / `hammer_risk` | −297 / −233 | 8,2 / 11,6 | −5,5 / +6,0 | `clean` / `perfect` | |
| | `bridge_kicker` | −282 / 220 | 9,2 | Mitte | keine | Abkürzung |
| Frostfire Run | `valhalla_normal` / `valhalla_risk` | −10 / −536 | 7,0 / 9,6 | −5,5 / +6,0 | `clean` / `perfect` | |
| | `leap_kicker` | 377 / −328 | 10,5 | Mitte | keine | Abkürzung |

### Gemessen: was in einem Rennen passiert

Zwölf KI-Karts, 200 s, Seed 731, Stufe `headliner`, analytischer Rennaufbau (`tools/vfx_jump_census.lua`; die Karts fahren mit etwa 24 bis 25 m/s auf die Rampe). Die Engine bestätigt die Zahlen für Razorline Riot im 90-s-Rennen (Spalte rechts: **echter Bullet-Boden**).

| Rampe | Sprünge (Karts) | Flugzeit s | Aufprall m/s (senkrecht) | Boden | Landezone | Engine (Razorline, 90 s) |
|---|---|---|---|---|---|---|
| Iron Chorus `speaker_normal` | 18 (12) | 1,17 | 10,9 | Asphalt | `clean` 18 | |
| `speaker_risk` | 6 (6) | 1,57 | 14,6 | Asphalt | `perfect` 6 | |
| Razorline `kicker_normal` | 25 (11) | 0,98 bis 1,00 | 8,9 bis 9,2 | Asphalt | `clean` 24 | 11 Landungen, 8,92 bis 9,19 m/s |
| `kicker_risk` | 11 (6) | 1,37 | 12,6 bis 12,9 | Asphalt | `perfect` 11 | 8 Landungen, 12,62 bis 12,89 m/s |
| `cut_kicker` | 13 (10) | 1,20 | 10,4 | Abkürzung | keine | 5 Landungen, 10,42 m/s; 3 davon im Nahbereich mit Metall-Material |
| Cathedral `gap_normal` | 16 (11) | 1,12 bis 1,13 | 10,3 bis 10,5 | Asphalt | `clean` 16 | |
| `gap_risk` | 8 (7) | 1,57 | 14,6 bis 14,8 | Asphalt | `perfect` 5 | |
| `bell_normal` | 20 (12) | 1,15 bis 1,17 | 10,6 bis 10,9 | Asphalt | `clean` 20 | |
| `bell_risk` | 1 (1) | 1,65 | 15,5 | Asphalt | `perfect` 1 | |
| `gallery_kicker` | 12 (7) | 1,23 | 10,8 | Abkürzung | keine | |
| Thunderforge `hammer_normal` | 16 (11) | 1,18 bis 1,20 | 10,9 bis 11,2 | Asphalt | `clean` 16 | |
| `hammer_risk` | 8 (7) | 1,68 bis 1,70 | 15,7 bis 15,9 | Asphalt | `perfect` 7 | |
| `bridge_kicker` | 9 (8) | 1,23 bis 1,25 | 10,8 bis 11,0 | Abkürzung | keine | |
| Frostfire `valhalla_normal` | 18 (12) | 1,07 bis 1,18 | 10,3 bis 12,2 | Asphalt | `clean` 17 | |
| `valhalla_risk` | 3 (3) | 1,52 bis 1,58 | 15,0 bis 16,0 | Asphalt | `perfect` 3 | |
| `leap_kicker` | 13 (10) | 1,45 | 13,0 | Abkürzung | keine | |

**Zwei Sorten Landung:** die normale Spur kommt mit **9 bis 12 m/s** auf, die Risiko-Spur mit **12,5 bis 16 m/s**; der Abstand ist so groß, dass `impact_speed` ein **belastbares** Signal für „leicht“ und „stark“ ist (Abschnitt 4). Alle Rampenlandungen sind für den Ton „heavy“ (ab 7 m/s) und über der Funkenschwelle der AP-09 nur die Risiko-Landungen (ab 12 m/s). Landungen **ohne** Rampe (Bodenwellen): im Census 5 auf Frostfire Run mit 0,02 s Flug und 0,54 m/s, in den Engine-Läufen **keine** (alle 24 `land` der Razorline-Läufe sind Rampenlandungen); das Gate hat dafür die Untergrenze `airtime` 0,08 s / `impact_speed` 2 m/s.

### Was es vorher gab

* **Wetter:** nass und Schnee werfen bei der Landung die Gischt-Wolke (AP-08).
* **Funken:** Landungen ab 12 m/s (Metall-Abkürzung ab 9 m/s) werfen je Hinterrad eine Garbe (AP-09).
* **Rückmeldung des eigenen Karts:** sechs stehende Funken in der Farbe der Driftstufe bei **jedem** `land` des Menschen (`effects.lua`, unverändert).
* **Trockener Asphalt, Boden neben der Straße, Absprung:** nichts. Die Landung auf der normalen Spur (9 bis 11 m/s, unter der Funkenschwelle) hatte nur die sechs stehenden Funken, aber **keinen Bodenkontakt**.

## 3. Auslöser, Rückfälle, Material

| Ereignis | Quelle | Schwelle | Wirkung | Rückfall / nichts |
|---|---|---|---|---|
| Absprung | `jump` | Tempo ≥ 8 m/s (`vfx.json jumps.takeoff.speed_from`) | Tritt aus den vier Rädern, Stärke `0,6 · (0,7 + 0,3 · Tempoanteil)`, die Räder werfen 0,2 s weiter (Halt) | langsamer: `slow`; weiter als 80 m vom verfolgten Kart: `far`; Wiederholung in 0,5 s: `cooldown`; ohne Reifenzustand: `no_tyres` |
| Landung | `land` | `impact_speed` ≥ 3 m/s und über der Gate-Untergrenze | Puff aus allen vier Rädern, Stärke `1,0 · Klasse · (0,55 + 0,45 · Aufprallanteil)` mit Aufprallanteil = (v − 3) / 12, Klasse 0,4 / 0,7 / 1,0 (Audio-Raster 0 / 4 / 7 m/s) | Bodenwelle (`airtime` < 0,08 s und < 2 m/s): `below_floor`; Pause von 0,3 s je Kart; Qualitätsstufe 0: `lod_off`; „reduzierte Bewegung“: Stärke × 0,6 |
| Riff-Rewind-Wiedergabe | leerer Bus, also **abgeleitet** (`hits.derive`) | Absprung: der Boden wird nach oben verlassen (> 1,5 m/s); Landung: wie AP-09 | dieselben zwei Handler | eine Kuppe ohne Steigen und ein Schnitt sind kein Absprung |

Material (`vfx.json jumps.contact`, Quelle `game/core/track/material.lua`):

| Material | Puff | Anmerkung |
|---|---|---|
| `asphalt`, `pit`, `route`, `kerb` | grauer Reifenqualm | die Wolke des Reifenqualms, Rad für Rad |
| `ground` | Staub in der Bodenfarbe der Strecke (`dust_color`) | ganze Stärke |
| `deck` | derselbe Staub, **45 %** (`dust.share`) | Schulterdeck erhöhter Läufe |
| `metal` | **nichts** | Metall-Abkürzung: der Kontakt sind die Funken (AP-09) |
| nasse oder verschneite Straße (`tyres.dry` < 0,5) | **nichts** | die Gischt (AP-08) ist der Kontakt |

## 4. Umsetzung

| Datei | Änderung |
|---|---|
| `game/core/feedback/jumps.lua` (neu) | der zweite Verbraucher des Cue-Gates (nach `hits.lua`): zwei Hörer (`jump`, `land`) am Rennbus, ein Gate je Bus, Schwellen, Entfernung zum verfolgten Kart (`hits.near`), Anfrage `tyres.puff`. Schreibt **nur** in den kosmetischen Reifenzustand (`session.tyres`), kein Ereignis, kein Kartfeld, kein Rennzustand. `attach` hängt die zwei Handler an die Ableitung der Wiedergabe |
| `game/core/racers/tyres.lua` | `M.puff(t, Menge, in_der_Luft)` und eigene Hüllkurven `puff_front`, `puff_rear`, `puff_dust` (**nicht** `smoke_*`: der Ton), Zerfall 3/s am Boden, **30/s in der Luft** (nach dem Halt), die Trails nehmen das Größere von Qualm und Puff; `reset` und ein Sprung des Karts (> 7 m) löschen sie |
| `game/render/tyre_smoke.lua` | die Räder **werfen auch in der Luft** weiter, solange `puff_hold` läuft (0,2 s nach dem Absprung); die Quelle am Rad nimmt das Größere von Qualm und Puff |
| `game/core/feedback/hits.lua` | `M.near` (herausgeführt), `M.on_derived` und die Absprung-Erkennung der Ableitung; die Landung ruft jetzt auch die Handler der Wiedergabe |
| `game/core/feedback/effects.lua` | bindet `jumps` wie `hits` (ein Hörersatz je Bus, `reset` bei jedem Binden) |
| `game/content/foundation/vfx.json`, `vfx.lua` | Abschnitt `jumps`: Schwellen, Stärken, Haltezeit, Materialtabelle, Reichweite (Wahlen, mit Anmerkung) |
| `game/main/devcap.lua` | **nur Entwicklerprotokoll** (`racing.cap_log`): je Puff eine Zeile `CAPJUMP` |
| `tests/vfx_jumps.lua` (neu), `tests/test_vfx_jumps.py` (neu), angepasst `tests/vfx_sparks.lua`, `tests/vfx_events.lua` (Hörerzählung: `land` 3, `jump` 1), `tools/validation/lua_modules.py`, `tests/test_validate_suite.py` (119 Module) | Abschnitt 6 |
| `tools/vfx_jump_census.lua` (neu), `tools/vfx_surface_capture.py` (Szenarien `jump_*`), `tools/vfx_surface_bench.lua`, `tools/vfx_rewind_capture.py` | Abschnitt 5 und 7 |

**Warum ein Puff im Qualmfeld und kein neues Teilchensystem:** das Qualmfeld (`wx_smoke`) trägt schon Material (Qualm oder Staub je Rad), Farbe, Ausblendung nach Entfernung und Kameraansicht und kostet je Bild gleich viel, ob er raucht oder nicht (jedes Rad besitzt seine Vierecke dauerhaft; ob eines „existiert“, entscheidet der Wert im Verlauf). Ein Funkenpool aus undurchsichtigen Modellen kann keinen weichen Puff zeichnen, ein neues `.particlefx` wäre ein neues Objekt (Modell-/Komponenten-Kapazität ist die engste Stelle). **Der Ton:** das Quietschen liest `smoke_front`/`smoke_rear`; deshalb eigene Hüllkurven.

**Gefunden beim Bauen (jeder Punkt im Test):** (1) eine erste Fassung schrieb den Puff in `smoke_front`/`smoke_rear` und hätte bei jeder Landung **quietschen** lassen; (2) die Räder werfen nur am Boden, ein Absprung-Tritt braucht deshalb den Halt; (3) ein Puff, der in der Luft weiter langsam zerfällt, würde **ein Stück Spur** hinter dem fliegenden Kart ziehen (der Verlauf erzeugt neue Stücke aus dem Wert „jetzt“): nach dem Halt wird er mit 30/s abgeschnitten.

## 5. Bild- und Zahlenbelege

Vulkan auf AMD Radeon 890M, 1280×720, 60 fps `x11grab`, Seed 731, kontrollierter Start vor der Rampe (`racing.review_node`, `review_lane`, 22 m/s, nur Gas), Ausrichtung über die Ereignis-Zeilen `CAPEV jump|land` und die HUD-Uhr. Werkzeug: `tools/vfx_surface_capture.py capture --scenario jump_razor_normal|jump_razor_risk|jump_iron|jump_ice|jump_cath|jump_forge|jump_field`.

* **Flugbahn und Zeiten, Wert für Wert** (jeweils der Lauf vor AP-10 gegen den Lauf mit AP-10, **dieselbe Engine, derselbe Seed**): `jump` und `land` nach Fahrer, Rennzeit, Flugzeit, Aufprallgeschwindigkeit und Rampe: Razorline normal (Landung bei 3,27 s, 1,000 s, 9,187 m/s), Razorline Risiko (3,67 s, 1,367 s, 12,622 m/s), Iron Chorus (3,58 s, 1,167 s, 10,884 m/s), Frostfire (2,47 s, 1,100 s, 10,805 m/s), Cathedral (3,45 s, 1,133 s, 10,545 m/s), Thunderforge (2,97 s, 1,200 s, 11,224 m/s) und das **90-s-Rennen mit zwölf Karts** auf Razorline Riot (**48 Ereignisse, alle identisch**): kein Wert weicht ab.
* **`sparks/jump-razorline-normal.jpg`**: Razorline Riot, normale Spur, Landung bei 3,27 s (Flug 1,00 s, 9,2 m/s; Puff-Stärke 0,78): bei +0,10 s und +0,25 s **graue Wolken aus den Rädern**, nach +0,5 s weg; vorher an derselben Stelle nur die sechs stehenden Funken.
* **`sparks/jump-razorline-takeoff.jpg`**: derselbe Sprung, Absprung bei 2,27 s (Stärke 0,59): bei +0,00 und +0,10 s **graue Puffs an der Rampenkante** hinter dem Kart; bei +0,25 und +0,50 s **nichts in der Luft** und keine Spur.
* **`sparks/jump-razorline-risk.jpg`**: Risiko-Spur (12,6 m/s, Stärke 0,91): der Puff steht neben den Landefunken (AP-09), den stehenden Boost-Funken und der blauen Landezone und ist dort **leise**; das ist die vollste Landung des Spiels, der Puff ist ihr schwächster Teil.
* **`sparks/jump-ice.jpg`, `jump-cathedral.jpg`, `jump-thunderforge.jpg`, `jump-iron.jpg`**: vorher / nachher je Strecke bei +0,10 und +0,25 s: hellgrauer Puff auf Frostfire Run, Staubwolke auf der Cathedral, Puff im Regen auf Thunderforge, Puff auf Iron Chorus.
* **`sparks/jump-field.jpg`**: das 90-s-Rennen mit zwölf Karts, Kamera auf dem Spielerkart: dieselben Landefunken und Puffs im vollen Feld, kein Gegner und kein Warnsignal wird verdeckt (der Puff liegt am Boden hinter den Rädern). Im Lauf: **20 Puff-Anfragen** für 48 Ereignisse (7 Absprünge und 7 Landungen auf Asphalt, je 3 auf der Metall-Abkürzung: dort entsteht **kein** Puff, die Anfrage wird im Reifenzustand zu nichts); die übrigen waren weiter als 80 m vom Spielerkart.
* **Riff-Rewind-Wiedergabe in der Engine** (`tools/vfx_rewind_capture.py`, Razorline Riot, Einrunden-Rennen mit dem Experten-Bot, sechs echte aufgezeichnete Höhepunkte, Wiedergabe „SHORTCUT SURPRISE“ der Metall-Abkürzung): im Rennen fragte Kart 1 **einen Absprung-Tritt (Stärke 0,59) und eine Landung (0,83)** an, beide auf **Metall** (dort entsteht kein Puff). Die Wiedergabe leitete aus den aufgezeichneten Zuständen **denselben Absprung und dieselbe Landung** ab (Stärke 0,59 und 1,0; `sparks/` hat dafür kein Bild: die Kamera der Wiedergabe steht weit, ein Puff ist darin **nicht zu erkennen**, belegt ist die Anfrage im Protokoll `CAPJUMP`). Zwei Abweichungen von live: **(1)** die Wiedergabe kennt die Abkürzung nicht (kein Routenfeld im Aufnahmezustand), das Material ist dort „Asphalt“: sie fragt einen Puff an, wo live keiner entstand; **(2)** die abgeleitete Landestärke (1,0) liegt über der echten (0,83), weil das senkrechte Tempo aus den 20-Hz-Zuständen geschätzt wird. Beides sind Feinheiten einer Wiedergabe, kein Fehler im Rennen.

## 6. Testfälle

`tests/vfx_jumps.lua` (reine Lua-Logik, gegen die **echten** Quellen: die echten Strecken, den echten Rennablauf mit seinen Rampen), **PASS**, 276 Prüfungen; `tests/test_vfx_jumps.py` (6): Quelltext-Wächter.

| Fall | Prüft |
|---|---|
| Daten | jede Materialklasse hat eine Puff-Art; Metall: nichts; Profile `jump_takeoff` / `landing` im Gate; Aufprallbereich deckt 9 bis 16 m/s; Absprungbereich enthält 24 bis 25 m/s; Absprung leiser als Landung, keiner dichter als ein blockierendes Rad |
| Puff im Reifenzustand | Asphalt: Qualm aus allen vier Rädern, hinten stärker; **`smoke_front/rear/brake_rear/drift_smoke` unberührt, Quietschen genau 0**; die Trails tragen den Puff; Boxengasse, Abkürzung, Kerb: Qualm; Schulterdeck: Staub mit 45 % des Bodens; Boden: Staub; **Metall: nichts**; nasse Straße: nichts; ohne Material: Qualm; Zerfall (nach 1,2 s unter 5 %, danach 0); zwei Anfragen in einem Bild: die stärkere; Absprung: Halt, Landung: kein Halt, Halt endet; Metall: kein Halt; `reset` und Sprung des Karts löschen alles |
| **Flug** | ein Kart in der Luft wirft **nichts** (Emission 0 nach dem Halt von 0,2 s), die Hüllkurve ist **0,5 s nach dem Halt weg**, der Verlauf nach 2,8 s leer (er erinnert 1,75 s); zehn Sekunden in der Luft: kein Verlauf |
| Verbraucher | Absprung mit 25 m/s: Tritt, Stärke zwischen Boden und Spitze; zweiter Absprung in 0,1 s: `cooldown`, später wieder; zu langsam: nichts; 100 m vom verfolgten Kart: nichts; Landungen: 1,5 m/s und 0,03 s Flug: nichts; Stärke wächst mit dem senkrechten Tempo (4 < 9,2 < 11,2 < 12,6 < 15,5 m/s), ab 15 m/s die Spitze, darüber nicht mehr; Qualitätsstufe 0: nichts; „reduzierte Bewegung“: ruhiger; ein Aufsetzer gleich nach einer Landung: dieselbe Wolke; ohne Reifenzustand: übersprungen, kein Fehler; Zurücksetzen: die erste Anfrage kommt sofort |
| **Zwölf Karts** | zwölf Landungen gleichzeitig (sechs bei Knoten 15, sechs bei Knoten 75): **genau sechs Puffs** (die Obergrenze des Profils), die sechs fernen mit Grund `far` |
| Wiedergabe | Boden verlassen und steigen: **ein** Tritt; Luft: nichts; Landung mit dem senkrechten Tempo des Bildes davor: ein Puff; eine Kuppe (Boden verlassen ohne zu steigen) und ein Schnitt: nichts |
| **Echte Rampen, Flugbahn unverändert** | zwölf-Fahrer-Rennen Razorline Riot, 60 s, durch den echten Rennablauf: **17 Sprünge, 16 Landungen (alle auf einer Rampe), 25 Puff-Anfragen** (7 abgewiesen als `far`, 1 `slow`); **das Rennen ist mit und ohne die Hörer identisch** (Summe aller Kartzustände) und **jedes `jump`/`land` hat dieselbe Zeit, Flugzeit und denselben Aufprall** |

Dazu `tests/vfx_events.lua` (Hörerzählung: `land` 3, `jump` 1 je Bus, auch nach mehrfachem Binden), `tests/vfx_sparks.lua`, `tests/racers_tyres.lua`, `tests/audio_tyres.lua` (das Quietschen unverändert), `tests/test_validate_suite.py` (119 Module).

## 7. Skalierung mit zwölf Fahrern, Kosten

* **Puff-Anfragen:** im 90-s-Rennen mit zwölf Karts **20 für 48 Ereignisse**; höchstens sechs Landungs-Puffs gleichzeitig (Profil `landing.max_active`), Karts weiter als 80 m vom Spielerkart fragen nichts an. **Kein zusätzliches Objekt.**
* **CPU** (`tools/vfx_surface_bench.lua`, Lua 5.4 des Testläufers, **nicht** LuaJIT: Obergrenze): zwölf Bodenwellen-Landungen je Bild (alle abgewiesen) **6 µs**, eine angenommene Landung (Gate und Puff) **1,2 µs**; `tyres.step` für zwölf Karts mit einem Puff in **jedem** Bild (der nie vorkommende ungünstigste Fall) 41 gegen 76 µs, also +35 µs je Bild; im echten Rennen fällt es höchstens in einzelnen Bildern an. Zusammen unter 0,3 % des 60-Hz-Budgets.
* **GPU:** `NOT MEASURED` für den Puff allein. Der Puff nutzt dasselbe GPU-Feld wie der Reifenqualm; die Zahl der Vierecke und der Zeichenaufrufe ändert sich **nicht**, nur wie viele davon in einem Bild sichtbar sind. Die 90-s-Aufnahme mit zwölf Karts: siehe Abschnitt 8.

## 8. Grenzen, Integrationsbedarf, Übergabe

* **Gebaut ist ein ruhiger Puff, kein Spektakel.** Auf der Risiko-Spur steht er im Schatten der Funken und der Landezone; auf Asphalt und Boden ist er klar zu sehen, auf Frostfire Run hell auf hellem Grund.
* **Der Absprung ist ein Tritt, keine Spur:** er sitzt dort, wo das Kart den Boden verlässt, nicht an der Rampenkante selbst (das Ereignis trägt keinen Ort).
* **`jump_landing` (Landezone, `perfect` / `clean`):** keine eigene Wirkung (`NOT IMPLEMENTED` mit Absicht): die Risiko-Landung hat schon die Funken (AP-09), die Boost-Funken des Karts und die Anzeige „PERFECT LANDING“; ein vierter Effekt wäre zu viel.
* **Die stehenden Funken des eigenen Karts** (sechs Striche in einer Reihe bei jedem `land`, `effects.lua`) sind **unverändert**; sie sind eine eigene Rückmeldung, auch für Drift-Boost, Remix und Abkürzungsende, und stehen als Reihe neben dem Kart. Ein Vorschlag für ein späteres Paket: aus der Reihe einen niedrigen Fächer nach hinten machen (nicht Teil von AP-10: die Funken teilen sich den Auslöser mit anderen Ereignissen).
* **`NOT MEASURED`:** die GPU-Zeit des Puffs allein; **`NOT TESTED`:** OpenGL, Koop-Splitscreen, Schneefall auf Frostfire Run (die Aufnahmen sind trocken; bei Schnee ist die Gischt der Kontakt), Puff auf Staub-Boden und Schulterdeck **in der Engine** (nur im Test; auf allen zehn Sprungstellen landet das Kart auf Asphalt oder der Abkürzung), ein Absprung von einer Metall-Abkürzung in der Wiedergabe.
* Übergabe: AP-11 (Zwölf-Fahrer-Prioritäten) bekommt mit `jump_takeoff` und `landing` zwei weitere Verbraucher des Gates; `max_active` und `priority` der Profile sind dort die Stellschrauben.

## 9. Dateien und Befehle

```
python3 tools/validation/run_lua.py tests/vfx_jumps.lua                # (mit dem Prelude des Suite-Läufers; ./tools/validate führt es)
python3 tools/validation/run_lua.py tools/vfx_jump_census.lua 200       # Sprünge je Rampe, Flugzeit, Aufprall (analytisch, zwölf KI-Karts)
python3 tools/validation/run_lua.py tools/vfx_surface_bench.lua HEAD
tools/vfx_surface_capture.py capture --scenario jump_razor_normal|jump_razor_risk|jump_iron|jump_ice|jump_cath|jump_forge|jump_field --label new --out DIR
tools/vfx_rewind_capture.py run --track razorline_riot --out DIR        # die Wiedergabe in der Engine: abgeleitete Funken und Puffs
```
