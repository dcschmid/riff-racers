# Sprint 3 (Partikel-FX und lebende Strecken): offene Punkte und Freigaben (AP-24)

Stand: 2026-11-22, Stand des Repositorys `b9e0073` (125 Commits seit `f4e953f`). **Dieses Dokument führt zusammen, was in den Paketdokumenten 01 bis 10 offen geblieben ist; es enthält keine neue Messung** außer dem, was in [`integration/`](integration/) steht (Commit-Übersicht, Eigentümer-Prüfung aller geänderten Dateien, Rollback-Probe). Statuswörter: `PASS`, `FAIL`, `PARTIAL`, `BLOCKED`, `NOT IMPLEMENTED`, `NOT TESTED`, `NOT MEASURED`. Eine Freigabe ist etwas, das **nur der Auftraggeber** erteilen kann; sie steht getrennt in Abschnitt 2.

## 1. Kurzfassung

* **Offene `FAIL`: keine.** Der einzige echte Sprint-3-Fehler (F-01, `cheer.lua` in der Riff-Rewind-Wiedergabe) ist behoben und in der Engine bestätigt (`10-regression-tests.md`).
* **Freigaben, die auf den Auftraggeber warten: keine Änderung an `game.project`, an Limits oder an Kapazitätsdateien beantragt**; offen sind Entscheidungen über Shader und Darstellung (Abschnitt 2.2) und acht Gestaltungs-/Prioritätsfragen (2.5).
* **`PARTIAL`-Pakete: 8** (AP-03, AP-05, AP-09, AP-10, AP-17, AP-22, AP-23, AP-24). **`BLOCKED`: 5**, `NOT IMPLEMENTED`: 7, `NOT TESTED`: 11, `NOT MEASURED`: 7 Einträge.
* **Der Sprint ist nicht `DONE`**: die 18 Quell-Abnahmekriterien waren nicht lieferbar (B-01), und die Pakete AP-03, AP-05, AP-09, AP-10, AP-17, AP-22, AP-23 sind `PARTIAL` (Begründung im Abschlussbericht); AP-24 selbst ist es wegen B-01.

## 2. Freigaben und Entscheidungen des Auftraggebers (getrennt von den technischen Punkten)

### 2.1 `game.project`, Limits, Kapazität: **keine Anfrage**

| Punkt | Befund | Beleg |
|---|---|---|
| `game.project` | in **keinem** Paket geändert, auch nicht vorübergehend: `git diff f4e953f b9e0073 -- game.project` ist leer (bestätigt) | `integration/ownership.json`, `regression/freeze-static-*.json` |
| Limits (`tools/riff_capacity/limits.json`) | unverändert (nicht in der Liste der Dateien außerhalb der eigenen Bereiche, 2.4) | `integration/ownership.json` |
| Kapazität | engster Wert: `model.max_count` 310 von 400 auf Frostfire Run (77,5 %, WARN ab 320); kein Limit über 78 %; Emitter 64 von 64 per Entwurf (CPU-Emitter im Spiel höchstens 26 von 64 gemessen); `particle_fx.max_particle_count` `NOT MEASURED` | 01-repository-guardrails.md §4, 04-metal-world-effects.md §5.3 |
| Ausblick | jedes weitere Paket, das CPU-Emitter über die Reserve hinaus oder eine neue Fabrik-Komponente braucht, braucht eine Freigabe (Vorlage und Diff-Werkzeug: `./tools/riff-capacity propose`); **keines ist beantragt** | 01-repository-guardrails.md §6 |

### 2.2 Globale Shader und Materialien

