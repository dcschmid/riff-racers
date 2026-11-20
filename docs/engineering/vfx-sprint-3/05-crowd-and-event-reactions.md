# Sprint 3 (Partikel-FX und lebende Strecken) — AP-17: Gruppenbasierte Zuschauerreaktionen

Stand: 2026-11-20. Alle Zahlen stammen aus Läufen dieses Pakets (Werkzeuge in 11, Bilder und Rohdaten in `crowd/`) oder tragen ihre Herkunft. Fehlendes heißt `NOT MEASURED`, `NOT TESTED`, `NOT IMPLEMENTED` oder `BLOCKED`.

## 1. Kurzfassung

* **Gebaut ist eine Gruppensteuerung für die Zuschauerblöcke, kein Verhalten je Figur:** `game/core/environment/crowd.lua` fasst die Blöcke einer Strecke zu **Flächen (Tribünen)** zusammen (Blöcke höchstens 45 m voneinander entfernt), und ein Ereignis des Rennens lässt die Flächen in der Nähe reagieren. Jeder Block hat **eigene, feste Zahlen** (Einsatzverzögerung, Stärke, Haltedauer, Sprungrate und -phase, alle aus einem Hash seiner Kennung: bei jedem Lauf gleich, nie zufällig), die Welle läuft vom Ort des Ereignisses weg (120 m/s, höchstens 1,2 s), eine Fläche mit höherer Priorität **übernimmt**, eine niedrigere unterbricht nicht, höchstens **vier Flächen** reagieren zugleich, jede (Fläche, Art) hat eine Abklingzeit. Nichts davon rührt eine Figur, ein Modell oder eine Animationsdatei an; geschrieben wird nur, **wie hoch ein Block springt** (`crowd.boost`, gelesen von `life.lua`).
* **Fünf Auslöser, alle bestehende Zustände des Rennens** (Kanten, einmal je Bild gelesen wie in `cheer.lua`, kein Hörer, nichts wird ins Rennen geschrieben): **Start** (`race.go_serial`), **letzte Runde** eines Menschen-Karts, **Zielflagge** eines Menschen-Karts, **Überholen** (Rang gewonnen und 0,6 s gehalten, der überholte Kart ist im Rennen, ≤ 30 m entfernt, nicht in der Boxengasse, nicht in den ersten 8 s) und **Landung** nach ≥ 0,45 s Flug. **Meisterschaft: `NOT IMPLEMENTED`**, weil die Meisterschaftsbilder (Sprint 2) keine Tribüne der Rennwelt zeigen und ein Zuschauer-Ereignis dort eine UI-Änderung wäre.
* **Der Schwall der Arena (AP-12/13) hebt das Publikum nicht mehr mit:** er hob alle Blöcke einer Strecke im Gleichschritt (`cheer.crowd`, Iron Chorus 0,9, Razorline 0,8, nur diese zwei Strecken). Der Schlüssel ist entfernt, `cheer.lua` hebt nur noch die Flammen, `presentation.values(session, plain)` liefert dem Publikum die Energie ohne Schwall. Flammen, Lichtinseln, Konfetti und LED-Wand der beiden Pakete sind **unverändert**.
* **Neu für jede der fünf Strecken ein Profil** (`tracks.<id>.atmosphere.crowd` in `game/content/foundation/vfx.json`, Zahlen unten): kein Takt, kein Puls, keine Tempoangabe (der Test verbietet die Wörter). Cathedral hat 0,7-fache Gewinne, weil ihre Terrassen von selbst schon stark schwingen.
* **Gemessen in der Engine (Vulkan, Radeon 890M, Seed 731, zwölf Karts):** fünf 125-s-Rennen, alle Ereignisse kamen aus echten Zuständen (Cathedral sieben, Frostfire drei, die anderen je eines); die drei Szenenfilme (Start, Überholen, Ziel) in **1280×720 und 1280×800**, mit und ohne (`racing.cap_fx_arena_off=crowd`) im selben Build, 60 Bilder je Sekunde, 0 Fehler, alle Medienprüfungen PASS, die „aus“-Läufe melden **null** Ereignisse.
* **Befund, der die Wirkung begrenzt (`crowd/line-distance.txt`):** auf Iron Chorus, Razorline Riot und Frostfire Run steht der nächste springende Block **173 bis 234 m** von der Startlinie entfernt; ein Sprung von 0,5 m ist dort **1,5 bis 2,1 Pixel** hoch (1280×720). Dort ist die Reaktion an Start und Ziel nicht zu erkennen (Frostfire: bei MEDIUM gar keine, der Block ist ausgedünnt, 3.4). Sichtbar ist sie auf **Cathedral (27 m: 6 bis 16 Pixel)** und **Thunderforge (50 bis 75 m: 3 bis 7 Pixel)** und überall, wo der Kart in Reichweite einer Tribüne überholt oder landet. Das ist eine Eigenschaft der Streckendaten, keine der Steuerung; sie zu ändern wäre eine Welt-/Asset-Änderung (Abschnitt 12).
* **Last:** **kein neues Objekt, keine neue Fabrik, kein neues Partikel** (`factory.create` in `life.lua` bleibt bei 3, ein Quelltext-Wächter prüft das); Capacity-Gate unverändert (**höchster Wert 77,5 %**, wie vor dem Paket). CPU (Lua 5.4, Obergrenze, nicht LuaJIT): `crowd.step` **0,75 bis 0,79 µs** je Bild, `crowd.boost` **0,23 bis 0,41 µs** je Block und Aufruf. Engine-Bildzeit und GPU: `NOT MEASURED`.
* **Nicht verändert:** Physik, Fahrverhalten, Drift, Sprünge, Kollisionen, KI, Boxenstopp, Reifenverschleiß, Wetter, Meisterschaft, Riff Rewind, Musik und Audio, alle Modelle und Animationsdateien (keine neue Figur, keine Sprachausgabe), Streckenlayout, `game.project`, UI/HUD/Menüs (Sprint 2), `assets/source`.

