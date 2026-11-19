# Sprint 3 (Partikel-FX und lebende Strecken) — Metal-Welt-Effekte: AP-12 Iron Chorus, Arena-Atmosphäre

Stand: 2026-11-19. Paket AP-12 (Phase D, Größe S). Dieses Dokument wächst mit den Streckenpaketen AP-13 bis AP-16 (je ein Abschnitt je Strecke); AP-12 ist der erste. Alle Zahlen stammen aus Läufen dieses Pakets (Werkzeuge in Abschnitt 11, Rohdaten in `iron-chorus/`) oder tragen ihre Herkunft. Fehlendes heißt `NOT MEASURED`, `NOT TESTED` oder `NOT IMPLEMENTED`.

# 1. Iron Chorus

## 1.1 Kurzfassung

* **Gebaut sind zwei Dinge, beide von Rennereignissen ausgelöst und keines an einen Takt gebunden:** (1) die **Arena-Antwort**: bei GO, beim Beginn der letzten Runde eines Menschen-Karts und beim Zieleinlauf eines Menschen-Karts schwillt die Musikenergie an, die Publikum, Flammentürme, emissive Akzente und die Bühnen-Lichtinseln schon lesen: **Lichtpuls, Publikumssprung, Flammenaufflackern in einem**; (2) **Konfetti** über dem Menschen-Kart, der die Zielflagge nimmt.
* **Taktsignal: es gibt keines, das zur hörbaren Musik passt (gemessen).** Das Spiel hat einen sichtbaren Takt von **148 BPM** (die Weltkonstante `music.bpm` der Metal-Welt, ein Platzhalter aus der Mureka-Planung, **für alle fünf Strecken gleich**); die hörbare Musik von Iron Chorus (`w01_01_iron_chorus.ogg`, ACE-Step, „human review pending“) läuft stabil mit **110 BPM** (Autokorrelation der Einsatzkurve: 0,95 bei 110; jedes 20-s-Fenster der 146,7-s-Schleife ergibt 110; **keine** Periodizität bei 148: −0,075 gegen eine Rauschuntergrenze von −0,073) und beginnt beim ersten Abspielen, **nicht** beim Rennstart. Deshalb **keine** Beat-Wirkung: weder neu noch angebunden.
* **Bestehende Beat-Wirkungen blieben unberührt** (Abschnitt 1.3): sie laufen auf dem sichtbaren 148-BPM-Takt, den die Projektdokumentation ausdrücklich unabhängig von der Musik nennt; **das ist ein Hinweis an Sie, keine Änderung** (Abschnitt 1.11).
* **Kosten:** kein Emitter, kein neues Objekt, kein Shader, keine Renderdatei: die Arena-Antwort ist ein Zahlenwert (0,5 µs je Bild), das Konfetti nutzt den **vorhandenen Funkenpool** (14 von 18 Einträgen, 1,5 s lang, **einmal** je Rennen und Menschen-Kart). Streckengeometrie, Gates, Hindernisse, HUD und KI sind unverändert.

## 1.2 Quellen gelesen

| Quelle | Inhalt für dieses Paket |
|---|---|
| `docs/worlds/iron-chorus.md` (Track-Doku, V6, **eingefroren**) | 1,95-km-Festivalrund um die **Main Stage** mit dem 85 m hohen **Skull Titan**, LED-Wand, 40 Flammentürmen; heller Tag in Rot, Orange und Anthrazit mit elektrischem Blau und Violett; sieben Abschnitte; „Change it only for a real bug … never for another look pass“ (Layout, Dekoration, Kit) |
| `docs/iron-chorus-gameplay-pass.md`, `docs/iron-chorus-world-life.md` | Bühnen-Pyro (zwei Flammenstrahlen, Falle), Hebe-Schranken, Schmiedepressen; Lebensdaten (Publikum, Gebläse, Kran, Pfanne) |
| `audio-handoff/references/WORLD-01_metal-world-1_BIBLE_DE.md` im Ordner „ audio-handoff“ (mit **führendem Leerzeichen**, Wurzel des Repositorys; Metal-Welt-Bibel, Entwurf vom 31.10.) | Iron Chorus: „monumentale Open-Air-Metal-Arena“, Palette **Charcoal / Ember Orange / Brushed Steel / Gold**, Hero-Moment „Einstieg durch die riesige Metal-Arena … vor einer jubelnden Haupttribüne“; die Bibel sagt selbst, ihre Einzelheiten seien **Vorschläge**, keine Bestandstatsachen |
| Concept Art | **im Repository nicht gefunden** (`NOT FOUND`): es gibt die Streckenkarte `assets/processed/ui/iron-chorus.png`, Engine-Bilder in `docs/` und `docs/images/weather/` und die Fahrbilder dieses Pakets; die Identität des Spiels ist die der Track-Doku (heller Festival-Tag), nicht die rostrote Schlucht der Bibel |
| `game/worlds/metal/iron_chorus_overlay.lua`, `life.json`, `world.lua` | Lichtinseln, Aussehen, Lebensdaten, Weltmusik 148 BPM |