| ID | Gegenstand | Stand | Entscheidung nötig |
|---|---|---|---|
| F-1 | `game/render/fx.material`, `fx_smoke.material`: kompaktes Vertex-Format (`color` als `TYPE_UNSIGNED_BYTE`, je 13 Zeilen), −30 % Partikel-Vertex-Puffer | **angewendet** in AP-04 (Dateien gehören laut Matrix S3, Zeile 3), validiert, 0 Shader-/Materialwarnungen in drei Bob-Builds; wirkt auf **alle** Partikel | zur Kenntnis; Rückbau: AP-04 (12-rollback.md) |
| F-2 | `fx.fp`: `tint` vormultiplizieren (P-04): `tint` blendet bisher nicht aus, bei `tint = (1,1,1,0,5)` bleibt die Farbe stehen und wird heller | **vorbereitet und geprüft, nicht angewendet** (Testprojekt); ändert das Bild aller Rauch- und Staubeffekte, berührt die Bloom-Maske im Alpha | **Freigabe offen** (Gestaltung und Pipeline) |
| F-3 | Partikel-Shader (`fx.fp`, `wx_*`) lesen `comfort` nicht: REDUCED BRIGHT EFFECTS wirkt auf Strecken-Partikel nicht | so seit vor Sprint 3 (V-04 des Audits), **nicht angefasst** (`NOT IMPLEMENTED`) | **Freigabe offen** (Shader-Änderung, die jeden Partikel betrifft) |
| F-4 | Echter Alpha-Blend für Rauch und Staub statt praktisch additivem `fx_smoke` | nicht gebaut; würde die Bloom-Maske im Alpha der HDR-Szene verfälschen | gestalterische und Pipeline-Entscheidung, **offen** |

### 2.3 Assets

| Datei | Änderung | Freigabe |
|---|---|---|
| `assets/processed/metal/tf-steam-jet.glb` | weicheres Dampfstrahl-Modell, von Thunderforge und Frostfire Run geteilt | **erteilt** („owner approval“, Commit `75316ac`) |
| `assets/licenses/registry.json`, `assets/blender/metal/README.md` | Hash und Hinweis zum Modell | zusammen mit dem Modell (`75316ac`) |
| neue Texturen, Meshes, Fabriken | keine | keine nötig |

Hinweis für Sprint 1: diese drei Dateien liegen in dessen Bereich; ein paralleler Zweig, der dieselben Dateien ändert, muss sie abgleichen.

### 2.4 Dateien außerhalb der eigenen Bereiche (Eigentümer-Prüfung gegen die Konfliktmatrix von AP-01, alle 609 geänderten Dateien: `integration/ownership.json`)

| Datei | Eigentümer (Matrix) | Status | Commits | Grund / Freigabe |
|---|---|---|---|---|
| `game/core/audio/presentation.lua` | GAMEPLAY-FREEZE (Zeile 13) | M | `744438c`, `6f3faf4` | benannte Ausnahme E-1: trotz des Ordnernamens die **Shader-Palette** (emissive Energie und Puls); kein Audio- oder Musikmodul liest sie |
| `game/core/kart/body.script` | GAMEPLAY-FREEZE (Zeile 13) | M | `84c5fce` | benannte Ausnahme E-2: **additive** Nutzlastfelder `px,py,pz,nx,nz` an den zwei Wand-Ereignissen; die Reaktion darunter liest sie nicht (Bullet-Kollisionstest auf fünf Strecken PASS); Folgeauftrag AP-09, vom Auftraggeber überlassen |
| `game/core/track/material.lua` | GAMEPLAY-FREEZE (Zeile 13) | A | `91bd202`, `575dea3`, `74e255d`, `73398f6` | benannte Ausnahme E-3 (in AP-24 gefunden): **neue**, rein lesende Datei im Verzeichnis `track`; Folgeauftrag AP-08 („Mach das bitte auch“); kein Physik-, KI-, Rennablauf- oder Boxenmodul lädt sie |
| `assets/blender/metal/README.md` | S1 (Zeile 8) | M | `75316ac` | Freigabe des Auftraggebers (2.3) |
| `assets/licenses/registry.json` | S1 (Zeile 8) | M | `75316ac` | Freigabe des Auftraggebers (2.3) |
| `assets/processed/metal/tf-steam-jet.glb` | S1 (Zeile 8) | M | `75316ac` | Freigabe des Auftraggebers (2.3) |
| `game/core/feedback/effects.lua` | S3+S1 (Zeile 5) | M | `97cf8e9`, `74e255d`, `73398f6`, `e7a1e0b`, `fdb30f4`, `75540cd`, `744438c`, `6793342`, `426d91e` | Effektteil, erlaubt (Matrix Zeile 5, „S3 (Effektteile)“); die Rückmeldungen des Spiels (Funken, Boost) bleiben |
| `game/core/racers/tyres.lua` | S3+S1 (Zeile 5) | M | `758cbae`, `913cfb2`, `fd99b43`, `575dea3`, `fdb30f4` | Effektteil, erlaubt (Zeile 5); Reifenqualm und Staub |
| `game/core/racers/view.lua` | S3+S1 (Zeile 5) | M | `fd99b43` | kleiner Veröffentlichungshaken (Zeile 5, +7/−1: lädt `material` und reicht das Material unter dem Kart an die Reifen) |
| `game/main/bootstrap.script` | SHARED (Zeile 6) | M | `e7a1e0b`, `65c423f`, `d3ce638` | zusätzliche `step`-Aufrufe (Zeile 6: erlaubt, kein geänderter Ablauf) |
| `game/render/lighting.lua` | SHARED (Zeile 4) | M | `65c423f` | +5 Zeilen, additiver Haken für Lichtinseln der Cathedral (Zeile 4: „nur nötigste additive Hooks“) |
| `tools/riff_capacity/demand.py` | SHARED (Zeile 14) | M | `65c423f`, `d3ce638` | Spawn-Modell nachgeführt (Zeile 14, mit Test) |
| `tools/riff_capacity/spawn.py` | SHARED (Zeile 14) | M | `65c423f`, `d3ce638`, `414e98a` | Spawn-Modell nachgeführt (Zeile 14, mit Test) |

