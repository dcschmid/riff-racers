# Sprint 3 (Partikel-FX und lebende Strecken) — Metal-Welt-Effekte: AP-12 Iron Chorus (Arena-Atmosphäre), AP-13 Razorline Riot (kontrollierte Intensität), AP-14 Into the Cathedral (monumentale Tiefe), AP-15 Thunderforge (Schmiede, Funken, Dampf), AP-16 Frostfire Run (Frost ohne Limitüberschreitung)

Stand: 2026-11-20. Pakete AP-12 bis AP-16 (Phase D, Größe S bzw. M). Dieses Dokument hat einen Abschnitt je Strecke: Abschnitt 1 ist Iron Chorus (AP-12), Abschnitt 2 Razorline Riot (AP-13), Abschnitt 3 Into the Cathedral (AP-14; Bilder in `cathedral/`), Abschnitt 4 Thunderforge (AP-15; Bilder in `thunderforge/`), Abschnitt 5 Frostfire Run (AP-16; Bilder und Rohdaten in `frostfire/`, mit der Limit-Tabelle in 5.3). Alle Zahlen stammen aus Läufen dieses Pakets (Werkzeuge in Abschnitt 11, Rohdaten in `iron-chorus/`) oder tragen ihre Herkunft. Fehlendes heißt `NOT MEASURED`, `NOT TESTED` oder `NOT IMPLEMENTED`. **Nachtrag AP-17:** der Schwall hebt das Publikum nicht mehr mit (`cheer.crowd` ist entfernt); wo die Abschnitte 1 und 2 vom Springen des Publikums beim Schwall sprechen, beschreiben sie den Stand bis AP-16. Das Publikum antwortet seither gruppenweise auf fünf Ereignisse (`05-crowd-and-event-reactions.md`). **Nachtrag AP-18:** der Schwall hat seither auch auf Cathedral, Thunderforge und Frostfire Run ein eigenes Profil, kennt das Überholen (`pass`) und lässt die Fahnen flattern (`banner`; Razorline Riot bekam es nachträglich); native Animationen ohne `music_gain` starten bei Energiewechseln nicht mehr neu (Kapitel 13 von `05-crowd-and-event-reactions.md`). Wo die Abschnitte 1 und 2 sagen, es gebe den Schwall nur auf Iron Chorus bzw. Razorline Riot, beschreiben sie den Stand bis AP-17.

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
| `cheer.flame` / `crowd` | 0,45 / 0,9 | Flammentürme wachsen um `0,45 · Anstieg`, das Publikum springt um `0,9 · Anstieg` höher (**AP-17: der Schlüssel `crowd` ist entfernt**, das Publikum antwortet gruppenweise, `05-crowd-and-event-reactions.md`) |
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
| `game/core/environment/life.lua` | ruft `cheer.step` vor der Lesung der Energie; die Flammentürme wachsen und das Publikum springt höher (`cheer.boost`), nur mit Anstieg (**AP-17:** nur noch die Flammen; das Publikum liest `crowd.boost`) |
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


# 2. Razorline Riot (AP-13)

Stand: 2026-11-20. Alle Zahlen stammen aus Läufen dieses Pakets (Werkzeuge in 2.10, Bilder in `razorline/`) oder tragen ihre Herkunft. Fehlendes heißt `NOT MEASURED`, `NOT TESTED`, `NOT IMPLEMENTED` oder `BLOCKED`.

## 2.1 Kurzfassung

* **Gebaut sind zwei Dinge, beide aus dem Rennzustand gelesen, keines an einen Takt gebunden:** (1) **Funken, wo ein Pressstempel aufschlägt** (Core Pit, die sechs hängenden Pressen): im Moment, in dem der Stempel die Straße erreicht, fliegen zwölf Funken an der Innenseite des Stempels entlang der Straße (`game/core/feedback/strikes.lua`); (2) **die Antwort der Riot-Tribünen** auf GO, die letzte Runde, die Flagge und die **Landung eines Menschen-Karts auf der Abkürzung** (derselbe Schwall wie in Iron Chorus, `game/core/environment/cheer.lua`, mit **eigenen, kleineren** Zahlen: die Flammenpylonen blühen auf, die vier animierten Riot-Terrassen springen höher, ein halber Anteil des Schwalls hebt die Energie, die Lichtinseln und emissiven Akzente lesen).
* **Sichtbar ist vor allem (1):** im Film (Vulkan, Radeon 890M, 1280×720, dasselbe Rennen mit und ohne) stehen gelbe Funkenstreifen am Fuß der Presse auf dem Fußabdruck, 25 m vor dem Kart noch gut zu sehen, die Straße und die Gegner bleiben lesbar (`razorline/ab-press-strike-*.jpg`). **Eine erste Fassung mit der Größe eines Kontaktfunkens war im Film ab 25 m Abstand nicht zu sehen** (gemessen, 2.7); die Größe der Funken ist deshalb das Vierfache des Kontaktfunkens (`scale` 3,0) und sie leben 1,5-mal so lang.
* **(2) ist bewusst klein:** Flammenfläche im Film +19 bis +37 % für etwa eine Sekunde nach der Flagge, Helligkeit des Bildes +1 bis +3,6 % in der ersten Sekunde nach GO und Flagge, beim Landen auf der Abkürzung im Rahmen der Streuung der beiden Läufe (±1,2 %). Es wird **kein roter Flächenanteil** hinzugefügt (2.7).
* **Nichts Neues an Emittern, Objekten, Shadern, Streckendaten:** die Funken sind der Funkenpool (18 Einträge) und seine Rangregeln aus AP-11; der Schwall ist eine Zahl; die Strecke, ihre Hindernisse, Rampen, Fallen und Abkürzungen sind unverändert (`git diff` leer für alles unter `game/worlds`, `game/core/track`, `game/core/kart`, `game.project`).
* **Nicht verändert wurden bewusst:** der Driftstaub und die Reifenspuren (im dichten Feld in Knife Alley gemessen und gelesen, 2.3), die Metallfunken der Wände und Landungen (AP-09; Landung auf der Abkürzung liefert sie schon), die Riot-Pyro-Strahlen (die Flammensäule ist selbst das Warnsignal).

## 2.2 Quellen gelesen

| Quelle | Inhalt für dieses Paket |
|---|---|
| `docs/worlds/razorline-riot.md` (V2, Polish 3, **eingefroren**, Korrekturdurchgang 2026-10-13) | 1,9-km-Thrash-Rund, sieben Abschnitte (Riot Arena, Knife Alley, Razor Bridge, Core Pit, Catwalk Cut, Driftwall Ring, Riot Finale), Magenta-Dämmerung mit Karmesin und Anthrazit; **Riot Kicker** (zwei Rampen auf der Startgeraden), **Catwalk Cut** mit Risikosprung über eine 22-m-Lücke, **sechs Pressen** im Core Pit (Zyklus 4,09 s = 12 Schläge zu 176 BPM), **zwei Pyro-Strahlen** in Knife Alley, Boxengasse |
| `docs/razorline-riot-corrective-pass.md` | Fußabdrücke der Gefahren sind auf die Straße gemalt, die Uhr der Gefahr treibt Spiel, Optik und Ton zugleich, die KI weicht nur aus, wenn die Gefahr bei der Ankunft scharf ist; die Pressen: **eine Hälfte der Straße ist immer frei** |
| `audio-handoff/references/WORLD-01_metal-world-1_BIBLE_DE.md` (Ordner „ audio-handoff“ mit führendem Leerzeichen; Entwurf vom 31.10., ausdrücklich **neue Vorschläge**) | Palette **Black / Hazard Yellow / Crimson / Cold Steel**; der Entwurf nennt andere Fallen (Shutters, Cargo Sliders) und Sprünge (Riot Gap, Container Kick) als die gebaute Strecke: **gefolgt wurde der gebauten Strecke**, nicht dem Entwurf (keine Umdeutung freigegebener Strecken); „kurze Schotter- und Metallstaub-Zonen am Kurvenrand“ gibt es in den Streckendaten nicht |
| Concept Art | **im Repository nicht gefunden** (`NOT FOUND`): die Track-Doku nennt das „Razorline Riot overview“-Bild als Vorlage, es liegt nicht im Repository; vorhanden sind die Streckenkarte `assets/processed/ui/razorline-riot.png`, `docs/rendering-2-0/riot-after-*.jpg` und die Fahrbilder dieses Pakets |
| `game/worlds/metal/razorline_riot/track.json`, `life.json`, `overlay.lua` | Gefahren (`timed_hazards`), Rampen, Landezonen, Abkürzung, 24 Lichtinseln, 134 Lebenseinträge (44 flackernde Flammenpylonen, 12 Lüfter, 10 Leuchtfeuer, 10 Glutströme, 5 Fahnen, 4 Riot-Terrassen, 6 Pressenköpfe an der Gefahrenuhr) |
| AP-05, AP-09, AP-10, AP-11 (diese Dokumente) | Emitter am Budget (26 von 26 Effekten), Funkenpool auf Razorline im dichten Feld voll (18 von 18), Sprungstellen, Rangregeln |

## 2.3 Bestand und die Problemstellen der Strecke

Die Strecke ist schon **dicht und rau**: Flammenpylonen mit Glut, Neon, Banner, Riot-Terrassen, gemalte Fußabdrücke der Gefahren. Die Umgebungs-Emitter stehen am Budget, der Funkenpool war im dichten Feld voll (AP-11). Die Frage dieses Pakets ist deshalb **nicht „mehr“, sondern „was fehlt und was darf nicht verdeckt werden“**. Die Problemstellen (Meter ab der Ziellinie aus den Knoten von `track.json`; Bilder: `build/ap13/old` gegen `look_new` und `look_dense`, vom selben Werkzeug):

| Stelle (Meter) | Was dort ist | Was nicht verdeckt werden darf | Was AP-13 dort tut | Befund im Bild |
|---|---|---|---|---|
| Start, **Riot Kicker** (0 bis 180; Rampen bei 119) | zwei Rampen auf der Startgeraden, blauer Landestreifen 149 bis 167 m, Terrassen und Flammenpylonen beiderseits | Rampenkanten, Landestreifen, Gegner an der Startlinie | der Schwall bei GO (kurz, ≤ 1,5 s) | Rampen und Landestreifen unverändert lesbar (`ab-go.jpg`) |
| **Knife Alley** (182 bis 369; sechs Wechselkurven, 14 bis 16 m, zwei Pyro-Strahlen bei 246 m und 322 m) | enge Wechselkurven, Riot-Mauern, Chevrons, dichtestes Feld des Rennens | Kurvenscheitel, Gegner, Chevrons, das Pyro-Telegraph | **nichts** (kein Ereignis, kein Schwall mehr zu dieser Zeit) | zwölf Karts, Kamera auf Kart 9: Scheitel, Gegner, Reifenqualm, Spuren gut lesbar (`dense-field-kart9.jpg`) |
| **Razor Bridge**, Hals (374 bis 771; Hals 11 m bei etwa 560 m) | erhöhtes Deck, 11 m breit, Wegweiser | Deckkante, Gegner | nichts | gelesen (`dense_d_560`): Kante, Gegner und Qualm lesbar |
| **Core Pit**, Pressenreihen A, B, C (776 bis 1172; Reihen bei 998, 1096, 1139 m) | überdachter Tunnel, sechs Pressen auf den Fußabdrücken, Lampen, Rampenköpfe | **Telegraph-Lampe, Fußabdruck, die freie Straßenhälfte, Gegner** | **die Funken beim Aufschlag** (Effekt 1) | Funken am Fuß des Stempels, die freie Hälfte und der Gegner bleiben frei (`ab-press-strike-*.jpg`) |
| **Catwalk Cut**: Gabelung 1172, Mund, Rampe, 22-m-Lücke, Landeplatte (1176 bis 1326) | gelbe Fahrbahnmarken, SHORTCUT-Tafel, orange Deckleuchten, Maschinengrube mit Feuer | Mund, Deckkante, Landeplatte, die Marken | der Schwall **nach** der Landung (Effekt 2); die Landefunken liefert AP-09 | Deck, Marken und Landeplatte unverändert (`ab-route-landing.jpg`) |
| **Driftwall Ring** (1331 bis 1638) | drei schnelle Bögen an der gemalten Mauer | Mauerkante, Fahrlinie | nichts | unverändert |
| **Riot Finale** und Ziel (1644 bis 1900) | Schikane, letzte Kurve, Ziellinie unter dem RIFF-RACERS-Portal | Linie, Banner „FINISH“ | der Schwall bei der Flagge (≤ 1 s, dann deckt die Ergebnisanzeige das Bild) | `ab-finish.jpg` |

## 2.4 Entscheidung: was gebaut wird und was nicht

| Kandidat | Entscheidung | Grund |
|---|---|---|
| **A. Funken beim Aufschlag der Pressen** (Metallfunken, Rennereignis aus der Gefahrenuhr) | **gebaut** | die Pressen sind das Kennzeichen des Core Pit und hatten keine Wirkung beim Aufschlag; die Uhr ist dieselbe reine Funktion, die Stempel, Lampe und Kollision lesen: kein neuer Takt, kein neues Ereignis auf dem Bus; der Funkenpool trägt sie; der Aufschlag ist ein Signal der Gefahr (die Funken markieren den Moment, in dem der Fußabdruck fest ist) |
| **B. Antwort der Riot-Tribünen** (Flammen, Terrassen, Rotlicht-Akzente über die Energie) auf GO / letzte Runde / Flagge / Landung auf der Abkürzung | **gebaut, klein** | dasselbe Muster wie Iron Chorus (AP-12): ein Zahlenwert aus dem Rennzustand; die Landung auf einer Abkürzung ist der Höhepunkt des Risikos der Strecke und hatte keine Tribünenantwort; **eigene kleinere Zahlen**, nur ein halber Anteil auf der Energie, weil das Neon dieser Strecke rot ist |
| Funken-/Staubwolke am Fahrbahnrand von Knife Alley, mehr Driftstaub | **nein** | im dichten Feld gemessen und gelesen: Scheitel, Gegner und Chevrons sind lesbar, der Funkenpool war schon voll (AP-11); mehr wäre „Überhöhung sämtlicher Partikellasten“ |
| roter Dunst oder Bodennebel in der Presshalle | **nein** | die Aufgabe verbietet rote Flächen und zusätzlichen Nebel, die Rand, Abkürzung oder Gegner verdecken; die Halle ist schon rot |
| Beat-Wirkung (Licht, Banner im Takt) | **nein** | kein Taktsignal, das zur Musik passt (1.4); die Gefahrenuhr (176 BPM) gehört zu den Gefahren, nicht zur Musik |
| Funken oder Glut beim Pyro-Strahl (Knife Alley) | **nein** | die Flammensäule ist selbst das Warnsignal der Gefahr; eine zweite Wolke an der Scheitelkurve würde genau das verdecken, was sie anzeigt |
| ein neuer Emitter je Presse | **nein** | Emitter stehen am Budget (26 von 26), die Aufgabe verlangt wiederverwendbare Ressourcen |
| Änderung an `lighting.lua`, Shadern, `life.json`, Streckendaten | **nein** | eingefrorene Strecke, keine globalen Renderänderungen |

## 2.5 Das Razorline-Effektprofil (`game/content/foundation/vfx.json`, `tracks.razorline_riot.atmosphere`)

| Feld | Wert | Bedeutung |
|---|---|---|
| `strikes.kinds` | `["press"]` | welche Gefahren schlagen auf (die zwei Pyro-Strahlen sind `burst` und bleiben ohne Funken) |
| `strikes.near` | 60 m | nur Pressen innerhalb dieses Abstands von einem Menschen-Kart fragen nach Funken (wie die Kontaktfunken, AP-09) |
| `strikes.count` / `speed` / `up` / `height` | 12 / 8 m/s / 3,2 m/s / 0,12 m | Funken je Aufschlag (zur Hälfte in jede Richtung der Straße), Startgeschwindigkeit, Aufwärtsanteil, Höhe über der Straße |
| `strikes.scale` / `life` | 3,0 / 1,5 | Größe und Lebensdauer im Verhältnis zum Kontaktfunken (gemessen nötig, 2.7) |
| `strikes.color` | (1,0 / 0,72 / 0,3) | warmes Orange-Gelb; **nie eine rote Fläche** |
| `cheer.go` / `final_lap` / `finish` / `route_landing` | 0,5 / 0,35 / 0,8 / 0,9 | Ziel des Schwalls je Ereignis (der erreichte Höchstwert liegt bei etwa vier Fünfteln davon) |
| `cheer.attack` / `decay` / `cap` / `calm` | 6 / s, 1,6 s, 1,3, 0,4 | Anstieg, Zeitkonstante, Gesamtdeckel der Energie (Iron Chorus: 2,0 s und 1,6), Faktor bei reduziertem Blitzen oder reduzierter Bewegung |
| `cheer.flame` / `crowd` / `energy` | 0,5 / 0,8 / 0,5 | Flammen wachsen um `0,5 · Schwall`, die Terrassen springen um `0,8 · Schwall` höher (**AP-17: entfernt, Gruppenreaktion**), **die Energie nimmt nur die Hälfte** (Neon und Lichtinseln lesen sie; Iron Chorus: alles) |
| Gate-Profil `press_strike` | `polled`, Signal, `max_active` 3, Qualitätsanteil `sparks`, reduziertes Blitzen: ruhig, halb | die Funken gehen durch dasselbe Gate wie alle Cues (Budget, Qualitätsstufe, Zugänglichkeit) |

Eine Strecke ohne `strikes` und `cheer` hat **nichts davon**.

## 2.6 Umsetzung

| Datei | Änderung |
|---|---|
| `game/core/feedback/strikes.lua` (neu) | findet den Aufschlag als **Kante des Zyklus** (`floor((t − Versatz − Landezeit) / Periode)`, die Landezeit ist das Ende der Schlagstufe nach derselben Buchführung wie `gimmicks.piston`/`stage`), fragt Rang (`hits.relevance`) und Gate, wirft zwei Büschel an der Innenseite des Stempels (nach vorn und nach hinten entlang der Straße); liest nur `session.clock.time`, `track.timed_hazards`, `track.points`; kein Hörer, nichts wird in Rennen, Karts oder Gefahr geschrieben, kein Objekt |
| `game/core/feedback/effects.lua` | erzeugt den Zustand mit dem Bus, ruft `strikes.step` nach `celebrate`, **nicht** bei Pause, **nicht** in der Riff-Rewind-Wiedergabe; `burst` kennt die optionalen Felder `scale` und `life` einer Anfrage (Standard 1: alle bisherigen Anfragen sind unverändert) |
| `game/core/environment/cheer.lua` | **neu:** der Auslöser `route_landing` (ein Menschen-Kart landet nach mindestens 0,35 s Flug, während `routes[id].active` gesetzt ist; ein Fall in die Grube hat die Route im selben Takt beendet und zählt nicht; nie in der Wiedergabe) und der Anteil `energy` der Energie |
| `game/content/foundation/vfx.json`, `vfx.lua` | das Profil `tracks.razorline_riot.atmosphere`, das Gate-Profil `press_strike` (neuer Quellentyp `polled`) |
| `game/main/devcap.lua` | **nur Entwicklung:** `CAPSTRIKE`-Zeilen, `strikes` in `CAPFX`, `racing.cap_fx_arena_off=strikes\|cheer\|1` (A/B je Effekt im selben Build) |
| Tests, Werkzeuge | 2.8, 2.10 |

Nicht berührt: `game.project`, Shader, Renderdateien, Streckendaten, Hindernisse, Fallen, Rampen, Abkürzung, KI, HUD, Audio und Musik, Riff Rewind, Wetter, Boxenstrategie.

## 2.7 Belege

**Methode.** Dasselbe Rennen (Seed 731, zwölf Karts, Stufe „Warm-Up“, KI-Feld, die Kamera folgt dem Spielerkart) **einmal mit und einmal ohne** den Effekt im **selben Build** (`racing.cap_fx_arena_off=strikes` bzw. `cheer`: nimmt nur diesen Teil des Profils weg), 60-fps-Film von `x11grab` auf dem privaten verschachtelten Fenster (Vulkan, Radeon 890M, 1280×720, `tools/vfx_razor_ab.py`). Die **Uhr des Spiels steht in jedem Bild der HUD**: zwei Ablesungen je Film legen die Gerade Bild ↔ Rennsekunde fest (60,0 Bilder je Sekunde, vom Medientest belegt); die Spielprotokolle (`CAPSTRIKE`, `CAP`, `CAPFX`) sagen, was das Spiel tat, die Filme, was der Spieler sah. Die Rennen sind in den ersten Sekunden Bild für Bild gleich und laufen danach um wenige Zehntelsekunden auseinander (Aus- und Ein-Lauf haben dieselbe Uhr im selben Bild auf 0,02 bis 0,08 s), die Karts stehen dann nicht mehr an derselben Stelle: **Unterschiede nach der ersten Sekunde sind Streuung der Läufe**, nicht Wirkung; ihre Größe steht jeweils dabei.