## 2. Quellen gelesen

| Quelle | Inhalt für dieses Paket |
|---|---|
| `game/core/environment/life.lua` | Zuschauer sind die Einträge `crowd-*` (Klasse `crowd`); Schwingung `oscillate` (Wippen über `motion.sample`, `music_gain`), Ausdünnung über `quality.crowd` und `item.rank`, Sichtweite 280 m mal `prop_distance`, Aktualisierung mit `crowd_rate` |
| `game/core/environment/motion.lua` (`cheer`) | bestehende **Vorbeifahrt-Reaktion**: ein Block springt im Umkreis von 55 m um den Kart höher; bleibt, wie sie ist |
| `game/core/environment/cheer.lua` (AP-12) | der Schwall: gemeinsamer Anstieg für Flammen **und** Publikum, nur Iron Chorus und Razorline; Vorbild für das Lesen von Zustandskanten |
| `game/worlds/metal/*/life.lua` | die Einträge je Strecke, ihre Orte, Bewegungsarten und Kennungen |
| `game/content/foundation/vfx.json` und `depth.lua` | Profile je Strecke, `depth.part(track, name)` samt Entwicklungsschalter `racing.cap_fx_arena_off` |
| `game/core/audio/presentation.lua` | `values(session)`: Energie samt Schwall |
| `game/main/devcap.lua`, `tools/vfx_razor_ab.py` | Entwicklungs-Zeilen und Filmwerkzeug (A/B im selben Build) |
| `docs/engineering/vfx-sprint-3/04-metal-world-effects.md`, `06-vfx-architecture.md` | AP-12/13 (Schwall), AP-06 (Ereignisse als Zustände, keine Hörer) |
| `docs/art-style.md`, `docs/3d-asset-pipeline.md` | Modelle und Animationen sind geschützt: keine neuen Figuren |

## 3. Bestand und Befund

### 3.1 Was es gab

| Strecke | Einträge `crowd-*` | davon springend (`oscillate`) | davon nativ (`sweep`) |
|---|---|---|---|
| Iron Chorus | 11 | 11 | 0 |
| Razorline Riot | 4 | 4 | 0 |
| Cathedral Circuit | 19 | 15 | 4 (schwingende Terrassen, **nicht anhebbar**) |
| Thunderforge | 10 | 10 | 0 |
| Frostfire Run | 14 | 14 | 0 |

Jeder Block ist ein Modell einer Terrasse (16 m × 4,5 m, 5 bis 12 k Dreiecke) mit Figuren, **ohne emittierende Flächen**: der Shader (`concert`) hat an ihnen nichts zu leuchten. **Die einzige Antwort, die ein solcher Block geben kann, ist die Bewegung seiner Position.**

### 3.2 Befunde

* **B-1 Gleichschritt.** Der Schwall von AP-12/13 hob **alle** Blöcke zugleich, mit demselben Faktor und demselben Verlauf: bei GO, letzter Runde und Ziel, auf zwei von fünf Strecken. Genau das, was dieses Paket vermeiden soll („nicht mechanisch einheitlich“).
* **B-2 Kein Ort.** Der Schwall kannte keinen Ort des Ereignisses: die Tribüne am anderen Ende der Strecke jubelte zum selben Zeitpunkt wie die am Start.
* **B-3 Das Wippen allein ist unsichtbar.** Der Eigenhub der Blöcke beträgt nur **0,13 bis 0,36 m** (`crowd/probe-lift.txt`, Spalte „lift“); ein Faktor darauf bewegt ab etwa 170 m weniger als **0,7 Pixel**. Ein Faktor auf das Wippen war darum die falsche Stellgröße; die neue Reaktion fügt einen **absoluten Sprung** (`hop`, 0,5 m beim Gewinn 1) hinzu.
* **B-4 Reichweite 130 m war falsch.** Die erste Fassung ließ Ereignisse nur 130 m weit wirken: auf **drei von fünf** Strecken (Iron Chorus, Razorline, Frostfire) hätte dann **nie** ein Block auf Start oder Ziel reagiert, weil der nächste Block 160 bis 250 m von der Startaufstellung entfernt steht. Gemessen und auf 280 m korrigiert (Sichtweite von `life.lua`); der Test 2b stellt „der Start erreicht eine Tribüne“ an der echten Startaufstellung, am letzten Startplatz und an der Startlinie jeder Strecke fest.
* **B-5 Vier Cathedral-Einträge sind keine Blöcke.** Die vier `sweep`-Terrassen werden von der Engine animiert und lassen sich nicht anheben; als Blöcke gezählt hätten sie Flächen mit toter Wirkung gebildet. Blöcke sind nur `oscillate`-Einträge (Cathedral: 15, nicht 19).
* **B-6 Strecken mit weit entfernten Tribünen** (3.4): die Wirkung an Start und Ziel ist dort physikalisch klein.

### 3.3 Flächen (Tribünen), gemessen und im Test festgehalten

Blöcke, die höchstens `area_gap` = 45 m voneinander entfernt stehen (direkt oder über einen Nachbarn), bilden eine Fläche.