## 1.3 Bestand: Lichter, Bühne, Publikum, Partikel

| Ebene | Was es gibt (Quelle) | Reagiert auf |
|---|---|---|
| Bühne | Main Stage mit Skull Titan, LED-Wand „RIFF RACERS“, Lichtgerüst mit Lampen und Schädel-Bannern, Start-/Zielbogen (Kit `main-stage-titan.glb` u. a.) | statisch; die LED-Wand und die emissiven Akzente leuchten mit der **Musikenergie** (`concert.x`, Shader `lowpoly.fp`) |
| Lichtinseln (nur Shader, keine echten Lichter) | 14 Regeln (`iron_chorus_overlay.lua`): Titan, Schmiedewand und -presse, Ofen, Portal, Lavabecken, Sprungbogen, Backstage-Halle, Riesengitarre, Lautsprechertürme, Flammenträger, Verstärkerwände; **fünf** mit `music` (Titan, Pressenrahmen, Sprungbogen, Backstage, Gitarre) | Musikenergie **und** den Taktpuls (148 BPM, sichtbarer Takt) |
| Flammen | 41 `flame-big` (39 Flackern, 2 Falle) und 27 `flame-core` (25 Drehung, 2 Falle) als Bühnen- und Türme-Dekoration; dazu die Umgebungs-Emitter der Strecke (Glut 39, Rauch 41, Funken 4, `04`-Inventar in `01-vfx-audit.md`) | Musikenergie (Flackern `music_gain` 0,6), Qualitätsstufe, Entfernung |
| Publikum | 11 bewegte Blöcke (`crowd-block-a` 5, `-b` 6, Schwingung, `music_gain` 1,6) vor den statischen Tribünen | Musikenergie, sichtbarer Takt (`bpm_sync`) |
| Mechanik | Pressen, Hebe-Schranken, Gebläse, Gitarre-Monolith, Kran, Pfanne, Riesenrad, Luftschiff, Boxenmannschaft | Rennuhr, nicht Takt |
| Fallen-Feuer | zwei Bühnen-Flammenstrahlen (`stage_jet_1/2`), Lampen und Leuchtfeuer | Spielstand der Falle, **Gameplay, unberührt** |
| Start | Startrauch der Karts (`start_fx.lua`) | Gaspedal in der Einführung |
| **Start-/Zielreaktion** | **keine** (nur ein Publikum, das bei **vorbeifahrenden Karts** höher springt, ist in `motion.lua` als `cheer` vorgesehen; Iron Chorus nutzt es nicht) | — |

**Lücke, aus der die zwei Wirkungen entstehen:** die Arena reagiert auf Musik und auf nichts im Rennen. Start, letzte Runde und Zielflagge, die Höhepunkte eines Rennens, haben **keine** Antwort der Bühne, des Publikums oder der Flammen.

## 1.4 Der Takt: gemessen, nicht angenommen

| Messung | Ergebnis |
|---|---|
| sichtbarer Takt des Spiels | `world.music.bpm = 148` (`game/worlds/metal/world.lua`), derselbe Wert für **alle fünf** Strecken (die je Strecke in `tracks.json` genannten 148 / 176 / 74 / 120 wirken auf die Bildwirkung **nicht**); `game/core/audio/clock.lua` zählt ihn ab Rennstart |
| hörbare Musik | Datei `assets/audio/processed/music/gaf/w01_01_iron_chorus.ogg`, `music.json`: Schleife 0 bis 146,72 s, „Provisional local ACE-Step; human review pending“, `loop_boundaries: null` |
| Tempo der Musik | Autokorrelation der Einsatzkurve (log-Spektralfluss, 22,05 kHz): Spitze bei **110 BPM (0,95)**, dazu die Hälfte 55 (0,93) und das Doppelte 220 (0,71); bei **148 BPM −0,075** (Rauschen im Mittel −0,073); **jedes** der 13 20-s-Fenster der Schleife (Schritt 10 s) ergibt **110 BPM** |
| Phase | die Musik **startet beim ersten Abspielen** und wird weder bei GO noch je Runde neu gestartet (`docs/AUDIO_SOUNDTRACK_INTEGRATION.md`: „Native race cues loop from first play and do not restart per lap or on GO … no beat-sync claim“) |
| Schluss | die Musik hat ein stabiles Tempo (110 BPM), der sichtbare Takt 148 BPM verhält sich dazu wie 1,35 : 1 (etwa 4 : 3), und die Phase ist **nicht gekoppelt**: **ein Rhythmus-Effekt wäre eine Behauptung ohne Beleg** |