**Effekt 1, Funken beim Aufschlag (Core Pit).**

| Messgröße | Wert |
|---|---|
| Aufschläge im 12-s-Fenster (Rennsekunden 45,85 bis 56,75) | **9** angenommen, Rang 1 (fern): 6, Rang 2 (nah): 3; 108 Funken angefordert; 74 Aufschläge der Strecke wurden bis dahin als zu fern abgewiesen |
| Funkenpool lebend (Höchstwert) / nicht gezeichnete Funken | 18 / **0** (kein Funke eines Menschen-Karts genommen, kein Aufschlag ohne Platz) |
| im Bild | gelbe Funkenstreifen am Fuß des Stempels, entlang der Straße, 0,05 bis 0,6 s nach dem Aufschlag; die freie Hälfte, die Lampe, der Gegner bleiben frei (`razorline/ab-press-strike-b2.jpg`: Reihe B, 25 m vor dem Kart, Aufschlag bei 50,95 s; `ab-press-strike-c1.jpg`: Reihe C bei 52,67 s) |
| Befund der **ersten Fassung** (Größe eines Kontaktfunkens, 0,7 bis 1,1) | im Film (`build/ap13/ab_v1`, `ab_v2`) **nicht sichtbar ab 25 m**, mit 2,6-facher Größe gerade sichtbar, mit 3,0 klar: deshalb `scale` 3,0, `life` 1,5; die Pressen sieht der Spieler 20 bis 50 m voraus |

**Effekt 2, Antwort der Tribünen.**

| Ereignis | Protokoll (`CAPFX.cheer`) | Bild (mit gegen ohne) |
|---|---|---|
| GO | Höchstwert **0,38** bei 0,5 s (Ziel 0,5), 0,12 bei 1,5 s, weg nach 3 s | Helligkeit **+2,6 bis +3,6 %** bei 0,15 bis 0,7 s, +1,0 % bei 2 s; Flammenfläche mit gegen ohne 0,82 bis 1,32 (wenige Pixel, streut) (`razorline/ab-go.jpg`) |
| Flagge (Rennsekunde 86,52) | Höchstwert **0,60** bei 87,0 s (Ziel 0,8) | Helligkeit **+0,8 bis +3,2 %** in der ersten Sekunde; Flammenfläche **+19 bis +37 %** von 0,2 bis 0,95 s nach der Flagge (davor 1,0); nach etwa 1,1 s deckt die Ergebnisanzeige das Bild (`razorline/ab-finish.jpg`) |
| Landung auf der Abkürzung (Review-Start auf der Route; Einfahrt 1,25 s, Absprung 2,83 s, Landung 4,03 s nach 1,2 s Flug mit 10,4 m/s, Ende der Route 6,0 s) | Höchstwert **0,69** bei 4,5 s, 0,05 bei 9 s | Helligkeit +0,1 bis +2,4 % (**im Rahmen der Streuung**: vor der Landung −1,2 %); Anteil gesättigt roter Bildpunkte mit gegen ohne: höchstens **0,5 Prozentpunkte** Unterschied, vor der Landung −0,1 Punkte: **kein roter Flächenanteil hinzugefügt**, der Rest ist Streuung (`razorline/ab-route-landing.jpg`) |

Die **Landung auf der Abkürzung** war mit dem Experten-Bot im Zwölferfeld **nicht zu filmen**: er fuhr in beiden Runden nicht in die Abkürzung (er kommt im Verkehr aus der Reihe oder neben den 9-m-Mund; fünf KI-Karts nahmen sie), das Spiel hat dafür seinen Review-Start (`racing.review_route`, `game/main/review.lua`: der Spieler 6 m auf der Route, 22 m/s, das übrige Feld parkt); Rampe, Lücke, Landeplatte und Grube sind die echten. Der Kart des Streckenfilms fliegt **1,2 s und landet auf der Platte** (kein Fall in die Grube).

**Sichtbarkeit an den Problemstellen (Zwölferfeld).** `razorline/dense-field-kart9.jpg`: die Kamera folgt Kart 9 durch Knife Alley (Meter 210, 266, 338) und über den Hals der Brücke (572), jeweils in der ersten Runde mit dem vollen Feld. Scheitel, Chevrons, die Gegner vor und neben dem Kart, Reifenqualm und Spuren sind lesbar; AP-13 fügt dort **nichts** hinzu. Der Streckenfilm der Pressen (`ab-press-strike-b2.jpg`) zeigt zugleich zwei Gegner auf der Straße vor dem Aufschlag: sie bleiben erkennbar.

**Nicht der Effekt, aber im Film zu sehen:** (a) in „Aus“-Filmen steht in der HUD zuweilen „BEST 1:26.46“ statt „-:--.--“: das **Profil `dev-capture` speichert die Rundenbestzeit** des vorherigen Laufs, ein Unterschied der Läufe, nicht der Effekte; (b) der Film der Abkürzung kommt aus dem Review-Start, dessen HUD „12TH“ zeigt (der Spieler steht auf dem Startplatz 12 des geparkten Feldes).

## 2.8 Tests

`tests/vfx_razor.lua` (reine Lua-Logik, gegen die **echten** Quellen: die echten Streckendaten, den echten Gefahrenzyklus, den echten Pool und das echte Gate, das echte Zwölf-Kart-Rennen): **PASS**, 422 Prüfungen (≈ 63 s); `tests/test_vfx_razor.py` (6): Quelltext-Wächter; angepasst: `tests/vfx_events.lua` (20 Profile, davon eines `polled`), `tests/vfx_arena.lua` und `tests/test_vfx_arena.py` (Razorline hat jetzt ein eigenes Profil: die Prüfungen „keine Wirkung auf anderen Strecken“ nehmen Into the Cathedral), `tests/test_validate_suite.py` (122 Module).

| Fall | Prüft |
|---|---|
| Daten | nur Razorline hat `strikes`; **das Profil nennt weder Takt noch BPM**; jede Zahl im vorgesehenen Raum; **eine Strecke mit eigenem Schwall hat kleinere Zahlen als Iron Chorus** (Ziel, letzte Runde, Flagge, Terrassen, Deckel; die stärkste Flammenaufblähung nicht darüber); nur ein Teil des Schwalls hebt die Energie; das Gate-Profil ist ein `polled`-Signal |
| Zyklus | für **alle sechs Pressen** über 60 s: genau **ein** Aufschlag je Zyklus, gefunden **in dem Bild, in dem der Stempel die Straße erreicht** (Ende der Schlagstufe nach `gimmicks.stage`), **nie vor dem Moment, in dem der Fußabdruck fest ist** (`gimmicks.extent`), erste Zeit wie authored (auch eine Presse mit halbem Versatz schlägt früh im Rennen) |
| Ort | der Startpunkt liegt auf der Innenseite des Stempels, auf der getroffenen Hälfte, in Höhe der Straße; die Richtung folgt der Straße |
| Funken in Pool und Gate | erster Frame nur „sehen“; **ein** Aufschlag je Zyklus; genau `count` Funken, zur Hälfte nach jeder Seite, im Kegel der Streuung um die Straßenachse (keiner quer über die Straße), Größe und Lebensdauer des Profils; Rang 2 nahe, Rang 1 fern, **120 m: nichts** (gezählt); **die Funken eines Menschen-Karts werden nie genommen**; Qualitätsstufe 0,5: halb, 0: keine; reduziertes Blitzen: halb; **Pause: nichts, und der Aufschlag kommt, wenn die Uhr den Moment erreicht (weder verloren noch doppelt)**; Wiedergabe: nichts; Strecke ohne Profil: nichts; **Uhr, die zurückspringt oder mehr als 0,5 s vorspringt: ein neuer Blick, kein Aufschlag**; Neustart; fünf Pressen im selben Bild: höchstens `max_active`, der Rest als Platzmangel gezählt; **kein Objekt wird angelegt** |
| Schwall | GO auf dem eigenen kleineren Ziel; **Landung nach Flug auf aktiver Route: der große Schwall**; ein Hüpfer von 0,2 s ist kein Flug; **ein Fall in die Grube (Route im selben Takt beendet): kein Jubel**; ein Sprung abseits der Route (Riot Kicker): nichts; ein KI-Kart: nichts; Wiedergabe: nichts; Iron Chorus kennt den Auslöser nicht; Ruhe bei reduziertem Blitzen; die Energie nimmt nur den Anteil des Profils (Iron Chorus weiter alles), **nie über dem Deckel, der Taktpuls unverändert**; Flammen und Terrassen nehmen den ganzen Schwall |
| **Das echte Rennen** | zwölf Karts, Razorline Riot, 75 s durch den echten Rennablauf: **das Rennen ist mit und ohne die Effekte Zustand für Zustand identisch**; **8 Aufschläge angenommen** (alle höchstens 60 m vom Menschen-Kart), 97 als zu fern abgewiesen; **jeder Aufschlag fällt auf den Moment des Zyklus** (innerhalb eines Bildes); der Pool nie über 18; GO-Schwall 0,38 unter dem Deckel |

Quelltext-Wächter (`tests/test_vfx_razor.py`): `strikes.lua` kennt keinen Bus, keine Musik, keinen Takt, keine Uhr außer der Rennuhr, kein `factory.create`, kein `go.*`, schreibt nichts außerhalb seines Zustands, liest nur `clock` und `track` der Sitzung; die Buchführung der Landezeit ist **dieselbe Formel** wie in `gimmicks.lua`; `effects.lua` erzeugt den Zustand mit dem Bus, ruft ihn nur außerhalb von Pause und Wiedergabe und bleibt der einzige Objekt-Macher; der Auslöser `route_landing` liest nur `grounded` und `routes.active` und schreibt nichts; das Profil enthält keine Taktwörter, nur Razorline hat `strikes`, kein Konfetti.

## 2.9 Last

CPU (`tools/vfx_surface_bench.lua`, Lua 5.4, also eine Obergrenze; Maschine ruhig): `strikes.step` **2,39 µs je Bild** auf Razorline (sechs Pressen, im Mittel über Bilder mit und ohne Aufschlag), 0,14 µs auf einer Strecke ohne Profil; **das Bild mit einem Aufschlag 8,2 µs** (Gate, Rang, zwei Anfragen; gezeichnet wird vom Pool); `cheer.step` 0,64 µs mit der Landungsprüfung (Iron Chorus 0,56). Engine: **kein neuer Emitter, kein neues Objekt, keine Zeichenaufrufe mehr** (die Funken sind der Pool); Komponenten, Fabriken, Modelle und Partikel-Effekte der Szene gleich dem Stand von AP-05 (`tools/vfx_lifecycle_run.py`, Razorline Riot: Rennen, Drift, Pause, Weiter und zwei Neustarts, 41 Zählerzeilen: Spielobjekte **2092**, Modelle **290**, Fabriken **135**, Partikel-Effekte der Szene **104**, Kollisionsobjekte **1113** in jeder Zeile, 0 Fehler, 0 Log-Probleme; Rohdaten `build/ap13/lifecycle/lifecycle-run.json`; der Lauf erreicht das Ziel und keine Presse nicht: die Funken sind Einträge des Funkenpools und legen keine Objekte an). Die **Bildzeit** wurde **nicht** verglichen (`NOT MEASURED`: kein Messfenster um die Pressen; die Ursachen einer Spitze wären Emitter oder Objekte, beide ändern sich nicht).

## 2.10 Dateien und Befehle

```sh
python3 tools/validation/run_lua.py tests/vfx_razor.lua                  # ≈ 63 s (zwei 75-s-Rennen mit zwölf Karts im Rechenmodell)
python3 -m unittest tests.test_vfx_razor
tools/vfx_razor_ab.py run --scene core|cut|start|finish --label on|off --out DIR        # derselbe Build mit und ohne den Effekt, Film
tools/vfx_razor_ab.py hud --scene SCENE --dir DIR                                       # die HUD-Uhr des ersten und letzten Bildes (ablesen)
tools/vfx_razor_ab.py frames --scene SCENE --dir DIR --on A,B --off A,B --times T,...   # Bilderstreifen aus | an
tools/vfx_razor_look.py run --out DIR --label old|new [--kart 9] [--plan "d:200,d:985"]  # Standbilder an den Problemstellen nach Rundenmeter
python3 tools/validation/run_lua.py tools/vfx_surface_bench.lua HEAD                      # CPU
```

Geändert oder neu: `game/core/feedback/strikes.lua` (neu), `game/core/feedback/effects.lua`, `game/core/environment/cheer.lua`, `game/content/foundation/vfx.json`, `vfx.lua`, `game/main/devcap.lua` (nur Entwicklung), `tests/vfx_razor.lua`, `tests/test_vfx_razor.py`, `tests/vfx_events.lua`, `tests/vfx_arena.lua`, `tests/test_vfx_arena.py`, `tests/test_validate_suite.py`, `tools/validation/lua_modules.py`, `tools/vfx_razor_ab.py`, `tools/vfx_razor_look.py`, `tools/vfx_surface_bench.lua`. **Rollback:** `git revert` der AP-13-Commits; nur die Funken abschalten: den Schlüssel `strikes` unter `tracks.razorline_riot.atmosphere` in `vfx.json` löschen und `./tools/assets data` ausführen (genauso `cheer` für den Schwall); für einen A/B im selben Build gibt es `racing.cap_fx_arena_off=strikes|cheer|1`.

## 2.11 Grenzen und offene Entscheidungen

* **Der Schwall ist klein** (2.7): wo die Flammen und Terrassen nicht im Bild stehen, sieht der Spieler fast nichts davon; die Helligkeit steigt um wenige Prozent. Wer ihn **deutlicher** will, hat die Zahlen `flame`, `crowd` (seit AP-17 entfernt: das Publikum steht in `05-crowd-and-event-reactions.md`) und `go`/`finish`/`route_landing` im Profil (eine Zeile je Zahl, kein Code); die Grenze, ab der er rote Flächen auf Fahrbahnrand und Abkürzung liest, wurde **nicht** gemessen (`NOT MEASURED`).
* **Die Funken stehen am Fuß des Stempels**, nicht auf der freien Hälfte; ein Kart, das neben dem Stempel durch die freie Hälfte fährt, sieht sie am Rand des Bildes und über der getroffenen Hälfte. Sie sind klein im Verhältnis zur Presse (ein Büschel von 3 m Länge); eine größere Wolke (Staub, Rauch) wurde **nicht** gebaut (Aufgabe: kein zusätzlicher Nebel).
* **Landung auf der Abkürzung im Zwölferfeld mit dem Experten-Bot:** nicht gefilmt (er nahm die Abkürzung nicht); Beleg aus dem Review-Start (2.7). Die KI-Karts auf der Abkürzung lösen nichts aus (nur Menschen-Karts).
* **Riff-Rewind-Wiedergabe:** die Funken und der Schwall kommen **bewusst nicht** in der Wiedergabe (`NOT TESTED` in der Engine; im Test belegt: kein Aufschlag, kein Jubel).
* **`NOT TESTED`:** OpenGL, Co-op-Splitscreen in der Engine (im Test: Rang über beide Menschen-Karts), Regen und Schnee auf Razorline, die Auflösung 1280×800 (aufgenommen: 1280×720), ein zweiter Mensch auf der Abkürzung.
* **`NOT MEASURED`:** die Bildzeit um die Pressen, die GPU-Zeit der Funken allein.
* **Übergabe an AP-14 bis AP-16:** der Quellentyp `polled` (ein Zustand, der ein Modul je Bild abfragt und der trotzdem durch das Gate geht), `strikes` ist für jede Gefahr mit dem Zyklus von `gimmicks.lua` benutzbar (Thunderforge hat Pressen und Stempel: nur ein Profil, kein Code), und der Auslöser `route_landing` in `cheer.lua` gilt für jede Strecke mit Abkürzung.

# 3. Into the Cathedral (AP-14)

Stand: 2026-11-20. Alle Zahlen stammen aus Läufen dieses Pakets (Werkzeuge in 3.10, Bilder und Rohdaten in `cathedral/`) oder tragen ihre Herkunft. Fehlendes heißt `NOT MEASURED`, `NOT TESTED`, `NOT IMPLEMENTED` oder `BLOCKED`.

## 3.1 Kurzfassung

* **Gebaut sind zwei kleine Dinge, beide aus den Knoten der Strecke aufgelöst, ohne Nebelwand, ohne Geometrie, ohne Takt:** (1) **warme Ember-Schwebeteilchen** (`motes`): 14 Quellen 3,5 bis 6 m über der Fahrbahn im Schiff, im Nordquerschiff, an der Apsis, im Kreuzgang und im letzten Schiff; sie benutzen den **vorhandenen Ember-Effekt** (keine neue Datei, keine neue Fabrik), nur kleiner getönt und größer skaliert, und laufen **durch dieselben Regeln wie die Flammen der Welt** (Reichweite 110 m, Dichteanteil, **dasselbe** Emitter-Budget von 52); (2) **Lichtflecken für das Buntglas** (`accents`): fünf Lichtinseln (Amethyst, Blau, Kerzengold) auf der Fahrbahn vor den verglasten Bögen von Apsis und Schiff, vom vorhandenen Lichtsystem (sechs Inseln je Bild, nur Shader) mit allen anderen eingereiht.
* **Gemessen, mit und ohne im selben Build, dieselben Kamerasituationen, beide Auflösungen:** die Lichtflecken heben die Helligkeit der Fahrbahn **dort, wo sie fallen**, um **8 bis 23 %** (Apsis +8 bis +12 %, Schiff +15 bis +23 %, im Moment des Starts neben einer Insel +43 bis +47 %) und **nirgends sonst** (−0,1 bis +0,5 %); die Teilchen sind im Bild als warme Orbs gegen das kalte Blau zu sehen (`cathedral/motes-closeup.jpg`); das Zählmaß für sie streut (+3 bis +7 runde warme Flecken je Bild bei 1280×720, −3 bis +3 bei 1280×800) und trägt allein keinen Beleg.
* **Tiefenverhalten in der Engine belegt:** eine Ember-Quelle **14 m unter** der Fahrbahn ist im Bild **nicht** zu sehen, dieselbe Quelle **1,5 m über** der Fahrbahn ist zu sehen (`cathedral/probe-depth.jpg`): der Partikelpass hat den Tiefentest an und schreibt keine Tiefe (`world_pass.lua`; ein Quelltext-Wächter hält das fest).
* **Last:** kein neues Modell, keine neue Fabrik, kein neuer Shader; die 14 Quellen kosten 14 Spielobjekte und 14 Partikel-Komponenten (Cathedral, Engine-Zählung: Spielobjekte 2107 → 2121 von 4 096; Partikel-Komponenten im Kapazitätsmodell 81 → 95 von 256), gleichzeitig laufen im Lebenslauf-Lauf 4 bis 17 Partikel-Effekte (die Emitter der Welt bleiben im Budget von 52 von 64); **CPU** +5,8 µs je Auswertung von `fx.step` (alle 0,35 s).
* **Keine Beat-Wirkung:** die hörbare Musik der Strecke läuft mit **95,5 BPM** (Fenster 20 s: 95,5 und 191,5), der sichtbare Takt der Welt steht auf 74 BPM, die Periodizität bei 74 ist **−0,006**: kein Taktsignal, das zur Musik passt (`cathedral/music-tempo.json`); nichts hier pulsiert.
* **Nicht verändert:** Streckenlayout, Hindernisse, Fallen, Rampen, Abkürzungen, Boxengasse, Modelle, Himmel, Nebel (`haze`), Shader, `game.project`.

## 3.2 Quellen gelesen