| Strecke | Blöcke | Flächen | Anmerkung |
|---|---|---|---|
| Iron Chorus | 11 | 1 | eine Reihe, 16,4 m Abstand, eine 164 m lange Tribüne neben der Start-Ziel-Geraden |
| Razorline Riot | 4 | 3 | |
| Cathedral Circuit | 15 | 7 | |
| Thunderforge | 10 | 6 | |
| Frostfire Run | 14 | 12 | fast jeder Block steht für sich |

### 3.4 Abstand der Tribünen zur Linie (`crowd/line-distance.txt`)

| Strecke | nächster Block zur Startlinie | Sprung beim Ziel-Gewinn (1,1: 0,55 m) bei 1280×720 | nächster Block zur Startaufstellung |
|---|---|---|---|
| Iron Chorus | 234 m | 1,5 px | 240 m |
| Razorline Riot | 173 m | 2,1 px | 169 m |
| Cathedral Circuit | 27 m | 9,3 px (Gewinn dort 0,77, also 0,385 m) | 27 m |
| Thunderforge | 61 m | 5,8 px | 50 m |
| Frostfire Run | 219 m | 1,6 px | 211 m |

Ein Sprung von *h* Metern in *d* Metern Abstand ist *h* · 649 / *d* Pixel hoch (Brennweite 649 px bei 58° senkrecht und 1280×720). **Frostfire:** der einzige Block in Reichweite der Aufstellung (`crowd_14`, 211 m) hat den Rang 0,952; bei MEDIUM (`crowd` = 0,70; die Engine-Läufe starteten mit AUTO, dessen Starttier MEDIUM ist, `quality_presets.lua`) ist er ausgedünnt, **ausgedünnte Blöcke reagieren nie**; darum fehlt der Start dort im 125-s-Lauf (`crowd/events-125s-five-tracks.json`), bei HIGH (`crowd` = 1) reagiert er mit 1 px.

## 4. Entscheidung: was gebaut wird und was nicht

| Möglichkeit | Entscheidung | Grund |
|---|---|---|
| Gruppensteuerung nach Flächen mit Priorität und Abklingzeit | **gebaut** | genau die Vorgabe; wenig Zustand (Zahlen je Block, eine Liste Flächen) |
| Absoluter Sprung zusätzlich zum Wippen | **gebaut** | B-3: ohne ihn sieht man nichts |
| Eigene Verzögerung, Stärke, Haltedauer, Rate und Phase je Block aus einem Hash | **gebaut** | uneinheitlich, aber bei jedem Lauf gleich (testbar, Neustart gibt dasselbe Bild) |
| Zufallszahlen je Bild oder je Ereignis | **nein** | nicht wiederholbar, nicht testbar |
| Neue Figuren, Sprechchöre, Sprachausgabe, neue Animationsdateien | **nein** | vom Paket und von Sprint 1 ausgeschlossen |
| Schwall-Hub des Publikums (AP-12/13) beibehalten | **nein, entfernt** | B-1: derselbe Auslöser, aber im Gleichschritt |
| Leuchten, Lichtpuls oder Takt im Publikum | **nein** | keine emittierenden Flächen (3.1), kein belegter Takt (AP-12) |
| Sprunghöhe nach Entfernung vergrößern, damit ferne Tribünen erkennbar springen | **nicht ohne Freigabe** | ein 16 m breiter Block, der 2 m springt, sieht nah aus wie eine schwebende Terrasse (Abschnitt 12) |
| Tribünen näher an die Strecke setzen oder neue Blöcke einfügen | **nicht in diesem Paket** | Welt-/Asset-Änderung (Sprint 1 geschützt) |
| Meisterschafts-Ereignisse | **`NOT IMPLEMENTED`** | keine Tribüne in den Meisterschaftsbildern; sie gehören der UI (Sprint 2) |

## 5. Gruppensteuerung

Alles in `game/core/environment/crowd.lua`; die Zahlen stehen je Strecke im Profil (6, 7).

| Baustein | Regel |
|---|---|
| **Flächen** | Blöcke ≤ `area_gap` (45 m) voneinander bilden eine Fläche (Zusammenfassen über Nachbarn); gebaut einmal je Strecke beim ersten Bild |
| **Wahl der Flächen** | ein Ereignis an Ort (x, z) erreicht die Flächen, deren Blöcke im `radius` des Ereignisses **und** in `range` (280 m) um den **verfolgten** Kart liegen; die dem verfolgten Kart nächsten zuerst |
| **Welle** | Beginn eines Blocks = Jetzt + min(Abstand / 120 m/s, 1,2 s) + Hash · 0,4 s; die Welle läuft also vom Ort weg, eine Tribüne weit hinten stimmt innerhalb von 1,2 s ein |
| **Stärke** | Gewinn des Ereignisses · (1 ± 0,18 nach Hash) · (1 − 0,35 · Abstand / Radius): nahe Blöcke etwas stärker, jeder eigen |
| **Verlauf** | Anstieg über 0,2 s, Halten (Haltedauer des Ereignisses · 0,8 bis 1,2 nach Hash), danach Abklingen mit der Zeitkonstante des Ereignisses; nach 5 Zeitkonstanten ist der Block frei |
| **Sprung** | Höhe = Stufe · 0,5 m · \|sin\| mit **eigener Rate** (2 Hz · 0,85 bis 1,15) und **eigener Phase** je Block: nie unter dem Boden, nie zwei Blöcke im Gleichschritt |
| **Ersetzen, nie addieren** | ein Block übernimmt eine neue Reaktion **anstelle** der alten; zwei Ereignisse im selben Bild geben nie die Summe |
| **Priorität** | Ziel 4 > Landung 3 > Start = Überholen 2 > letzte Runde 1; während eine Fläche reagiert, darf sie nur ein Ereignis **höherer** Priorität übernehmen, ein gleiches oder niedrigeres unterbricht nicht |
| **Höchstens vier Flächen** zugleich (`max_areas`) | verdeckte Flächen zählen nicht gegen die Grenze |
| **Abklingzeit** je (Fläche, Art) | Start und letzte Runde 20 s, Ziel 20 s, Überholen 5 s, Landung 4 s: eine Wiederholung wird verschluckt |
| **Sichtbarkeit** | nur Blöcke, die `life.lua` zeigt (Anteil `quality.crowd`, Sichtweite 280 m · `prop_distance`) reagieren; ausgedünnte oder ferne Blöcke bleiben **unberührt** und kosten nichts |
| **Ruhiger Modus** (`accessibility.reduced_motion`) | alle Stufen mal **0,4** |