Methode und Zahlen sind mit `python3 tools/vfx_music_tempo.py` wiederholbar (Rohdaten: `iron-chorus/music-tempo.json`).

## 1.5 Entscheidung: was gebaut wird und was nicht

| Kandidat | Entscheidung | Grund |
|---|---|---|
| **A. Arena-Antwort** (Lichtpuls, Publikum, Flammen) auf GO / letzte Runde / Ziel | **gebaut** | liest vorhandene Zustände, kostet einen Zahlenwert, nutzt die vorhandenen Wege (Energie-Lesung der Lichtinseln, des Publikums, der Flammen, der emissiven Akzente), kein Takt |
| **B. Konfetti** beim Zieleinlauf | **gebaut** | der Funkenpool trägt das flache, taumelnde Stück (AP-09) schon; 14 Stücke, 1,5 s, einmal je Rennen; verdeckt kein Warnsignal (im Ziel gibt es keines) |
| Lichtpuls im Takt der Musik / Publikum im Takt | **nein** | kein belegtes Taktsignal (1.4) |
| Bühnen-Pyro-Stoß bei GO mit neuen Emittern | **nein** | die Umgebungs-Emitter stehen auf Iron Chorus **am Budget** (26 von 26 Effekten, AP-11); ein neuer Stoß braucht Plätze, die es nicht gibt; die Falle `stage_jet` ist Gameplay |
| Änderung in `lighting.lua` / Shadern | **nein** | die Aufgabe verbietet globale Render-/Shader-Änderungen; die Lichtinseln lesen die Energie schon |
| Änderung der Lebensdaten (`life.json`, `iron_chorus_dress.py`) | **nein** | eingefrorene Strecke, erzeugte Daten; das Profil liegt in `vfx.json` |
| ein vierter Effekt (Boxen, Tribünen-Schriftzüge, Himmel) | **nein** | die Aufgabe nennt höchstens zwei bis drei; zwei sind klar sichtbar, die dritte Sache wäre Dekoration um der Dekoration willen |

## 1.6 Das Iron-Chorus-Effektprofil (`game/content/foundation/vfx.json`, `tracks.iron_chorus.atmosphere`)

| Feld | Wert | Bedeutung |
|---|---|---|
| `cheer.go` | 0,8 | Anstieg der Musikenergie zum Start (Ziel; der erreichte Höchstwert liegt bei etwa 0,8 davon, weil der Wert schon fällt, während er steigt) |
| `cheer.final_lap` | 0,45 | wenn ein Menschen-Kart seine letzte Runde beginnt |
| `cheer.finish` | 1,1 | wenn ein Menschen-Kart die Flagge nimmt |
| `cheer.attack` / `decay` | 6 / s, 2,0 s | Anstieg (kein Blitz: etwa 0,15 s) und Zeitkonstante des Abklingens |
| `cheer.cap` | 1,6 | die Gesamtenergie (Musik plus Anstieg) geht nie darüber (die Lichtinseln begrenzen bei 1,4) |
| `cheer.calm` | 0,4 | Faktor bei **reduziertem Blitzen** oder **reduzierter Bewegung** (nur die zwei bestehenden Schalter) |
| `cheer.flame` / `crowd` | 0,45 / 0,9 | Flammentürme wachsen um `0,45 · Anstieg`, das Publikum springt um `0,9 · Anstieg` höher |
| `confetti.count` | 14 | Stücke (der Pool hat 18; Qualitätsstufe `particles` skaliert) |
| `confetti.palette` | Ember Orange, Gold, Brushed Steel, Elektroblau, Violett | die Palette der Bibel und der Track-Doku |
| `confetti.ahead / gap / spread / height` | 5,5 m / 3,5 m / 11 m / 2,5 bis 6 m | vor dem Kart, **nie über der Fahrlinie** (die Mitte des Bildes gehört dem Zielbanner und dem Kart), zu beiden Seiten, oberhalb |
| `confetti.life`, `gravity`, `up` | 1,3 bis 1,7 s, 3 m/s², 1,5 bis 4 m/s | die Stücke **verlassen die Szene, bevor sie landen** (sie schrumpfen in der Luft; frühester Aufprall 1,76 s) |