| Quelle | Inhalt für dieses Paket |
|---|---|
| `docs/worlds/cathedral-of-ash.md` (Track-Doku, **frozen**, Umbau 2026-10-11, Spiel-/Kollisionsdurchgang 2026-10-12, Integrationsdurchgang 2026-10-14) | Mondlichtruine bei Nacht, 2521 m über vier Ebenen, 394 Knoten; **Stimmung:** blau-violetter Stein, warme Fackel- und Kohlebecken-Inseln, Buntglas als farbige Leuchtflächen, hoher Mond, Nebel und Bloom; **Feuer** ist Modell plus Flackern plus Glut und Rauch; zwei Abkürzungen (Cloister Cut, Broken Gallery), zwei Sprungpaare, fünf Fallen (Schuttfall ×2, Wasserspeier ×2, Glockenpendel), Boxengasse; der Spielfluss lebt davon, dass die **Kamera die Wahrzeichen sieht** |
| `audio-handoff/references/WORLD-01_metal-world-1_BIBLE_DE.md` (Ordner „ audio-handoff“ mit führendem Leerzeichen; Entwurf vom 31.10., **neue Vorschläge**) | Palette **Indigo / Amethyst / Cold Silver / Candle Gold**; „Zweite Gefahr: Bühnennebelinseln … nie unsichtbare Hindernisse oder vollständige Sichtblockade“ (gebaut wurde das **nicht**); der Entwurf nennt andere Abkürzungen und Sprünge als die gebaute Strecke: **gefolgt wurde der gebauten Strecke** |
| `game/worlds/metal/cathedral_of_ash/overlay.lua`, `life.json`, `track.json` | `look` (Belichtung 1,13, Bloom, Hemisphäre 0,40), Dunst `haze` 45 bis 340 m (höchstens 0,62), **Lichtregeln** (Kohlebecken, Fackel, Bogen mit Kronleuchter, Startportal, Rosenwand, Statue, Glockenturm, Kreuzgangtor, Brunnen, Boxen), 11 Lichtinseln in den Streckendaten, 943 Landmarken, 122 Lebenseinträge (34 Flammen mit Glut und Rauch, 6 Rauchfahnen, 35 Fahnen, 8 Laternen, 2 Fledermausschwärme), `music.bpm` 74 |
| Concept Art | **im Repository nicht gefunden** (`NOT FOUND`): es gibt die Streckenkarte, Engine-Bilder in `docs/` und die Fahrbilder dieses Pakets; die Identität ist die der Track-Doku |
| AP-05, AP-11 (diese Dokumente) | Emitter-Budget 52 von 64, Cathedral läuft mit höchstens 15 von 26 Effekten (**Spielraum**), Komponenten-Grenzen |

## 3.3 Bestand und Befund

Die Strecke ist **monumental gebaut** (Arkaden, Rippenbögen mit Kronleuchtern, Rosenwand, die Apsiswand mit ihren Buntglasfenstern, Glockenturm, Mond) und **kalt**: Blau und Violett überall, warm nur an Fackeln und Kronleuchtern. Was im Bild fehlt, sind **Tiefenhinweise**:

| Befund (Standbilder des unveränderten Standes, `old720` der Läufe, Kamera auf dem Spielerkart und auf Kart 9) | Folge |
|---|---|
| Die Luft im Schiff ist **leer**: keine einzige Partikel zwischen den Bögen, obwohl Glut von 34 Flammen aufsteigt (sie steht an den Fackeln, nicht im Raum) | der Raum hat keine Tiefe in der Mitte |
| Das **Buntglas** (Schiff, Apsis, Kreuzgang) leuchtet nur als Fläche; es wirft **kein Licht auf die Straße**, die Fahrbahn ist einfarbig blauviolett | die Glaswand ist Kulisse, nicht Lichtquelle |
| Die Warm-Kalt-Spannung gibt es nur an Fackeln und Kronleuchtern | wenig Kontrast in der Fahrbahnebene |
| Die Fahrbahn und die Gegner sind überall **gut lesbar** | **nichts davon darf verloren gehen** |

## 3.4 Entscheidung: was gebaut wird und was nicht

| Kandidat | Entscheidung | Grund |
|---|---|---|
| **A. warme Schwebeteilchen** (der vorhandene Ember-Effekt, wenige Quellen) | **gebaut** | der Raum bekommt Tiefe in der Mitte; warm gegen kalt; keine neue Datei, kein neuer Emitter-Typ, das vorhandene Budget und die vorhandenen Regeln (Reichweite, Dichteanteil, Ruhe bei reduzierter Bewegung) |
| **B. Lichtflecken des Buntglases** (Lichtinseln auf der Fahrbahn) | **gebaut** | das Glas wird zur Lichtquelle; Amethyst, Blau und Kerzengold sind die Palette der Bibel; vorhandenes Shader-System, keine Transparenz, keine Geometrie, kein Takt |
| flächiger Nebel / Bühnennebelinseln | **nein** | die Aufgabe verbietet Nebelwände; der Dunst der Strecke (`haze`) besteht schon |
| Lichtkegel als durchscheinende Kegel (Geometrie) | **nein** | wäre ein neues Modell mit transparenter Fläche (Occlusion-Risiko, Sprint 1); die Lichtinsel auf der Fahrbahn ist der Kegel im Bild, der gelesen werden darf |
| Lichtpuls im Takt | **nein** | kein Taktsignal (3.1) |
| Änderungen an `overlay.lua`, `life.json`, `track.json`, Shadern, `lighting`-Regeln der Landmarken | **nein** | eingefrorene Strecke, erzeugte Daten, keine globalen Renderänderungen; das Profil liegt in `vfx.json` |
| eigene Partikel-Datei „Asche“ (blasser, langsamer) | **nein** | bräuchte eine neue Fabrik in allen fünf Rennkollektionen (erzeugte Dateien) |

## 3.5 Das Cathedral-Effektprofil (`game/content/foundation/vfx.json`, `tracks.cathedral_of_ash.atmosphere`)

`node` = ein Knoten der Runde, `lateral` = Meter rechts der Mittellinie, `height` = Meter über dem Knoten; aufgelöst von `game/core/environment/depth.lua` (auch bevor die Rennsitzung die Strecke vorbereitet hat: die Richtung kommt dann vom nächsten Knoten, höchstens 0,5 m Abweichung).

| Feld | Wert | Bedeutung |
|---|---|---|
| `motes.sources` | 14 Quellen: Schiff 3, 11, 17, 19, 22; Nordquerschiff 32, 55; Apsis 68, 84; Kreuzgang 132; letztes Schiff 328, 342, 351, 370 | 3,5 bis 6 m über der Fahrbahn, 5 bis 7 m neben der Mittellinie, **in der Fahrbahn**, nie hinter einer Wand; jede Quelle **mindestens 30 m** von jeder Falle, Rampe, jedem Abkürzungsmund und jeder Boxengassen-Marke entfernt (der Test hält das fest) |
| `motes.scale` / `tint` | 2,6 / (1,0 / 0,9 / 0,75), Stärke 0,75 | Größe des Ember-Effekts (bei 1,2 waren die Teilchen aus 60 m nur 1 bis 3 Bildpunkte groß: gemessen, kein Schwebeteilchen), Tönung nach unten (Kerzengold) |
| `accents.pools` | fünf: Apsis Knoten 69 (Amethyst), 74 (Kerzengold), 79 (Blau), jeweils 8 m links der Mittellinie auf der Straße; Schiff Knoten 12 (rechts) und 20 (links) in Blauviolett | auf der Straße vor den Fenstern, deren Farbe sie tragen (die Apsisbögen stehen 26 bis 31 m **links**, die Schiffsbögen 18 m beiderseits) |
| `accents.radius` / `intensity` / `priority` | 20 m / 2,4 / 1,6 (Apsis), 14 m / 2,0 / 2,0 (Schiff) | Lichtinsel wie die der Streckendaten; **kein** `music`-Eintrag, kein Puls, kein Flackern; Rang ≥ dem der Fackeln, damit sie unter den sechs Inseln je Bild vorkommen |

Eine Strecke ohne diese Teile hat **nichts davon**; `racing.cap_fx_arena_off=1|motes|accents` (nur Entwicklung) lässt sie weg.

## 3.6 Umsetzung

| Datei | Änderung |
|---|---|
| `game/core/environment/depth.lua` (neu) | reine Funktionen: `motes(track)` (Quellen für `fx.new`), `accents(track)` (Lichtinseln im Format der Streckendaten), `place` (Knoten, seitlich, Höhe); liest nur Daten, schreibt nichts, kein Hörer, kein Objekt |
| `game/core/environment/fx.lua` | `fx.new(config, rules, weather, extras)`: Extra-Quellen sind **Quellen wie die anderen** (derselbe Bereich, derselbe Dichteanteil, **dasselbe** Budget, dieselbe Auslauf-Regel); die Tönung wird **nach jedem `play`** gesetzt (eine Konstante lässt sich nur auf einem laufenden Effekt setzen: die Engine warnte 20-mal, bevor das so war); bei **reduzierter Bewegung** laufen die Extra-Quellen nicht |
| `game/core/environment/life.lua`, `game/main/bootstrap.script` | reichen die Quellen von `depth.motes(track)` an `fx.new` weiter (je eine Zeile) |
| `game/render/lighting.lua` | die Lichtinseln aus `depth.accents` werden wie die `light_pools` der Streckendaten eingereiht (sechs je Bild, Rang nach Abstand und Priorität) |
| `game/content/foundation/vfx.json`, `vfx.lua` | das Profil |
| `game/main/devcap.lua` | **nur Entwicklung:** `racing.cap_fx_arena_off` kennt die Teile `motes` und `accents`; `racing.cap_mote_probe=above\|below` mit `racing.cap_mote_node` (eine Ember-Quelle 1,5 m über bzw. 14 m unter der Fahrbahn, bei Rennsekunde 2,0 gespielt: der Tiefenbeleg; die eine zusätzliche Spawn-Stelle steht im Registrar des Kapazitätsmodells) |
| `tools/riff_capacity/spawn.py`, `demand.py` | das Kapazitätsmodell kennt die neue Spawn-Stelle in `fx.lua` und zählt die Quellen des Profils (vorher: „UNBEKANNT“, jetzt gezählt) |
| Tests, Werkzeuge | 3.8, 3.10 |

Nicht berührt: `game.project`, Shader, Renderdateien (`world_pass.lua` wird nur gelesen), Streckendaten, Hindernisse, Fallen, Rampen, Abkürzungen, KI, HUD, Audio und Musik, Riff Rewind, Wetter, Boxenstrategie.

## 3.7 Belege

**Methode.** Dieselben Kamerasituationen **einmal ohne und einmal mit** die Teile im **selben Build** (`racing.cap_fx_arena_off=1` lässt das ganze Profil weg, `motes` oder `accents` je einen Teil), Vulkan auf der Radeon 890M, **beide Zielauflösungen 1280×720 und 1280×800**, `tools/vfx_razor_look.py` (Standbilder nach Rundenmeter der ersten Runde mit dem vollen Feld von zwölf Karts; die Kamera auf dem Spielerkart und auf Kart 9, einem Kart aus der Mitte des Feldes). Das Rennen ist deterministisch (Seed 731); die Bilder eines Paars liegen auf wenige Hundertstelsekunden **am selben Augenblick** (die Rennuhr der HUD steht im Bild; Paare, deren Uhr um mehr als eine Zehntelsekunde abweicht, sind für Messwerte nicht benutzt). **Zwei Zwischenstände stehen im Verlauf:** die erste Fassung der Teilchen (Maßstab 1,2) war aus 60 m nicht zu sehen (1 bis 3 Bildpunkte), die zweite (Maßstab 2,6, Tönung nicht gesetzt) lief mit voller Stärke, weil die Tönung auf einem **gestoppten** Effekt nicht gesetzt werden kann (20 Warnungen der Engine im Lebenslauf-Lauf, danach behoben: Tönung nach dem `play`, 0 Log-Probleme).

**Lichtflecken (`accents`) und Teilchen (`motes`) getrennt, mit gegen ohne** (Helligkeit des Fahrbahnstreifens in der Bildmitte unten; „Flecken“ = die Zahl runder, warmer, leuchtender Flecken von 20 bis 1 600 Bildpunkten im oberen Teil des Bildes ohne die HUD-Felder, ohne den Effekt / mit ihm):

| Stelle (Rennsekunde / Rundenmeter) | Lichtflecken allein: Fahrbahn 720 | 800 | Teilchen allein: Flecken 720 | 800 |
|---|---|---|---|---|
| Schiff, kurz nach dem Start (3,5 s) | **+43,4 %** | **+47,0 %** | 4 → 7 | 5 → 7 |
| Schiff, geradeaus (6 s) | +0,5 % | +0,3 % | 4 → 9 | 7 → 10 |
| Schiff, Meter 150 | **+14,9 %** | **+21,6 %** | 5 → 11 | 16 → 13 |
| Apsis, Meter 520 | **+8,0 %** | **+10,0 %** | 14 → 21 | 17 → 20 |

Gleicher Augenblick, Kamera auf dem Spielerkart, 1280×720, das ganze Profil (`cathedral/ab-zones-720.jpg`): Schiff (Meter 66) **+22,8 %**, Nordquerschiff (Meter 282) **−0,1 %**, Apsis (Meter 520) **+11,8 %**, Kreuzgang (Meter 984) **+0,4 %**: das Licht fällt **nur** dort, wo die Inseln stehen. Die Karts in der Insel werden amethyst überstrahlt, sind aber klar zu lesen; Fahrbahnrand, Gegner, Boostfeld und die Zeiger der HUD bleiben frei (`cathedral/ab-nave-720.jpg`, `ab-zones-720.jpg`, `ab-zones-800.jpg`).

**Die Teilchen** sind im Bild warme Orbs zwischen den Bögen gegen das kalte Blau (`cathedral/motes-closeup.jpg`: Vergrößerung des Schiffs 3,5 s nach dem Start); das Zählmaß streut (Flammenflackern und Fenster sind in beiden Bildern gleich, aber nicht Bild für Bild: bei 1280×800 war es an einer Stelle kleiner als ohne), belegt sind die Teilchen deshalb durch die Bilder und den Tiefenbeleg.

**Tiefenverhalten und Occlusion in der Engine** (`racing.cap_mote_probe`, nur Entwicklung; `cathedral/probe-depth.jpg`): eine Ember-Quelle (Maßstab 2, 2 m links der Mittellinie) am Knoten 9, bei Rennsekunde 2,0 gespielt und etwa 1,2 s später aus der Kamera `high` (von oben auf die Fahrbahn; die Embers steigen schnell und wären mit der Verfolgerkamera aus dem Bild) fotografiert; drei Läufe, sonst gleich: **ohne** Quelle (oben im Bild): keine Embers auf der Fahrbahn; **1,5 m über der Fahrbahn** (Mitte): die orangen Embers stehen auf der Fahrbahn vor dem Kart, **sie sind zu sehen**; **14 m unter der Fahrbahn** (unten): **nichts ist zu sehen**, das Bild gleicht dem ohne Quelle (zwei frühere Sonden mit 3 bis 12 m unter der Fahrbahn waren nicht aussagekräftig: die Embers lagen außerhalb des Bildes, die Quelle hinter der Kamera). Der Partikelpass zeichnet mit **eingeschaltetem Tiefentest und ohne Tiefenschreiben** nach der undurchsichtigen Welt (`game/render/world_pass.lua`, ein Quelltext-Wächter hält das fest): ein Ember hinter einem Pfeiler, einer Wand oder unter der Fahrbahn wird nicht gezeichnet; es gibt **keine** transparente Fläche, die etwas verdeckt (keine Geometrie, kein Nebel).

**Engstellen und Kurven mit Gegnern** (`cathedral/dense-field-kart9.jpg`, 1280×720, Kamera auf Kart 9 in der ersten Runde mit dem vollen Feld von zwölf Karts, ein Bild je Abschnitt der Runde, zeilenweise: Schiff, Nordquerschiff, Apsis, Südquerschiff, Kreuzgang, Galerie, Glockenturm, letztes Schiff; ein Bild (Südquerschiff) war veraltet, seine HUD-Uhr zeigte die Zeit des Vorbildes, und wurde neu aufgenommen): Fahrbahn, Gegner vor und neben dem Kart (auch in der Kurve der Apsis und im vollen Feld nach dem Start), Kerben, Boostfelder und die Zeiger der HUD sind überall lesbar; die Teilchen stehen über der Fahrbahn zwischen den Bögen, nicht auf ihr; **die beiden Abkürzungen und die Sprünge** liegen mindestens 30 m von jeder Ember-Quelle entfernt (der Test hält das fest) und die Lichtinseln liegen weder an den Fallen noch an den Mündern der Abkürzungen noch an der Boxengasse.

**Beide Zielauflösungen:** die Vorher-nachher-Bilder (`cathedral/ab-zones-720.jpg`, `ab-zones-800.jpg`, Kamera auf dem Spielerkart) und alle Messwerte der Tabelle liegen in 1280×720 **und** 1280×800 vor; das Dichtefeld mit der Kamera auf Kart 9 ist in 1280×720 eingecheckt (die Läufe in 1280×800 liegen als Rohdaten unter `build/`, nicht im Repository).


## 3.8 Tests

`tests/vfx_depth.lua` (reine Lua-Logik gegen die **echten** Streckendaten und den **echten** Code von `fx.lua` mit der Defold-Schnittstelle nach den gemessenen Regeln): **PASS**, 247 Prüfungen (≈ 1 s); `tests/test_vfx_depth.py` (7): Quelltext-Wächter; angepasst: `tests/vfx_arena.lua`, `tests/test_vfx_arena.py` (Cathedral hat jetzt Tiefenteile, aber weder Schwall noch Funken), `tests/test_validate_suite.py` (123 Module); unverändert, aber maßgeblich: `tests/test_riff_capacity.py` (jede `factory.create`-Stelle muss im Registrar des Kapazitätsmodells stehen: die Sonde in `devcap.lua` und die Extra-Quellen in `fx.lua` brachen ihn, bevor sie eingetragen waren).

| Fall | Prüft |
|---|---|
| Daten | nur die Cathedral hat `motes` und `accents`; kein Takt, keine Musik, kein Puls, kein Flackern; 8 bis 16 Quellen, **niedrig** (2,5 bis 8 m), **in der Fahrbahn**, in den fünf monumentalen Abschnitten (im Schiff die meisten); fünf Lichtinseln, **kühl oder bernsteinfarben, nie rot**, Radius und Stärke im Raum; die Apsis-Inseln liegen auf der **Seite des Glases**; **jede Quelle mindestens 30 m, jede Insel mindestens 20 m von jeder Falle, Rampe, jedem Abkürzungsmund und jeder Boxen-Marke** |
| Auflösen | Position = Knoten, seitlich rechts, Höhe darüber (gegen `landings.frame`); **vor und nach dem Vorbereiten der Strecke** dieselbe Stelle (≤ 0,5 m); andere Strecke, keine Strecke: nichts; der Entwicklungsschalter lässt je einen Teil weg, ein fremder Schalter ändert nichts, im Release ist er wirkungslos; **die Strecke wird nicht verändert** |
| Extra-Quellen in `fx.lua` | je Quelle ein Objekt, gestoppt; **nichts wird beim Anlegen getönt** (die Engine warnt sonst), **nach dem `play` beide Emitter**; nur die Quellen in 110 m laufen; ein niedrigerer Feueranteil dünnt sie aus; **reduzierte Bewegung: keine, und kein Aufruf auf einem gestoppten Effekt**; nach dem Auslauf kommen sie zurück; Neustart: alle gestoppt; **40 Flammen und die Quellen um einen Kart verlangen nie mehr als 52 Emitter** |

Quelltext-Wächter (`tests/test_vfx_depth.py`): das Profil nennt keinen Takt; `depth.lua` kennt keinen Bus, keine Musik, kein `factory`/`go`/`particlefx` und schreibt nichts in Strecke oder Sitzung; `fx.lua` hat **drei** Spawn-Stellen und benutzt **die vorhandene** Ember-Fabrik, setzt die Tönung nur nach `play`, lässt Extra-Quellen bei reduzierter Bewegung weg und behält das Budget (52, zwei Emitter je Effekt, derselbe Prüfsatz für alle Quellen); `lighting.lua` reiht die Inseln **ohne** `music` ein und hat weiter sechs Inseln je Bild; **`world_pass.lua` zeichnet die additiven Partikel mit eingeschaltetem Tiefentest und ohne Tiefenschreiben** (der Beleg dafür, dass ein Ember hinter einem Pfeiler oder unter der Straße nicht gezeichnet wird); das Kapazitätsmodell kennt die Spawn-Stelle.