**Zustandswechsel.** Ein Neustart (`life.reset`) leert alle Reaktionen und merkt sich nichts (der nächste Start wird wieder bejubelt, mit denselben Zahlen); eine **Riff-Rewind-Wiedergabe** hat keine Ereignisse und leert beim Umschalten; ein **Sprung des verfolgten Karts > 30 m** (Respawn, Wiedergabeschnitt, Kamerawechsel auf einen anderen Kart) wirft die Reaktionen des verlassenen Ortes weg; ein **Kamerawechsel** wählt die Flächen nach dem neuen verfolgten Kart (`session.devcap_target`); ein **Streckenwechsel** erzeugt über `life.new` einen neuen Zustand und holt das Profil der neuen Strecke.

## 6. Auslöser

Alle sind **Zustandskanten**, einmal je Bild gelesen, nur für Menschen-Karts (`session.humans[].entrant_id`), nicht in der Pause, nicht in einer Wiedergabe. Es gibt keinen Hörer am Bus und keinen Schreibzugriff auf das Rennen.

| Ereignis | Quelle (Zustand) | Bedingung | Ort | Priorität |
|---|---|---|---|---|
| `go` | `race.go_serial` (Phase `racing`) | einmal je Start; ein Neustart bringt es zurück | Kart des Menschen (Aufstellung) | 2 |
| `final_lap` | `race.drivers[i].laps` | Runden > 1 und `laps` ≥ Rundenzahl − 1, einmal je Rennen | Kart | 1 |
| `finish` | `race.drivers[i].finished` | einmal je Menschen-Kart | Kart (an der Linie) | 4 |
| `pass` | `race.drivers[i].position`, `session.karts[j]` | Rang besser und **0,6 s gehalten**; **ein Kart, der vorn war, ist nun hinten**, ≤ 30 m entfernt, nicht in der Boxengasse; nicht in den ersten 8 s (Startgewühl) | Kart | 2 |
| `landing` | `session.karts[i].grounded` | Flugzeit ≥ 0,45 s | Landeplatz | 3 |
| Meisterschaft | — | — | — | **`NOT IMPLEMENTED`** (keine Tribüne in der Rennwelt) |

**Überholen und AP-06.** AP-06 führt *Überholen als Bus-Ereignis* als `BLOCKED` (die einzige Erkennung hängt am Reaktions-Controller, eine verlässliche gehörte in den Rennablauf, der eingefroren ist; „ohne Freigabe kein Überhol-Effekt“). Dieses Paket **ändert daran nichts**: es sendet **kein** Ereignis, schreibt nichts in den Rennablauf und gibt keinem anderen Verbraucher etwas; es liest nur den Rang (`position`) und den Abstand der Karts als Zustand und leitet **für die Zuschauer allein** ein vorsichtiges „Überholen“ ab (Rang gewonnen, gehalten, der überholte Kart nah und fahrend). Das Paket AP-17 verlangt die Überholen-Reaktion ausdrücklich; wenn Sie die Ableitung dennoch nicht wollen, ist sie mit einer Profilzeile abschaltbar (`events.pass.gain` auf 0, der Test pinnt heute 0 < `gain`, müsste dann angepasst werden) und braucht keinen Code.

Die ersten vier kommen aus Zuständen, die `cheer.lua` und AP-06 schon lesen; `grounded` ist dasselbe Feld, das der Landepuff aus AP-10 liest. Die **Boxengasse** wird über `session.karts[j].pit.state` erkannt (nicht `RACING` = nicht gezählt), damit ein Boxenstopp-Platzwechsel kein Überholen ist.

## 7. Das Profil (`game/content/foundation/vfx.json`, `tracks.<id>.atmosphere.crowd`)

Gemeinsame Zahlen aller fünf Strecken (eine Entwurfsentscheidung, **keine Messung**):

| Schlüssel | Wert | Bedeutung |
|---|---|---|
| `range` | 280 m | Abstand zum verfolgten Kart, bis zu dem eine Fläche reagiert (Sichtweite von `life.lua`) |
| `speed`, `max_delay`, `jitter` | 120 m/s, 1,2 s, 0,4 s | Welle: Laufzeit, Deckel, Streuung nach Hash |
| `amp_jitter` | 0,18 | Streuung der Stärke nach Hash (± 18 %) |
| `attack` | 0,2 s | Anstieg |
| `hop`, `hop_rate` | 0,5 m, 2 Hz | Sprung des Blocks beim Gewinn 1 |
| `max_areas`, `area_gap` | 4, 45 m | Flächen zugleich, Abstand für eine Fläche |
| `calm` | 0,4 | Faktor im ruhigen Modus |
| `pass_after`, `pass_hold`, `pass_distance`, `landing_air` | 8 s, 0,6 s, 30 m, 0,45 s | Erkennung von Überholen und Landung (vorsichtig) |

