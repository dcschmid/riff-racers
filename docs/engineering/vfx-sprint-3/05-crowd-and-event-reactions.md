# Sprint 3 (Partikel-FX und lebende Strecken) — AP-17: Gruppenbasierte Zuschauerreaktionen und AP-18: Bühnenlicht, Banner und Dekoration (Kapitel 13)

Stand: 2026-11-20. Alle Zahlen stammen aus Läufen dieses Pakets (Werkzeuge in 11, Bilder und Rohdaten in `crowd/`) oder tragen ihre Herkunft. Fehlendes heißt `NOT MEASURED`, `NOT TESTED`, `NOT IMPLEMENTED` oder `BLOCKED`.

> **Nachtrag 2026-12-23:** Die Gruppensteuerung (Flächen, Ereignisse, Wellen, Vorrang) gilt weiter. Neu ist, was sie bewegt: kein Block springt mehr als Ganzes. Jede Person bewegt sich für sich in `game/render/crowd.vp`, eine Reaktion macht die Leute eines Blocks nur aufgeregter (`crowd_react`). Wippen (`oscillate`) und Sprunghöhe je Block (`hop`) aus diesem Dokument gibt es nicht mehr. Heutiger Stand: [crowd-lod](../../crowd-lod.md).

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

---

# 13. Licht und Banner (AP-18)

Stand: 2026-11-20. Alle Zahlen stammen aus Läufen dieses Pakets (Werkzeuge in 13.12, Bilder und Rohdaten in `stage/`) oder tragen ihre Herkunft. Fehlendes heißt `NOT MEASURED`, `NOT TESTED`, `NOT IMPLEMENTED` oder `BLOCKED`.

## 13.1 Kurzfassung

* **Status PASS, mit kleiner Wirkung und benannten Lücken.** Die drei Abnahmepunkte sind erfüllt (verstärkt echte Rennmomente: gemessen; kein neues verdecktes Hindernis und kein Renderproblem: gemessen und getestet; keine globale Render-Konfiguration geändert: Shader, `lighting.lua`, `game.project`, Modelle und Lebensdaten sind unberührt). Die Wirkung ist **bewusst ein Tonwert und kein Blitz**: ≈ +1 bis +3 % Bildhelligkeit auf der Spitze des Start-Schwalls, Banner mit 7 bis 11° zusätzlichem Ausschlag, Flammen bis +24 % größer (errechnet: `flame` · Schwall, nicht in Pixeln gemessen).
* **Gebaut sind vier Dinge, alle aus vorhandenen Zuständen des Rennens und keines an Takt oder Audio gebunden:** (1) der **Schwall** der Arena (AP-12/13) hat jetzt auf **allen fünf** Strecken ein eigenes, kleineres Profil (Cathedral, Thunderforge, Frostfire Run neu): Lichtinseln, emissive Akzente und Flammen antworten dort auf Start, letzte Runde und Ziel; (2) das **Überholen** ist ein kleiner vierter Auslöser (mit der Erkennung der Tribünen aus AP-17, `passes.lua`, einmal je 6 s); (3) die **Banner** (die `*-flag-*`-Fahnen: 5 auf Razorline Riot, 35 auf Cathedral, 28 auf Frostfire Run) bekommen beim Schwall ein **zweites, schnelleres Schwingen** auf ihrem ruhenden Drehpunkt, das auf ihr eigenes Schwingen addiert wird; (4) ein **Fehler im vorhandenen Schwingen der Banner** ist behoben (B-3).
* **Der gefundene Fehler (B-3):** `native_animation.lua` hat jede native Animation bei **jedem Wechsel der Energiestufe** abgebrochen und neu gestartet, auch bei Einträgen **ohne** `music_gain`, die die Energie gar nicht lesen. Ein Neustart läuft immer zum **unteren** Ende; ein Banner auf dem Weg nach oben kehrte dadurch mitten im Schwung um. Seit AP-13 passierte das bei den fünf Fahnen von Razorline Riot bei jeder Stufe des Schwalls; mit dem neuen Schwall auf Cathedral und Frostfire Run hätte es 63 Banner getroffen. **Im laufenden Spiel gemessen** (Sonde `CAPSWAY`): der erste Entwurf dieses Pakets (die Fahne breiter schwingen lassen, durch Neustart) zeigte eine Änderung des Schritts von 0,43 auf 3,34 Grad je Bild (das 7,8-fache); der Entwurf ist verworfen, der Fehler an der Wurzel behoben.
* **Das Flattern ist glatt, im Spiel gemessen:** Änderung des Schritts im Schwall gegenüber dem ruhigen Schwingen der Fahne selbst: **0,9- bis 3,0-fach** (zulässig bis 4,2-fach, errechnet aus der zusätzlichen Rate und Größe), in allen zwölf gemessenen Banner-Reihen ohne Sprung. Der Gesamtwinkel steigt von 20,6° auf bis zu 27,6° (Start Cathedral) bzw. 26,7° (Ziel Cathedral).
* **Keine Abhängigkeit von einem Audio-Takt (Schritt 5):** die neuen Reaktionen lesen nur Zustände des Rennens (`go_serial`, `laps`, `finished`, `position`, Abstand und `pit.state` der Karts); ein Quelltext-Wächter verbietet `audio`, `beat`, `bpm`, `music`, `clock` in `cheer.lua` und `passes.lua`, kein Profilschlüssel nennt einen Takt. Der vorhandene Puls `concert.y` im Shader (148-BPM-Zähler des Spiels, nicht die Musik: 110 BPM, AP-12) ist **unverändert**.
* **Sprint-2-Optionen respektiert:** `reduced_flashing` und `reduced_motion` senken den Schwall auf das 0,4-fache; unter `reduced_motion` gibt es **gar kein** zusätzliches Banner-Schwingen.
* **Last:** kein neues Objekt, keine Fabrik, kein Partikel, kein Draw-Call (`factory.create` in `life.lua` bleibt 3; Capacity-Gate unverändert, höchster Wert 77,5 %). CPU (Lua 5.4, Obergrenze): `cheer.step` 1,2 / 1,5 µs je Bild (ruhig / Schwall), `cheer.flutter` 0,55 µs, das zusätzliche Schwingen **≈ 1,2 µs je Banner und Bild**, nur während eines Schwalls (3 bis 5 s). Bildzeit und GPU: `NOT MEASURED`.

