# Sprint 4 (Audio) — S4-08: Metal-Musik-Kandidaten und Varianten (adaptive Musik)

Stand: 2026-11-23, Branch `feat/sprint4-audio-forge`. **Kandidaten und Messungen, nichts im Spiel.** Es wurde keine Spiel-, Asset- oder Konfigurationsdatei geändert; es liegt keine Audiodatei im Spiel-Repository; **niemand hat die Kandidaten gehört** (der Inhaber hört, siehe §7); Stimmen, Natürlichkeit, Genre-Treffer und Ermüdung sind **NOT MEASURED** (ein Messgerät hört das nicht).

Kennzeichnung: **VERIFIED** = in diesem Paket gemessen oder an Dateien/Code belegt; `NOT MEASURED` / `NOT TESTED` nach den gemeinsamen Regeln.

> **Nachtrag S4-09 (2026-11-23):** der Inhaber hat die sieben Kandidaten gehört („ich finde die alle gut geworden. nehmen wir alle rein …“). Sie sind **im Spiel**: Master, Vorbis und `music.json`-Cues (`approved-assets.csv`, `03-audio-assets.md` §16); angebunden über `tracks.<strecke>.final_lap` (vier Strecken) und `worlds.metal.*_sting`; die Engine startet das Final-Lap-Stück (Smoke-Log). **`iron_chorus` bleibt ohne Final-Lap-Stück** (kein verträglicher Take, weiter offen). Die Spalten `listening`/`approved` im Register `manifest.csv` bleiben `pending`/`false`: **die Freigabe führt `approved-assets.csv`**, nicht dieses Kandidatenregister.

## 1. Kurzbefund

1. **Es gibt genau zwei echte Lücken** (S4-05, hier bestätigt): `tracks.*.final_lap` ist bei **allen fünf** Strecken `null` (die letzte Runde ändert nur den Pegel um +1 dB), und die Welt `metal` hat **keinen** `*_sting`-Eintrag, sodass die Hooks `victory`, `new_record`, `reward_unlock` ins Leere laufen. Alles andere (Menü, Garage, Meisterschaft, Ergebnis, Podium, Rewind, fünf Rennstücke) ist belegt und bleibt unangetastet. Intensitäts-Stems oder weitere Varianten sind **kein** nachgewiesener Bedarf.
2. **Das Tempo im Prompt ist nicht das Ist-Tempo, aber `--bpm` wirkt** (§5): bei den **alten** Rennstücken (gewünschter Bereich nur im Prompt-Text) trifft **keines** den Bereich sicher; bei den **neuen** Takes mit `--bpm` trafen **alle fünf Vorgaben auf 2 % genau** (teils als halbe/doppelte Zeit). Meine S4-06-Notiz „`--bpm` wird nicht ausgeführt“ war **falsch** und ist berichtigt (`02-game-audio-forge.md` G-13).
3. **Die Tonart ist der schwache Punkt** (§5): sie ist über `gaf` nicht vorzugeben (G-15). Von 16 Takes (12 Final-Lap, 4 Stinger) sind **9** tonartlich zum Basisstück verwandt, **7** nicht.
4. **Ergebnis:** **7 Kandidaten** (4 von 5 Final-Lap-Stücken, alle 3 Stinger), **2 Reserven**, **7 Verworfene**. **Für `iron_chorus` gibt es keinen verträglichen Take** (drei Takes, drei unverwandte Tonarten); das Stück bleibt **offen** (§8).
5. **Neue Befunde am Bestand** (nur dokumentiert, nichts geändert): die Tempo-Werte in `game/content/tracks.json` (148/176/74/120/140) stimmen bei vier von fünf Strecken **nicht** mit dem gemessenen Tempo der laufenden Stücke überein (Takt-Effekte `bpm_sync` laufen daher bei diesen Strecken neben der Musik); die Schleifennaht von `razorline_riot` und `cathedral_of_ash` ist **gemessen** 249 ms bzw. 268 ms (rund 41 % eines Schlags) daneben, `cathedral_of_ash` springt dort zudem um 14 dB (§3).

## 2. Bestand: Zuordnung und Überblendungen (VERIFIED, aus `music.json`, `music.lua`, `music_player.lua`)