Eine Strecke ohne `atmosphere` hat **nichts davon**: `session.cheer` bleibt nil, alle Zahlen sind die von vorher.

## 1.7 Umsetzung

| Datei | Änderung |
|---|---|
| `game/core/environment/cheer.lua` (neu) | der Schwellwert: findet die drei Ereignisse als **Kanten des Rennzustands** (`race.go_serial`, `drivers[i].laps`, `drivers[i].finished`, nur Menschen-Karts), steigt, fällt, schreibt **nur** `session.cheer`; `energy` (Summe mit Deckel), `boost` (Faktor für Flammen und Publikum) |
| `game/core/audio/presentation.lua` | die Energie, die die Arena zeigt, ist Musik plus Anstieg (`cheer.energy`); der Taktpuls bleibt **unverändert** |
| `game/core/environment/life.lua` | ruft `cheer.step` vor der Lesung der Energie; die Flammentürme wachsen und das Publikum springt höher (`cheer.boost`), nur mit Anstieg |
| `game/core/feedback/effects.lua` | `confetti` und `celebrate`: das Konfetti beim Zieleinlauf eines Menschen-Karts, aus dem vorhandenen Pool, Rang des Spielers (AP-11), nie in einer Wiedergabe |
| `game/content/foundation/vfx.json`, `vfx.lua` | das Profil (nur Iron Chorus) |
| `game/main/devcap.lua` | **nur Entwicklung**: `CAPFX` zeigt `cheer` und `celebrated`; `racing.cap_fx_arena_off=1` nimmt die Atmosphäre im selben Build weg (A/B) |
| Tests, Werkzeuge | Abschnitt 1.9, 1.10 |

Nicht berührt: `game.project`, Shader, Renderdateien, Streckendaten, Hindernisse und Fallen, KI, HUD, Audio und Musik, Riff Rewind.

## 1.8 Belege

**Methode:** derselbe Build, dasselbe deterministische Rennen (Seed 731, zwölf Karts, drei Runden auf Stufe „Warm-Up“, KI-Feld, Spielerkart mit Autoplay), **einmal mit** und **einmal ohne** die Atmosphäre (`racing.cap_fx_arena_off=1` nimmt das Profil vor jeder Lesung weg); zwei Abschnitte als 60-fps-Film auf dem privaten verschachtelten Fenster (Vulkan, Radeon 890M, 1280×720): der Start (vom Countdown bis vier Sekunden nach GO) und das Ziel (etwa 12 s vor dem Zieleinlauf bis 14 s danach). Die Schlüsselbilder stehen **im Film**, nicht im Protokoll: der „GO!“-Schriftzug (erstes Bild mit der Cyan-Schrift) und der „FINISH“-Schriftzug (erstes Bild mit der großen weißen Schrift); beide Läufe liegen darin **3 Bilder** (GO: 2,700 s gegen 2,750 s) und **1 Bild** (Ziel: 12,600 s gegen 12,583 s) auseinander, die Bilder zeigen denselben Augenblick desselben Rennens. Werkzeug: `tools/vfx_iron_ab.py` (Film, Schlüsselbilder), `tools/vfx_iron_look.py` (Standbilder aller Momente, auch gegen den Build **vor** dem Paket).

| Bild | Zeigt |
|---|---|
| `iron-chorus/ab-go.jpg` | GO, 0,25 / 0,5 / 0,8 / 1,2 s nach dem Schriftzug, oben ohne, unten mit |
| `iron-chorus/ab-go-zoom.jpg` | derselbe Augenblick (0,5 s), Ausschnitt: die **Flammentürme am Bogen und die Bühne** leuchten und wachsen, die LED-Wand glüht stärker, das Publikum springt höher (in Standbildern nur an den Rändern der Tribünen zu sehen, im Film deutlich) |
| `iron-chorus/ab-finish.jpg` | Zieleinlauf des Menschen-Karts, 0,3 / 0,6 / 1,0 / 1,5 s nach dem Schriftzug |
| `iron-chorus/ab-finish-zoom.jpg` | 0,3 s nach dem Schriftzug, Ausschnitt: **Konfetti in Orange, Gold, Stahl, Blau und Violett zu beiden Seiten der Fahrlinie** vor den Tribünen, größere Flammen, leuchtende LED-Wand; die Mitte (Banner „FINISH 4TH“, Kart) bleibt frei |