## 13.2 Inventar (Schritt 1)

Aus den echten Lebensdaten der fünf Strecken gelesen (`stage/inventory-life-entries.txt`, `stage/light-pools.txt`, `stage/banner-flame-distances.txt`):

| Strecke | Lichtinseln (alle mit `music`-Eintrag) | Flammen (flackernd / drehend) | Banner (`*-flag-*`) | sonstige Dekoration | Warnlampen (nicht angefasst) |
|---|---|---|---|---|---|
| Iron Chorus | 20 | 39 / 25 | 0 | Bühne, Kran, Gebläse | `iron-beacon` 4, `gate-lamp` 5 (zeitgesteuert) |
| Razorline Riot | 24 | 44 / 20 | **5** (`riot-flag-a/b`) | Embers 10, Kräne | `razor-beacon` 10 blinkend + 2, `gate-lamp` 6 |
| Cathedral Circuit | 11 (+ 5 Fensterlichter, AP-14, ohne `music`) | 34 | **35** (`cath-flag-a/b`) | 8 Hängelaternen, 4 Wasserbecken | `flame-jet` 2 (Gefahr) |
| Thunderforge | 17 | 7 | 0 (17 Windsäcke, kein Banner) | Kräne, Zug, Seilbahn | `tf-beacon` 7, Blitze 24 (Wetter) |
| Frostfire Run | 17 | 10 + 12 pulsierend | **28** (`ff-flag-a/b`) | 2 Drachenaugen, 3 Kettenschalen | `ff-beacon-lamp` 6, Flammenstrahlen (Gefahr) |

* **Lichtinseln** (`game/render/lighting.lua`, höchstens sechs je Bild, kein Echtzeitlicht): jede Insel einer Strecke hat einen `music`-Eintrag und liest die Energie (`1 − e + e · min(1,4, Energie)`): der Schwall hebt sie **ohne Codeänderung**, sobald die Strecke ein Schwall-Profil hat.
* **Emissive Akzente:** der Shader (`lowpoly.fp`) hebt emittierende Flächen um `1 + Energie · (0,3 + Puls · …)`; auch das liest die Energie.
* **Flammen:** nur die flackernden (`flicker`) wachsen mit dem Schwall (`cheer.boost`, Klasse `fire`).
* **Banner:** native `sweep`-Animationen **ohne `music_gain`**, Ausschlag 15 bis 25° (0,26 bis 0,44 rad), Eigenrate 0,50 bis 0,87 Hz (`stage/banner-rates.txt`). Die Stoffbahn ist 2,6 m (Cathedral), 3,7 m (Frostfire) und 3,0 m (Razorline) lang, die Stange 9 m hoch (Modelle: `assets/processed/metal/*.glb`).
* **Entfernung und Abdeckung** (Anteil der Straßenknoten mit mindestens einem Teil in 60 m): Banner Cathedral **83 %**, Frostfire **94 %**, Thunderforge (Windsäcke) 72 %, Razorline nur **8 %** (nächstes Banner 73 m von der Linie); Flammen Cathedral 86 %, Razorline 74 %, Iron 52 %, Frostfire 31 %, Thunderforge 12 %.
* **Warnlampen** (`*-beacon*`, `gate-lamp`, Gefahrenflammen) sind an die Zeitlinie der Gefahren gebunden und **werden nicht berührt**: ein Warnsignal darf weder gestört noch verstärkt noch verdeckt werden.

## 13.3 Befunde