`game/ui/**`, `game/app/**`, `native/**`, `game/core/preferences/**`, die Rennkollektionen, `game/worlds/**/*.model` und `*.collection`, `game/content/{drivers,karts,wheels,environment,pit}/**`: **keine Änderung** (die Zeilen 8 bis 11 der Matrix tauchen oben nur mit den drei Assets auf). Zahl der Dateien je Bereich: GAMEPLAY-FREEZE (row 13): 3, S1 (row 8): 3, S3 (row 15): 460, S3 (row 16): 2, S3 (row 2): 2, S3 (row 3): 9, S3+S1 (row 5): 3, S3-OTHER: 123, SHARED (row 14): 2, SHARED (row 4): 1, SHARED (row 6): 1.

### 2.5 Entscheidungen des Auftraggebers (keine Freigabe einer Änderung, nichts blockiert)

| ID | Paket | Frage | Beleg |
|---|---|---|---|
| D-01 | AP-22 | Die bestätigte Regression von Iron Chorus (Median +7,4 %, P99 +9,4 %, 31 gepaarte Läufe) hinnehmen, weiter untersuchen oder durch gezieltes Zurücknehmen einzelner Effekte senken? (Hauptthread-bound, CPU 102 %, GPU-Zeit unverändert.) | 09-performance.md §1, §8 |
| D-02 | AP-12 | Der sichtbare Takt von 148 BPM (Lichtinseln, Publikum, Shader) läuft nicht zur hörbaren Musik von Iron Chorus (110 BPM). Bestehende Beat-Wirkungen blieben unberührt: bewusst nicht geändert, ein Hinweis. | 04-metal-world-effects.md §1.11 |
| D-03 | AP-17 | Überholen: die Zuschauer leiten es aus dem Rang ab (Freigabe offen); wer es nicht will, setzt `events.pass.gain` im Profil auf 0. | 05-crowd-and-event-reactions.md §12 |
| D-04 | AP-13, AP-17, AP-18 | Die Wirkungen der Tribünen, Banner und des Schwalls sind absichtlich klein (+1 bis +3 % Helligkeit, Fahnen bis 11°): deutlicher wäre eine Zahl je Profil (`finish`, `go`, `banner`, `flame`, Deckel 1,6 Energie). | 05-crowd-and-event-reactions.md §13.13, 04-metal-world-effects.md §2.11 |
| D-05 | AP-19 | Cathedrals unklassierte Flammen und Fahnen (101 Einträge) laufen ohne Entfernungsstufe; eine Klasse dafür würde sie auf niedrigen Stufen ausdünnen. | 08-lod-and-budgets.md §12 |
| D-06 | AP-08 | Stärke und Farbe des Staubs (`dust.share`, `DUST_PEAK`, `dust.blend`): eine Geschmacksfrage am Bild. | 03-driving-effects.md (Oberflächen §8) |
| D-07 | AP-21 | S-01 Thunderforge: die Dampfwolke der Forge-Kurve füllt etwa 18 % der Bildbreite (gewolltes Gefahrensignal): Deckkraft oder Größe senken? S-09: soll der Lichtbogen bei REDUCED STAGE FLASHES blasser werden (ohne zu verschwinden)? | 07-accessibility.md §22 |
| D-08 | AP-23 | Audio-Pegel (F-13): RMS auf HEAD 0,11 bis 0,13 dB unter der Basis, kein Sound-Aufruf hinzugefügt, Ursache offen: untersuchen oder hinnehmen? | 10-regression-tests.md A.5.4 |