Ereignisse (Iron Chorus, Razorline, Thunderforge, Frostfire; **Cathedral je mal 0,7** bei `gain`):

| Ereignis | `gain` | `radius` | `hold` | `decay` | Priorität | `cooldown` |
|---|---|---|---|---|---|---|
| `go` | 0,7 | 280 m | 1,0 s | 1,5 s | 2 | 20 s |
| `final_lap` | 0,45 | 280 m | 0,8 s | 1,4 s | 1 | 20 s |
| `finish` | 1,1 | 280 m | 2,0 s | 2,2 s | 4 | 20 s |
| `pass` | 0,55 | 90 m | 0,6 s | 1,1 s | 2 | 5 s |
| `landing` | 0,65 | 100 m | 0,6 s | 1,1 s | 3 | 4 s |

Der Test verlangt: Ziel größer als Start größer als letzte Runde, Ziel-Priorität über Landung über Start über Überholen über letzte Runde, jede Zahl im vorgesehenen Raum, **kein** Wort `bpm`, `beat`, `tempo`, `music`, `rhythm`, `pulse` im Profil, **kein** `crowd`-Schlüssel mehr im `cheer`-Profil, **kein** Profil im Eintrag `default`.

## 8. Intervall- und Lastgrenzen

| Größe | Grenze | Herkunft |
|---|---|---|
| Aktualisierung der Blöcke | `crowd_rate` der Qualitätsstufe, **8 bis 60 je Sekunde** | unverändert: derselbe Takt wie das Wippen; `crowd.step` selbst läuft je Bild, braucht aber nur Vergleiche |
| gleichzeitig reagierende Flächen | **4** | Profil, Test 6 |
| Lebensdauer einer Reaktion | Beginn + 0,2 s Anstieg + Haltedauer + 5 Zeitkonstanten; Höchstfall Ziel: 1,6 (Welle) + 0,2 + 2,4 + 11 ≈ **15 s** nach dem Ereignis, danach ist der Block frei | `crowd.boost` löscht abgelaufene Reaktionen |
| Ereignisse gleicher Art in einer Fläche | Abklingzeit 4 bis 20 s | Profil, Test 5 |
| neue Spielobjekte, Modelle, Partikel, Fabriken | **0** | Quelltext-Wächter (`factory.create` in `life.lua` bleibt 3), Capacity-Gate |
| zusätzliche `go.set_position`-Aufrufe | nur für **reagierende** Blöcke, im Takt von `crowd_rate` (wie das Wippen, das sie ohnehin setzt) | `life.lua` |
| Zustand | je Block eine Tabelle `r` (nur während einer Reaktion) und drei Hash-Zahlen; je Fläche einige Zahlen | `crowd.lua` |
| Dauerlauf ohne Nutzen | **keiner**: ohne Profil kehrt `crowd.step` sofort zurück; ohne Reaktion liefert `boost` `1, nil`, und es gibt keine Animation, die ohne Ereignis läuft | Test 9 |

**CPU (`tools/vfx_surface_bench.lua`, Lua 5.4 des Testläufers, nicht LuaJIT des Spiels: Obergrenze).**

| Fall | µs |
|---|---|
| `crowd.step` je Bild ohne Ereignis, Cathedral (19 Einträge, 15 Blöcke) | 0,751 |
| dasselbe mit laufender Reaktion | 0,755 |
| dasselbe, Iron Chorus (11 Blöcke) | 0,785 und 0,792 |
| `crowd.new` und ein Ereignis, das eine Tribüne erreicht | 110,2 (Cathedral), 77,6 (Iron Chorus), **einmal je Rennen und Ereignis** |
| `crowd.boost` je Block und Aufruf | 0,234 (Cathedral), 0,413 (Iron Chorus) |

Im Höchstfall (Cathedral, alle 15 Blöcke reagieren): 0,76 + 19 · 0,23 ≈ **5,2 µs je Bild**, nur im Takt der Blöcke. Engine-Bildzeit, GPU-Zeit und Speicher: `NOT MEASURED` (kein neues Objekt, keine neue Fabrik, kein Draw-Call; die Bewegung nutzt denselben Aufruf wie das Wippen).

## 9. Belege

**Methode.** Dieselben Rennen einmal ohne und einmal mit die Gruppenreaktion **im selben Build** (`racing.cap_fx_arena_off=crowd`), Seed 731, zwölf Karts, Cathedral Circuit (nächste Tribüne 27 m), Vulkan auf der Radeon 890M, 60 Bilder je Sekunde, ausgerichtet an der HUD-Uhr (`tools/vfx_razor_ab.py hud`), Bildschirmsperre geprüft (`kscreenlocker_` = 0). Die Szenen: `crowd_go` (neun Sekunden ab der Zählung), `crowd_pass` (Überholen bei Rundenmeter ≈ 1 715, Rennsekunde 71,5), `crowd_finish` (24 Sekunden bis in die Ergebnisseite). Rohdaten: `crowd/events-125s-five-tracks.json`, Bilder in `crowd/`.

**Ereignisse im echten Rennen (fünf Läufe zu 125 s, `CAPCROWD`-Zeilen der Engine):**