* **B-1 Die Banner reagierten auf nichts.** Sie haben kein `music_gain`; auch auf Razorline Riot, wo es seit AP-13 einen Schwall gibt, bewegte er keine Fahne.
* **B-2 Drei von fünf Strecken hatten keinen Schwall.** Cathedral, Thunderforge und Frostfire Run hatten kein `cheer`-Profil: Lichtinseln, Akzente und Flammen standen bei Start, letzter Runde und Ziel ruhig.
* **B-3 Native Animationen wurden bei jedem Energiewechsel neu gestartet** (Abschnitt 13.1). Behoben in `native_animation.lua` (`follows_energy`); `tests/native_animation.lua` hält es fest. Das gilt für **alle** nativen Einträge ohne `music_gain` (Fahnen, Schwenkkräne, Boxencrews, Hängelaternen), nicht nur für Banner.
* **B-4 Die vier nativen Tribünen der Cathedral** (`sweep` mit `music_gain`) hätten den neuen Schwall mitgenommen, obwohl AP-17 das Publikum vom Schwall getrennt hat. Der native Zweig von `life.lua` gibt der Klasse `crowd` jetzt ebenfalls die Energie **ohne** Schwall.
* **B-5 Zwei Erkennungen von „Überholen“ wären entstanden.** Die der Tribünen (AP-17) wurde deshalb in `passes.lua` herausgezogen; Tribünen und Schwall lesen **dieselbe** Definition (Rang gewonnen und 0,6 s gehalten, überholter Kart ≤ 30 m, nicht in der Boxengasse, nicht in den ersten 8 s).
* **B-6 Der Takt im Shader ist kein Audio.** `clock.lua` zählt 148 BPM ab Rennstart (und sendet `beat` auf dem Bus), `presentation.lua` leitet daraus den Puls ab; die Musik hat 110 BPM ohne Phasenkopplung (AP-12). Nichts davon ist neu oder verändert; **neu gebaut wurde nichts, was diese Zähler liest.**

## 13.4 Entscheidung: was gebaut wird und was nicht

| Möglichkeit | Entscheidung | Grund |
|---|---|---|
| Schwall-Profil auch für Cathedral, Thunderforge, Frostfire (kleinere Zahlen) | **gebaut** | B-2; nutzt den vorhandenen, getesteten Weg; gemessen +1 bis +3 % Helligkeit |
| Überholen als kleiner Schwall | **gebaut** | vom Paket verlangt; liest nur Zustände; höchstens einer je 6 s, kleinster Wert (0,2) |
| Banner schwingen beim Schwall stärker | **gebaut**, als **Drehpunkt-Schwingen** | kein Neustart, kein neuer Zustand der Animation; glatt (13.9) |
| Das native Schwingen der Banner breiter machen (Neustart) | **verworfen** | im Spiel gemessen: Umkehr mitten im Schwung (B-3) |
| Fehler B-3 beheben | **gebaut** | gefunden, billig, betrifft nur Einträge, die die Energie nie gelesen haben |
| Echtzeitlicht, Schatten, neue Lichtinseln, Shader- oder `lighting.lua`-Änderung | **nein** | Paket und AP-12 verbieten globale Render-Änderungen; die Lichtinseln reagieren schon |
| Warnlampen, Gefahrenflammen, Blitze | **nein** | Warnsignale |
| Windsäcke (Thunderforge), Hängelaternen (Cathedral), Drachenaugen (Frostfire) bewegen | **nein** | keine Banner; Windsack und Laterne sind Wetter- bzw. Raumzeichen, die Drachenaugen pulsieren schon |
| Lichtpuls im Takt der Musik | **nein** | kein belegtes Taktsignal (AP-12, B-6) |
| Konfetti, neue Emitter | **nein** | Emitter stehen am Budget (AP-11); Konfetti gibt es seit AP-12 auf Iron Chorus |
| Meisterschaft | `NOT IMPLEMENTED` | keine Rennwelt in den Meisterschaftsbildern (UI, Sprint 2) |

## 13.5 Die wiederverwendbaren Regler (Controls)

Alles liegt im Profil `tracks.<id>.atmosphere.cheer` in `game/content/foundation/vfx.json`; eine neue Strecke bekommt Licht- und Bannerreaktionen, indem sie dieses Profil bekommt (**kein Code**, `./tools/assets data` erzeugt `vfx.lua`).

| Schlüssel | Bedeutung | Iron | Razorline | Cathedral | Thunderforge | Frostfire |
|---|---|---|---|---|---|---|
| `go`, `final_lap`, `finish` | Höhe des Schwalls bei Start, letzter Runde, Ziel | 0,8 / 0,45 / 1,1 | 0,5 / 0,35 / 0,8 | 0,45 / 0,3 / 0,7 | 0,5 / 0,35 / 0,8 | 0,5 / 0,35 / 0,8 |
| `pass`, `pass_cooldown` | Überholen (**neu**): Höhe, Mindestabstand in s | 0,25 / 6 | 0,2 / 6 | 0,2 / 6 | 0,2 / 6 | 0,2 / 6 |
| `route_landing` | Landung auf einer Abkürzung (AP-13) | — | 0,9 | — | — | — |
| `attack`, `decay` | Anstieg und Abfall (Zeitkonstanten) | 6 / 2,0 | 6 / 1,6 | 6 / 1,8 | 6 / 1,6 | 6 / 1,6 |
| `cap` | Deckel der Energie samt Schwall | 1,6 | 1,3 | 1,25 | 1,3 | 1,3 |
| `energy` | Anteil des Schwalls, den die Energie (Lichtinseln, Akzente) nimmt | 1 | 0,5 | 0,5 | 0,5 | 0,5 |
| `flame` | Flackerflammen wachsen um `flame · Schwall` | 0,45 | 0,5 | 0,35 | 0,4 | 0,4 |
| `banner` (**neu**) | zusätzliches Schwingen der Fahnen als Anteil ihres Ausschlags (Deckel 0,6) | — | 1,0 | 1,0 | — | 1,0 |
| `calm` | Faktor bei `reduced_flashing` / `reduced_motion` | 0,4 | 0,4 | 0,4 | 0,4 | 0,4 |