### 2.6 Übergaben an andere Sprints

| an | Punkt | Beleg |
|---|---|---|
| Sprint 2 (UI/HUD) | S-02: auf allen vier Abkürzungen und im Backstage-Tunnel (Iron Chorus) steht der Routentext doppelt übereinander (`game/ui/hud/tokens.lua`, `hold` und `follow`). | 07-accessibility.md §22 |
| Sprint 2 (UI/HUD) | S-08: der Himmel hinter der Hinweistext-Zone ist auf Iron Chorus hell; Kontrastmessung und Schrift mit eigenem Rand gehören zu Sprint 2. | 07-accessibility.md §22 |
| Sprint 2 (Einstellungen) | Die Texte der Einstellungen erwähnen die Strecken-Effekte nicht (REDUCED FLASHING, REDUCED BRIGHTNESS, REDUCED MOTION wirken jetzt auch auf sie). | 07-accessibility.md §12 |
| Sprint 1 (Strecken-Optik) | S-03: Iron Chorus, Start: die Fahrbahn ist warm aufgehellt, der orangefarbene Rivale hat wenig Kontrast; der Schwall ist **nicht** die Ursache (Beleuchtung und Dunst der Arena). S-07: Wimpelketten stehen hinter dem Hinweistext (Requisit). | 07-accessibility.md §22 |
| Sprint 1 (Assets) | `assets/processed/metal/tf-steam-jet.glb`, `assets/licenses/registry.json` und `assets/blender/metal/README.md` wurden mit Freigabe des Auftraggebers für das weichere Dampfstrahl-Modell geändert (Commit `75316ac`); wer die Metal-Assets parallel ändert, muss diese drei Dateien abgleichen. | 04-metal-world-effects.md §4.12 |

### 2.7 Bereits erteilte Freigaben (aus den Commit-Betreffen)

| Commit | Paket | Betreff |
|---|---|---|
| 75316ac | AP-15-FU | Sprint 3 follow-up to AP-15/AP-16 (owner approval): softer steam jet model tf-steam-jet shared by Thunderforge and Frostfire Run: 19 faceted puffs in  |
| 5370c1f | AP-16-FU | Sprint 3 follow-up to AP-16 (owner: "ja mach das"): the pale steam puff is back on Frostfire Run, and every puff object is turned to face the kart bef |
| 7b7abfc | AP-16-FU | Sprint 3 follow-up 2 to AP-16 (owner: "ja mach das"): the dust of the falling blocks (Cathedral, Thunderforge, Frostfire Run) is turned to face the fo |

Weitere Freigaben, die der Auftraggeber im Gespräch erteilte (AP-08: „Mach das bitte auch“ zum Material unter dem Kart; AP-09: Folgeaufträge, die Entscheidung dem Agenten überlassen), stehen in den Paketdokumenten und im Projekt-Memory, **nicht** in den Commit-Betreffen; sie sind hier nicht neu belegt.


## 3. Offene technische Punkte nach Status

**`FAIL`: keine offen.** Gefundene und behobene Fehler: F-01 (`cheer.lua`, Commit `fcd3315`), der Neustart-Knick der Bühne (AP-18, `ad2e0c3`), zwei Lebenszyklus-Fehler (AP-05), Messartefakte und Werkzeugfehler (AP-23: F-03 bis F-07 und F-09 bis F-11; Umgebung: der NVIDIA-Treiber der Maschine hing, F-08, und zwei Läufe blieben ungeklärt stehen, F-12).