| Strecke | Ereignisse (Art, Blöcke / Flächen, Rennsekunde) |
|---|---|
| Iron Chorus | `go` 6 / 1 (0 s) |
| Razorline Riot | `go` 3 / 2 (0 s) |
| Cathedral Circuit | `go` 7 / 3 (0 s), `pass` 1 / 1 (36,6), `pass` 2 / 1 (60,1), `pass` 2 / 1 (71,5), `landing` 3 / 2 (75,4), `pass` 3 / 2 (80,3), `landing` 3 / 2 (84,5) |
| Thunderforge | `go` 7 / 4 (0 s) |
| Frostfire Run | `pass` 2 / 2 (49,4), `pass` 2 / 2 (82,6), `landing` 2 / 2 (83,2); `go` fehlt (3.4: bei MEDIUM ausgedünnt) |

Die „aus“-Läufe der Filme melden **0** Ereignisse, die „an“-Läufe dieselben wie oben (Seed 731): Start 7 / 3; Überholen: `pass` 1 / 1 (36,6), 2 / 1 (60,1), 2 / 1 (71,5), `landing` 3 / 2 (75,4); Ziel: `go` 7 / 3, `pass` 1 / 1 (41,4), `landing` 1 / 1 (58,5), `landing` 3 / 2 (72,5), `finish` 7 / 3 (101,8). Mit 1280×800 dieselben Ereignisse zur selben Rennsekunde.

**Was die Bilder zeigen** (`crowd/crowd-go-tribune-off-on-720.jpg` und `-sequence-720.jpg`, `crowd-go-frame-off-on-720.jpg`, `crowd-pass-off-on-720.jpg`, `crowd-finish-off-on-720.jpg`, je links aus, rechts an, und `crowd-go-800.jpg`, `crowd-pass-800.jpg`, `crowd-finish-800.jpg`: vier Bilder je Szene aus dem 1280×800-Film):

* **Start.** Die Blöcke der nahen Tribüne (27 bis 68 m, Cathedral) heben sich nach dem Start nacheinander von ihren Stufen ab; die Folge `crowd-go-tribune-sequence-720.jpg` zeigt die vorderen Reihen in 0,1-s-Schritten bei 1,3 bis 1,7 s in verschiedener Höhe, **nicht** in einer Linie. Die Rechnung dazu (`crowd/probe-lift.txt`, echtes `life.step`, echte Blöcke): `stand_crowd_1` hebt sich in 6 s von **6,8 px** (nur Eigenhub) auf **16,0 px**, `stand_crowd_2` von 5,0 auf 11,5 px, `stand_crowd_3` von 3,3 auf 6,6 px.
* **Überholen und Ziel.** Die Figuren am linken Bildrand springen beim Überholen (71,5 s) und nach der Flagge (101,8 s); die Ziel-Reaktion läuft 2 s und klingt über 2,2 s ab, die Ergebnisseite blendet zwischen 103,0 und 104,5 s auf und beendet das Bild (`crowd-finish-800.jpg`).
* **Lesbarkeit.** In allen Bildern bleiben HUD, Hinweistexte („POSITION GAINED“, „FINISH 4TH“), Gegner und Fahrbahn frei; die Reaktion liegt am Rand und verdeckt nichts.

**Was die Bilder nicht zeigen, ehrlich:** ein **Pixelvergleich mit/ohne** ist wegen der Abweichung der Autoplay-KI nach dem Start **nicht belastbar** (gemessen: mittlere Differenz im Tribünenausschnitt 4,2 bis 9,0, im Kontrollausschnitt der Straße 2,4 bis 5,0: nicht zu trennen). Die Wirkung ist belegt durch die Ereigniszeilen der Engine, die Rechnung mit dem echten `life.step` und die Bildfolge, **nicht** durch eine Differenz. Auch das Auge unterscheidet auf Cathedral „an“ von „aus“ nur, weil die Terrassen dort ohnehin lebhaft sind: dort ist die Reaktion **unterscheidbar, aber leise**. Auf Iron Chorus, Razorline und Frostfire gibt es **keinen** Film der Reaktion: sie wäre dort (3.4) nicht zu erkennen.

**Kritische Anlagen:** keine neue Fläche, kein neues Licht und kein neues Modell; Fahrbahn, Gefahren, Rampen, Boxengasse, Boostfelder, Warnsignale sind unberührt (kein Eingriff in Daten, Kollision oder Gameplay-Zustand).

**Gesamtlauf:** `./tools/defold build` 0 Fehler (seit der letzten Codeänderung unverändert); `./tools/defold smoke`: `RUNTIME PASS` (fünf Fahrer, Bullet-Rampen, drei gültige Runden; Xvfb, also **kein** GPU-Leistungstest); `./tools/validate`: **PASS** in 601 s (491 Lua-Dateien, 485 Python-Tests, `vfx_crowd PASS: 2005 checks`).

## 10. Tests

`tests/vfx_crowd.lua` (reine Lua-Logik gegen die **echten** Streckendaten, das **echte** `crowd.lua` und das **echte** `life.step`; Defold-Schnittstelle nach den gemessenen Regeln): **PASS, 2 005 Prüfungen (0,18 s)**. `tests/test_vfx_crowd.py`: 5 Wächter. Beide laufen in `./tools/validate` (127. Lua-Modul, `tools/validation/lua_modules.py`).