Die Höhe des Schwalls steigt nicht sofort: bei GO erreicht er 0,35 bis 0,38, beim Ziel 0,52 bis 0,59 (Engine, `stage/swell-per-scene.json`), bei einem Überholen 0,15.

**Entwicklungsschalter** (nur Entwicklungsbauweise, in einer Auslieferung unwirksam): `racing.cap_fx_arena_off=cheer` nimmt den **ganzen** Schwall einer Strecke weg (Vorher-Stand für Cathedral, Thunderforge, Frostfire); `racing.cap_stage_off=1|pass|banner` nimmt nur die zwei Zutaten dieses Pakets weg (Vorher-Stand für Iron Chorus und Razorline Riot); `racing.cap_sway=1` schaltet die Sonde `CAPSWAY` ein.

## 13.6 Umsetzung

| Datei | Änderung |
|---|---|
| `game/core/environment/passes.lua` (neu) | die eine Definition von „Überholen“ (aus `crowd.lua` herausgezogen, Verhalten gleich: 2 005 Prüfungen von `vfx_crowd` bestehen unverändert) |
| `game/core/environment/cheer.lua` | Auslöser `pass` mit Abklingzeit (nie im Countdown, nie in einer Wiedergabe, nur Menschen), `M.flutter(session)` (Schwall mal `banner`, Deckel `FLUTTER_MAX` = 0,6, 0 unter `reduced_motion`), Schalter `cap_stage_off` |
| `game/core/environment/life.lua` | `M.banner(asset)` (nur `*-flag-*`, **keine Klasse**: nie ausgedünnt, versteckt oder angehoben), `flutter_sway` (`item.base · Drehung(extra)` auf dem Drehpunkt, Rate 2,3-fach der Eigenrate, höchstens ≈ 2,0 Hz, Größe `flutter · Ausschlag`; mit Schwall 0 wird der Drehpunkt einmal zurückgesetzt), Energie ohne Schwall auch für native Publikumstribünen, Haken `sway_probe` |
| `game/core/environment/native_animation.lua` | `follows_energy`: ein Eintrag ohne `music_gain` wird bei Energiewechsel **nicht** abgebrochen und neu gestartet (B-3) |
| `game/content/foundation/vfx.json`, `vfx.lua` | Profile (13.5) |
| `game/main/devcap.lua` | Sonde `CAPSWAY` (nur Entwicklung, `racing.cap_sway=1`) |

**Warum das Schwingen auf dem Drehpunkt liegt:** jede native `sweep`-Fahne hängt an einem ruhenden Drehpunkt (`item.pivot`, `life.new`). Das Flattern dreht diesen Drehpunkt um `flutter · Ausschlag · sin(2π · 2,3 · Eigenrate · t + Phase)`; die native Animation des Kindobjekts läuft **unberührt** weiter, die Summe beider Schwingungen ist glatt, weil nichts neu gestartet wird.

## 13.7 Stroboskop, Blendung, Durchdringung, harte Animation (Schritt 4)

| Punkt | Maß | Beleg |
|---|---|---|
| Stroboskop | kein Blitz: der Schwall steigt mit der Zeitkonstante 1/6 s und fällt in 1,6 bis 2,0 s; Überholen höchstens alle 6 s (0,17 Hz); das Flattern schwingt mit höchstens 2,0 Hz (`banner-rates.txt`), ist Bewegung und kein Hell-Dunkel-Wechsel | Profil, Test 2 und 4 |
| Blendung | Bildhelligkeit **+1 bis +3 %** auf der Spitze des Start-Schwalls, nach 2 s ≤ +0,8 % (13.9); Energie nie über `cap` (1,25 bis 1,6, die Lichtinseln klemmen bei 1,4) | `stage/luma-*.json` |
| Durchdringung der Strecke | Stoffbahn 2,6 bis 3,7 m an 9 m hoher Stange; bei der größten Summe (1,6-facher Ausschlag) bleibt die Spitze jedes Banners **≥ 3,7 m** vom Straßenrand entfernt (Razorline 3,7 m, Cathedral 6,7 m, Frostfire 7,1 m; ohne Flattern 4,3 / 7,1 / 7,7 m); höchstens 0,6 m gehen verloren | `stage/banner-clearance.txt`, Test 6 (die Längen sind gegen die GLB-Dateien gepinnt) |
| harte Animation | kein Sprung, kein Neustart; Änderung des Schritts 0,9- bis 3,0-fach (Grenze 4,2) | 13.9 |
| `reduced_flashing` / `reduced_motion` | Schwall ×0,4; unter `reduced_motion` kein zusätzliches Banner-Schwingen | Test 3 und 4 (Lua); in der Engine `NOT TESTED` |
| Rennton | nichts liest oder schreibt Audio, Musik oder die Ereignisse des Audio-Busses | Wächter `test_vfx_stage.py` |