**Zahlen (Spielprotokoll `CAPFX`, derselbe Lauf, Rennsekunden):**

| Ereignis | Wann | Anstieg (Höchstwert) | Weg |
|---|---|---|---|
| GO | 0,0 s | **0,63** bei 0,5 s (Ziel 0,8) | 0,52 (1,0 s) · 0,32 (2,0 s) · 0,15 (3,5 s) |
| letzte Runde | etwa 153,5 s | 0,36 (Ziel 0,45) | 0,22 (154,0 s) · 0,10 (155,6 s) · 0,03 (157,6 s) |
| Zieleinlauf | 229,3 s | **0,83** bei 230,1 s (Ziel 1,1) | 0,51 (231,1 s) · 0,19 (233,1 s) |
| Konfetti | 229,6 bis 231,1 s | 14 Pool-Einträge belegt | 0 bei 231,6 s |

**Helligkeit der Bühnen- und Bogenzone** (mittlere Luminanz des Ausschnitts, mit gegen ohne): GO +0,5 s **+3,1 %**, +1,2 s +1,1 %; Ziel +0,3 s **+5,9 %**, +1,0 s +3,6 %. Die Wirkung ist **bewusst klein im Mittel** (Tonwert, nicht Blitz): der Anstieg trifft nur die Teile, die auf Energie reagieren; die Flammen und das Konfetti tragen die sichtbare Wirkung.

**Normale Fahrt und Überholen:** zwischen den Ereignissen ist **nichts verändert** (Anstieg 0, `session.cheer` fällt nach 7 Zeitkonstanten auf 0, jede Zeile ohne Ereignis des Protokolls zeigt 0): in den Standbildern bei 9 s, 20 s und in der letzten Runde (`old_*` gegen `new_*`) sind Fahrlinie, Gegner, Kerbs, Warnschilder und Zeiger gleich. Ein Überholen gibt es als Ereignis nicht (`BLOCKED`, `06-vfx-architecture.md` §2); die Tribünen reagieren auf vorbeifahrende Karts weiter nur mit der Musikenergie wie vorher.

**Last:** (1) **kein neuer Emitter, kein neues Objekt:** das Konfetti ist der Funkenpool (im Spielprotokoll nie mehr als 18 belegt, beim Zieleinlauf 14 für 1,5 s), die Antwort der Arena ist eine Zahl; (2) CPU `tools/vfx_surface_bench.lua` (Lua 5.4, Obergrenze): `cheer.step` **0,54 µs** je Bild auf Iron Chorus, **0,12 µs** auf jeder anderen Strecke, `presentation.values` 0,58 → 0,81 µs (ohne / mit Anstieg); das Bild mit dem Konfetti einmal je Rennen; (3) Komponenten, Fabriken, Modelle und Partikel-Effekte der Szene **gleich** denen vor dem Paket und über zwei Neustarts (`tools/vfx_lifecycle_run.py`, Iron Chorus: Rennen, Drift, Pause, Weiter und zwei Neustarts, 36 Zählerzeilen: Spielobjekte **2025**, Modelle **270**, Fabriken **127**, Partikel-Effekte der Szene **87**, Kollisionsobjekte **1093** in jeder Zeile, gleich dem Stand von AP-05 (`02-defold-particle-optimizations.md`), 0 Fehler, 0 Log-Probleme; Rohdaten `build/ap12/lifecycle/lifecycle-run.json`; **der Lauf erreicht das Ziel nicht**: das Konfetti selbst belegt nur Einträge des Funkenpools und legt keine Objekte an, sein Ende zeigen der Test und das Protokoll des Zielfilms); (4) die Bildzeit wurde **nicht** verglichen (`NOT MEASURED`: kein Messfenster um GO und Ziel; die Ursachen einer Spitze wären Emitter oder Objekte, und beide ändern sich nicht).