**Gesamtlauf:** `./tools/defold build` 0 Fehler; `./tools/defold smoke`: `RUNTIME PASS` (fünf Fahrer, Bullet-Rampen, drei gültige Runden); `./tools/validate`: **PASS** in 664 s (131 Lua-Module, 489 Lua-Dateien, 461 Python-Tests).

## 3.9 Last

CPU (`tools/vfx_surface_bench.lua`, Lua 5.4, also eine Obergrenze; Maschine ruhig): `fx.step` je Auswertung (alle 0,35 s) **10,7 µs** mit den 34 Flammen, **16,5 µs** mit den 14 Quellen dazu (**+5,8 µs** je Auswertung, etwa 0,3 µs je Bild); das Auflösen von Teilchen und Lichtinseln **16,6 µs einmal je Rennen**. Engine (`tools/vfx_lifecycle_run.py`, Cathedral, Rennen, Drift, Pause, Weiter und zwei Neustarts; 44 Zählungen; Lauf nach dem letzten Stand des Profils, danach wurde nur die Entwicklungssonde in `devcap.lua` geändert): Spielobjekte **2121** (bei allen 44 Zählungen gleich, vorher 2107), Modelle 283 und Fabriken 137 (unverändert), laufende Partikel-Effekte 4 bis 17, Zeichenaufrufe 110 bis 349 (Streuung des Rennens, kein Vergleichslauf), **0 Fehler, 0 Probleme im Log**; die Zahl der Spielobjekte steigt über die Neustarts nicht. Die **Bildzeit** wurde **nicht** verglichen (`NOT MEASURED`: kein Messfenster; die Wirkung der Teilchen auf die Zeichenaufrufe ist null, es gibt keine neue Zeichenart; die Lichtinseln ändern die Zahl der Inseln je Bild nicht, sie ändern ihre Auswahl). **Capacity-Gate** (`./tools/riff-capacity check --all`): Cathedral Spielobjekte 2 137 von 4 096 (52,2 %, Szenario „pit“), Partikel-Komponenten 95 von 256 (37,1 %, „grid“; die Quellen sind eingerechnet), Fabriken 137 von 256, Modelle 301 von 400, Kollisionsobjekte 1 147 von 1 600; das Gesamturteil bleibt „UNKNOWN“ **wie vor diesem Paket** (vier Einstellungen ohne Beweis: `particle_fx.max_particle_count`, `resource.max_resources`, `rig.max_instance_count`, `sound.max_sound_instances`).

## 3.10 Dateien und Befehle

```sh
python3 tools/validation/run_lua.py tests/vfx_depth.lua                                   # ≈ 1 s
python3 -m unittest tests.test_vfx_depth tests.test_riff_capacity
tools/vfx_razor_look.py run --out DIR --label off|on --track cathedral_of_ash --plan zones [--size 1280x800] [--kart 9] [--extra racing.cap_fx_arena_off=1|motes|accents]
python3 tools/vfx_depth_compare.py --off DIR --on DIR --shots d_66,d_520 --out FILE.jpg   # Streifen aus | an mit Messwerten
tools/vfx_razor_look.py run ... --extra racing.cap_mote_probe=above|below|none racing.cap_fx_arena_off=1   # der Tiefenbeleg
python3 tools/vfx_music_tempo.py assets/audio/processed/music/gaf/w01_03_into_the_cathedral.ogg --clock-bpm 74
python3 tools/validation/run_lua.py tools/vfx_surface_bench.lua HEAD                        # CPU
```

Geändert oder neu: `game/core/environment/depth.lua` (neu), `fx.lua`, `life.lua`, `game/main/bootstrap.script`, `game/render/lighting.lua`, `game/content/foundation/vfx.json`, `vfx.lua`, `game/main/devcap.lua` (nur Entwicklung), `tools/riff_capacity/spawn.py`, `demand.py`, `tests/vfx_depth.lua`, `tests/test_vfx_depth.py`, `tests/vfx_arena.lua`, `tests/test_vfx_arena.py`, `tests/test_validate_suite.py`, `tools/validation/lua_modules.py`, `tools/vfx_razor_look.py` (jede Strecke, Auflösung, Zonenplan), `tools/vfx_depth_compare.py` (neu), `tools/vfx_surface_bench.lua`. **Rollback:** `git revert` der AP-14-Commits; nur die Wirkung abschalten: den Schlüssel `motes` und/oder `accents` unter `tracks.cathedral_of_ash.atmosphere` in `vfx.json` löschen und `./tools/assets data` ausführen (eine Strecke ohne Profil verhält sich wie vorher, das Kapazitätsmodell zählt dann keine Quellen).

## 3.11 Grenzen und offene Entscheidungen

* **Nicht gebaut:** Lichtkegel als durchscheinende Geometrie, Bühnennebelinseln, eine eigene blasse „Asche“-Partikel (bräuchte eine neue Fabrik in allen fünf Rennkollektionen, erzeugte Dateien): die Aufgabe und die Sprint-Regeln (kein Nebel, keine Pipeline-Änderung) sagen nein; **Entscheidung für Sie**, ob eine eigene Aschen-Partikel (blasser, langsamer, ein neuer Effekt in `game/content/fx/`) in einem späteren Paket gewünscht ist.
* **Die Teilchen sind warm-orange** (der Ember-Effekt hat die Farbe im Effekt, die Tönung kann sie nur dämpfen, nicht umfärben): sie lesen sich als Kerzenglut im kalten Stein, nicht als Mondstaub.
* **Das Zählmaß für die Teilchen streut** (runde warme Flecken im Bild: Flammenflackern und Fenster sind in beiden Bildern gleich, aber nicht Bild für Bild; bei 1280×800 war die Zählung an zwei Stellen **kleiner** als ohne): belegt sind die Teilchen durch die Bilder und den Tiefenbeleg, nicht durch die Zählung.
* **Die Lichtflecken im Schiff sind kräftig** (Helligkeit der Fahrbahn bis +43 % in der Nähe einer Insel, im Mittel der Schiffstrecke +15 bis +19 %): sie färben Karts in der Insel (Amethyst); Gegner und Fahrbahn bleiben lesbar; wer sie ruhiger will, senkt `intensity` im Profil (eine Zahl je Insel, kein Code).
* **Verglasung des Kreuzgangs** (Bögen 14 m neben der Straße) hat **keine** Lichtinsel (nicht gebaut: Rang und Platz unter den sechs Inseln des Brunnens und des Tors).
* **Riff-Rewind-Wiedergabe:** nicht getestet in der Engine (`NOT TESTED`); die Quellen gehören der Welt, nicht dem Rennen: ein Schnitt des Fokus leert sie wie die Flammen (`fx.lua` flush).
* **`NOT TESTED`:** OpenGL, Co-op-Splitscreen (die Quellen folgen dem ersten Kart, wie die Glut der Flammen), Regen auf Into the Cathedral (Zustand `rain`), reduzierte Bewegung in der Engine (im Test belegt), ein vollständiges Rennen mit zwölf Karts über mehrere Runden in der Engine mit den Effekten (belegt: die erste Runde mit dem vollen Feld, Kamera auf dem Spielerkart und auf Kart 9).
* **`NOT MEASURED`:** die Bildzeit; die GPU-Zeit der Teilchen und Lichtinseln allein.
* **Übergabe an AP-15 und AP-16:** `depth.lua` und der Quellentyp „Extra-Quellen“ sind für jede Strecke mit Profil benutzbar (Thunderforge, Frostfire Run): ein Profil, kein Code; die Abstandsregel (30 m zu Fallen, Rampen, Abkürzungsmündern, Boxengasse) steht als Test, der auf die Strecke angepasst werden kann.


# 4. Thunderforge (AP-15)

Stand: 2026-11-20. Alle Zahlen stammen aus Läufen dieses Pakets (Werkzeuge in 4.10, Bilder und Rohdaten in `thunderforge/`) oder tragen ihre Herkunft. Fehlendes heißt `NOT MEASURED`, `NOT TESTED`, `NOT IMPLEMENTED` oder `BLOCKED`.

## 4.1 Kurzfassung

* **Gebaut sind zwei Effekte, beide an echten Quellen der Gefahren der Strecke, keiner frei schwebend, keiner an einen Takt gebunden:** (1) **Funken, wo der Stahlkopf eines Hammers aufschlägt** (`strikes`, die zwei Hämmer `hammer_1` und `hammer_2` der Kurve „The Hammer“): das Modul und die Zahlen der Pressen von Razorline Riot (AP-13), nur mit einem neuen Feld `ids`, das die Gefahren benennt (die beiden fallenden Felsen der Klippenfahrt sind auch Pressen und werfen **keine** Funken); (2) **ein Dampfimpuls aus dem Schlot eines Dampfventils, wenn dessen Ausstoß beginnt** (`steam`, die zwei Ventile `steam_vent_1` und `steam_vent_2` in der Schmiede): der vorhandene Einmal-Staubeffekt (`#fx_dust`), blass getönt, aus der Spitze des Entlüftungsschlots (`tf-vent-stack`), der an der Bande neben dem Ventil steht.
* **Beide laufen auf dem reinen Rennuhr-Zyklus der Gefahr** (`game/core/track/gimmicks.lua`), demselben, den der Strahl, der Hammerkopf und die Kollision lesen: der Aufschlag und der Ausstoß werden als **Kante des Zykluszählers** gefunden, nicht als Zeitgeber. Nichts wird in das Rennen, die Karts oder die Gefahr geschrieben.
* **Nicht gebaut** (4.4): ein dritter Effekt („Hitze-Akzent“): die Hitze der Schmiede tragen schon die Lichtinseln für Tiegel, Lavabecken, Fackelstapel und Kühlturm (`overlay.lua`), ein neuer Effekt hätte dort keine neue Quelle; Dampf an den Kühltürmen und Fackelstapeln (weit von der Straße, die Flammen dort rauchen schon); Funken beim Fels; die weißen Dampfstrahl-**Modelle** der Ventile (Gefahrenbild, nicht angefasst).
* **Gemessen, mit und ohne im selben Build, 60-Bilder-Filme mit der HUD-Uhr als Kalibrierung, beide Zielauflösungen:** die Funken des Hammers sind im Bild als orangeweißer Fächer am Fuß des Hammers zu sehen (`thunderforge/ab-hammer-720.jpg`, `-800.jpg`); die Dampfimpulse als blassgraue Wolke über dem Schlot neben den Strahlen (`ab-vents-720.jpg`, `-800.jpg`). Fläche: Funken 0,22 bis 0,27 % des Bildes, Dampf bis etwa 0,7 % (im Maximum bis 2,9 %, obere Schranke); beides **oberhalb** des Straßenbands vor dem Kart.
* **Last (12 Karts, 100 s, Engine):** Spielobjekte 1821 → 1823 von 4096, Partikel-Komponenten 32 → 34 von 256 (+2: ein Staubeffekt je Ventil), Modelle und Fabriken unverändert; Partikelecken je Sekundenmessung höchstens 6120 gegen 6072 ohne (+48 = 8 Bildflächen), Zeichenaufrufe höchstens 337 gegen 334; **CPU** +0,64 µs je Bild (Dampf) und +1,57 µs je Bild (Funkenprüfung) in Lua 5.4 (Obergrenze). Bildzeit und GPU-Zeit: `NOT MEASURED`.
* **Gemessen: die hörbare Musik hat bei 120 BPM eine starke Periodizität (0,854), genau der sichtbare Takt der Strecke (`music.bpm` 120)**; die Phase ist **nicht gemessen**, und die Gefahren laufen ohnehin auf der Rennuhr, nicht auf der Musik: **kein Effekt hier ist auf einen Schlag gelegt**, und wir behaupten keinen (`thunderforge/music-tempo.json`; Hinweis an Sie in 4.11).
* **Nicht verändert:** Streckenlayout, Hindernisse, Gefahren (Zyklus, Fußabdruck, Kollision), Rampen, Abkürzungen, Boxengasse, Modelle, Himmel, Wetter, Shader, `game.project`.

## 4.2 Quellen gelesen

| Quelle | Inhalt für dieses Paket |
|---|---|
| `docs/worlds/machine-reign.md` (Track-Doku, Umbau 2026-10-11, Spiel-/Kollisionsdurchgang 2026-10-13, Integrationsdurchgang 2026-10-14) | Gewitter über einer Bergschmiede bei Nacht, 2467 m über drei Ebenen, 282 Knoten, drei Abkürzungen (Furnace Cut, Maintenance Tunnel, Broken Bridge), ein Sprung mit Zwillingsrampen (The Hammer), Boxengasse; **Gefahren** (120-BPM-Raster, je mindestens eine Sekunde Warnung, mehr als 4,4 m freie Straße, nie mehr als ein Viertel der Geschwindigkeit): ein Lichtbogen, zwei Felsfälle, **zwei Dampfventile**, **zwei Hämmer**; Stimmung: kaltes Sturmblau, dunkler Stahl, das warme Orange der Schmiede (das einzige Feuer); „Feuer“ sind Flammen auf den Schloten, drehende Zahnräder und Manipulatorarme |
| `audio-handoff/references/WORLD-01_metal-world-1_BIBLE_DE.md` (Entwurf vom 31.10., **neue Vorschläge**) | Setting „gigantische Gipfelschmiede mit Wolkenfronten, Wettermaschinen, Glühöfen“, Palette **Storm Blue / Molten Orange / Iron Black / Electric White**, „Zweite Gefahr: seitliche Dampfausstöße mit gut sichtbarer, früh einsetzender Warnanimation“; die gebaute Strecke weicht ab (Hämmer statt Thunder Coils): **gefolgt wurde der gebauten Strecke** |
| `game/worlds/metal/machine_reign/{track.json,life.json,overlay.lua}` | 7 Zeitgefahren, 559 Landmarken, 118 Lebenseinträge (7 Flammen mit Glut und Rauch, 6 Rauchfahnen, 1 Funkenquelle am Tiegel, 24 Blitzblätter, 12 Zahnräder, Rotoren und Arme …), Lichtregeln für Portal, Tiegel, Lavabecken, Fackelstapel, Kühlturm, Hammerportal; Regen immer an (`environment.weather`), `music.bpm` 120 |
| Concept Art | **im Repository nicht gefunden** (`NOT FOUND`): die Identität ist die der Track-Doku |
| AP-05, AP-11, AP-13, AP-14 (diese Dokumente) | Emitter-Budget 52 von 64, Thunderforge hat **Spielraum** im Budget (28 Partikel-Komponenten, höchstens 30 von 52 Emittern in Betrieb), `strikes` mit Gate-Profil `press_strike`, die `extras` von `fx.lua`, die Abstandsregel der Tiefenteile |

## 4.3 Bestand und Befund

**Wo die Schmiede arbeitet** (reale Anlagen der Strecke, Rundenmeter = Bogenlänge der Knoten, 2455 m):

| Anlage | Stelle | Was schon an ihr passiert |
|---|---|---|
| Tiegel (46 m) mit Lavabecken, Hochofen, Schmiedemaschinen | Schmiede, Meter 967 bis 1140 | Flamme, Glut, Rauch und eine Funkenquelle an der Tiegelspitze, Lichtinseln (Tiegel 46 m Radius, Lava 34 m) |
| Fackelstapel (3), Schornsteine (3), Kühltürme (2) | 70 bis 90 m neben der Straße | Flammen mit Glut und Rauch (7), Rauchfahnen (6), Lichtinseln |
| **Dampfventile** `steam_vent_1`, `_2` mit Entlüftungsschlot (`tf-vent-stack`, 6,5 m) | Schmiede, Meter 1027 und 1071, links an der Bande | Gitter + Warnlampe, zwei **weiße Dampfstrahl-Modelle** wachsen im Ausstoß (1,2 s von 4 s); der Schlot steht still |
| **Hämmer** `hammer_1`, `_2` unter Hammerrahmen (18 m) | The Hammer, Meter 1434 und 1443, auf gegenüberliegenden Seiten | ein Stahlkopf fällt aufs Pflaster (Warnlampe, Schatten, 4 s Zyklus); **der Aufschlag ist stumm** |
| Felsfälle `rockfall_1`, `_2` | Klippenfahrt, Meter 837 und 867 | fallender Block mit **Staub** oben und beim Aufschlag (`life.lua`) |
| Lichtbogen `arc_climb` | Blitzanstieg, Meter 397 | Blitz-Modell; keine Funken (der Bogen ist Wetter, keine Anlage) |

**Befund (Standbilder des unveränderten Standes, `ab-*`-Filme „aus“, Kamera auf dem Spielerkart):**

| Befund | Folge |
|---|---|
| Der Hammerkopf trifft das Pflaster **ohne jede Spur**: kein Funke, kein Staub | ein Stahlkopf auf Asphalt ist die eine Anlage der Strecke, die Funken werfen müsste |
| Der **Schlot** des Ventils steht still, während zwei weiße Strahlen aus dem Gitter schießen | der Dampf hat keine sichtbare Quelle am Schlot; ein Impuls dort erklärt, woher der Dampf kommt |
| Die Dampfstrahlen sind **dicke, rein weiße Modelle** (im Bild „Zähne“), bei Annäherung ein großer heller Fleck | war **Gefahrenbild, nicht Teil von AP-15**; **nach der Freigabe des Auftraggebers neu modelliert (4.12)**; der Dampfimpuls steht daneben, nicht darüber (4.7) |
| Der Experten-Bot des Rundenprobe-Werkzeugs nimmt den **Furnace Cut** und fährt an den Ventilen vorbei | die Filme der Ventile nutzen den Autoplay-Fahrer (`tools/vfx_razor_ab.py` Szene `vents`) |
| Regen (CPU-Emitter), 24 Blitzblätter und die Weltlichter laufen immer | der Diff zweier Läufe zeigt Regen und Blitz, **jeder** Vergleich ist deshalb ein Bildvergleich mit Ausschnitt, kein Pixelvergleich des ganzen Bildes |

## 4.4 Entscheidung: was gebaut wird und was nicht

| Kandidat | Entscheidung | Grund |
|---|---|---|
| **A. Funken am Hammerkopf** (`strikes`, `ids` = beide Hämmer) | **gebaut** | echte Quelle (Stahl auf Asphalt), echter Zyklus, vorhandenes Modul und der vorhandene 18-Eintrag-Pool: kein neues Objekt, kein neuer Emitter |
| **B. Dampfimpuls am Schlot** (`steam`, vorhandener Staubeffekt, getönt) | **gebaut** | echte Quelle (der Schlot neben dem Ventil, 6,5 m hoch an der Bande), echter Zyklus (Beginn des Ausstoßes), ein Emitter je Puff, im gemeinsamen Budget; kein neues Asset, keine neue Fabrik (`#fx_dust` steht in jeder Rennkollektion) |
| Funken beim Felsfall | **nein** | ein Fels wirft Staub, und den hat er schon (`life.lua`); Funken wären ohne Quelle |
| Dritter Effekt „Hitze-Akzent“ (Embers am Lavabecken, Lichtinsel) | **nein** | die Lichtinseln für Tiegel, Lava, Fackelstapel und Kühlturm gibt es schon, das Lavabecken liegt 30 m **unter** der Straße; ein Effekt dort wäre Dekoration ohne neue Quelle und mit nachgewiesenem Platzbedarf im Budget |
| Dampf an Kühltürmen und Fackelstapeln | **nein** | 80 bis 90 m von der Straße, die Rauchfahnen dort gibt es schon |
| flächige Dampfwand, Nebel über der Schmiede, Dauerfeuer | **nein** | die Aufgabe verbietet Wände und frei schwebende Emitter; unklare Gefahrenzonen |
| Änderung der Dampfstrahl-Modelle, der Hammerköpfe, der Lichtregeln | **nein** | Gefahrenbild und Modelle (Sprint 1), `overlay.lua`/`life.json` sind erzeugt/eingefroren |
| Effekt im Takt der Musik | **nein** | die Phase der Musik zur Rennuhr ist nicht gemessen (4.1) |

## 4.5 Das Thunderforge-Effektprofil (`game/content/foundation/vfx.json`, `tracks.machine_reign.atmosphere`)