**`PARTIAL`-Pakete:** AP-03 (zwei Szenengruppen fehlen; die Vorlage VFX-01..11 liegt nicht im Repository (`BLOCKED`)); AP-05 (zwei Lebenszyklus-Fehler behoben; ein Teil der Rewind-Wiedergabe nur in Mock und Simulation); AP-09 (Funken im Bild belegt; echter Kontaktpunkt der Bande nicht verfügbar (`BLOCKED`), Wandort aus der Geometrie abgeleitet; zwei Folgeaufträge); AP-10 (Puff funktioniert, Flugbahn unverändert; Puff in der Rewind-Wiedergabe, GPU-Zeit, OpenGL, Koop, Schnee offen); AP-17 (Tribünen 170 bis 234 m von der Linie auf drei Strecken: Wirkung nur in Kartnähe); AP-22 (Regression Iron Chorus +7,4 % Median bestätigt; Ursache nicht auf Ebene einer Effektgruppe (`BLOCKED`)); AP-23 (Fehler F-01 gefunden und behoben; Spieler-Boxenstopp, Koop, Release-Engine `NOT TESTED`; Audio-Pegel 0,12 dB tiefer (F-13)); AP-24 (Berichte, Rollback-Probe und Eigentümer-Prüfung geliefert; die 18 Quell-Abnahmekriterien nicht prüfbar (`BLOCKED`)).

### 3.1 BLOCKED

| ID | Pakete | Bereich | Punkt | Beleg / nächster Schritt |
|---|---|---|---|---|
| B-01 | AP-24 | Abnahme | Die **18 Quell-Abnahmekriterien** liegen in keinem Paketauftrag, in keiner Datei des Repositorys und in keinem Memory-Eintrag zu Sprint 3 vor (Datei-Memory und TinyContext durchsucht) und wurden hier **nicht geprüft** und nicht rekonstruiert. Geprüft wurden die Abnahmepunkte jedes einzelnen Pakets (Paketstatus) und die verbindlichen Regeln der Paketaufträge. | Der Auftraggeber liefert den Wortlaut der 18 Kriterien; die Zuordnung zu den Belegen ist dann eine kurze Tabelle (§5 im Abschlussbericht). |
| B-02 | AP-06, AP-17 | Ereignisse | Überholen als Bus-Ereignis: die einzige Erkennung hängt am Reaktions-Controller (nicht verlässlich); eine verlässliche gehört in den Rennablauf (Gameplay-Freeze). Die Zuschauer leiten es selbst aus dem Rang ab (`events.pass.gain` im Profil auf 0 schaltet das ab). | 06-vfx-architecture.md §9, 05-crowd-and-event-reactions.md §12 |
| B-03 | AP-03, AP-22 | Messung | Die Quellvorlage VFX-01 bis VFX-11 liegt nicht im Repository; die Zuordnung der elf Szenarien ist die von AP-03. | 09-performance.md §3, §13 |
| B-04 | AP-22 | Performance | Die Ursache der Iron-Chorus-Regression auf Ebene **einer** Effektgruppe: die Bisektion zeigt eine Treppe über AP-06 bis AP-18, jede Stufe im Rauschen, die A/B-Varianten schließen die einzelnen Gruppen als Hauptursache aus, ein Kontrollexperiment (Vorher-Stand mit denselben drei Gruppen aus) bleibt unklar. | 09-performance.md §8 |
| B-05 | AP-09 | Funken | Echter Kontaktpunkt und Wandnormale der Bande: Bullet meldet ihn in der Dicke der Wand (0,25 m hinter der Fläche); der Wandort wird aus der Streckengeometrie abgeleitet. | 03-driving-effects.md (Funken §8) |

### 3.2 NOT IMPLEMENTED