## 13.8 Keine Audio-Beat-Ereignisse (Schritt 5)

* **Was es gibt:** `game/core/audio/clock.lua` zählt Schläge aus `Rennuhr · bpm / 60` (148 BPM, für alle fünf Strecken) und sendet `beat` auf den Bus; `presentation.lua` leitet daraus `pulse = exp(−(Schlag mod 1) · 7)` ab (0 unter `reduced_flashing`). **Das ist keine Analyse der Musik**: sie hat nach AP-12 110 BPM (Autokorrelation), die Phase ist nicht gekoppelt.
* **Was die neuen Reaktionen lesen:** nur Rennzustände (`race.go_serial`, `race.phase`, `race.elapsed`, `drivers[i].laps/finished/position`, `karts[i].x/z/grounded/pit.state`, `session.rewind_playback`) und Einstellungen (`accessibility.reduced_*`). `cheer.lua` und `passes.lua` enthalten die Wörter `audio`, `beat`, `bpm`, `music`, `clock`, `events.`, `math.random`, `RR_EV` **nicht** (Wächter), das Profil nennt weder Takt noch Rhythmus noch Audio (Wächter und `tests/vfx_stage.lua` 1).
* **Was unverändert bleibt:** der Puls im Shader und die `music.pulse`-Einträge der Lichtinseln: sie hängen am 148-BPM-Zähler, nicht an einem Audio-Ereignis. Wer das für irreführend hält, entscheidet darüber getrennt (AP-12, Hinweis an den Auftraggeber).

## 13.9 Belege: vorher / nachher je betroffener Strecke

**Methode.** Derselbe Build, dieselbe Saat (731), zwölf Karts, Autoplay, Vulkan auf der Radeon 890M, 60 Bilder je Sekunde, ausgerichtet an der HUD-Uhr (`tools/vfx_razor_ab.py ... hud`), Bildschirmsperre geprüft (`kscreenlocker_` = 0). **Aus** = der Stand vor diesem Paket im selben Build: `racing.cap_fx_arena_off=cheer` auf Cathedral, Thunderforge, Frostfire (dort gab es keinen Schwall); `racing.cap_stage_off=1` auf Razorline Riot (Schwall ja, aber ohne Überholen und Flattern). Szenen: `stage_go_*` (Start, 9 s ab der Zählung), `stage_pass_cath` (Überholen bei 71,5 s), `stage_finish_*` (Zieleinlauf nach einer Runde), 1280×720 je „aus“ und „an“, dazu 1280×800 „an“. Alle 29 vollständigen Läufe (18 Paare der ersten Reihe, 4 Wiederholungen mit der erweiterten Sonde, 7 Filme in 1280×800): 0 Fehler (außer der bekannten Socket-Meldung), alle Medienprüfungen PASS; ein „aus“-Lauf (Frostfire, Start) blieb beim Engine-Start hängen (240 s ohne `countdown`, kein Fehler im Spiel) und wurde wiederholt. Beide Zustände laufen nach dem Start nicht deckungsgleich weiter (die Autoplay-KI weicht ab): **Bildvergleiche nach dem Start sind Bildfolgen, keine Pixeldifferenzen.**

| Szene | Schwall (Spitze, Engine) | Bilder | Bildhelligkeit an gegen aus (Kontrolle im Countdown) |
|---|---|---|---|
| Cathedral, Start | 0,35 | `stage/go-cath-off-on-720.jpg`, `go-cath-banner-crop-off-on-720.jpg`, `go-cath-800.jpg` | +1,96 % bei +0,3 s, +1,86 % (+0,6), +1,15 % (+1,0), +0,18 % (+2,0); Kontrolle −0,00 % |
| Frostfire Run, Start | 0,38 | `go-ff-off-on-720.jpg`, `go-ff-800.jpg` | +2,00 %, +1,25 %, +1,28 %, +0,22 %; Kontrolle −0,09 % |
| Thunderforge, Start | 0,38 | `go-tf-off-on-720.jpg`, `go-tf-800.jpg` | +2,62 %, +2,84 %, +1,30 %, +0,76 %; Kontrolle +0,29 % |
| Razorline Riot, Start (Schwall in beiden; nur die Fahnen) | 0,38 | `go-razor-off-on-720.jpg`, `go-razor-800.jpg` | +2,02 %, +0,11 %, +1,48 %, −0,10 % bei **gleichem** Schwall: das ist die Streuung der Methode (Abweichung der KI), also **unter ≈ 2 % nach dem Start kein Befund** |
| Cathedral, Überholen | 0,15 | `pass-cath-off-on-720.jpg` | `NOT MEASURED` (Wirkung klein: Fahnen ≤ 15 % Zusatz, Helligkeit < 1 %) |
| Cathedral, Ziel | 0,53 | `finish-cath-off-on-720.jpg`, `finish-cath-800.jpg` | `NOT MEASURED` (siehe unten) |
| Frostfire, Ziel | 0,59 | `finish-ff-off-on-720.jpg`, `finish-ff-800.jpg` | `NOT MEASURED` |
| Razorline, Ziel | 0,58 | `finish-razor-off-on-720.jpg`, `finish-razor-800.jpg` | `NOT MEASURED` |
| Thunderforge, Ziel | 0,59 | `finish-tf-off-on-720.jpg` | `NOT MEASURED` |