| Teil | Feld | Wert | Bedeutung |
|---|---|---|---|
| `strikes` | `kinds` / `ids` | `["press"]` / `["hammer_1","hammer_2"]` | nur die zwei Stahlhämmer, nicht die Felsfälle |
| `strikes` | `near`, `count`, `speed`, `up`, `height`, `scale`, `life` | 60 m, 12, 8 m/s, 3,2 m/s, 0,12 m, 3,0, 1,5 | die Zahlen von Razorline Riot (dort gemessen: kleiner war ab 25 m nicht zu sehen) |
| `strikes` | `color` | (1,0 / 0,8 / 0,42) | Stahl auf Asphalt: orangegelb, nie rot |
| `steam` | `kind` / `hazards` | `burst` / `["steam_vent_1","steam_vent_2"]` | die zwei Dampfventile |
| `steam` | `landmark` / `within` | `tf-vent-stack` / 16 m | der Schlot, der innerhalb von 16 m vom Knoten der Gefahr steht; **ohne Schlot kein Puff** |
| `steam` | `height` / `scale` | 6,6 m / 2,4 | Spitze des Schlots (6,5 m hoch); 2,4-mal die Größe des Staubeffekts (bei 1,4 war der Puff aus 60 m nur etwa 25 Bildpunkte groß: gemessen) |
| `steam` | `tint` / `min_smoke` | (1,7 / 1,8 / 2,0 / 1,0) / 0,4 | blass, kühl, nie warm; die niedrigste Qualitätsstufe (Rauchanteil 0,30) lässt die Puffs weg, alle anderen zeigen beide |

**Quellpositionen** (aus den Daten der Strecke aufgelöst; Rundenmeter = Bogenlänge der Knoten):

| Gefahr | Knoten / Meter | Takt (Rennuhr) | Quelle (x, y, z) |
|---|---|---|---|
| `steam_vent_1` | 118 / 1027 | Ausstoß beginnt bei 2,3 s + 4 s·n (Warnung 1,0 s, Strahl 0,3 + 0,9 s, Rückzug 0,5 s) | Schlot (−497,9 / 36,6 / 2,3), Sockel (−498 / 30 / 2) |
| `steam_vent_2` | 124 / 1071 | 4,3 s + 4 s·n (Versatz 2,0 s) | Schlot (−500,1 / 36,6 / −56,4) |
| `hammer_1` | 166 / 1434 | Aufschlag bei 2,6 s + 4 s·n | Innenseite des Kopfes (−359,8 / Straßenhöhe / −221,2), Seite +1, Reichweite 8 m |
| `hammer_2` | 167 / 1443 | 4,6 s + 4 s·n (Versatz 2,0 s) | (−369,3 / Straßenhöhe / −211,9), Seite −1 |

Abstand zu allem, was der Spieler lesen muss (gemessen an den realen Daten, vom Test mit **mindestens 25 m** gefordert): Schlot 1 → Mund des Furnace Cut **52 m**, Schlot 2 → Ende des Furnace Cut **48 m**, Hammer 1 → Zwillingsrampe **64 m**, Hammer 2 → **76 m**; zur Boxengasse mehr als 700 m, zu Boostfeldern und den anderen Mündern der Abkürzungen mehr als der Test fordert. Die Hämmer und die Ventile liegen mehr als 60 m auseinander.

## 4.6 Umsetzung

| Datei | Änderung |
|---|---|
| `game/core/feedback/strikes.lua` | `cfg.ids` (optional): nur diese Gefahren der Art; ohne `ids` verhält sich Razorline Riot wie vorher |
| `game/core/environment/steam.lua` (neu) | reine Funktionen: `puffs(track)` löst die Quellen aus den Daten auf (Schlot = nächste Landmarke des Profils innerhalb `within` m vom Knoten der Gefahr, sonst keine Quelle), `cycle`/`begins` (der Zykluszähler des Ausstoßes), `stack`, `hazard`; liest nur Daten, schreibt nichts, kein Hörer, kein Objekt; derselbe Entwicklungsschalter wie die anderen Teile |
| `game/core/environment/fx.lua` | `extras` der Art `puff`: ein Staubobjekt je Quelle (gestoppt angelegt, die Tönung **nach** dem `play`), `puffs(state,session)` je Bild: Kante des Zykluszählers (`steam.cycle`), nur im Bereich (110 m), nur wenn die Qualitätsstufe es zeigt, **nicht** bei reduzierter Bewegung, nur wenn das gemeinsame Budget von 52 Emittern es erlaubt (die lebenden Puffs zählen mit); eine Uhr, die zurückging oder sprang, ist ein neuer Blick, kein Ausstoß; `reset` räumt auf |
| `game/main/bootstrap.script` | reicht `steam.puffs(track)` zu den Tiefenquellen an `life.new` weiter (3 Zeilen) |
| `game/content/foundation/vfx.json`, `vfx.lua` | das Profil |
| `game/main/devcap.lua` | **nur Entwicklung:** eine Zeile `CAPPUFF` je gespielten Puff; `racing.cap_fx_arena_off=steam\|strikes\|1` (die Teile einzeln aus) |
| `tools/riff_capacity/spawn.py`, `demand.py` | das Kapazitätsmodell zählt die Puffs (`profile_puffs`: nur Ventile mit Schlot), vorher „UNBEKANNT“ für diese Quelle |
| Tests, Werkzeuge | 4.8, 4.10 |

Nicht berührt: `game.project`, Shader, Renderdateien, `world_pass.lua`, Streckendaten, `life.json`, Hindernisse, Gefahren, Rampen, Abkürzungen, KI, HUD, Audio und Musik, Riff Rewind, Wetter, Boxenstrategie.

## 4.7 Belege

**Methode.** Dieselben Rennen **einmal ohne und einmal mit** die Teile im **selben Build** (`racing.cap_fx_arena_off=strikes` bzw. `=steam` lässt nur den Teil weg), Vulkan auf der Radeon 890M, **beide Zielauflösungen 1280×720 und 1280×800**, zwölf Karts, Regen an, Qualitätsstufe der Capture-Läufe (MEDIUM). Das Rennen ist deterministisch (Seed 731); gefilmt wurde mit `tools/vfx_razor_ab.py` bei 60 Bildern je Sekunde, jeder Film trägt die Rennuhr der HUD, **zwei Ablesungen je Film** (erstes und letztes Bild) legen die Zuordnung Bild ↔ Rennsekunde fest; ein Paar „aus | an“ ist ein Paar **desselben Augenblicks** auf wenige Hundertstelsekunden (die HUD-Uhren stehen in jedem Bild: Hammer 720: an 56,60 → 64,60, aus 56,70 → 64,66; 800: an 56,66 → 64,65, aus 56,68 → 64,65; Ventile 720: an 40,68 → 49,65, aus 40,68 → 49,66; 800: an 40,68 → 49,66, aus 40,70 → 49,68). **Zwei Zwischenstände stehen im Verlauf:** (a) Standbilder des Rundenmeter-Werkzeugs waren für diese Augenblicke unbrauchbar (die Aufnahme liegt 0,25 s hinter dem gemeldeten Rennzeitpunkt, und die Streuung ist ±0,1 s: ein Bild zeigte die Uhr 0:58,46 für einen gemeldeten Augenblick von 58,72, **vor** dem Aufschlag), deshalb der Film; (b) die **erste Fassung des Dampfimpulses lief nie**: das Qualitäts-Preset der Capture-Läufe hat den Rauchanteil 0,65, und der zufällige Rang der beiden Quellen (0,92 und 0,78) schloss beide aus; behoben mit der Mindeststufe `min_smoke` (4.5), die zwei Quellen nicht von einem Zufallsanteil abhängig macht. Die erste Größe (Maßstab 1,4) war aus 60 m nur 25 Bildpunkte groß und wurde auf 2,4 gesetzt.

**Hammerfunken** (`thunderforge/ab-hammer-720.jpg`, `ab-hammer-800.jpg`; Zeilen 0,10 / 0,25 / 0,40 s nach dem Aufschlag von `hammer_1` bei Rennsekunde 58,6, links aus, rechts an): `CAPSTRIKE` meldet den Aufschlag bei 58,6 s (12 Funken, Rang 1: ein menschliches Kart in 60 m, nicht in 25 m) und von `hammer_2` bei 60,6 s (12 Funken, Rang 2). Im Bild: **ein Fächer aus orangeweißen Funken am Fuß des Hammers auf der Fahrbahn**, nach 0,25 s breiter, nach 0,4 s fast verglüht; im „aus“-Bild ist an derselben Stelle nichts. Größter heller Zuwachs im Ausschnitt: **2 000 bis 2 800 Bildpunkte = 0,22 bis 0,27 % des Bildes** (720 und 800; gemessen ohne das strenge HUD-Uhr-Tor von `vfx_diff_compare.py`, das Paare mit 0,02 bis 0,04 s Versatz verwirft: obere Schranken), bei 39 bis 50 % der Bildhöhe, also **oberhalb des Straßenbands vor dem Kart** (das Band beginnt bei 55 %). Der Hammerkopf, seine Warnlampe, der Schatten und die Straßenmarkierung bleiben frei.

**Dampfimpulse** (`ab-vents-720.jpg`, `ab-vents-800.jpg`; Zeilen 0,3 / 0,6 / 0,9 s nach dem Ausstoß von `steam_vent_2` bei 44,3 s): `CAPPUFF` meldet je einen Puff bei 38,3, 42,3, 44,3, 46,3 und 48,3 s (`steam_vent_1` alle 4 s ab 2,3 s, `steam_vent_2` ab 4,3 s, nur solange das Kart im Bereich der Stufe ist: 110 m bei HIGH, 99 m bei MEDIUM). Im Bild: **eine blassgraue Wolke über dem Schlot**, gleichzeitig mit den weißen Strahlen, nach 0,6 s am größten, nach 0,9 s verflogen; die Strahl-Modelle und das Gefahrenfeld auf der Straße sind **unverändert** und bleiben die klare Warnung. Fläche des größten Zuwachses: 0,45 bis 0,73 % des Bildes bei 0,3 s und 0,9 s, **bis 1,8 bis 2,9 % im Maximum bei 0,6 s** (obere Schranke: die Strahlen wachsen in derselben Zeit, die kleine Zeitstreuung der Paare zählt als Zuwachs mit); Straßenband vor dem Kart (nur die durch die HUD-Uhr bestätigten Paare, 800): 0,34 % bei 0,3 s und 0,013 % bei 0,6 s: **die Wolke deckt die Straße nicht**.

**Kritische Anlagen und die Lesbarkeit:**

| Anlage / Information | Prüfung | Ergebnis |
|---|---|---|
| Dampfventile (Gefahrenfeld, Warnlampe, Strahl-Modelle) | Filme 720 und 800, aus gegen an | unverändert, Wolke daneben und darüber; der Schlot steht an der Bande, 14 m neben der Mitte |
| Hämmer (Kopf, Lampe, Schatten) | Filme 720 und 800 | unverändert, Funken am Fuß, klein (≈ 0,25 % des Bildes) |
| Mündern und Enden der drei Abkürzungen (Furnace Cut, Maintenance Tunnel, Broken Bridge) und die Rampen | Abstand der neuen Quellen (Test, ≥ 25 m) | **PASS**, kleinster Abstand 48 m (Schlot 2 → Ende des Furnace Cut) |
| Boxengasse (Ein-/Ausfahrt, Buchten, Schilder) | Abstand (Test) | **PASS**, mehr als 700 m |
| Boostfelder, Warnsignale, HUD | Abstand (Test) und die Bilder | **PASS**, HUD, Pfeil, Abstandsanzeige und Gegner in allen Bildern frei |
| Gegner im dichten Feld | zwölf Karts in den Filmen (der Gegner vor dem Spielerkart, der Verfolger) | lesbar; Funken und Wolke stehen nicht über ihnen |

**Overdraw (Obergrenzen, nur CPU-/Partikelzahlen und Bildfläche; GPU-Zeit `NOT MEASURED`):** ein Puff = **ein Emitter** (`dust_0`, höchstens 14 Teilchen = 14 Flächen, 84 Ecken), 1,7 s lang, höchstens zwei zugleich (die Ventile sind um 2 s versetzt); die Funken sind **undurchsichtige Modelle** des Funkenpools (kein additives Überzeichnen, kein neues Objekt). Die Engine-Zählung (12 Karts, 100 s, einmal je Sekunde): **Partikelecken im Maximum 6120 mit, 6072 ohne, Mittel 2728 gegen 2600, Zeichenaufrufe im Maximum 337 gegen 334, laufende Partikeleffekte im Maximum 13 gegen 8** (`thunderforge/census-on-off.json`); der Regen (vier Emitter) bleibt der größte Posten.

## 4.8 Tests

`tests/vfx_forge.lua` (reine Lua-Logik gegen die **echten** Streckendaten, den **echten** Gefahrenzyklus und den **echten** Code von `strikes.lua`, `effects.lua`, `fx.lua`, `steam.lua`; die Defold-Schnittstelle nach den gemessenen Regeln): **PASS**, 16 108 Prüfungen (≈ 0,2 s); `tests/test_vfx_forge.py` (9): Quelltext-Wächter; angepasst: `tests/vfx_razor.lua`, `tests/vfx_arena.lua`, `tests/test_vfx_razor.py` (Thunderforge hat jetzt `strikes`, aber nur mit `ids`), `tests/test_vfx_depth.py` (die eine `create`-Stelle für Embers **und** Staub), `tests/test_validate_suite.py` (124 Module).

| Fall | Prüft |
|---|---|
| Daten | nur Thunderforge hat `steam`; Razorline Riot behält **alle** Pressen (kein `ids`); die Hämmer sind Pressen der Strecke, die Felsfälle auch und stehen **nicht** in `ids`; die Ventile sind `burst`-Gefahren mit `cue steam`, jedes hat einen Schlot in 16 m; Zahlen im vorgesehenen Raum, blass und kühl, nie warm, kein Takt, kein Puls |
| Zyklus | der Zykluszähler des Ausstoßes wächst genau dann, wenn die Stufe der Gefahr (`gimmicks.stage`) `strike` wird, vier Kanten in vier Perioden, für beide Ventile |
| Auflösen | Position = Spitze des Schlots; vor und nach dem Vorbereiten der Strecke dieselbe Stelle; andere Strecke, keine Strecke, **kein Schlot: nichts**; der Entwicklungsschalter (`steam`, `1`) lässt sie weg, ein fremder ändert nichts, im Release ist er wirkungslos |
| Abstand | jede Quelle und jedes Hammerende mindestens 25 m von Rampen, Mündern und Enden der Abkürzungen, Boostfeldern, Boxen-Marken; Ventile und Hämmer mehr als 60 m auseinander |
| Puff in `fx.lua` | ein Staubobjekt je Quelle, gestoppt, **nichts wird beim Anlegen getönt**, die Tönung **nach dem `play`** auf `dust_0`; je Ausstoß ein Puff (vier Ausstöße, vier Puffs), auf dem Bild, in dem er beginnt; nie ein Aufruf auf einem gestoppten Effekt; weit entfernt nichts; Stufe 0 und 0,30 nichts, 0,45 bis 1,25 beide; reduzierte Bewegung nichts; ein Sprung der Uhr über den Ausstoß oder zurück: ein neuer Blick; Neustart räumt auf; **das gemeinsame Budget (52 Emitter) wird nie überschritten, ein Puff wartet auf einen freien Emitter** |
| Hämmer durch den echten Funkenpool | der Aufschlag auf dem Bild, in dem der Kopf die Straße erreicht, 12 Funken, **kein** Funke für den Felsfall, ein Aufschlag je Periode, **kein Objekt wird angelegt** |

Quelltext-Wächter (`tests/test_vfx_forge.py`): das Profil nennt keinen Takt und keine freie Quelle; `steam.lua` kennt keinen Bus, keine Musik, kein `factory`/`go`/`particlefx` und schreibt nichts; `fx.lua` hat weiter **drei** Spawn-Stellen, benutzt die vorhandene Staub-Fabrik (jede Rennkollektion hat sie), setzt die Tönung nur nach `play`, findet den Puff auf `steam.cycle`, behandelt eine Uhr, die sprang, als neuen Blick, lässt Puffs bei reduzierter Bewegung und auf der niedrigsten Stufe weg und rechnet sie in das Budget; `strikes.lua` legt nichts an; das Kapazitätsmodell zählt die Puffs.

**Gesamtlauf:** `./tools/defold build` 0 Fehler; `./tools/defold smoke`: `RUNTIME PASS` (fünf Fahrer, Bullet-Rampen, drei gültige Runden); `./tools/validate`: **PASS** in 679 s (132 Lua-Module, 490 Lua-Dateien, 470 Python-Tests).

## 4.9 Last

CPU (`tools/vfx_surface_bench.lua`, Lua 5.4, also eine Obergrenze; echte Lebenseinträge der Strecke): `fx.step` je **Bild** 0,69 µs, mit den zwei Puffs 1,33 µs (**+0,64 µs** je Bild für die Kantenprüfung); `strikes.step` je Bild 0,14 µs ohne Profil, 1,70 µs mit dem `ids`-Profil der Hämmer (**+1,57 µs**, sieben Zeitgefahren); das Auflösen der Quellen 171 µs **einmal je Rennen** (die Landmarken werden einmal durchsucht). Engine (`tools/vfx_lifecycle_run.py`, Thunderforge, Rennen, Drift, Pause, Weiter, zwei Neustarts; 44 Zählungen): Spielobjekte **1823** (bei allen Zählungen gleich, vorher 1821), Partikel-Komponenten **34** (vorher 32), Modelle 278 und Fabriken 140 unverändert, Kollisionsobjekte 925, laufende Partikeleffekte 2 bis 15, Zeichenaufrufe 97 bis 289, **0 Fehler, 0 Probleme im Log**; nichts steigt über die Neustarts. **Capacity-Gate** (`./tools/riff-capacity check --all`): Thunderforge Spielobjekte 1 835 von 4 096 (Szenario „pit“, +2), Partikel-Komponenten 30 von 256 (Modell, „grid“, +2), Modelle 296 von 400, Fabriken 140 von 256 unverändert; das Gesamturteil bleibt „UNKNOWN“ **wie vor diesem Paket** (vier Einstellungen ohne Beweis). Die **Bildzeit** wurde **nicht** verglichen (`NOT MEASURED`, kein Messfenster); die Engine-Zählung der Partikelecken und Zeichenaufrufe (4.7) ist die Annäherung.

## 4.10 Dateien und Befehle

```sh
python3 tools/validation/run_lua.py tests/vfx_forge.lua                                     # ≈ 0,2 s
python3 -m unittest tests.test_vfx_forge tests.test_vfx_razor tests.test_vfx_depth tests.test_riff_capacity
python3 tools/vfx_razor_ab.py run --scene hammer|vents --label on|off --out DIR [--size 1280x800]   # Film, 60 Bilder/s
python3 tools/vfx_razor_ab.py hud --scene SCENE --dir DIR                                    # die HUD-Uhr des ersten und letzten Bildes
python3 tools/vfx_razor_ab.py frames --scene SCENE --dir DIR --on A,B --off A,B --times 58.6 --dts=0.1,0.25,0.4
python3 tools/vfx_diff_compare.py --pairs OFF.png:ON.png,...                                 # Zuwachs, Fläche, HUD-Uhr-Prüfung
python3 tools/vfx_field_census.py run --out DIR --tracks machine_reign --label on|off [--extra racing.cap_fx_arena_off=1]
python3 tools/vfx_lifecycle_run.py run --out DIR --tracks machine_reign --retries 2 --census 2
python3 tools/vfx_music_tempo.py assets/audio/processed/music/gaf/w01_04_thunderforge.ogg --clock-bpm 120
python3 tools/validation/run_lua.py tools/vfx_surface_bench.lua HEAD                        # CPU
```

Geändert oder neu: `game/core/feedback/strikes.lua`, `game/core/environment/steam.lua` (neu), `fx.lua`, `game/main/bootstrap.script`, `game/content/foundation/vfx.json`, `vfx.lua`, `game/main/devcap.lua` (nur Entwicklung), `tools/riff_capacity/spawn.py`, `demand.py`, `tests/vfx_forge.lua` (neu), `tests/test_vfx_forge.py` (neu), `tests/vfx_razor.lua`, `tests/vfx_arena.lua`, `tests/test_vfx_razor.py`, `tests/test_vfx_depth.py`, `tests/test_validate_suite.py`, `tools/validation/lua_modules.py`, `tools/vfx_razor_ab.py` (Szenen `hammer` und `vents`, `--size`), `tools/vfx_diff_compare.py` (neu), `tools/vfx_surface_bench.lua`. **Rollback:** `git revert` der AP-15-Commits; nur die Wirkung abschalten: den Schlüssel `steam` und/oder `strikes` unter `tracks.machine_reign.atmosphere` in `vfx.json` löschen und `./tools/assets data` ausführen (eine Strecke ohne Profil verhält sich wie vorher, das Kapazitätsmodell zählt dann keine Puffs).