| ID | Pakete | Bereich | Punkt | Beleg / nächster Schritt |
|---|---|---|---|---|
| I-01 | AP-06 | Ereignisse | Drift-Ende ohne Boost als Ereignis; Kollisionen, Box und Gefahr in der Rewind-Wiedergabe (die Aufnahme hält sie nicht fest). | 06-vfx-architecture.md §9 |
| I-02 | AP-09 | Funken | Holz-Splitter; ein Effekt für das Metall-Material. | 03-driving-effects.md (Funken §8) |
| I-03 | AP-10 | Sprung | Eine Wirkung für `jump_landing` (Landezone, bewusst) und ein Fächer statt der Reihe stehender Funken beim Landen (Vorschlag). | 03-driving-effects.md (Sprung §8) |
| I-04 | AP-11 | Priorität | Rang nach **Sichtbarkeit im Bild** statt nach Entfernung (bräuchte die Kameramatrix im Verbraucher). | 06-vfx-architecture.md §20 |
| I-05 | AP-12 bis AP-16 | Strecken | Beat-Wirkung (kein Taktsignal, das zur hörbaren Musik passt); Cathedral: Lichtkegel als Geometrie, Nebelinseln, eigene Aschen-Partikel (Regeln des Sprints). | 04-metal-world-effects.md §1.11, §3.11 |
| I-06 | AP-17, AP-18 | Crowd | Meisterschaft: Tribüne und Banner in den Meisterschaftsbildern (gehören der UI). | 05-crowd-and-event-reactions.md |
| I-07 | AP-20 | Accessibility | Die Partikel-Shader (`fx.fp`, `wx_*`) lesen `comfort` nicht: die Helligkeitseinstellung wirkt auf Strecken-Partikel nicht (war schon vor Sprint 3 so; Shader-Änderung, siehe Freigabe F-3). | 07-accessibility.md §12 |

### 3.3 NOT TESTED

| ID | Pakete | Bereich | Punkt | Beleg / nächster Schritt |
|---|---|---|---|---|
| T-01 | AP-07 bis AP-21 | Grafik | OpenGL-Pfad **mit den Effekten im Bild**: gebaut, aber zur Laufzeit nur Vulkan gesehen. (AP-23: ein Langzeitplan und die Rewind-Wiedergabe auf Cathedral liefen auf OpenGL ohne Meldung.) | je Paketdokument, 10-regression-tests.md RT-17 |
| T-02 | alle | Koop | Koop-Splitscreen mit zwei Menschen in der Engine (nur im Lua-Test, jeder Betrachter einzeln). | je Paketdokument |
| T-03 | AP-07 bis AP-18 | Rewind | Die **Wirkung** der Effekte in der Rewind-Wiedergabe in der Engine (Funken, Puffs: teils bewusst aus). AP-23 hat die Wiedergabe selbst auf drei Strecken in der Engine ohne Skriptfehler gefahren (nach dem Fix F-01). | 10-regression-tests.md RT-10 |
| T-04 | AP-12 bis AP-16, AP-19, AP-20 | Auflösung | 1280×800 in den Paketen, die nur 1280×720 aufnahmen (AP-21 hat alle fünf Strecken in beiden Auflösungen angesehen, AP-22 in 1280×800 gemessen); 800p reduziert/nass/Schnee/Feld/Abkürzung/Boxengasse `NOT MEASURED`. | 07-accessibility.md §24 |
| T-05 | AP-14 bis AP-16 | Qualität | Qualitätsstufen außer MEDIUM in der Engine (im Test belegt); HIGH ist in AP-22 gemessen. | je Paketdokument |
| T-06 | AP-14, AP-15 | Wetter | Dynamisches Wettersystem (Starkregen, Schnee) mit den Effekten: die Läufe waren trocken; Frostfire bei Schnee: Splitter und Aschepuff auf Entfernung nicht zu sehen. | 04-metal-world-effects.md |
| T-07 | AP-12 bis AP-16 | Rennen | Ein volles Dreirundenrennen mit den Effekten auf **Razorline, Thunderforge und Frostfire** (Iron Chorus und Cathedral: AP-23, volle Rennen bis zur Flagge; Iron Chorus: ein 9-Runden-Rennen mit Wetter und 13 Boxenstopps). | 10-regression-tests.md RT-11, RT-16 |
| T-08 | AP-23 | Spielfälle | Boxenstopp des **Spielers** (im Autoplay fordert die KI keinen an), Fahrerwechsel im laufenden Prozess (im Quick Race nicht vorgesehen). | 10-regression-tests.md RT-18, RT-19 |
| T-09 | AP-23 | Release | Release-Engine und das Linux-ZIP (`22bdc7d`): gebaut und per Prüfsumme geprüft, **nicht gestartet**; alle Läufe auf der Debug-Engine. | 10-regression-tests.md RT-24 |
| T-10 | AP-22 | Hardware | Hardware außer der Radeon 890M (Steam Deck: Vorgabe, nicht vorwegnehmen); 1920×1080. | 09-performance.md §12 |
| T-11 | AP-24 | Rollback | Das Verhalten **nach** einem Teil-Rollback (Tests grün?): geprüft ist nur, dass der Rückbau anwendbar ist und der Baum dem Stand davor entspricht (Stapel-Leiter), nicht dass der zurückgebaute Stand die Tests besteht. | 12-rollback.md §6 |