**Warum es für das Ziel keine Helligkeitszahl gibt:** beim Durchfahren des Ziel-Bogens ändert sich die Bildhelligkeit in beiden Läufen um das 1,8-fache innerhalb von 1,5 s (138 auf 75); der Lauf „an“ und der Lauf „aus“ liegen auf der Uhr bis zu 0,1 bis 0,3 s auseinander, und bei dieser Steilheit macht das allein bis zu 20 % Unterschied (gemessen: +21 % bei +102,3 s, aber auch +1 % davor und danach). Eine Zahl daraus wäre erfunden. Aus dem Start (dort ist die Ausrichtung auf 0,05 s genau und die Kontrolle im Countdown identisch) folgt linear: bei 0,53 bis 0,59 etwa +3 %, im Bereich der Messung von AP-12 (+3 bis +6 % in der Bühnenzone).

**Was die Bilder zeigen:** die Fahne der Cathedral steht im „an“-Bild stärker gedreht, die Flamme daneben ist größer (`go-cath-banner-crop-off-on-720.jpg`, Zeilen 2 bis 4); auf Frostfire Run schlägt die rote Fahne rechts der Straße im „an“-Bild um einige Grad weiter aus. Der Unterschied ist **klein und ruhig**: ein Zuschauer sieht keinen Sprung, wohl aber, dass die Arena „mitgeht“. HUD, Hinweistexte („GO!“, „FINISH 1ST“), Gegner, Fahrbahn, Warnschilder und Zeiger bleiben in allen Bildern frei.

**Das Flattern im Spiel gemessen** (`stage/sway-banners-total.json`, Sonde `CAPSWAY`, drei Banner je Szene, ein Wert je Bild: Winkel des eigenen Schwingens **plus** Zusatz auf dem Drehpunkt):

| Szene | Banner | Gesamtwinkel ruhig → im Schwall (Grad) | größter Zusatz | Änderung des Schritts im Schwall / ruhig | Sprung |
|---|---|---|---|---|---|
| Cathedral, Start | 3 | 17,2 → 21,5 · 20,6 → 27,6 · 20,6 → 24,9 | 7,2° | 1,66 · 1,52 · 1,06 | nein |
| Frostfire, Start | 3 | 18,3 → 24,3 · 18,3 → 20,6 · 21,8 → 26,3 | 8,3° | 2,93 · 2,08 · 3,04 | nein |
| Razorline, Start | 3 | 14,9 → 18,2 · 21,8 → 23,7 · 18,3 → 24,2 | 8,3° | 1,98 · 1,55 · 1,80 | nein |
| Cathedral, ganze Runde (vier Schwälle) | 3 | 17,2 → 21,5 · 20,6 → 27,5 · 20,6 → 26,7 | 11,1° | 0,97 · 0,91 · 0,90 | nein |

Das Urteil `kein Sprung` verlangt höchstens das 3,3-fache des größten Schritts und das 5-fache der größten Änderung des Schritts im ruhigen Schwingen derselben Fahne (errechnet: das Zusatzschwingen hat 2,3-fache Rate und höchstens 0,6 Ausschlag, also höchstens 1 + 0,6 · 2,3² = 4,2-fache Änderung). **Der verworfene erste Entwurf lag bei dem 7,8-fachen** (0,43 auf 3,34 Grad je Bild; die Rohdaten dieses ersten Laufs wurden nicht aufbewahrt, die Werte stehen hier aus der Sitzung).

## 13.10 Tests

`tests/vfx_stage.lua` (reine Lua-Logik gegen den **echten** Code von `cheer`, `passes`, `native_animation`, `life` und die **echten** Banner-Einträge): **PASS, 766 Prüfungen (0,2 s)**; `tests/test_vfx_stage.py`: 6 Wächter; `tests/native_animation.lua` um den Fall „ohne `music_gain` kein Neustart“ erweitert (PASS); `vfx_crowd` (2 005) und `vfx_arena` (88) bestehen nach dem Herausziehen von `passes.lua` unverändert.