**Offene Hinweise:** (a) beide Filme wurden mit dem Entwicklungsprofil `dev-capture` aufgenommen: dessen **Rundenbestzeit** stand im zweiten Lauf schon in der Zeitanzeige („BEST 1:13.99“, im ersten „-:--.--“), ein Unterschied der Läufe, **nicht** der Atmosphäre; (b) der Film zeigt die Wirkung im Bild nicht als Takt: im Zeitverlauf gibt es **kein** periodisches Muster.

## 1.9 Tests

`tests/vfx_arena.lua` (reine Lua-Logik, gegen die **echten** Quellen: die echten Strecken, den echten Rennablauf mit zwölf Karts, die echte Bewegungs- und Präsentationsfunktion), **PASS**, 87 Prüfungen; `tests/test_vfx_arena.py` (5): Quelltext-Wächter.

| Fall | Prüft |
|---|---|
| Daten | nur Iron Chorus hat ein Profil, die vier anderen Strecken und `default` keines; Ziel > Start > letzte Runde; Deckel, Anstieg, Abfall, ruhiger Faktor, Flammen- und Publikumsanteil im Maß; **das Profil nennt weder Takt noch BPM**; Konfetti: höchstens 14, fünf Farben, beide Seiten, **endet vor dem frühesten Aufprall** |
| Anstieg | vor dem Rennen still; **GO steigt an** (kein Sprung), erreicht etwa vier Fünftel des Ziels, fällt nach 3 s unter ein Drittel; dasselbe GO ruft **nicht erneut**; ein KI-Kart in der letzten Runde oder im Ziel: **nichts**; ein Menschen-Kart in der zweiten Runde: nichts; letzte Runde und Flagge je **einmal**; zwei Ereignisse in einem Bild: das größere, nicht die Summe; Abklingen auf unter 8 % nach drei Zeitkonstanten |
| Einstellungen | reduziertes Blitzen **und** reduzierte Bewegung: genau der ruhige Anteil; **Pause: der Anstieg steht**; Neustart: das GO des neuen Rennens ruft wieder; eine Strecke ohne Profil: `session.cheer` bleibt **nil** |
| Was die Arena liest | `presentation.values`: Energie plus Anstieg, **nie über dem Deckel**, **der Taktpuls unverändert** (derselbe Wert mit und ohne Anstieg), ohne Anstieg dieselbe Zahl auf jeder Strecke; Publikum springt mit echter `motion.sample` etwa doppelt so hoch, die Flammen flackern stärker; `boost` nur für Flammen und Publikum, sonst 1 |
| Konfetti | kein Konfetti, bis ein **Menschen**-Kart die Flagge nimmt (KI nicht); dann **genau 14**, vor dem Kart, über ihm, **zu beiden Seiten der Linie, nie darüber**, in der Palette, Rang des Spielers; **einmal**; **nach 1,7 s alle weg, keines vom Boden genommen**; Stufe 0,5: 7; Co-op: jede Flagge wirft ihr eigenes; andere Strecke, Wiedergabe, Pause: keines; Neustart: wirft wieder; ein Stoß eines fernen Karts nimmt dem Konfetti nichts (AP-11) |
| **Das echte Rennen** | zwölf Karts, Iron Chorus, drei Runden durch den echten Rennablauf: **GO bei 0,00 s, letzte Runde bei 156,87 s, Zielflagge bei 232,02 s, je einmal und in dieser Reihenfolge**; Spitze 0,87 (unter dem Deckel 1,6); **14 Konfetti**; **das Rennen ist mit und ohne die Atmosphäre Zustand für Zustand identisch** |

Quelltext-Wächter (`tests/test_vfx_arena.py`): kein Takt, keine Uhr, keine Musik und kein Hörer in `cheer.lua`; die einzige Schreibstelle außerhalb des eigenen Zustands ist `session.cheer`; die Präsentation addiert nur und lässt den Taktpuls (`math.exp(-(beat%1)*7)`) stehen; das Konfetti ist ein Stoß des vorhandenen Pools (ein `factory.create` im Modul); Audiodienst und Musikspieler kommen nicht vor. Dazu die Tests der Pakete AP-09 bis AP-11 (`vfx_sparks`, `vfx_jumps`, `vfx_priority`) unverändert PASS.

## 1.10 Dateien und Befehle