### 3.4 NOT MEASURED

| ID | Pakete | Bereich | Punkt | Beleg / nächster Schritt |
|---|---|---|---|---|
| M-01 | AP-07 bis AP-22 | GPU | GPU-Zeit je Effektgruppe und je Pass, Overdraw je Gruppe (die Engine liefert keinen Zähler; die Zeitvergleiche liegen im Rauschen eines ausgelasteten Rechners). | 08-lod-and-budgets.md §12, 09-performance.md §12 |
| M-02 | AP-12 bis AP-16 | Bildzeit | Bildzeit um die Ereignisse (GO, Ziel, Pressen) und die Schichten über einem Bildpunkt; Spitzen über volle Runden und fahrende Felder. | je Paketdokument |
| M-03 | AP-01, AP-16 | Limits | `particle_fx.max_particle_count`, `resource.max_resources`, `rig.max_instance_count`, `sound.max_sound_instances` zur Laufzeit (das Kapazitätsmodell nennt sie UNKNOWN; es meldet kein FAIL). | 01-repository-guardrails.md §4 |
| M-04 | AP-22 | Speicher | VRAM/GTT sind Kategorien des gemeinsamen Hauptspeichers der APU; keine Vorhersage für andere Hardware. | 09-performance.md §9 |
| M-05 | AP-23 | Audio | Die Wellenform Basis gegen HEAD Probe für Probe; die Ursache des Pegelunterschieds von 0,12 dB RMS (F-13): ein Lauf mit **allen** Effekten aus und eine Wiederholung der Arena-Aus-Messung würden es klären. | 10-regression-tests.md A.5.4 |
| M-06 | AP-08 | Wetter | Wetterzahl unter Dach und zwischen Ideallinie und Rand. | 03-driving-effects.md (Oberflächen §8) |
| M-07 | AP-22 | Performance | Ursache der Iron-Chorus-Stufen je Paket (B-04) sowie die Streuung der Einzelläufe (18 bis 30 % je Arm). | 09-performance.md §6 |

## 4. Befundlisten der Pakete

* **S-01 bis S-09** (AP-21, Sichtbarkeit): kein Befund wurde als Fehler eines Effekts bestätigt und geändert; S-01, S-09 sind Entscheidungen (D-07), S-02 und S-08 gehen an Sprint 2, S-03 und S-07 an Sprint 1, S-04, S-05 und S-06 sind im Test festgeschrieben bzw. kein Spielerpfad (`07-accessibility.md` §22).
* **F-01 bis F-13** (AP-23): F-01 behoben; F-02 (Speicherstufen) eingeordnet, auf Basis und HEAD gleich; F-03 bis F-07, F-09, F-10, F-11 Werkzeug und Messmethode, behoben; F-08 Umgebung (NVIDIA-Treiber); F-12 zwei Stillstände ohne belegte Ursache; **F-13 Audio-Pegel offen** (`10-regression-tests.md` A.6).
* **Befunde V-xx** (AP-02, Inventar, `01-vfx-audit.md` §8) und **P-xx** (AP-04, `02-defold-particle-optimizations.md`): kein offener Fehler außer der Freigabe F-2 (`tint`).

## 5. Was nicht geprüft werden konnte

Die **18 Quell-Abnahmekriterien** (B-01): nicht geprüft. Ihr Wortlaut war in keinem Auftrag enthalten; ihn aus den Paketaufträgen zu rekonstruieren wäre eine Erfindung. Geprüft und im Abschlussbericht belegt sind stattdessen die Abnahmepunkte jedes Pakets und die verbindlichen Regeln der Paketaufträge (Gameplay-Freeze, `game.project` schreibgeschützt, Schutz der Sprints 1 und 2, zwölf Fahrer, fünf Strecken, 1280×800 und 1280×720, Radeon 890M).