| Abschnitt | Prüft |
|---|---|
| 1 Daten | jede Strecke hat ein Profil; Ziel ≥ Start ≥ letzte Runde ≥ Überholen > 0; Abklingzeit 4 bis 12 s; Deckel, Anstieg, Abfall, Faktor sinnvoll; **Banner-Anteil genau dort, wo die Strecke Banner hat** (0 / 5 / 35 / 0 / 28 aus den Lebensdaten); kein Wort für Takt, Beat, Audio |
| 2 Überholen | je Strecke: ein Überholen hebt den Schwall auf etwa seinen Wert und er stirbt ab; ein zweites innerhalb der Abklingzeit zählt nicht, danach wieder; nicht in den ersten 8 s, nicht aus der Boxengasse, nicht aus 120 m, nicht ohne gehaltenen Rang, nicht in einer Wiedergabe, nicht in der Pause, nicht für KI-Karts, nicht im Countdown; Neustart vergisst Ränge und Abklingzeit; Tribünen und Schwall nutzen dieselbe Definition |
| 3 Flattern | Schwall mal Anteil, Deckel 0,6, 0 ohne Schwall, ohne Anteil, ohne Profil, unter `reduced_motion`; `reduced_flashing` mindert es mit dem Schwall; **der Anteil ist ein Regler** (halber Anteil, halbes Flattern) |
| 4 Drehpunkt-Schwingen | mit dem **echten** `life.step` und den echten Bannern: Zusatz zwischen einem Zehntel und 0,6 des Ausschlags, **kein Sprung** (< 0,25 Ausschlag je Bild), startet bei null, die native Animation **wird nie abgebrochen**, Drehpunkte anderer Teile bleiben unberührt, nach dem Schwall steht der Drehpunkt wieder auf seiner Drehung; `reduced_motion`, Pause und Neustart; **eine sweepende Publikumstribüne nimmt den Schwall nicht, eine Laterne mit gleichem `music_gain` schon**; Iron Chorus und Thunderforge drehen keinen Drehpunkt |
| 6 Durchdringung | die Spitze jedes Banners bleibt bei der größten Summe ≥ 3 m vom Straßenrand; das Flattern kostet höchstens 1,5 m Abstand |
| Wächter (Python) | Quelltext von `cheer.lua`/`passes.lua` ohne Audio, Takt, Uhr, Zufall; `passes.lua` schreibt nur eigene Tabellen; Tribünen und Schwall rufen `passes.step`; nur Banner bekommen das Flattern, `life.lua` behält seine drei `factory.create`; `native_animation.lua` kennt kein `flutter`; **die Stofflängen des Tests sind die der Modelle** (GLB-Köpfe und Generator) |

**Mutationsprüfung.** 21 absichtliche Fehler (Flattern ohne Größe, ohne Deckel, auf jedem Drehpunkt, Drehpunkt nicht zurückgesetzt, Neustart behält Drehung, zu schnelles Flattern, native Animation folgt immer der Energie, kein `reduced_motion`, keine Abklingzeit, Überholen im Countdown und in der Wiedergabe, Publikum nimmt den Schwall, Boxengasse, Abstand, Haltezeit und Startgewühl ignoriert, Windsack als Banner, Anteil ignoriert, Überholen mit der Höhe von GO, Neustart behält Abklingzeit, Überholen für KI-Karts): **alle werden gefangen**. Drei überlebten zuerst (Publikumstribüne, Startgewühl, Anteil) und führten zu schärferen Tests; ein Schutz gegen die Pause (`not paused`) war nicht prüfbar, weil bei Pause weder Uhr noch Schwall laufen: er wurde **entfernt**.

Zusätzlich angepasst, weil sie den neuen Schlüssel oder die fünf Profile kannten: `tests/test_vfx_arena.py`, `test_vfx_razor.py`, `test_vfx_depth.py`, `test_vfx_frost.py`, `tests/vfx_arena.lua`, `tests/test_validate_suite.py` (128 Module).

**Gesamtlauf:** `./tools/defold build` 0 Fehler; `./tools/defold smoke`: `RUNTIME PASS` (fünf Fahrer, Bullet-Rampen, drei gültige Runden; Xvfb, also **kein** GPU-Leistungstest); `./tools/validate`: **PASS** in 695 s (136 Lua-Module, 492 Lua-Dateien, 491 Python-Tests, `vfx_stage PASS: 766 checks` als 128. Modul). Der erste Lauf von `validate` fand **fünf veraltete Festlegungen** in älteren Tests (sie nahmen an, Cathedral, Thunderforge und Frostfire hätten keinen Schwall, und eine Attrappe kannte `cheer.flutter` nicht): angepasst, danach der volle Lauf grün.

**Nicht getestet:** Co-op-Splitscreen mit zwei Menschen in der Engine, `reduced_flashing`/`reduced_motion` in der Engine (im Lua-Test belegt), OpenGL, die Riff-Rewind-Wiedergabe in der Engine, ein Film des Überholens auf Iron Chorus (dort nur die Zutat „Überholen“, im Lua-Test belegt), Helligkeit im Ziel (13.9), Bildzeit und GPU-Zeit.

## 13.11 Last