**Zuordnung** (`audio-music-assignments.csv`, 24 Cues): je Rennstrecke `continuous`, `main` (beide Schleife, ganze Datei, `fade 0`, `overlap 0`) und `preview` (die ersten 20 s, keine Schleife); `world:metal` trägt `menu_music`, `results_music`, `garage_music`, `championship_music`, `podium_music`, `champion_music`, `rewind_music`. **Alle 12 Dateien sind vorläufig** (lokal erzeugtes ACE-Step, Hörtest ausstehend, Beschluss D-06).

**Überblendungen** (feste Zahlen aus dem Code): Rennstart `play(continuous, Gain 0,8, Blende 0,8 s)`; Menü 0,65/1 s; Ergebnis 0,65/1,5 s; die Blenden sind **komplementäre Kosinuskurven** (`music_player.lua`), die Cue-Uhren laufen **je Cue für sich** (keine Taktsynchronisation). **Letzte Runde:** `enter_final_lap` merkt `final_pending = {cue = tracks.<id>.final_lap, wait = 2}` vor und wechselt nach **2 s** oder **sofort an einer `transition_marker`-Zeit** des laufenden Cues (`transition_markers` sind bei allen fünf Strecken **leer**) mit `play(cue, 0,8, 0,8 s)`; fehlt der Cue, bleibt der Satz und nur der Pegel steigt (+1 dB, Glättung 0,4 s). **Ein Cue ohne Schleife** kehrt **2 s vor seinem Ende** mit 1 s Blende zum Rennstück (`main`) zurück: ein Final-Lap-Stück ohne Schleife endet also **nie in Stille**. **Stinger:** `music.sting(name)` sucht `world.<name>_sting`, wirkt **nur im Ergebnismodus** und legt ihn mit Gain 0,65 als **Overlay** über die Ergebnismusik.

**Folge für die Kandidaten:** (a) ein Final-Lap-Stück muss **Tempo und Tonart des Rennstücks** teilen (der Wechsel ist eine 0,8-s-Kreuzblende ohne Taktsynchronisation), idealerweise beginnt sein Taktgitter bei 0 s, dann lässt sich mit einer Marke auf dem Taktgitter des Rennstücks phasengleich einsteigen; (b) ein Stinger braucht nur die **Tonart** der Ergebnismusik (Overlay über ein Stück, dessen Takt er nicht trifft), und er muss **kurz** sein.

## 3. Messung des Bestands (VERIFIED; `base-measurements.json`)

Gemessen an den Ogg-Dateien, die das Spiel heute abspielt, mit `tools/audio_pipeline/music_measure.py` (Onset-Autokorrelation mit Kammfilter auf 0,1-BPM-Raster; Krumhansl-Kessler-Tonartprofile; Naht: Pegelsprung, Spektralähnlichkeit, Taktgitterfehler) und gegengeprüft mit dem GAF-Skript `gaf-quality.py` (ganzzahliges BPM aus 20-ms-Blöcken). **Das Werkzeug ist an synthetischen Signalen mit bekannter Wahrheit geprüft** (Tempo 100/128/143/174 auf 1,5 % genau, Tonart, Stimmung ±12 Cent, Schleifennaht, Ende; 9 Tests). **Beide Verfahren sind Periodizitätsmessungen:** sie stimmen beim Puls überein, aber **nicht** bei dessen Oktave; deshalb steht neben dem Tempo die halbe/doppelte Zeit.