| Abschnitt | Prüft |
|---|---|
| 1 Daten | jede Strecke hat das Profil, Zahlen im vorgesehenen Raum, Prioritäten rangieren Ziel > Landung > Start ≥ Überholen > letzte Runde, **kein Takt**, kein `crowd` im Schwall, kein Profil im Eintrag `default` |
| 2 Flächen | jeder Block in genau einer Fläche; **Anzahl der Blöcke und Flächen je Strecke festgeschrieben** (11/1, 4/3, 15/7, 10/6, 14/12); die vier `sweep`-Terrassen sind keine Blöcke |
| 2b echte Startaufstellung und Linie | der Start und die Flagge erreichen auf **jeder** Strecke an erstem und letztem Startplatz und an der Linie mindestens einen Block (der Fehler B-4) |
| 3 Hash | derselbe Block gibt dieselben Zahlen, verschiedene Blöcke verschiedene, über die Reichweite verteilt |
| 4 Start | nahe Blöcke reagieren, **jeder mit eigenem Beginn und eigener Stärke** (Streuung ≥ 0,15 s und ≥ 0,05); **keine Linie**: an einem Zeitpunkt unterscheiden sich die Blöcke um ≥ 0,12; der Sprung geht nie unter den Boden, kommt zwischen zwei Sprüngen auf null zurück, **keine zwei Blöcke springen im Gleichschritt** (≥ 0,15 m Unterschied), zwei Blöcke mit **gleichem** Beginn und gleicher Stärke springen trotzdem verschieden (Rate und Phase nach Hash); nichts über Gewinn · Streuung; die Welle läuft vom Gitter weg; kein Block jenseits des Radius; nach den Zeitkonstanten ist alles wieder 1; **ein zweiter Start desselben Rennens wiederholt sich nicht, ein Neustart bringt ihn zurück, mit denselben Zahlen** |
| 5 Prioritäten und Kollisionen | die Flagge übernimmt eine Fläche, eine niedrigere Reaktion unterbricht keine höhere, **gleichzeitige Ereignisse addieren sich nie**, die Abklingzeit verschluckt eine Wiederholung (nach 14 s verschluckt, nach 21 s gezählt, auch nachdem die Fläche ausgelaufen ist) |
| 6 Grenze der Flächen | mehr Flächen in Reichweite als `max_areas`: die dem verfolgten Kart nächsten reagieren, die anderen nicht; **verdeckte Flächen zählen nicht gegen die Grenze**; die Reihenfolge der Blöcke in der Liste ist ohne Wirkung |
| 7 Sichtbarkeit | verdeckte Blöcke reagieren nie, Blöcke jenseits `range` nie; **ein Kamerawechsel** lässt verlassene Flächen los |
| 8 Ereignisse als Kanten | letzte Runde und Flagge einmal; Überholen nur mit gehaltenem Rang, nahem und fahrendem überholtem Kart, nicht in der Boxengasse, nicht beim Start; Landung nur nach Flugzeit; **keine Ereignisse in einer Wiedergabe**, Schnitt über 30 m räumt auf |
| 9 ohne Profil | eine Strecke ohne Profil und der Entwicklungsschalter lassen alles beim Alten |
| 10 `life.lua` | das echte `life.step` mit den echten Blöcken von Iron Chorus: nach dem Start heben sich die nächsten Blöcke höher als ohne, die anderen nicht, **ohne dass ein Schwall beteiligt ist** |
| Wächter (Python) | `crowd.lua` schreibt nichts ins Rennen und in kein Modell (nur eigene Zahlen); `life.lua` ruft es nur auf einem laufenden, nicht pausierten Rennen auf und wendet es **nur auf die Klasse `crowd`** an; der Schwall hebt das Publikum nicht mehr; jede Strecke hat das Profil; **keine neue `factory.create`** |

**Mutationsprüfung.** Der Test wurde gegen 16 absichtliche Fehler im Modul und in `life.lua` geprüft (je eine Änderung, erwartet `LUA FAIL`, danach aus der Sicherung `build/ap20/*.good` zurückgesetzt); **alle werden gefangen**. Vier überlebten zuerst und führten zu neuen oder schärferen Tests: die Abklingzeit nach auslaufender Fläche, verdeckte Flächen gegen die Grenze, die Reihenfolge „nächste zuerst“ und die gemeinsame Phase des Sprungs (zwei Blöcke mit gleichem Beginn); ein toter Zweig (`keep`) wurde entfernt.

Zusätzlich geprüft und angepasst, weil sie den entfernten Schlüssel `cheer.crowd` und den neuen `crowd`-Schlüssel kannten: `tests/vfx_arena.lua`, `tests/vfx_razor.lua`, `tests/test_vfx_arena.py`, `tests/test_vfx_razor.py`, `tests/test_vfx_depth.py`, `tests/test_vfx_forge.py`, `tests/test_vfx_frost.py`, `tests/test_validate_suite.py` (127 Module). Danach laufen alle sieben Python-Dateien (45 Tests) und die Lua-Tests `vfx_arena` (88), `vfx_razor` (421), `vfx_fall_dust` (69) grün.

**Nicht getestet:** Splitscreen mit zwei Menschen-Karts in der Engine (`NOT TESTED`; der Lua-Test deckt mehrere Menschen im Zustand ab, die Engine lief mit einem); Meisterschaft (`NOT IMPLEMENTED`); ein Engine-Lauf mit Streckenwechsel (`NOT TESTED`; der Wechsel erzeugt mit `life.new` einen neuen Zustand, das deckt der Lua-Test über das Profil je Strecke ab); GPU-Zeit (`NOT MEASURED`).

## 11. Dateien und Befehle