## 4.11 Grenzen und offene Entscheidungen

* **Die Dampfstrahl-Modelle der Ventile** waren dicke, rein weiße Blöcke („Zähne“): **erledigt, 4.12** (vom Auftraggeber freigegeben, neu modelliert).
* **Die Musik hat bei 120 BPM eine starke Periodizität (0,854), und die Gefahren laufen im 4-s-Zyklus (8 Schläge): wären Rennuhr und Musik in der Phase bekannt, könnten Hammer und Dampf auf dem Schlag liegen.** Die Phase (wann der erste Schlag der Musik zur Rennuhr liegt) ist `NOT MEASURED`; wir behaupten keinen Gleichklang. **Entscheidung für Sie**, ob ein späteres Paket die Phase misst.
* **Der Dampfimpuls ist blassgrau**, kein reines Weiß: er soll neben den weißen Strahlen nicht mit ihnen verschmelzen; Größe (`scale`) und Mindeststufe (`min_smoke`) sind zwei Zahlen im Profil.
* **Die Hämmer haben Rang 1 bei den Funken, wenn das Kart weiter als 25 m entfernt ist** (der Pool vergibt dann niedrigere Plätze: Funken des eigenen Karts gehen vor, gemessen in AP-11/13).
* **Nur die Qualitätsstufe MEDIUM** (die der Capture-Läufe) wurde in der Engine gesehen; die anderen Stufen sind durch Tests belegt (4.8).
* **`NOT TESTED`:** OpenGL, Co-op-Splitscreen, das dynamische Wettersystem (Starkregen, die Läufe hatten es aus; der immer laufende Regen der Strecke war an), Riff-Rewind-Wiedergabe in der Engine (die Funken sind dort bewusst aus, der Puff folgt der Weltuhr), reduzierte Bewegung in der Engine (im Test belegt), ein vollständiges Rennen über drei Runden mit den Effekten in der Engine (belegt: die ersten 65 s mit dem vollen Feld von zwölf Karts, die Ausstöße und Aufschläge in ihnen).
* **`NOT MEASURED`:** Bildzeit; GPU-Zeit der Puffs und Funken allein; die Zahl der Schichten über einem Bildpunkt (die Engine-Zählung der Ecken ist die Annäherung).
* **`NOT IMPLEMENTED`:** Funken beim Felsfall, ein dritter Effekt, Dampf an Kühltürmen (4.4).
* **Übergabe an AP-16 (Frostfire Run):** `strikes` mit `ids` und der Quellentyp `puff` (ein Einmaleffekt an einer Landmarke einer Gefahr, auf dem Zykluszähler) sind für jede Strecke mit Profil benutzbar; die Frostfire-Gefahren (`ff-flame-jet`, `ff-ice-fa…`) sind Modelle auf dem gleichen Zyklus.

## 4.12 Nachtrag: das weichere Dampfstrahl-Modell (vom Auftraggeber freigegeben, 2026-11-20)

Auftrag („mach das bitte, hast meine Freigabe“): die Dampfstrahl-Modelle, die in 4.11 als Entscheidung offen standen, weicher modellieren. Das Modell `tf-steam-jet` ist **eines für beide Strecken** (`presentation.json`: `tf-steam-jet` und `ff-steam-jet` zeigen auf dieselbe GLB-Datei), die Änderung gilt also auf Thunderforge **und** Frostfire Run.

| | vorher | nachher |
|---|---|---|
| Form | drei übereinandergesetzte Kegel, 108 Dreiecke, glatte Kanten | **19 flache, facettierte Wölkchen** (Ikosphären der Stufe 1, in der Höhe gestaucht, um die Achse verdreht und versetzt), 380 Dreiecke: ein wallender Dampf statt eines Zahns |
| Größe, Ursprung | 1,7 × 1,0 × 1,6 m, Ursprung an der Düse | **1,7 × 1,0 × 1,7 m, Ursprung an der Düse**: dieselbe Hülle, dieselbe Auslegung im Spiel (`life.lua`: `timed` + `grow` + `up`, gestreckt auf 6 m) |
| Farbe (`COLOR_0`) | drei Töne von (0,62 / 0,75 / 0,95) bis (0,86 / 0,93 / 1,0) | **ein Verlauf** von (0,31 / 0,37 / 0,45) am Fuß bis (0,22 / 0,27 / 0,35) am Kopf, dunklere Flächen nach unten; die Oberflächenantwort bleibt `0` (leuchtend) |
| Datei | 7 588 Byte | 39 924 Byte |

**Wie sie entstand und warum die Farbe so ist.** Modelliert in der laufenden Blender-Sitzung über die vorhandene MCP-Verbindung (Referenz = das alte Modell und die Bilder aus 4.3), ohne Generator und ohne Fremdgeometrie; ausgeliefert mit `use_selection=True`, `use_active_scene=True`, `export_vertex_color='NAME'` und zurückgelesen mit `tools/render_audit/glb_info.py`. **Vier Fassungen wurden im Spiel gesehen:** (1) die Form mit den Farben des alten Modells wurde im Spiel doch **reinweiß** (der leuchtende Anteil wird mit dem Emissiv-Gewinn der Float-Szene und dem Bloom verstärkt: die Farbe des Modells liegt **weit unter** dem, was im Bild ankommt), (2) Faktor 0,55 war grau-blau, aber noch flach, (3) Faktor 0,65 hell, (4) die **Endfassung**: Faktor 0,55 mit einem Verlauf (hell und dicht am Fuß, kühler und dünner am Kopf) und stärkerem Unterschied zwischen den nach oben und den nach unten zeigenden Flächen. Die Filme der Fassungen liegen unter `build/`, die Endfassung als Bilder in `thunderforge/jet-soft-720.jpg`, `-800.jpg` und `frostfire/jet-soft-720.jpg`, `-800.jpg` (links vorher, rechts nachher; Zeilen 0,3 / 0,6 / 0,9 s nach dem Ausstoß; **beide Zielauflösungen**, HUD-Uhr als Kalibrierung: Thunderforge 720 nachher 40,75 → 49,73, vorher 40,68 → 49,65; 800 nachher 40,75 → 49,73, vorher 40,68 → 49,66; Frostfire 720 nachher 61,86 → 70,85, vorher 61,85 → 70,83; 800 nachher 61,83 → 70,81, vorher 61,81 → 70,80).

**Was sich im Bild ändert:** der Strahl ist eine **Wolke mit Binnenstruktur und einem fransigen Rand** statt eines glatten, glühenden Zahns; die Fläche und die Lage der Gefahr bleiben dieselben (gleiche Hülle, gleiche Auslegung), das **Gefahrenfeld auf der Straße, die Warnlampe und die Gitter sind unverändert** und bleiben die Warnung; auf Thunderforge steht der Dampfimpuls (4.5) jetzt **sichtbar neben und über** dem Strahl (Spalte rechts oben), weil der Strahl nicht mehr alles überstrahlt. Kollision, Zyklus und Wirkung der Gefahr sind **nicht berührt** (sie lesen `gimmicks.lua`, nicht das Modell).

**Kosten:** keine neue Datei im Spiel, **keine neue Modell-Komponente, keine neue Fabrik, keine neuen Spielobjekte** (dieselben Einträge in `life.json`: vier Strahlen auf Thunderforge, zwei auf Frostfire); die Dreiecke je Strahl steigen von 108 auf 380 (zusammen 6 Strahlen: 648 → 2 280 Dreiecke, **nur sichtbar, solange ein Strahl im Bild ist**, höchstens zwei Ventile gleichzeitig). Bildzeit `NOT MEASURED`. **Gesamtlauf:** `./tools/defold build` 0 Fehler; `./tools/defold smoke`: `RUNTIME PASS`; `./tools/validate`: **PASS** in 726 s (133 Lua-Module, 490 Lua-Dateien, 476 Python-Tests).

**Gesamtlauf des Folgeauftrags:** `./tools/defold build` 0 Fehler; `./tools/defold smoke`: `RUNTIME PASS`; `./tools/validate`: **PASS** in 717 s (133 Lua-Module, 490 Lua-Dateien, 476 Python-Tests).

**Erledigt im Folgeauftrag („ja mach das“):** (a) der blasse Dampfpuff auf Frostfire Run wurde mit dem neuen Strahl versucht: er ist **sichtbar und im Profil** (5.1); die Ursache der Unsichtbarkeit war nicht der Strahl, sondern die Ausrichtung des Staub-Sprites, die in `fx.lua` für alle Puffs behoben ist (auch Thunderforge, Bild `thunderforge/ab-vents-facing-720.jpg`); (b) Farbe und Wölkchenzahl: **nicht nochmals angefasst**: der Strahl liest sich auf beiden Strecken und in beiden Auflösungen (4.12, 5.8) und ist kein Grund für eine weitere Modellrunde.

# 5. Frostfire Run (AP-16)

Stand: 2026-11-20. Alle Zahlen stammen aus Läufen dieses Pakets (Werkzeuge in 5.10, Bilder und Rohdaten in `frostfire/`) oder tragen ihre Herkunft. Fehlendes heißt `NOT MEASURED`, `NOT TESTED`, `NOT IMPLEMENTED` oder `BLOCKED`.

## 5.1 Kurzfassung

* **Frostfire Run mit Imani Reed und zwölf Fahrern startet und läuft unter den freigegebenen Limits: kein `BLOCKED`.** `game.project` wurde nur gelesen und ist unverändert; **kein Limit liegt über 78 %** (`model.max_count` 310 von 400 mit zwei Boxendiensten, der engste Wert). **Die Änderungen dieses Pakets brauchen +4 Spielobjekte und +4 Partikel-Komponenten (die vier Puffs), keine Modell-Komponente und keine Fabrik** (5.3).
* **Gebaut sind drei Effekte, alle an echten Quellen der Gefahren der Strecke, keiner frei schwebend, keiner an einen Takt gebunden, ohne neues Asset, ohne neues Modell, ohne neue Fabrik:** (1) **Eissplitter, wo ein fallendes Eisschelf die Straße trifft** (`strikes` mit `debris`, die zwei Gefahren `ice_fall_1` und `ice_fall_2`): dieselbe Funktion und derselbe 18-Eintrag-Pool wie die Funken der Pressen (AP-13) und der Hämmer (AP-15), nur dass die Teile **flache, trudelnde Eisstücke** sind, wie die der Eisbande der Strecke (AP-09); (2) **ein Puff heißer Asche aus dem Schlot eines Lavaschlots, wenn dessen Ausstoß beginnt** (`ash`, `lava_vent_1`, `lava_vent_2`): der vorhandene Einmal-Staubeffekt (`#fx_dust`), heiß getönt, aus der Spitze des `ff-vent-stack`, der an der Bande neben dem Lavaschlot steht: **der warme Akzent gegen das kalte Violettblau** am Anfang des Infernoschlunds; (3) **ein blasser Dampfpuff aus dem Schlot jedes Dampfventils, wenn dessen Ausstoß beginnt** (`steam`, `steam_vent_1`, `steam_vent_2`): derselbe Einmal-Staubeffekt wie auf Thunderforge (AP-15), blass getönt, aus der Spitze des `ff-vent-stack` neben dem Ventil.
* **Der freigegebene Frost-/Hitze-Kontrast bleibt, wie er gebaut ist:** keine Lichtinsel, kein Nebel, keine Farbe der Strecke wurde geändert; der Aschepuff ist die einzige warme Zutat, er steht über der Bande neben der Flamme des Lavaschlots, nicht auf der Straße.
* **Der Dampfpuff war zuerst „nicht zu sehen“ und wurde entfernt; die Ursache war falsch gelesen, er ist zurück (Folgeauftrag):** in der ersten Fassung (mit dem alten, weißen Strahl) zeigte das Bild nur dünne senkrechte Striche statt einer Wolke (`frostfire/steam-tried-720.jpg`, `steam-streaks-before-facing.jpg`); ich schob das auf „blass gegen die weißen Strahlen und den hellen Himmel“ und nahm den Effekt heraus. **Das war nur halb richtig.** Der Staubeffekt hat **einen** Emitter, dessen Sprites in Richtung der +Z-Achse des Objekts zeigen (`dust.particlefx`: `PARTICLE_ORIENTATION_DEFAULT`, Rotation 0; die Rauch- und Glut-Effekte haben dafür einen zweiten, um 90° gedrehten Emitter): von der Seite sieht man die Flächen **von der Kante**. Auf Thunderforge fiel das nicht auf (die Kamera schaut dort entlang dieser Achse), auf Frostfire läuft die Straße quer zur Achse. **Behebung in `fx.lua`:** das Puff-Objekt wird vor dem `play` mit `go.set_rotation` zum Kart gedreht (für **alle** Puffs: Thunderforge, Frostfire Dampf und Asche; ein Test und ein Quelltext-Wächter halten es fest). Mit der Drehung und dem weicheren Strahl (4.12) ist der Puff eine **klare grau-weiße Wolke über dem Schlot** (`ab-steam-720.jpg`, `-800.jpg`); er steht wieder im Profil.
* **Gemessen, mit und ohne im selben Build, 60-Bilder-Filme mit der HUD-Uhr als Kalibrierung, beide Zielauflösungen:** die Eissplitter sind als blauweiße Stücke am Fuß des Schelfs zu sehen (`ab-icefall-720.jpg`, `-800.jpg`), der Aschepuff als warme Wolke über dem Schlot neben der Flamme (`ab-ash-720.jpg`, `-800.jpg`); Fläche: Splitter 0,13 bis 0,27 % des Bildes, Aschepuff 0,17 bis 0,28 % bei 1280×720 (bis 1,1 % bei 1280×800, obere Schranke mit Messstreuung), beides **oberhalb** des Straßenbands vor dem Kart. **Mit dem echten Schneewetter** (`racing.weather_preset=heavy_snow`, Kartgischt, Schnee auf der Straße) laufen beide ohne Fehler, sind aber auf die Entfernung, in der der Fahrer die Gefahren dort sieht (60 bis 100 m), im Schneetreiben **nicht mehr zu erkennen** (`snow-icefall.jpg`, `snow-ash.jpg`): sie sind Zusatz, nie Information.
* **Last (zwölf Karts, 100 s, Engine):** Spielobjekte 2119 → 2123 von 4096, Partikel-Komponenten 95 → 99 von 256 (Szenenzählung; die vier Puffs), Modelle 292 und Fabriken 137 und Kollisionsobjekte 1160 **unverändert**; laufende Partikeleffekte im Maximum 27 gegen 27 ohne, Partikelecken im Maximum 16 128 gegen 16 068 (Mittel 8 196 gegen 8 117); **CPU** +1,11 µs je Bild (die vier Puffs) und +1,34 µs je Bild (die Eisprüfung) in Lua 5.4 (Obergrenze). Bildzeit und GPU-Zeit: `NOT MEASURED`.
* **Gemessen: die hörbare Musik hat 156,5 BPM (Periodizität 0,803), der sichtbare Takt der Strecke 140 BPM (−0,103): kein Gleichklang**; die Gefahren laufen auf der Rennuhr im 140-BPM-Raster, kein Effekt hier ist auf einen Schlag gelegt (`frostfire/music-tempo.json`).
* **Nicht verändert:** Streckenlayout, Hindernisse, Gefahren (Zyklus, Fußabdruck, Kollision), Eiszonen, Rampen, Abkürzungen, Boxengasse, Modelle, Himmel, Wetter, Shader, `game.project`.

## 5.2 Quellen gelesen

| Quelle | Inhalt für dieses Paket |
|---|---|
| `docs/worlds/frostfire-run.md` (Track-Doku, Umbau 2026-10-11, Rettungsdurchgang 2026-10-14/15) | Dämmerung, kaltes Violettblau mit Polarlicht im Nordwesten, Vulkanglut im Südosten; 2571 m über 27 m Höhe, 344 Knoten, drei Routen (High Road, Hellfire Leap, Glacier Cut), Boxengasse, zwei kleine Sprünge (Valhalla); **sechs Gefahren im 140-BPM-Raster** (jede Periode eine ganze Zahl von Schlägen, mehr als 4,4 m freie Straße): zwei fallende Eisschelfe (`press`), zwei Lavaschlote (`burst`, Flamme), zwei Dampfventile (`burst`, Dampf); Schnee um das Kart (`environment.weather = {snow = 1.0}`); drei Eiszonen (Griff 0,70 bis 0,74) |
| `game.project` (nur gelesen), `docs/engineering/vfx-sprint-3/baseline/capacity-overview.md`, `./tools/riff-capacity check --all`, `check --driver imani_reed` | die Limits und der Ausgangsstand, 5.3 |
| `docs/engineering/vfx-sprint-3/03-driving-effects.md` (AP-07, 08, 10) | Schulterstaub in der Bodenfarbe (auf Frostfire der Schnee der Strecke), Gischt und Pulver im Wettersystem, Absprung-/Landepuffs, Eisbande wirft Eissplitter |
| `audio-handoff/references/WORLD-01_metal-world-1_BIBLE_DE.md` (Entwurf vom 31.10., **neue Vorschläge**) | Frostfire Run als Finale, Frost-/Feuer-Kontrast; die gebaute Strecke weicht in Einzelheiten ab: **gefolgt wurde der gebauten Strecke** |
| Concept Art | **im Repository nicht gefunden** (`NOT FOUND`): die Identität ist die der Track-Doku |
| AP-05, AP-11, AP-13, AP-15 (diese Dokumente) | Emitter-Budget 52 von 64, `strikes` mit `ids`, die `extras` von `fx.lua` mit der Art `puff`, die Abstandsregel |

## 5.3 Kapazität vor jeder Änderung und danach (Imani Reed, zwölf Fahrer)

`game.project` wurde **nur gelesen** (die Werte stehen in `tests/test_vfx_frost.py` als Wächter: kein Limit erhöht, keine Überschreibung, `max_emitter_count` nicht gesetzt). Modell = `./tools/riff-capacity check --all` (Szenario „pit“ = zwei Boxendienste, das vom Code erzwungene Maximum; „grid“ = Startaufstellung), Engine = Szenenzählung des Lebenslauf-Laufs (`tools/vfx_lifecycle_run.py`, Rennen, Drift, Pause, Weiter, zwei Neustarts).

| Limit (`game.project`) | Wert | vorher: Modell / Engine | nachher: Modell / Engine | Anteil nachher |
|---|---:|---|---|---:|
| `collection.max_instances` (Spielobjekte) | 4096 | 2131 / 2119 | **2135 / 2123** | 52,1 % |
| `model.max_count` | 400 | 310 / 292 | **310 / 292** | **77,5 %** (Warnschwelle des Werkzeugs 80 % = 320) |
| `factory.max_count` | 256 | 137 / 137 | **137 / 137** | 53,5 % |
| `particle_fx.max_count` | 256 | 91 / 95 | **95 / 99** | 37,1 % (Modell) |
| `physics.max_collision_object_count` | 1600 | 1160 / 1160 | **1160 / 1160** | 72,5 % |
| `light.max_count` / `sound.max_component_count` | 8 / 192 | 2 / 128 | 2 / 128 | 25,0 % / 66,7 % |
| `particle_fx.max_particle_count` | 4096 | `UNKNOWN` (nur zur Laufzeit) | `UNKNOWN`; Partikelecken je Bild im Maximum 16 152 (nicht vergleichbar mit Teilchen) | — |
| Emitter-Budget der Szene | 64 (Engine-Vorgabe, nicht gesetzt); 52 von `fx.lua` | kein Zähler | die vier Puffs zählen im Budget von 52 (Einzeltest) | — |

**Imani Reed** (`neo_soul_kart`): 60 Spielobjekte (50 Knochenobjekte) und 10 Modell-Komponenten, auf allen Strecken gleich; **ohne Imani** wären es 300 Modell-Komponenten mit Boxen. Der **engste Wert** ist `model.max_count`: **10 Komponenten bis zur Warnschwelle, 90 bis zum Limit**; jeder modellbasierte Effekt wäre hier der teuerste, deshalb sind beide Effekte dieses Pakets **keine Modelle**: die Splitter sind Einträge des vorhandenen Funkenpools (18 Modelle, seit AP-09 in jeder Welt), die Puffs Staubeffekte (Partikel, keine Modelle). **Die Modell-Komponenten sind vor und nach dem Paket gleich (292 in der Engine, 310 mit Boxen im Modell).** Das Modell stimmt bei Modellen, Fabriken und Kollisionsobjekten mit der Engine überein; die Spielobjekte liegen in der Engine **6 über dem Modell ohne Boxendienste** (Modell 2117, Engine 2123; die Ursache blieb schon in AP-03 unaufgeklärt).