| Stück | Genre (Master) | Dauer | gewünscht (Prompt) | Streckendaten `bpm` | gemessener Puls (Oktave) | Tonart (Korrelation) | Naht: Pegelsprung / Taktfehler |
|---|---|---:|---|---:|---|---|---|
| Iron Chorus | Traditional Heavy Metal / NWOBHM / Arena Metal | 146,72 s | 148–158 | 148 | 110,0 (219,9, 73,3) | B minor 0,853 | -0,4 dB / 64 ms (11,6 %) |
| Razorline Riot | Old-school Thrash Metal / Speed Metal | 192,14 s | 188–202 | 176 | 100,0 (200,0, 66,7) | B minor 0,548 | -3,6 dB / 249 ms (41,4 %) |
| Cathedral of Ash | Gothic Metal / Doom Metal | 199,58 s | 105–120 | 74 | 95,0 (190,0, 76,0) | F minor 0,728 | -14,2 dB / 268 ms (42,4 %) |
| Machine Reign | European Power Metal / Melodic Speed Metal | 176,0 s | 168–182 | 120 | 60,0 (120,0, 240,0) | A minor 0,808 | -0,7 dB / 55 ms (5,5 %) |
| Frostfire Run | Gothenburg Melodic Death Metal / restrained Symphonic Metal | 145,82 s | 175–190 | 140 | 79,0 (158,0, 105,4) | C# minor 0,74 | 0,4 dB / 59 ms (7,8 %) |
| (Ergebnismusik `results_main`) | Rock / Metal | 37,18 s | – | – | 100,0 (200,0, 66,7) | D major 0,805 | -0,6 dB / 73 ms |

Befunde (alle **gemessen, nicht gehört**):

* **Gewünschter Bereich ≠ Ist-Tempo.** Nur `razorline_riot` trifft seinen Bereich (188–202, gemessen 200 als doppelte Zeit von 100). `iron_chorus` (gewünscht 148–158, gemessen 110/220), `cathedral_of_ash` (105–120, gemessen 95/190), `frostfire_run` (175–190, gemessen 158 oder 79) und `machine_reign` (168–182, gemessen 60/120/240) liegen daneben. Der Bereich stand bei der Erzeugung nur im Prompt, nicht als `--bpm`.
* **Streckendaten und Musik laufen auseinander.** `session.world.music.bpm` (aus `tracks.json`, Werte der früheren Mureka-Stücke) treibt `bpm_sync`-Animationen und den Shader-Puls (`life.lua`, `presentation.lua`, `clock.lua`). Bei `iron_chorus` (148 gegen 110/220), `razorline_riot` (176 gegen 100/200), `cathedral_of_ash` (74 gegen 95/190) und `frostfire_run` (140 gegen 79/158) passt das Tempo **nicht**; nur `machine_reign` (120 = doppelte Zeit von 60) passt. **Nicht geändert** (Streckendaten und Sprint-3-Fläche, Gameplay-Freeze). Vorschlag: die Werte nach Ihrem Hören der Stücke angleichen (Paket nach Ihrer Wahl).
* **Schleifennaht.** Alle fünf Rennstücke laufen als harte Schleife (ganze Datei, Naht Ende→Anfang). Gemessen sind `iron_chorus` (64 ms, −0,4 dB), `machine_reign` (55 ms, −0,7 dB), `frostfire_run` (59 ms, +0,4 dB) unauffällig; **`razorline_riot` 249 ms (41 % eines Schlags)** und **`cathedral_of_ash` 268 ms (42 %) bei −14,2 dB** zeigen einen Taktstolperer und einen Pegelsprung beim Neustart der Schleife. Am synthetischen Test blieb der Fehler einer taktgenauen Schleife unter 60 ms und der einer um 230 ms verschobenen lag über 120 ms; ob der Stolperer hörbar ist, entscheidet Ihr Ohr (D-06). Alle Dateien enden **offen** (die Musik läuft am Dateiende weiter), keine endet in Stille.
* **Benennung.** Die Strecke `machine_reign` spielt das Stück `w01_04_thunderforge` (Master: „European Power Metal / Melodic Speed Metal“), während `tracks.json` sie „Industrial Metal“ nennt. Das Final-Lap-Stück folgt der **gespielten Musik** (Power Metal), nicht dem Namen.
* **Lautheit/Spitzen:** −18,0 bis −19,1 LUFS, −4,0 bis −5,9 dBTP (unter der Grenze von −2 dBTP aus `music.json`); Stereo-Korrelation, Zehn-Sekunden-Pegelkurve und alle weiteren Zahlen: `base-measurements.json`.

## 4. Lücken, die es wirklich gibt (und was ich nicht anlege)