| Datei | Art | Inhalt |
|---|---|---|
| `game/core/environment/crowd.lua` | neu | die Gruppensteuerung: `new`, `reset`, `step`, `trigger`, `boost`, Entwicklungs-Haken `log` |
| `game/core/environment/life.lua` | geändert | `crowd.new/reset/step`; die Klasse `crowd` liest Stufe und Sprung aus `crowd.boost`; die Energie des Publikums ohne Schwall |
| `game/core/environment/cheer.lua` | geändert | hebt nur noch die Flammen |
| `game/core/audio/presentation.lua` | geändert | `values(session, plain)` |
| `game/content/foundation/vfx.json`, `vfx.lua` | geändert | Profil je Strecke, `cheer.crowd` entfernt; `vfx.lua` ist `./tools/assets data` (als Text bearbeitet, nicht neu formatiert) |
| `game/main/devcap.lua` | geändert | Zeile `CAPCROWD` (nur Entwicklung) |
| `tests/vfx_crowd.lua`, `tests/test_vfx_crowd.py` | neu | 2 005 Prüfungen, 5 Wächter |
| `tests/vfx_arena.lua`, `vfx_razor.lua`, `test_vfx_*.py`, `test_validate_suite.py` | geändert | s. Abschnitt 10 |
| `tools/validation/lua_modules.py` | geändert | `vfx_crowd` |
| `tools/vfx_crowd_probe.lua` | neu | wie hoch sich jeder Block hebt, mit und ohne Start, in Pixeln bei 1280×720 |
| `tools/vfx_surface_bench.lua` | geändert | CPU-Block für `crowd` (am Ende der Datei) |
| `tools/vfx_razor_ab.py` | geändert | Szenen `crowd_go`, `crowd_pass`, `crowd_finish`, Ergebnisfeld `crowd` |
| `docs/engineering/vfx-sprint-3/05-crowd-and-event-reactions.md`, `crowd/` | neu | dieses Dokument, Bilder und Rohdaten |

```
python3 tools/validation/run_lua.py tests/vfx_crowd.lua
python3 tools/validation/run_lua.py tools/vfx_crowd_probe.lua [Energie]        # Hub je Block in Pixeln
python3 tools/validation/run_lua.py tools/vfx_surface_bench.lua                # CPU-Block steht am Ende
python3 tools/vfx_razor_ab.py run --scene crowd_go --label on|off --out build/ap20/ab_crowd_go [--size 1280x800]
python3 tools/vfx_razor_ab.py hud --scene crowd_go --dir build/ap20/ab_crowd_go
python3 tools/vfx_razor_ab.py frames --scene crowd_go --dir ... --on 6.38 --off 6.31 --times 1.3 --crop 0,110,520,230
python3 tools/vfx_razor_look.py run --out build/ap20/events_<strecke> --label e --track <strecke> --plan "t:125" --size 1280x720
racing.cap_fx_arena_off=crowd        # Entwicklungsschalter (nur Entwicklungsbauweise): die Gruppenreaktion aus, die Blöcke behalten ihr Wippen
```

**Rollback.** Die Commits dieses Pakets zurücknehmen (`git revert`, vier getrennte Commits: Code, Tests, Werkzeuge, Dokumentation); das stellt auch den Schwall-Hub des Publikums (`cheer.crowd`) von AP-12/13 wieder her, weil er im selben Code-Commit entfernt wurde. Ohne Zurücknehmen: der Entwicklungsschalter `racing.cap_fx_arena_off=crowd` lässt nur die Gruppenreaktion aus; in einer Auslieferung ist er unwirksam.

## 12. Grenzen und offene Entscheidungen

* **Wirkung nur in Kartnähe.** Wie 3.4 zeigt, steht auf Iron Chorus, Razorline und Frostfire der nächste Block 173 bis 234 m von der Linie; dort ist der Sprung an Start und Ziel 1,5 bis 2,1 Pixel hoch, also nicht zu erkennen. Auf diesen Strecken sieht man die Reaktion bei einem Überholen oder einer Landung neben einer Tribüne, nicht an der Linie. **Freigabe nötig, falls Sie das ändern wollen:** (a) Tribünen näher an die Strecke setzen oder neue Blöcke einfügen (Welt-/Asset-Änderung, Sprint 1), oder (b) die Sprunghöhe mit dem Abstand zum Kart wachsen lassen (bei 240 m 2 m für ≈ 6 px; aus der Nähe sähe eine so springende 16-m-Terrasse wie eine schwebende Platte aus). Ich habe weder (a) noch (b) gebaut.
* **Cathedral ist leise, weil sie ohnehin lebendig ist:** die Gewinne sind dort 0,7-fach, damit die schon schwingenden Terrassen nicht übertreiben; wer sie lauter will, ändert die Zahlen im Profil.
* **Ausdünnung bei niedrigen Stufen:** bei MEDIUM und darunter reagieren nur die gezeigten Blöcke (Anteil 0,70 bei MEDIUM, 0,35 bei PERFORMANCE); das ist gewollt („keine unsichtbare Animation ohne Nutzen“) und auf Frostfire sichtbar: dort fällt der Start ganz aus.
* **Überholen (Freigabe offen):** AP-06 führt das Bus-Ereignis `overtake` weiter als `BLOCKED`; die Zuschauer leiten es hier selbst aus dem Rang ab (Abschnitt 6), ohne den Rennablauf oder den Bus zu berühren. Wenn Sie das nicht wollen, `events.pass.gain` im Profil auf 0.
* **Meisterschaft:** `NOT IMPLEMENTED` (keine Tribüne in den Meisterschaftsbildern; die gehören der UI).
* **Splitscreen mit zwei Menschen:** die Logik behandelt jeden Menschen-Kart, aber die Engine wurde nicht mit zwei Menschen gefahren (`NOT TESTED`).
* **Autoplay-Abweichung:** die Szenen sind an Rennsekunden ausgerichtet; ein Pixelvergleich mit/ohne ist nicht belastbar (Abschnitt 9).
* **`game.project`:** nur gelesen, unverändert; das Capacity-Gate zeigt keine Änderung (höchster Wert 77,5 %).