```sh
python3 tools/validation/run_lua.py tests/vfx_arena.lua                  # ≈ 3,5 Min (ein volles Dreirunden-Rennen mit zwölf Karts im Rechenmodell)
python3 -m unittest tests.test_vfx_arena
python3 tools/vfx_music_tempo.py                                         # das Tempo der Musik gegen den sichtbaren Takt
tools/vfx_iron_look.py run --out DIR --label old|new                     # Standbilder aller Momente (zwölf Karts, drei Runden)
tools/vfx_iron_ab.py run --out DIR --label on|off                        # derselbe Build mit und ohne Atmosphäre, Film von Start und Ziel
python3 tools/validation/run_lua.py tools/vfx_surface_bench.lua HEAD     # CPU
```

Geändert oder neu: `game/core/environment/cheer.lua` (neu), `game/core/audio/presentation.lua` (zwei Zeilen), `game/core/environment/life.lua` (fünf Zeilen), `game/core/feedback/effects.lua` (Konfetti), `game/content/foundation/vfx.json`, `vfx.lua`, `game/main/devcap.lua` (nur Entwicklung), `tests/vfx_arena.lua`, `tests/test_vfx_arena.py`, `tools/validation/lua_modules.py`, `tests/test_validate_suite.py`, `tools/vfx_iron_look.py`, `tools/vfx_iron_ab.py`, `tools/vfx_music_tempo.py`, `tools/vfx_surface_bench.lua`. **Rollback:** `git revert` der AP-12-Commits; eine Strecke ohne Profil (und der Build ohne die Commits) verhält sich wie vorher; das Profil allein lässt sich mit dem Löschen des Schlüssels `atmosphere` unter `tracks.iron_chorus` in `vfx.json` abschalten (`./tools/assets data`).

## 1.11 Grenzen und offene Entscheidungen

* **Hinweis an Sie (Takt, keine Änderung):** der sichtbare Takt von 148 BPM (Lichtinseln mit `music.pulse`, Publikum mit `bpm_sync`, `concert.y` im Shader: ein Aufleuchten der emissiven Teile bei jedem Schlag) läuft **nicht** zur hörbaren Musik von Iron Chorus (110 BPM, Phase nicht gekoppelt); das Projekt hat ihn ausdrücklich unabhängig von der Musik gelassen (`docs/audio.md`). **Entscheidung für Sie:** (1) so lassen, (2) den Takt der Metal-Welt auf die gemessenen Tempi der Strecken setzen (hilft nur gegen das Tempo, nicht gegen die Phase), (3) den Taktpuls auf Iron Chorus abschalten (eine Zeile in der Überlagerung, die Energie bliebe). Ich habe **nichts** davon geändert (Aufgabe: Audio und Musik unberührt, keine globalen Renderänderungen).
* **Überholen:** es gibt kein Überholen-Ereignis (`BLOCKED`, `06-vfx-architecture.md` §2); ein Rennen mit Überholmanövern wurde gefilmt (das gefilmte Rennen enthält Positionswechsel), eine **gezielte** Überholszene gibt es nicht.
* **Zwölf Fahrer:** alle Bilder zeigen das volle Feld; das Konfetti gehört dem Menschen-Kart, die Antwort der Arena folgt **nur** Menschen-Karts (ein KI-Ziel löst nichts aus).
* **`NOT TESTED`:** OpenGL, Co-op-Splitscreen in der Engine (im Test: jede Flagge wirft ihr Konfetti), Regen auf Iron Chorus, die Auflösung 1280×800 (aufgenommen: 1280×720), ein Mensch, der **nicht** als Erster oder Letzter einläuft (der Lauf zeigt Platz 4; die Wirkung hängt nicht vom Platz ab), eine Wiedergabe (Riff Rewind) des Zieleinlaufs: bewusst **keine** Wirkung (die Wiedergabe hat keine Ereignisse).
* **`NOT MEASURED`:** die Bildzeit um GO und Ziel.
* **Übergabe an AP-13 bis AP-16:** dasselbe Muster, ein Profil je Strecke unter `tracks.<id>.atmosphere` in `vfx.json` (die Felder `cheer` und `confetti` sind für jede Strecke lesbar; Palette und Verstärkungen je Track-Bibel), und die Messung des Taktes (`tools/vfx_music_tempo.py`) **vor** jeder Beat-Wirkung; die Umgebungs-Emitter stehen auf Iron Chorus und Razorline Riot **am Budget**, neue Strecken-Emitter brauchen Plätze aus AP-05/AP-11.