| Lücke | Beleg | Kandidaten |
|---|---|---|
| `GM-MUS-03` letzte Runde, 5 Strecken | `tracks.*.final_lap = null` (`music.json`), nur +1 dB | je Strecke ein Final-Lap-Stück (§6) |
| `GM-MUS-02` Stinger `victory`, `new_record`, `reward_unlock` | `worlds.metal` hat keinen `*_sting`-Eintrag; `music.sting()` findet nichts | 3 Stinger (§6) |
| `GM-MUS-04` Duell: Musik zurücknehmen | reine Mischlogik (S4-30) | **keine Datei** |
| Intensitätsstufen / Stems | `audio.dynamic_music` (+0,5/+1 dB Energie) vorhanden; **kein** belegter Bedarf an Stems | **keine** (nicht angelegt) |

Frei verfügbare Pakete (Ihre Regel „erst freie Pakete“): für **Stinger** habe ich Freesound (CC0), OpenGameArt und Kenney „Music Jingles“ durchsucht: Treffer sind Schlüsselbund- und Münzgeräusche, ein 80er-Arp-Siegesstück (CC0, kein Metal), „Smooth Guitar Fanfare“ (CC-BY 4.0, nicht Metal) und „Winner“ (CC-BY 3.0, Klavier); **nichts davon passt zu Metal und CC0**. Für **Final-Lap-Stücke** kann kein freies Paket Tempo und Tonart eines bestimmten Stückes treffen. Daher ACE-Step (L20, **CLEAR**).

## 5. GAF-Vorbereitung und was sich gezeigt hat