Es gibt **keinen neuen Überlauf** und **keine Freigabe, die zu beantragen wäre**: ein `game.project`-Diff wird nicht vorgeschlagen.

## 5.4 Bestand und Befund

**Wo Frostfire Run arbeitet** (reale Quellen der Strecke, Rundenmeter = Bogenlänge der Knoten, 2563 m):

| Anlage | Stelle | Was schon an ihr passiert |
|---|---|---|
| Fallende Eisschelfe `ice_fall_1`, `_2` (`ff-ice-ledge`, Eisblock `ff-ice-fall`, Schatten, Warnlampe) | Frozen Fang, Meter 496 und 523, rechts innen in der Kurve nach dem gefrorenen See | der Block hängt 9 m hoch, zittert in der Warnung, fällt, liegt und zerbröselt (`life.lua`); **ein weißer Staubpuff** oben und beim Aufprall; sonst nichts |
| Lavaschlote `lava_vent_1`, `_2` (`ff-vent-grate`, `ff-vent-stack`, Flammenstrahl-Modelle `ff-flame-jet`) | Infernoschlund, Meter 1107 und 1118, rechts und links an der Bande | Gitter, Warnlampe, orange Flammenstrahl-Modelle im Ausstoß (1,1 s von 5,1 s); **der Schlot steht still** |
| Dampfventile `steam_vent_1`, `_2` (`ff-steam-grate`, `ff-vent-stack`, Strahl-Modelle `ff-steam-jet`) | Frostfire Collapse, Meter 1592 und 1641 | weiße Strahl-Modelle im Ausstoß |
| Flammen (22), Funkenquellen (20), Rauchfahnen (20), Fahnen, Zuschauer | verteilt | Glut, Rauch, Funken (`fx.lua`); Wetter: Schnee um das Kart |

> Nachtrag Sprint 6 F05-T09 (2026-12-27): Die zwei Lavaschlote sind jetzt die ersten beiden von acht Feldern der Thermal Vent Sequence (`grate` mit `cue` thermal, `ff-thermal-field` statt `ff-vent-grate`, Takt 6,857 s). Der Aschepuff hängt weiter an `lava_vent_1` und `_2`, `kind` in `vfx.json` ist `grate`. Orte und Zeiten der Tabellen unten beschreiben den Stand vor diesem Paket.

**Befund (Standbilder des unveränderten Standes, `frostfire/baseline-zones-720.jpg`, zwölf Karts, Imani im Feld):**

| Befund | Folge |
|---|---|
| Der **Frost-/Hitze-Kontrast ist stark und gebaut** (violette Eiswände, Polarlicht, orange Rift und Maw) | er bleibt unverändert, jeder Zusatz muss ihm folgen |
| Das fallende Eis trifft die Straße **mit weißem Staub, aber ohne Eisstücke**; ein Eisschelf ist die eine Anlage der Strecke, deren Aufprall Stücke werfen würde | Eissplitter (5.4/A) |
| Der **Lavaschlot** speit eine Flamme aus einem stillen Schlot | ein warmer Aschepuff aus dem Schlot gibt der Flamme eine Quelle und der kalten Szene ihren heißen Akzent (B) |
| **Schneekontakt gibt es:** die Gischt (Pulver, gepackt, Matsch) im Wettersystem, der Schulterstaub in der Schneefarbe der Strecke, die Eisbande wirft Eissplitter bei Wandberührung, die Absprung-/Landepuffs | **nicht verdoppelt**; kein neuer Schneekontakt-Effekt (AP-07 bis AP-10) |
| Eine **Verwehung** (Schnee, der über die Straße weht) hat keine Quelle in den Daten: die drei `ff-snowdrift-*`-Einträge sind große Schneedecken-Modelle, keine Quelle für bewegten Schnee | nicht gebaut: ein Emitter ohne Quelle wäre frei schwebend |

## 5.5 Entscheidung: was gebaut wird und was nicht

| Kandidat | Entscheidung | Grund |
|---|---|---|
| **A. Eissplitter am fallenden Eis** (`strikes`, `ids` = beide Eisfälle, `debris`) | **gebaut** | echte Quelle (das Schelf trifft das Pflaster), echter Zyklus, vorhandener Pool: kein neues Objekt, **keine** Modell-Komponente |
| **B. Aschepuff am Lavaschlot** (`ash`, vorhandener Staubeffekt, heiß getönt) | **gebaut** | echte Quelle (der Schlot neben dem Lavaschlot), echter Zyklus (Beginn des Ausstoßes), ein Emitter je Puff im gemeinsamen Budget; der **Kontrastakzent**, den die Aufgabe nennt |
| Dampfpuff an den Dampfventilen (`steam`) | **gebaut** (zuerst entfernt, dann zurück) | echte Quelle (der Schlot neben dem Ventil), echter Zyklus; die erste Fassung zeigte Striche statt einer Wolke, weil der Staubeffekt nur einen Emitter hat: mit der Drehung zum Kart und dem weicheren Strahl (4.12) sichtbar (5.1) |
| Schneekontakt am Kart | **nein** | gibt es (AP-07 bis AP-10): Gischt, Staub in der Schneefarbe, Eissplitter an der Bande |
| Verwehung (Schnee über die Straße) | **nein** | keine Quelle in den Daten; ein freier Emitter über der Fahrbahn verdeckt Gegner und Fahrbahnrand |
| Lichtinseln, Nebel, Eisglanz, Farbänderungen | **nein** | der Kontrast ist freigegeben; die Aufgabe verbietet Nebelwände |
| Änderung der Strahl-Modelle, der Eisblöcke, der Lichtregeln, `life.json` | **nein** | Gefahrenbild und Modelle (Sprint 1), erzeugte Daten |
| `game.project`, Fabriken, Modelle | **nein** | kein Bedarf: 5.3 |
| Effekt im Takt der Musik | **nein** | Musik 156,5 BPM gegen 140 (5.1) |

## 5.6 Das Frostfire-Effektprofil (`game/content/foundation/vfx.json`, `tracks.frostfire_run.atmosphere`)

| Teil | Feld | Wert | Bedeutung |
|---|---|---|---|
| `strikes` | `kinds` / `ids` | `["press"]` / `["ice_fall_1","ice_fall_2"]` | die zwei fallenden Eisschelfe (die einzigen Pressen der Strecke) |
| `strikes` | `count`, `speed`, `up`, `height`, `scale`, `life`, `near` | 10, 7 m/s, 3 m/s, 0,12 m, 3,0, 1,5, 60 m | wie die Pressen und Hämmer, ein wenig weniger Stücke |
| `strikes` | `debris` / `color` / `accent` / `accent_share` | `true` / (0,30 / 0,62 / 1,0) / (0,92 / 0,97 / 1,0) / 0,4 | flache trudelnde Stücke in Eisblau, 40 % davon fast weiß: die Farben der Eisbande (AP-09) |
| `steam` | `kind` / `hazards` | `burst` / `["steam_vent_1","steam_vent_2"]` | die zwei Dampfventile |
| `steam` | `landmark` / `within` | `ff-vent-stack` / 17 m | der Schlot auf der Seite der Gefahr; **ohne Schlot kein Puff** |
| `steam` | `height` / `scale` | 6,8 m / 2,4 | Spitze des Schlots; 2,4-mal die Größe des Staubeffekts |
| `steam` | `tint` / `min_smoke` | (1,7 / 1,8 / 2,0 / 1,0) / 0,4 | blass und kühl, nie warm; die niedrigste Qualitätsstufe lässt den Puff weg |
| `ash` | `kind` / `hazards` | `burst` / `["lava_vent_1","lava_vent_2"]` | die zwei Lavaschlote |
| `ash` | `landmark` / `within` | `ff-vent-stack` / 17 m | der Schlot innerhalb von 17 m vom Knoten der Gefahr **auf der Seite der Gefahr** (`steam.stack` prüft die Seite: ein Schlot gegenüber gehört einem anderen Ventil); **ohne Schlot kein Puff** |
| `ash` | `height` / `scale` | 6,8 m / 2,4 | Spitze des Schlots (6,6 m hoch); 2,4-mal die Größe des Staubeffekts |
| `ash` | `tint` / `min_smoke` | (2,0 / 1,1 / 0,45 / 1,0) / 0,4 | heiß: rot und orange vor blau; die niedrigste Qualitätsstufe lässt den Puff weg |

**Quellpositionen** (aus den Daten der Strecke aufgelöst):

| Gefahr | Knoten / Meter | Takt (Rennuhr, 140 BPM-Raster: 12 Schläge = 5,143 s) | Quelle (x, y, z) |
|---|---|---|---|
| `ice_fall_1` | 47 / 496 | Aufschlag bei 3,543 s + 5,143 s·n (Warnung 1,71 s, Fall 0,5 s) | Innenseite des Schelfs (243,8 / Straßenhöhe / 317,1), Seite +1, Reichweite 8 m |
| `ice_fall_2` | 50 / 523 | 6,114 s + 5,143 s·n (Versatz 2,571 s) | (270,0 / Straßenhöhe / 319,3) |
| `lava_vent_1` | 131 / 1107 | Ausstoß beginnt bei 3,593 s + 5,143 s·n (Warnung 1,29 s, Strahl 0,25 + 0,85 s, Rückzug 0,45 s) | Schlot (342,8 / 11,2 / −170,1) |
| `lava_vent_2` | 132 / 1118 | 6,164 s + 5,143 s·n (Versatz 2,571 s) | Schlot (373,8 / 11,4 / −178,9) |
| `steam_vent_1` | 206 / 1592 | Ausstoß beginnt bei 2,586 s + 4,286 s·n (10 Schläge; Warnung 1,29 s, Strahl 0,3 + 0,9 s, Rückzug 0,5 s) | Schlot (302,8 / 17,1 / −508,5) |
| `steam_vent_2` | 212 / 1641 | 4,729 s + 4,286 s·n (Versatz 2,143 s) | Schlot (250,0 / 19,0 / −514,1) |

Abstand zu allem, was der Spieler lesen muss (gemessen an den realen Daten; der Test fordert **mindestens 25 m**, für Boostfelder **15 m**, weil ein Schlot die Straße von der Bande aus säumt): Eisschelf 1 → Mund der High Road **125 m**, Schelf 2 → **113 m**, Boostfeld `fang_boost` 127 und 153 m; Aschepuff 1 → Mund des Hellfire Leap **91 m**, Puff 2 → **78 m**, Boostfeld `maw_boost` **19 m** und **27 m** (der Puff steht 6,8 m hoch über der Bande, das Feld liegt auf der Straße: kein Überlapp im Bild); Dampfpuff 1 → Mund des Glacier Cut **91 m**, Puff 2 → **47 m**, Boostfeld `glacier_boost` 209 und 160 m; Boxengasse mehr als 1 300 m.

## 5.7 Umsetzung

| Datei | Änderung |
|---|---|
| `game/core/feedback/strikes.lua` | `cfg.debris` (optional): die Stücke sind Eisstücke des Funkenpools (`debris=true`, `accent`, `accent_share`) statt Funken; ohne `debris` verhalten sich Razorline Riot und Thunderforge wie vorher |
| `game/core/environment/fx.lua` | (Folgeauftrag) das Puff-Objekt wird **vor dem `play` zum Kart gedreht** (`go.set_rotation(vmath.quat_rotation_y(atan2(kx-px,kz-pz)))`): der Staubeffekt hat einen Emitter, dessen Sprites nach +Z zeigen, von der Seite sind sie Kanten (5.1); gilt für alle Puffs, auch die von Thunderforge |
| `game/core/environment/steam.lua` | zwei Teile mit derselben Form (`steam` für Thunderforge, `ash` für Frostfire: `PARTS`), der Schlot muss **auf der Seite der Gefahr** stehen (`stack` prüft die Seite, weil auf Frostfire zwei Schlote 11 m auseinander an gegenüberliegenden Seiten stehen) |
| `game/content/foundation/vfx.json`, `vfx.lua` | das Profil |
| `tools/riff_capacity/spawn.py` | `profile_puffs` zählt beide Teile und prüft die Seite wie der Code; das Kapazitätsmodell zählt die vier Puffs |
| Tests, Werkzeuge | 5.8, 5.10 |

`bootstrap.script` und `devcap.lua` sind **unverändert** (die Puff-Quelle und das Budget aus AP-15 tragen auch diese Strecke); `fx.lua` hat die eine Zeile der Drehung (Tabelle). Nicht berührt: `game.project`, Shader, Renderdateien, Streckendaten, `life.json`, Hindernisse, Gefahren, Eiszonen, Rampen, Abkürzungen, KI, HUD, Audio und Musik, Riff Rewind, Wetter, Boxenstrategie.

## 5.8 Belege

**Methode.** Wie AP-15: dieselben Rennen einmal ohne und einmal mit die Teile im selben Build (`racing.cap_fx_arena_off=strikes`, `=ash` bzw. `=steam`), Vulkan auf der Radeon 890M, **1280×720 und 1280×800**, zwölf Karts (Imani Reed im Feld: er steht in der HUD-Zeile des Schneelaufs), der Autoplay-Fahrer fährt das Kart des Spielers; Filme mit 60 Bildern je Sekunde (`tools/vfx_razor_ab.py`, neue Szenen `icefall`, `frostsvents`, `lava`), die HUD-Uhr jedes Films an zwei Stellen abgelesen (Eisfall 720: an 17,30 → 27,28, aus 17,30 → 27,26; 800: an 17,31 → 27,30, aus 17,30 → 27,26; Lava 720: an 44,55 → 52,51, aus 44,45 → 52,43; 800: an 44,53 → 52,51, aus 44,58 → 52,55). Qualitätsstufe der Capture-Läufe (MEDIUM). **Zwei Fehlgriffe stehen im Verlauf:** (a) die ersten Bilder der **Dampfventile** und der **Lavaschlote** zeigten die Ereignisse zu früh oder zu spät (das Kart war an den Schloten schon vorbei oder noch 150 m entfernt): die Szenen wurden auf die Ausstöße gelegt, bei denen das Kart 50 bis 70 m davor ist; (b) der erste Schnee-Lauf war **keiner**: `racing.weather=off` der Capture-Läufe gewinnt gegen eine spätere Einstellung desselben Schlüssels, das Bild war das trockene mit dem Schnee des Streckenprofils; das Werkzeug lässt das `off` jetzt weg, wenn ein Wetter-Preset verlangt wird. Die Filme der Dampf- und Aschepuffs **mit der Drehung** (Folgeauftrag): HUD-Uhr Dampf 720 an 61,90 → 70,88, aus 61,85 → 70,81; 800 an 61,90 → 70,86, aus 61,83 → 70,81; Asche 720 an 44,46 → 52,45, aus 44,43 → 52,43; 800 an 44,50 → 52,48, aus 44,50 → 52,48; Thunderforge 720 an 40,66 → 49,65, aus 40,68 → 49,66.

**Eissplitter** (`ab-icefall-720.jpg`, `-800.jpg`; Zeilen 0,10 / 0,25 / 0,45 s nach dem Aufschlag von `ice_fall_2` bei Rennsekunde 21,55 s, links aus, rechts an): `CAPSTRIKE` meldet den Aufschlag mit 10 Stücken (Rang 2: ein Kart in 25 m). Im Bild: **blauweiße, leuchtende Stücke fliegen vom Fuß des Schelfs über die Straße**, nach 0,45 s verglüht; im „aus“-Bild ist der Block mit seinem Staub allein. Größter heller Zuwachs im Ausschnitt: **1 300 bis 2 700 Bildpunkte = 0,13 bis 0,27 % des Bildes** (720 und 800; ohne das strenge HUD-Uhr-Tor von `vfx_diff_compare.py`, das Paare mit 0,02 bis 0,04 s Versatz verwirft: obere Schranken), bei 45 bis 63 % der Bildhöhe links neben dem Straßenband vor dem Kart. Der Eisblock, seine Warnlampe, der Schatten und die Straße bleiben frei.

**Aschepuff** (`ab-ash-720.jpg`, `-800.jpg`; Zeilen 0,3 / 0,6 / 0,9 s nach dem Ausstoß von `lava_vent_1` bei 44,75 s): `CAPPUFF` meldet je einen Puff bei 44,75, 47,32, 49,88 s ... (`lava_vent_1` ab 3,593 s, `lava_vent_2` ab 6,164 s, nur solange das Kart im Bereich ist). Im Bild: **eine orangebraune Aschewolke über dem Schlot links, neben und über der Flamme**, nach 0,6 s am größten, nach 0,9 s verflogen; die Flammenstrahl-Modelle, das Boostfeld, die Straße und die Fahne über der Straße sind unverändert. Fläche: 0,17 bis 0,28 % bei 1280×720, bei 1280×800 0,28 bis 1,14 % (obere Schranke: die Flammen flackern mit der Musikenergie, die Läufe unterscheiden sich in den fernen Flammen auch ohne den Effekt); Lage bei 15 bis 35 % der Bildhöhe, also **über der Bande, nicht auf der Straße**.

**Dampfpuff** (`ab-steam-720.jpg`, `-800.jpg`; Zeilen 0,2 / 0,45 / 0,7 / 1,0 s nach dem Ausstoß von `steam_vent_2` bei 64,73 s; `steam-streaks-before-facing.jpg` zeigt die Fassung ohne Drehung mit den Strichen): `CAPPUFF` meldet je einen Puff bei 62,60, 64,73, 66,88 und 69,03 s. Im Bild: **eine grau-weiße Wolke steigt aus dem Schlot links neben dem Strahl auf**, nach 0,45 s am größten, nach 1,0 s ausgedünnt; der Strahl (das weichere Modell, 4.12), das Gefahrenfeld auf der Straße, das Boostfeld und die Gegner sind unverändert. **Aschepuff mit der Drehung** (`ab-ash-facing-720.jpg`, `-800.jpg`): eine orangebraune Aschewolke über der Flamme des Lavaschlots, klarer als vorher; **Thunderforge** mit der Drehung (`thunderforge/ab-vents-facing-720.jpg`): der Puff steht wie vorher sichtbar neben und über dem Strahl, nichts ist schlechter geworden.

**Mit Schneewetter** (`snow-icefall.jpg`, `snow-ash.jpg`; `racing.weather_preset=heavy_snow`, die HUD zeigt „HEAVY SNOW“ und „SNOW ON ROAD“, Kartgischt und Pulver sind da, Imani fährt im Feld mit; Aufschlag bei 21,55 s und Ausstoß bei 52,47 s): beide Effekte **laufen ohne Fehler** (`CAPSTRIKE` und `CAPPUFF` melden sie), sind aber in 60 bis 100 m im Schneetreiben **nicht mehr zu sehen**. Das ist die Rolle der Effekte: **Zusatz**, die Gefahren selbst (Block, Schatten, Lampe, Strahl-Modelle) bleiben das Warnsignal.

**Kritische Anlagen und die Lesbarkeit:**

| Anlage / Information | Prüfung | Ergebnis |
|---|---|---|
| Fallendes Eis (Block, Schatten, Warnlampe) | Filme 720 und 800 | unverändert; die Splitter fliegen **nach** dem Aufschlag, die Warnung (1,7 s) bleibt allein |
| Lavaschlote (Flammenstrahl-Modelle, Lampe, Gitter) | Filme 720 und 800 | unverändert; der Puff steht über der Bande, nicht über dem Gefahrenfeld |
| Mündern und Enden der drei Routen (High Road, Hellfire Leap, Glacier Cut), Rampen (Valhalla), Hellfire-Absprung | Abstand der neuen Quellen (Test, ≥ 25 m) | **PASS**, kleinster Abstand 78 m (Puff 2 → Mund des Hellfire Leap) |
| Boostfelder, Warnsignale, HUD, Gegner im Feld von zwölf Karts | Bilder und Abstand (Test, Boostfelder ≥ 15 m) | **PASS**, HUD, Pfeil, Abstandsanzeige, Boostfelder und Gegner in allen Bildern frei |
| Boxengasse (Ein-/Ausfahrt, Buchten, Schilder) | Abstand (Test) | **PASS**, mehr als 1 300 m |
| Eiszonen (`ice_lake`, `ice_shelf`, `ice_glaze`) | unverändert; keine neue Fläche, kein Glanz | **PASS** |