| Größe | Wert | Herkunft |
|---|---|---|
| neue Spielobjekte, Modelle, Fabriken, Partikel, Draw-Calls | **0** | `factory.create` in `life.lua` bleibt 3 (Wächter); Capacity-Gate: alle Status OK, höchster Wert **77,5 %** (wie vor dem Paket) |
| `cheer.step` je Bild | 1,19 µs ruhig, 1,54 µs im Schwall | `tools/vfx_surface_bench.lua`, Lua 5.4 (Obergrenze), auf einem durch einen fremden Dienst ausgelasteten Rechner (Streuung ≈ ± 30 %) |
| `cheer.flutter` je Bild | 0,55 µs | dito |
| zusätzliches Schwingen | ≈ 1,2 µs je Banner und Bild (35 Banner: ≈ 44 µs), nur während eines Schwalls | dito, `life.step` nur der Banner: 29 µs ruhig, 73 µs im Schwall |
| zusätzliche Engine-Aufrufe | ein `go.set_rotation` je Banner und Bild **nur im Schwall** (3 bis 5 s je Ereignis); `go.cancel_animations` und `go.animate` **weniger** als vorher | `life.lua`, `native_animation.lua`; der Engine-Aufruf selbst ist im Bench ein Platzhalter: `NOT MEASURED` |
| Bildzeit, GPU-Zeit, Speicher | `NOT MEASURED` | kein neues Objekt, keine Änderung am Renderpfad |

## 13.12 Dateien, Befehle, Rollback

| Datei | Art |
|---|---|
| `game/core/environment/passes.lua` | neu |
| `game/core/environment/{cheer,crowd,life,native_animation}.lua`, `game/main/devcap.lua` | geändert |
| `game/content/foundation/vfx.json`, `vfx.lua` | geändert (Profile) |
| `tests/vfx_stage.lua`, `tests/test_vfx_stage.py` | neu; `tests/native_animation.lua`, `tests/vfx_crowd.lua`, `vfx_arena.lua`, `test_vfx_arena/razor/depth/frost.py`, `test_validate_suite.py`, `tools/validation/lua_modules.py` angepasst |
| `tools/vfx_stage_sway.py`, `tools/vfx_stage_luma.py` | neu (Sonde auswerten, Helligkeit an gegen aus) |
| `tools/vfx_razor_ab.py`, `tools/vfx_surface_bench.lua` | Szenen `stage_*`, Ergebnisfeld `sway`; CPU-Block am Ende |
| `docs/engineering/vfx-sprint-3/05-…md` (dieses Kapitel), `stage/` | Dokumentation, Bilder, Rohdaten |

```
python3 tools/validation/run_lua.py tests/vfx_stage.lua
python3 tools/vfx_razor_ab.py run --scene stage_go_cath|stage_pass_cath|stage_finish_cath|stage_go_ff|stage_finish_ff|stage_go_tf|stage_finish_tf|stage_go_razor|stage_finish_razor --label on|off --out <dir> [--size 1280x800] [--extra racing.cap_sway=1]
python3 tools/vfx_razor_ab.py hud --scene <scene> --dir <dir>
python3 tools/vfx_stage_sway.py <dir>/<scene>_on.json            # Exit 1, wenn ein Banner springt
python3 tools/vfx_stage_luma.py --on A_on.mp4 --off A_off.mp4 --on-last 6.3 --off-last 6.26 --times=-0.5,0.3,0.6,1,2,4
```

**Rollback.** `git revert` der Commits dieses Pakets (Code, Tests, Werkzeuge, Dokumentation getrennt). Das nimmt auch die Korrektur B-3 zurück. Ohne Zurücknehmen: `racing.cap_fx_arena_off=cheer` (der ganze Schwall einer Strecke), `racing.cap_stage_off=1|pass|banner` (nur die Zutaten dieses Pakets), oder im Profil `banner`/`pass` entfernen bzw. `pass` auf 0 (der Test pinnt 0 < `pass`).

## 13.13 Grenzen und offene Entscheidungen

* **Die Wirkung ist klein, absichtlich.** Helligkeit ≈ +1 bis +3 %, Fahnen bis 11° zusätzlich, das Überholen kaum sichtbar (Schwall 0,15). Wer es **deutlicher** will, ändert Zahlen im Profil (`finish`, `go`, `banner`, `flame`; Deckel 1,6 Energie, 0,6 Flattern): eine Zeile je Zahl, kein Code. Ich habe es nicht lauter gemacht, weil die Pakete Blendung und harte Animation ausschließen und kein Maßstab für „zu hell“ vorliegt (die Schwelle, ab der die Straßenlichter blenden, ist `NOT MEASURED`).
* **Thunderforge** hat nur Licht und Flammen (sieben, weit weg): der Effekt liegt bei +2,6 bis +2,8 %, nahe an der Messgrenze; die Windsäcke bewegen sich nicht mit.
* **Razorline Riot** hat nur fünf Fahnen, die erste 73 m von der Linie; das Flattern ist dort selten im Bild (8 % der Strecke haben eine Fahne in 60 m).
* **Banner auf Iron Chorus** gibt es nicht; dort wirkt nur das neue Überholen. Ohne Film (`NOT TESTED` in der Engine).
* **Der Takt im Shader** (148 BPM aus der Rennuhr, nicht Audio) bleibt wie er ist (13.8).
* **Fremde Last:** die Messungen liefen auf einem Rechner, den ein fremder Dienst (`llama-server`, ≈ 6 Kerne) auslastete; die CPU-Zahlen streuen deshalb um etwa ± 30 %, die Helligkeitsvergleiche und die Winkelreihen sind davon nicht betroffen (sie zählen Bilder, nicht Zeit).