* **Presets:** `music-stinger` v1, `music-final-lap` **v2** (die Schablone enthielt „driving double-kick drums, gritty guitars“, das widerspricht einem Doom- oder Industrial-Stück; jetzt trägt der Betreff den vollen Stil), **neu** `music-final-lap-cover` v1. **Prompts:** der **vorhandene** Stil-Text des Stückes aus `docs/audio-production/catalog.json` (ohne seinen Verneinungssatz, den die Schablone liefert) plus „Final-lap version of this same song …“ und ein Tempo-/Tonart-Hinweis; Stinger mit Tonart der Ergebnismusik (D-Dur/h-Moll), Länge und „ending on a held chord“. Job-Liste: `music-candidates/gaf-jobs.s4-08.json` (16 Jobs; Plan-Hashes zum Zeitpunkt der Läufe: `2b8e655f…` Runde 1 mit 8 Jobs, `85b07651…` Runde 2 mit 14, `80526b93…` Runde 3 mit 16; **heute** `c1d6f3f7…`, weil die BPM-Anmerkungen der Presets danach berichtigt wurden: nur Text, die Kommandos sind dieselben).
* **Tempo (G-13):** `--bpm` wird erzwungen. Vorgaben 110, 200, 95, 120, 158 ergaben 112, 100 (= 200/2), 190 (= 95·2), 60 (= 120/2), 160: **fünf von fünf auf 2 % genau** (der Puls kann halbe oder doppelte Zeit sein). Auch **Cover** übernehmen das Tempo der Quelle **exakt** (110,0 / 100,0 / 95,1 / 60,0 / 79,0 BPM gegen die Basis) und beginnen **auf dem Takt** (Taktgitter bei 0,00 bis 0,04 s).
* **Tonart (G-15):** nicht vorgebbar. Text-zu-Musik: der Tonart-Hinweis im Prompt wirkte teilweise (3 von 5 verwandt: `razorline_riot`, `cathedral_of_ash`, `frostfire_run`; `iron_chorus` F-Moll, `machine_reign` D-Dur unverwandt). Cover: bei `cathedral_of_ash` **treu** (Quelle und Cover C#-Dur), sonst **wandert die Tonart** (h-Moll → Dis-Moll, h-Moll → Fis-Moll, a-Moll → D-Dur, cis-Moll → h-Moll); Stärke 1,0 (Runde 3) half bei `machine_reign` (D-Moll, verwandt), nicht bei `iron_chorus` (Gis-Dur).
* **Auswahl des Cover-Ausschnitts:** das lauteste 90-s-Fenster des Masters. **Die Wahl ist schwach begründet:** die Fenster liegen nur **0,1 bis 1,9 dB** über dem Dateimittel (die Stücke sind dynamisch gleichmäßig); welcher Abschnitt „der stärkste“ ist, ist eine Hörfrage. Ausschnitte und Hashes: `cover-sources.json` (Dateien im Kandidatenspeicher).
* **Messwerte der Läufe (VERIFIED, aus den Job-Sidecars):** Musik 60 s: **+4319 MiB** VRAM, 14,0–14,6 s Wandzeit; Cover 90 s: +4317 MiB, 16,4–16,6 s; Stinger (10 s angefragt, 9,4–9,8 s geliefert): +2699 bis +2705 MiB, 7,1–7,8 s. Alle Läufe über die serielle Warteschlange.

## 6. Die Kandidaten (VERIFIED; `music-candidates/manifest.csv`, 16 Takes, 66 Spalten)

**Regel für die Auswahl** (`decisions.json`): **verträglich**, wenn das Tempo dem Basistempo auf 3 % entspricht (halbe und doppelte Zeit zählen als derselbe Puls) und die Tonart mindestens **sechs der sieben** Tonleitertöne mit der Basistonart teilt (gleich, parallel, relativ oder „nah“: höchstens eine Vorzeichen-Stufe entfernt). Bei einem Stinger zählt **nur die Tonart** (er startet in einer beliebigen Phase der Ergebnisschleife). Unter verträglichen Takes eines Stücks ist der **längste** der Kandidat, bei Gleichstand die engere Tonart; die übrigen sind Reserven; ein Stück ohne verträglichen Take bekommt **keinen** Kandidaten.

| Take | Methode | Dauer | Tempo | Tonart (Verhältnis zur Basis) | Entscheidung | Messhinweise |
|---|---|---:|---|---|---|---|
| `mus-final-lap-iron-chorus-t1` | Text | 59,6 s | 112,0 BPM (Basis 110,0, 1,8 %) | F minor (other) | verworfen | key F minor is not related to the base B minor (relation: other) / clipping 0.0010 % of samples / loop seam: level jumps +44.3 dB |
| `mus-final-lap-razorline-riot-t1` | Text | 60,0 s | 100,0 BPM (Basis 100,0, 0,0 %) | D major (relative) | Reserve | clipping 0.0012 % of samples / loop seam: level jumps +46.4 dB |
| `mus-final-lap-cathedral-of-ash-t1` | Text | 60,0 s | 190,0 BPM (Basis 95,0, 0,0 %) | C minor (close) | Reserve | clipping 0.0005 % of samples / loop seam: level jumps +42.2 dB |
| `mus-final-lap-machine-reign-t1` | Text | 59,6 s | 60,0 BPM (Basis 60,0, 0,0 %) | D major (other) | verworfen | key D major is not related to the base A minor (relation: other) / clipping 0.0008 % of samples / loop seam: level jumps +44.2 dB |
| `mus-final-lap-frostfire-run-t1` | Text | 59,6 s | 160,0 BPM (Basis 79,0, 1,3 %) | C# major (parallel) | **Kandidat** | clipping 0.0005 % of samples / loop seam: level jumps +43.4 dB |
| `mus-sting-victory-t1` | Text | 9,44 s | 230,2 BPM (nur erfasst) | A# major (other) | verworfen | key A# major is not related to the base D major (relation: other) / sound lasts until 8.9 s: a sting needs an excerpt of a few seconds (trim at a bar  |
| `mus-sting-new-record-t1` | Text | 9,44 s | 143,6 BPM (nur erfasst) | B minor (relative) | **Kandidat** | tuning +20 cents against the base (a difference over 15 cents is audible when both play) / clipping 0.0005 % of samples |
| `mus-sting-reward-unlock-t1` | Text | 9,44 s | 223,1 BPM (nur erfasst) | G major (close) | **Kandidat** | sound lasts until 8.1 s: a sting needs an excerpt of a few seconds (trim at a bar line, fade in S4-09) / clipping 0.0014 % of samples |
| `mus-final-lap-iron-chorus-t2` | cover | 90,0 s | 110,0 BPM (Basis 110,0, 0,0 %) | D# minor (other) | verworfen | key D# minor is not related to the base B minor (relation: other) / clipping 0.0006 % of samples |
| `mus-final-lap-razorline-riot-t2` | cover | 90,0 s | 100,0 BPM (Basis 100,0, 0,0 %) | F# minor (close) | **Kandidat** | clipping 0.0004 % of samples / loop seam: level jumps +22.7 dB |
| `mus-final-lap-cathedral-of-ash-t2` | cover | 90,0 s | 95,1 BPM (Basis 95,0, 0,1 %) | C# major (close) | **Kandidat** | clipping 0.0005 % of samples / loop seam: level jumps +8.4 dB |
| `mus-final-lap-machine-reign-t2` | cover | 90,0 s | 60,0 BPM (Basis 60,0, 0,0 %) | D major (other) | verworfen | key D major is not related to the base A minor (relation: other) / clipping 0.0006 % of samples / loop seam: level jumps +19.0 dB |
| `mus-final-lap-frostfire-run-t2` | cover | 90,0 s | 79,0 BPM (Basis 79,0, 0,0 %) | B minor (other) | verworfen | key B minor is not related to the base C# minor (relation: other) / clipping 0.0008 % of samples / loop seam: level jumps +18.8 dB / loop seam: beat g |
| `mus-sting-victory-t2` | Text | 9,84 s | 200,3 BPM (nur erfasst) | D major (same) | **Kandidat** | sound lasts until 8.8 s: a sting needs an excerpt of a few seconds (trim at a bar line, fade in S4-09) / clipping 0.0009 % of samples |
| `mus-final-lap-iron-chorus-t3` | cover | 90,0 s | 110,0 BPM (Basis 110,0, 0,0 %) | G# major (other) | verworfen | key G# major is not related to the base B minor (relation: other) / clipping 0.0003 % of samples |
| `mus-final-lap-machine-reign-t3` | cover | 90,0 s | 60,0 BPM (Basis 60,0, 0,0 %) | D minor (close) | **Kandidat** | clipping 0.0007 % of samples / loop seam: level jumps +23.2 dB |

Vorgesehene Spielzustände und Bezug (Pflichtfelder des Registers): Final-Lap-Stücke → `tracks.<id>.final_lap` (Strecke `<id>`, 2 s nach dem Hook `final_lap`, Rückkehr zu `<id>_main` 2 s vor ihrem Ende); Stinger → `worlds.metal.victory_sting` / `new_record_sting` / `reward_unlock_sting` (Ergebnismodus, Overlay über `results_main`: D-Dur, 100 BPM). Das Taktgitter jedes Kandidaten (`beat_phase_s`, `beat_period_s`) steht im Register; die Cover beginnen auf dem Takt, die Text-Takes nicht (Phase 0,00 bis 0,29 s).

Alle Rohdateien sind **heiß** (−10,8 bis −16,9 LUFS, bis +0,3 dBTP, 0,0003 bis 0,0014 % der Samples am Anschlag) und die 60-s-Stücke **blenden am Ende aus** (−43 bis −46 dB). Normalisierung, Zuschnitt (die Stinger sind 9,4–9,8 s lange Stücke, brauchbar ist ein **Ausschnitt** von 3 bis 4 s, vorgeschlagen als ganze Takte: 3,1 bis 3,6 s) und Blenden gehören in **S4-09**.

## 7. Zum Anhören (**Sie** müssen hören)

`~/dev/github/game-audio-forge/output/riff-racers-s4/listening/music-1/` (außerhalb des Repositorys; Pegel nur per Gain auf −18 LUFS angeglichen, die Rohdateien bleiben unberührt; Erläuterung in `README.txt` dort):

* `final_lap_<strecke>.wav` (4 Dateien) und **`final_lap_<strecke>_transition.wav`**: das Rennstück, dann der Kandidat nach der echten 0,8-s-Kreuzblende des Spiels, **auf dem Taktgitter** eingesetzt. Das zeigt den Wechsel so, wie er klingen würde.
* `sting_<name>.wav` (3), `sting_<name>_excerpt.wav` (der vorgeschlagene Ausschnitt) und **`sting_<name>_over_results.wav`** (der Ausschnitt über der Ergebnismusik, wie das Spiel ihn spielt).

Gefragt: **Klingt es nach dem Stück, zu dem es gehört? Stört der Wechsel (Tonart, Tempo, Wucht)? Gesang oder Artefakte? Ermüdet es? Passt der Stinger über der Ergebnismusik?** Bei den Cover-Stücken zusätzlich: Klingt es wie dasselbe Lied, nur wuchtiger?

## 8. Offene Punkte, Entscheidungen, Vorschläge

* **`iron_chorus` hat keinen verträglichen Final-Lap-Take** (F-Moll, Dis-Moll, Gis-Dur gegen h-Moll; die Takes-Grenze von 3 ist erreicht). Möglichkeiten: (a) **mehr Takes** (braucht Ihre Freigabe der Überschreitung des Budgets; die Trefferquote je Take liegt bei den Text-Takes rechnerisch um 20 %), (b) eine **`--keyscale`-Option in `gaf`** (Änderung am Repository des Inhabers, G-15; **nur auf Ihre Anweisung**), (c) einen Abschnitt des **eigenen Stücks** als Final-Lap-Stück nehmen (Tonart und Tempo stimmen per Definition; braucht Ihr Hören des Hauptstücks, die Verarbeitung lehnt Ausschnitte sonst ab), (d) der Strecke vorerst keinen Final-Lap-Wechsel geben (heutiges Verhalten, +1 dB).
* **Tonart bei `frostfire_run`:** der Kandidat steht in **C#-Dur** gegen das Hauptstück in **cis-Moll** (parallel: dieselbe Tonika, anderer Modus, heller). Ob das als Steigerung wirkt oder fremd, hören Sie.
* **`new_record`:** Stimmung **+20 Cent** gegen die Ergebnismusik (gemessen an einem kurzen Stück: unsicher); ein Grund zum genauen Hinhören.
* **Nicht Teil dieses Pakets** (Folgepakete, nichts davon getan): `music.json` um die Cues und `final_lap`/`*_sting`-Einträge erweitern; `transition_markers` aus dem Taktgitter ableiten (Marke = Takt des Rennstücks − Taktphase des Kandidaten); Ogg-Export, Normalisierung, Zuschnitt, Blenden und Freigabe (S4-09); Streckendaten-BPM angleichen; die Schleifennähte von `razorline_riot` und `cathedral_of_ash` hören und ggf. beschneiden.
* **Risiken:** Tonart und Tempo sind **geschätzt** (Krumhansl-Profile bei Power-Akkorden mehrdeutig; Korrelationen 0,4–0,9; kurze Stinger unsicherer), der Takt (4/4) ist **angenommen**; Stimmen/Gesang **NOT MEASURED**; die Kandidaten sind Rohdateien (heiß, mit Ausblendung); die ACE-Step-Läufe sind **nicht bitgenau wiederholbar** (der LM-Lauf ist zufällig): die **Dateien** sind das Ergebnis, nicht das Rezept (Hashes im Register).

## 9. Befehle, Tests, Rollback

```bash
.cache/ui-qa/bin/python tools/audio_pipeline/music_measure.py DATEI...                          # Tempo, Tonart, Naht, Ende, Pegel
.cache/ui-qa/bin/python tools/audio_pipeline/music_candidates.py sources                         # die Cover-Quellen (Ausschnitte der eigenen Master)
.cache/ui-qa/bin/python tools/audio_pipeline/gaf_jobs.py plan|run --jobs docs/engineering/audio-sprint-4/music-candidates/gaf-jobs.s4-08.json
.cache/ui-qa/bin/python tools/audio_pipeline/music_candidates.py build|verify|listening          # Register, Prüfung, Hörordner
.cache/ui-qa/bin/python -m unittest tests.test_music_measure tests.test_music_candidates tests.test_gaf_jobs
```

**Rollback:** `docs/engineering/audio-sprint-4/music-candidates/`, `tools/audio_pipeline/{music_measure,music_candidates}.py`, `tests/test_music_{measure,candidates}.py`, das Preset `music-final-lap-cover.json` löschen, `music-final-lap.json` auf v1 und die BPM-Notizen der Presets zurücksetzen, die Cover-Unterstützung in `gaf_jobs.py` (`git revert`), die Zeilen G-13 bis G-15 und das Muster `music_(measure|candidates)` aus `00-scope-and-safety.md` entfernen; im Kandidatenspeicher `candidates/music-*` und `listening/music-1/`. **Kein Spiel-, Asset- oder Konfigurationsstand ist berührt.**