**Overdraw (Obergrenzen; GPU-Zeit `NOT MEASURED`):** ein Puff = **ein Emitter** (`dust_0`, höchstens 14 Teilchen = 14 Flächen), 1,7 s lang, höchstens zwei zugleich (die Schlote sind um 2,6 s versetzt); die Eissplitter sind **undurchsichtige Modelle** des Funkenpools (kein additives Überzeichnen, kein neues Objekt, höchstens 10 je Aufschlag). Engine-Zählung (12 Karts, 100 s, einmal je Sekunde, `frostfire/census-on-off.json`): **laufende Partikeleffekte im Maximum 27 mit, 27 ohne, Mittel 9,31 gegen 8,98; Partikelecken im Maximum 16 152 gegen 16 140, Mittel 7 882 gegen 7 523; Spielobjekte 2 121 gegen 2 119; Zeichenaufrufe im Mittel 167,6 gegen 167,5** (die Spitzen der Zeichenaufrufe streuen von Sekunde zu Sekunde in beide Richtungen um mehr als 100: 344 gegen 227 und 177 gegen 293 für dieselbe Rennsekunde, sie sind **kein** Beleg). Beide Läufe sehen dieselben **neun Absprünge und neun Landungen** des Feldes (`jumps_gate`), nichts wurde abgewiesen.

**Gesamtlauf:** `./tools/defold build` 0 Fehler; `./tools/defold smoke`: `RUNTIME PASS` (fünf Fahrer, Bullet-Rampen, drei gültige Runden); `./tools/validate`: **PASS** in 709 s (133 Lua-Module, 490 Lua-Dateien, 476 Python-Tests).

## 5.9 Tests

`tests/vfx_frost.lua` (reine Lua-Logik gegen die **echten** Streckendaten, den **echten** Gefahrenzyklus und den **echten** Code von `strikes.lua`, `effects.lua`, `fx.lua`, `steam.lua`; Defold-Schnittstelle nach den gemessenen Regeln): **PASS**, 37 889 Prüfungen (≈ 0,2 s); `tests/test_vfx_frost.py` (6): Quelltext-Wächter **und die Limits von `game.project`** (nur gelesen); angepasst: `tests/vfx_forge.lua`, `tests/vfx_razor.lua`, `tests/vfx_arena.lua`, `tests/test_vfx_forge.py`, `tests/test_vfx_razor.py`, `tests/test_validate_suite.py` (125 Module).

| Fall | Prüft |
|---|---|
| Daten | nur Frostfire hat `ash`, `steam` nur Thunderforge und Frostfire; die Eisfälle sind die **zwei** Pressen der Strecke; die Lavaschlote sind `burst`-Gefahren mit dem Flammen-Cue, die Dampfventile mit dem Dampf-Cue; Zahlen im vorgesehenen Raum; **Stücke kalt (blau vor rot), ein Teil fast weiß; Asche heiß (rot vor blau)**; kein Takt, kein Puls |
| Zyklus | der Zykluszähler wächst genau mit der Stufe `strike` für **alle vier** Schlote und Ventile; ein Schlag je Periode |
| Auflösen | vier Quellen, je an der Spitze **des eigenen Schlots auf der Seite der Gefahr** (je Ventil ein anderer, Querlage mit dem Vorzeichen der Seite und außerhalb der Fahrbahn); vor und nach dem Vorbereiten der Strecke dieselbe Stelle; kein Schlot, kein Puff; die Schalter `steam` und `ash` lassen je ihren Teil weg, `1` beide, `strikes` ändert nichts, im Release unwirksam |
| Abstand | jede Quelle und jeder Eisfall mindestens 25 m (Boostfelder 15 m) von Rampen, Mündern und Enden der Routen, Boxen-Marken |
| Puff in `fx.lua` | vier Staubobjekte, gestoppt angelegt, die Tönung (die Farbe des jeweiligen Teils) nach dem `play`, **vor dem `play` zum Kart gedreht (+Z zeigt auf das Kart)**, ein Puff je Ausstoß beider Schlote (vier Ausstöße, vier Puffs); weit entfernt nichts; reduzierte Bewegung nichts; niedrigste Stufe nichts; Sprung der Uhr: neuer Blick |
| Eisfall durch den echten Funkenpool | der Aufschlag auf dem Bild, in dem das Schelf die Straße erreicht, 10 Stücke, **alle vom Typ „Stück“, nie ein Funke, alle kalt**, auf der Innenseite des Schelfs; ein Aufschlag je Periode; **nichts für die Schlote**; kein Objekt wird angelegt; Razorline und Thunderforge werfen weiter Funken |

Quelltext-Wächter (`tests/test_vfx_frost.py`): das Profil hat genau drei Teile und nennt keinen Takt; die Gefahren und die vier Schlote sind die der Strecke; `strikes.lua` legt weiter nichts an (kein `factory`, `particlefx`, `go`), die Stücke kommen aus `debris`; `steam.lua` hat die zwei Teile und prüft die Seite; das Kapazitätsmodell zählt vier Puffs für Frostfire und zwei für Thunderforge (`tests/test_vfx_forge.py` hält die Drehung vor dem `play` fest); **`game.project` hält die Limits, gegen die gemessen wurde** (Spielobjekte 4096, Partikeleffekte 256, Modelle 400, Fabriken 256, Kollisionsobjekte 1600, `max_emitter_count` nicht gesetzt).

## 5.10 Last, Dateien und Befehle

CPU (`tools/vfx_surface_bench.lua`, Lua 5.4, also eine Obergrenze; die echten Lebenseinträge der Strecke): `fx.step` je **Bild** 0,81 µs, mit den vier Puffs 1,91 µs (**+1,11 µs**); `strikes.step` je Bild 0,14 µs ohne Profil, 1,48 µs mit dem `ids`-Profil (**+1,34 µs**, sechs Zeitgefahren); das Auflösen der Quellen 0,6 ms einmal je Rennen (die Landmarken werden viermal durchsucht). Engine (`tools/vfx_lifecycle_run.py`, Frostfire Run, Rennen, Drift, Pause, Weiter, zwei Neustarts; 37 Zählungen, **Rohdaten `lifecycle-before.json`/`-after.json`**): vorher Spielobjekte 2119, Partikel-Komponenten 95; **nachher (Zwischenstand mit nur dem Aschepuff) 2121 und 97**, Modelle 292, Fabriken 137, Kollisionsobjekte 1160 **gleich**, laufende Partikeleffekte 2 bis 7, **0 Fehler, 0 Probleme im Log**; nichts steigt über die Neustarts. **Streckenwechsel** (zweiter Lauf, `--tracks frostfire_run,machine_reign,frostfire_run`: Pause → Streckenwahl → Thunderforge → Streckenwahl → Frostfire Run, je mit Rennen, Pause, Weiter und zwei Neustarts; 118 Zählungen): Frostfire Run zeigt **bei jeder Rückkehr dieselbe Szene**; mit den **vier Puffs** (Endstand, Rohdaten `lifecycle-switch-with-steam.json`) 2123 Spielobjekte, 99 Partikel-Komponenten, 292 Modelle, 137 Fabriken, 1160 Kollisionsobjekte, Thunderforge dazwischen seine (1823 / 34 / 278 / 140 / 925); **0 Fehler, 0 Probleme im Log** (der Lauf mit nur dem Aschepuff: 2121 / 97, `lifecycle-switch.json`).

```sh
python3 tools/validation/run_lua.py tests/vfx_frost.lua                                     # ≈ 0,2 s
python3 -m unittest tests.test_vfx_frost tests.test_vfx_forge tests.test_vfx_razor tests.test_riff_capacity
python3 tools/vfx_razor_ab.py run --scene icefall|frostsvents|lava --label on|off --out DIR [--size 1280x800] [--extra racing.weather_preset=heavy_snow]
python3 tools/vfx_razor_ab.py hud --scene SCENE --dir DIR       # dann: frames --scene SCENE --dir DIR --on A,B --off A,B --times T --dts=...
python3 tools/vfx_field_census.py run --out DIR --tracks frostfire_run --label on|off [--extra racing.cap_fx_arena_off=1]
python3 tools/vfx_lifecycle_run.py run --out DIR --tracks frostfire_run --retries 2 --census 2
python3 tools/vfx_music_tempo.py assets/audio/processed/music/gaf/w01_05_frostfire_run.ogg --clock-bpm 140
python3 tools/validation/run_lua.py tools/vfx_surface_bench.lua HEAD                        # CPU
./tools/riff-capacity check --all ; ./tools/riff-capacity check --driver imani_reed         # nur gelesen
```

Geändert oder neu: `game/core/feedback/strikes.lua`, `game/core/environment/steam.lua`, `game/core/environment/fx.lua` (die Drehung der Puffs), `game/content/foundation/vfx.json`, `vfx.lua`, `tools/riff_capacity/spawn.py`, `tests/vfx_frost.lua` (neu), `tests/test_vfx_frost.py` (neu), `tests/vfx_forge.lua`, `tests/vfx_razor.lua`, `tests/vfx_arena.lua`, `tests/test_vfx_forge.py`, `tests/test_vfx_razor.py`, `tests/test_validate_suite.py`, `tools/validation/lua_modules.py`, `tools/vfx_razor_ab.py` (drei Frostfire-Szenen, `--extra`), `tools/vfx_surface_bench.lua`. **Rollback:** `git revert` der AP-16-Commits; nur die Wirkung abschalten: den Schlüssel `strikes` und/oder `ash` unter `tracks.frostfire_run.atmosphere` in `vfx.json` löschen und `./tools/assets data` ausführen (eine Strecke ohne Profil verhält sich wie vorher, das Kapazitätsmodell zählt dann keine Puffs).

## 5.11 Grenzen, Blocker und offene Entscheidungen

* **Bestätigte Blocker: keine.** Frostfire Run mit Imani und zwölf Fahrern startet, läuft (Start, Drift, Pause, Weiter, zwei Neustarts, Streckenwechsel in der Engine) und bleibt unter allen freigegebenen Limits; es ist **kein `game.project`-Diff nötig** und keiner wird vorgeschlagen. Die Grenze, die ein späterer Effekt zuerst trifft, ist `model.max_count` (10 Komponenten bis zur Warnschwelle): jeder **modellbasierte** Effekt auf dieser Strecke braucht dort eine Freigabe, ein Partikel- oder Poolbasierter nicht.
* **Im Schneetreiben des Wettersystems sind die Eissplitter und der Aschepuff auf Entfernung nicht zu sehen** (5.8); der Dampfpuff ist dort zu sehen (5.12): sie sind Zusatz; ob die Splitter dort größer sein sollen, ist eine Zahl im Profil (`scale`).
* **Der Dampfpuff:** war in der ersten Fassung „nicht zu sehen“; die Ursache war die Ausrichtung des Sprites (5.1), nicht der Strahl. Mit der Drehung zum Kart und dem weicheren Strahl (4.12) ist er im Profil und im Bild sichtbar.
* **Die Musik** (156,5 BPM) hat mit dem sichtbaren Takt (140 BPM) **keinen** Gleichklang; die Gefahren laufen im 140-BPM-Raster der Rennuhr: kein Effekt liegt auf einem Schlag.
* **Die Aschewolke hat eine eigene Farbe** (orangebraun, alpha-gemischt): der Staubeffekt ist kein additiver Funke; sie liest sich als heiße Asche im Glutlicht, nicht als Funkenflug. Farbe und Größe sind zwei Zahlen im Profil.
* **`NOT TESTED`:** OpenGL, Co-op-Splitscreen, Riff-Rewind-Wiedergabe in der Engine (die Splitter sind dort bewusst aus, der Puff folgt der Weltuhr), reduzierte Bewegung in der Engine (im Test belegt), die Qualitätsstufen außer MEDIUM in der Engine (im Test belegt), ein volles Dreirundenrennen mit den Effekten (belegt: die ersten 100 s mit dem vollen Feld von zwölf Karts), die Eiszonen mit den Effekten im Bild.
* **`NOT MEASURED`:** Bildzeit; GPU-Zeit der Splitter und Puffs allein; die Schichten über einem Bildpunkt; `particle_fx.max_particle_count` zur Laufzeit.
* **`NOT IMPLEMENTED`:** Schneeverwehung, ein neuer Schneekontakt, (der Dampf an den Ventilen ist inzwischen gebaut, 5.1).
* **Übergabe an AP-17:** die drei Streckenpakete (AP-12 bis AP-16) haben je ein Profil in `vfx.json` (`atmosphere`) und gemeinsame, getestete Bausteine (`strikes` mit `ids`/`debris`, `steam.lua` mit den Teilen, die `extras` von `fx.lua`); alle Schalter `racing.cap_fx_arena_off=1|<Teil>` sind nur Entwicklung.

## 5.12 Nachtrag 2 (Folgeauftrag „ja mach das“): Dampfpuff im Schnee, Staub der fallenden Blöcke

### Dampfpuff im Schneetreiben

* **Befund: mit der Vorgabe-Qualität (AUTO) lief im Schnee kein einziger Puff, auch kein Aschepuff.** Ursache, gemessen mit einer vorübergehenden Debug-Ausgabe am Tor des Puffs (entfernt, nicht im Commit): der Rauch-Anteil der Qualitätsstufe fiel im Lauf von 0,65 (MEDIUM) auf **0,39**, und das Profil verlangt mindestens `min_smoke` **0,4**. Der Wert kommt aus der **ersten Druckstufe der AUTO-Qualität** (`game/render/quality_presets.lua`: `p.smoke=p.smoke*.6`, „ferne Partikel zuerst“), die unter Last einsetzt; im Schnee-Lauf mit Aufnahme und GPU-Schneevolumen war sie ab etwa 42 s aktiv (`smoke 0.39` in allen Randzeilen danach).
* **Das ist gewolltes Verhalten, war aber nirgends gesagt:** ein Dekorationspuff wird unter Last als Erstes abgeworfen. Jetzt festgehalten: `tests/vfx_forge.lua` und `tests/vfx_frost.lua` prüfen den Anteil **0,39** (kein Puff), `tests/test_vfx_fall_dust.py` rechnet 0,65 × 0,6 gegen `min_smoke` nach. **Ihre Entscheidung:** soll der Puff schon bei Druckstufe 1 weichen (so wie jetzt) oder erst bei der niedrigsten Stufe (`min_smoke` ≤ 0,35, eine Zahl im Profil)?
* **Mit fester Stufe MEDIUM (`racing.graphics_quality=MEDIUM`) und dem Schnee des Wettersystems (`racing.weather_preset=heavy_snow`):** die Puffs laufen (`CAPPUFF` bei 66,88, 69,03 und 71,17 s), ohne Fehler. Im Bild (`frostfire/snow-steam-720.jpg`, `-800.jpg`; Zeilen 0,2 / 0,5 / 0,8 s nach dem Ausstoß von `steam_vent_1`, links aus, rechts an) steigt in 55 bis 65 m **eine graue Wolke aus dem Schlot links neben dem Strahl auf**: **sichtbar, aber dezent gegen den Schnee** (und teils hinter den Namenszeilen der HUD, die links stehen; die HUD bleibt lesbar). HUD-Uhr: 720 an 64,16 → 73,18, aus 64,21 → 73,21; 800 an 64,21 → 73,20, aus 64,21 → 73,16.
* **Damit stimmt meine Vorhersage („gilt vermutlich auch hier“) für den Dampfpuff nicht:** die Eissplitter und der Aschepuff sind im Schneetreiben auf 60 bis 100 m nicht mehr zu sehen (5.8), der Dampfpuff schon, weil er größer ist (Skala 2,4, Tönung über 1) und senkrecht aufsteigt.

### Staub der fallenden Blöcke (`life.lua`)

* **Befund (Rechnung):** die Sprites des Staubeffekts zeigen nach +Z des Objekts (5.1). Wie viel von der Fläche eine Kamera hinter dem Kart sieht, ist der Betrag des Kosinus der Fahrtrichtung an der Stelle zur +Z-Achse: **Frostfire** `ice_fall_1` **0,07**, `ice_fall_2` **0,11** (fast reine Kante), **Thunderforge** `rockfall_1` **0,25**, `rockfall_2` **0,56**, **Cathedral** `ruin_fall_1` **0,41**, `ruin_fall_2` **0,52** (jeweils Anteil der Breite, 1,0 = von vorn). Frostfire war also am stärksten betroffen.
* **Befund (Bild):** `frostfire/fall-dust-facing-720.jpg` (Aufprall von `ice_fall_2` bei 21,55 s, Zeilen 0,15 / 0,4 / 0,8 / 1,2 s danach, links **ohne** die Drehung, rechts **mit**, im selben Build über `racing.cap_dust_face=0`): ohne die Drehung steht bei 0,4 s **ein dünner senkrechter Strich** neben dem Block, mit der Drehung ein **blasser Fleck**. Der Unterschied ist **klein**: der Staub ist ohnehin zurückhaltend (Grau 0,5, Spitzenalpha 0,75, keine Tönung über 1, 1,1 s Lebensdauer) und aus der Verfolgerkamera klein. **Thunderforge** (`thunderforge/fall-dust-facing-720.jpg`): der Staub am Felsfall ist in beiden Spalten dezent, der Unterschied im Film **nicht eindeutig**. **Cathedral:** der Block stand in den Aufnahmen **nicht im Bild**: **kein Bildbeleg**, nur die Rechnung. Die späteren Aufschläge von Frostfire (24,12 und 26,69 s) lagen für die Kamera zu weit weg.
* **Änderung:** `game/core/environment/life.lua` dreht die zwei Staubobjekte jedes Blocks (oben beim Zittern, unten beim Aufprall) vor dem `play` zum **verfolgten Kart** (wie die Puffs in `fx.lua`); `emitter()` gibt dazu die Objektkennung zurück. Entwicklungsschalter `racing.cap_dust_face=0` lässt die Drehung weg (gleicher Build, Vorher-nachher-Filme; im Release wirkungslos; Szenen `fall_ice`, `fall_rock`, `fall_ruin` in `tools/vfx_razor_ab.py`). **Keine neuen Objekte, keine neue Fabrik, kein neuer Aufrufort von `factory.create`** (das Kapazitätsmodell kennt `life.lua` unverändert).
* **Tests:** `tests/vfx_fall_dust.lua` (69 Prüfungen, mit dem **echten** `life.lua`, dem echten Gefahrenzyklus und den **echten** Einträgen der drei Strecken): zwei Staubobjekte je Block, in zwei Zyklen gespielt, jedes `play` mit vorheriger Drehung, deren +Z auf das Kart zeigt (auf allen drei Strecken), ein Kart über 160 m entfernt: kein Staub, der Schalter lässt die Drehung weg, im Release wirkungslos. **Mutationsprüfung:** ohne die Drehung und mit der Drehung **nach** dem `play` schlägt der Test an (beides ausgeführt). `tests/test_vfx_fall_dust.py` (4): der Effekt hat **einen** Emitter, der Rauch zwei; die Drehung steht vor dem `play` beider Objekte; kein neuer Spawn-Ort; der Druckstufen-Wert gegen `min_smoke`.
* **Kosten:** ein `go.set_rotation` je Stufenwechsel des Blocks (zwei je Zyklus und Block, nur innerhalb von 160 m): `NOT MEASURED` (nicht messbar klein gegen das Bild); Lebenslauf der drei Strecken in der Engine (`tools/vfx_lifecycle_run.py`, Rennen, Drift, Pause, Weiter, zwei Neustarts, Streckenwechsel; 125 Zählungen): Cathedral 2121 Spielobjekte / 95 Partikel-Komponenten, Thunderforge 1823 / 34, Frostfire Run 2123 / 99, Modelle, Fabriken und Kollisionsobjekte unverändert, **0 Fehler, 0 Log-Probleme** (`frostfire/lifecycle-three-tracks-fall-dust.json`).
* **Gesamtlauf:** `./tools/defold build` 0 Fehler; `./tools/defold smoke`: `RUNTIME PASS`; `./tools/validate`: **PASS** in 596 s (134 Lua-Module, 490 Lua-Dateien, 480 Python-Tests).
* **Grenzen:** der Gewinn im Bild ist **klein** und nur auf Frostfire belegt; andere Kamerawinkel (Orbit, Hubschrauber, Ziel-/Podiumskameras) wurden nicht gemessen; `NOT TESTED`: OpenGL, Co-op (der Staub dreht sich dort zum ersten Kart, wie die Puffs), Riff-Rewind-Wiedergabe.
