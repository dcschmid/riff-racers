# Sprint 4 (Audio) — S4-08: Metal-Musik-Kandidaten und Varianten (adaptive Musik)

Stand: 2026-11-23, Branch `feat/sprint4-audio-forge`. **Kandidaten und Messungen, nichts im Spiel.** Es wurde keine Spiel-, Asset- oder Konfigurationsdatei geändert; es liegt keine Audiodatei im Spiel-Repository; **niemand hat die Kandidaten gehört** (der Inhaber hört, siehe §7); Stimmen, Natürlichkeit, Genre-Treffer und Ermüdung sind **NOT MEASURED** (ein Messgerät hört das nicht).

Kennzeichnung: **VERIFIED** = in diesem Paket gemessen oder an Dateien/Code belegt; `NOT MEASURED` / `NOT TESTED` nach den gemeinsamen Regeln.

> **Nachtrag S4-09 (2026-11-23):** der Inhaber hat die sieben Kandidaten gehört („ich finde die alle gut geworden. nehmen wir alle rein …“). Sie sind **im Spiel**: Master, Vorbis und `music.json`-Cues (`approved-assets.csv`, `03-audio-assets.md` §16); angebunden über `tracks.<strecke>.final_lap` (vier Strecken) und `worlds.metal.*_sting`; die Engine startet das Final-Lap-Stück (Smoke-Log). **`iron_chorus` bleibt ohne Final-Lap-Stück** (kein verträglicher Take, weiter offen). Die Spalten `listening`/`approved` im Register `manifest.csv` bleiben `pending`/`false`: **die Freigabe führt `approved-assets.csv`**, nicht dieses Kandidatenregister.

> **Nachtrag S4-28 (2026-11-26):** der Audit des vorhandenen Routings, der Zustandsplan (`music_state.lua`) und seine Routen mit Rückfall auf die alten Pfade stehen in **§10** und im Vertrag `music-state-contract.md`; dieses Dokument bleibt sonst, wie es zu S4-08 war.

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

## 10. S4-28 — Musikzustände und vorhandenes Routing: Audit und Zustandsplan

Stand 2026-11-26. Berührt: das neue Modul `game/core/audio/music_state.lua` (der Zustandsplan), `game/core/audio/music.lua` (der Plan lebt im Koordinator; `RACE` und `FINAL_LAP` nehmen ihre Route über den Plan), `game/core/audio/session.lua` (die Rennsitzung **veröffentlicht** ihre Eingaben), `tools/audio_pipeline/world_mix.py` (Aufnahmemodi `music`, `musicfield`), das neue Werkzeug `music_evidence.py`, Tests, Doku. **Kein** Cue, **keine** Überblendung, **kein** Pegel, **keine** Hook-Reihenfolge, **kein** `game.project`, keine Sprint-1/2/3-Datei und keine Gameplay-Datei geändert. Der Vertrag steht in `music-state-contract.md`.

### 10.1 Kurzfassung

1. **Befund:** das Routing des Soundtracks ist **vollständig und funktioniert** (Menü, Vorschau, Rennen, letzte Runde, Ergebnis, Stinger, Ducks, Pause, Neustart: §10.2), aber es gibt **keinen Zustand im Code**, nur Modi des Koordinators und Hooks: Start, Duell und Sieg sind nirgends benannt. Der Audit fand **zehn Tatsachen**, die die Folgepakete kennen müssen (§10.3), darunter drei, die man dem Code nicht ansieht: nach der Flagge schreitet die Rennsitzung nicht mehr (die Shell pausiert das Rennen), ein Neustart ist ein harter Schnitt, und ein Duell flattert im echten Rennen ohne zusätzliche Entprellung.
2. **Änderung** (kein Klang, kein Pegel, keine Überblendung berührt): `game/core/audio/music_state.lua`, ein **lesender, deterministischer Zustandsplan** mit sieben Zuständen nach Priorität (`PRE_RACE` < `RACE` < `CHASE` < `FINAL_LAP` < `FINISH` < `RESULTS` < `VICTORY`) und zwei Zuständen außerhalb des Rennens (`OUT`, `CHAMPIONSHIP`); alle außer `CHASE` folgen aus eingerasteten Tatsachen; `CHASE` (ein Duell: Groll ab Stufe `rival` **und** unter 120 m entlang der Strecke, beides Maße, die das Spiel schon hat) ist entprellt (2 s halten, 4 s weg, mindestens 6 s, 6 s Pause bis zum nächsten); die Pause friert die Rennzähler ein, **nicht** die Haltezeit der Ergebnisse (1,5 s). Der Plan lebt im Koordinator (`music.plan`), die Rennsitzung veröffentlicht nur. **Routen mit Rückfall auf die alten Pfade** (`music_state.route`): ein nicht registrierter oder nicht ladbarer neuer Cue lässt die laufende Phrase weiterlaufen, nichts startet neu, nichts wird still; `music.lua` nimmt `RACE` und `FINAL_LAP` über die Route (dieselben Entscheidungen wie vorher, auf 600 zufälligen Registern gegen den alten Code verglichen).
3. **State-Machine-Tests** (`tests/music_state.lua`, beide Interpreter, **3718 Prüfungen**): jeder Übergang mit Zeiten, die Rangfolge gleichzeitiger Tatsachen, die Pause (zehn Minuten Pause zählen nicht), das Flattern (ein Duell, das **jedes Bild** an- und ausgeht: in zehn Minuten **kein** CHASE; 20 Zufallsrennen à 15 Minuten: jede Phase ≥ 6 s, jeder Abstand ≥ 14 s; letzte Runde und Flagge, die an- und abgelesen werden: je **ein** Wechsel), Determinismus (zwei Läufe, Zeile für Zeile gleich), Co-op, Wiedergabe, Neustart, das Lesen einer Rennsitzung mit den Schwellen des HUD und von `rivalry`, die Routen mit allen Rückfällen und der Plan **gegen den echten Koordinator auf allen fünf Strecken**; **37 von 37 Mutationen** fallen auf. `tests/music.lua` (der Vertrag des Koordinators) läuft **unverändert** grün.
4. **Ein Rennen mit allen Hauptzuständen** (echte Engine 1.14.1, die Soundtrack-Probe der App, §10.5): **zwölf Karts, sieben Runden, fünf gesetzte Grollpaare**: `PRE_RACE → RACE → CHASE (vier Phasen) → FINAL_LAP → FINISH → RESULTS`, dazu in den Rundenfixtures `VICTORY`; der Plan und der Koordinator stimmen bei jedem Wechsel überein, das Final-Lap-Stück beginnt **2,03 bis 2,04 s** nach dem Moduswechsel, die Ergebnismusik **im Bild** der Flagge, die Haltezeit ist **1,50 s** Wanduhr; Iron Chorus ohne Final-Lap-Stück: dieselbe Phrase läuft weiter, `FINAL_LAP` ist nur ein Zustand. **0 Skriptfehler**, höchstens zwei Musikstimmen (eine nur während der Kreuzblende). Die bestehende Menü-/Neustart-/Pausen-Probe der Baseline (AB-08) besteht dreimal.
5. **Offen:** der Plan **steuert noch nichts** (so gewollt: S4-29 bis S4-31 hängen daran); **nicht gehört**, weil nichts anders klingt; `CHAMPIONSHIP` in der Engine `NOT TESTED` (nur Lua mit dem echten Koordinator); der harte Schnitt beim Neustart ist als Befund F-7 festgehalten, nicht geändert.
6. **Status: PASS** (Abnahmekriterien erfüllt: bestehende Musik und Überblendungen unverändert, die Übergänge deterministisch dokumentiert und getestet; die Lücken stehen in §10.7).

### 10.2 Audit: das vorhandene Routing (VERIFIED, `music.lua`, `music_player.lua`, `music_scene.lua`, `music.json`, die Sender in `game/`)

Der Koordinator (`music.lua`) bekommt alles über **Hooks** (`audio.music_hook`); die Musik läuft auf der **Wanduhr** der Shell (`M.clock`), nicht auf der Rennzeit. Eine Operation, die native Objekte berührt, geht in eine Warteschlange und läuft im nächsten Update der Shell.

| Hook | Sender | Reaktion des Koordinators | Cue, Pegel, Blende |
|---|---|---|---|
| `menu` {Welt, Szene, Schritt} | `app/flow.lua` (jede Szene), Meisterschaft (`ui/championship/*`), Riff Rewind (`main/rewind.lua`) | `play_menu_music`: die Szene wählt den Cue (`music_scene.cue`), **Einstellungs-Szenen erben** den laufenden | `menu_main`, `global_garage`, `global_championship`, `global_podium`, `global_champion`, `global_riff_rewind`; 0,65 / 1 s; fehlt der Szenen-Cue, `menu_music` |
| `world_preview`, `stop_preview` | `ui/common/audio.lua` | Vorschau 20 s nach 0,5 s Verweilen; danach zurück zur Menüstimme | `<strecke>_preview`; 0,65 / 0,8 s |
| `race_start` | `audio/session.lua` (beim Anlegen der Rennsitzung) | `start_race_music(Strecke, **Zwang**)`: **die Rennmusik beginnt mit dem Rennbild**, nicht mit dem Start | `tracks.<id>.continuous` (Schleife, ganze Datei); 0,8 / 0,8 s; mit Zwang wird eine laufende Stimme **sofort gestoppt** (F-7) |
| `race` | `audio/feedback.lua` (Start) | `start_race_music(Strecke)` ohne Zwang: **ändert nichts**, solange dieselbe Rennmusik läuft | – |
| `final_lap` | `audio/feedback.lua` (einmal je Rennen, `shared.final_lap`) | `enter_final_lap`: Modus `final`, Energie +1 dB (nur mit `audio.dynamic_music`), das Final-Lap-Stück **nach 2 s** oder an einer Marke | `tracks.<id>.final_lap`, wenn es registriert und nicht `main` ist; 0,8 / 0,8 s; sonst bleibt die Phrase |
| `results` | `audio/feedback.lua` (**alle** Menschen im Ziel) | `finish_race` → `play_results_music`: Modus `results`, die Stinger-Warteschlange wird frei | `worlds.metal.results_music`; 0,65 / 1,5 s |
| `victory`, `new_record`, `reward_unlock` | `app/results_flow.lua` (Platz 1), `ui/results/cues.lua` | `sting(name)`: **nur im Modus `results`**, einmal je Name, als Überlagerung | `worlds.metal.<name>_sting`; 0,65, die Ergebnismusik −3 dB darunter, der Schwanz bleibt ganz |
| `amplify`, `groove_high`, `solo` | `audio/feedback.lua` | Energie +1 dB (Remix), +0,5 dB (Groove hoch); `solo` nichts | nur mit `audio.dynamic_music`; Glättung 0,4 s |
| `duck` | Intro, Zählung (0,3 s), Start (0,6 s), letzte Runde (0,6 s), Ergebnis (0,8 s), Boxenservice (benannter Grund), Gefahrenwarnung (0,6 s) | −3 dB, Glättung 0,12 s; benannte Gründe überlappen sich | – |
| **Pause** | `app/flow.lua` (Pausenmenü), `app/results_flow.lua` (die Shell pausiert das Rennen, wenn die Ergebnisse feststehen), `main/rewind.lua` | `music.pause(p)`: pausiert **nur** die Modi `race` und `final` (die Ergebnismusik und die Menümusik laufen weiter); die Uhren der Schleifen stehen | – |
| **Neustart** (Pausenmenü: Neustart) | `app/flow.lua` → neue Rennsitzung | `race_start` mit Zwang (siehe oben) | – |

Fünf Strecken, vier mit Final-Lap-Stück (S4-09), Iron Chorus ohne; **`transition_markers` sind überall leer**, die Wartezeit ist also immer die 2 s. Die Cue-Uhren laufen je Cue für sich, **keine Taktsynchronisation** (S4-08 §2).

### 10.3 Befunde (alle VERIFIED: Test oder Engine-Lauf genannt)

| Nr. | Befund | Beleg |
|---|---|---|
| F-1 | **Es gibt keinen Zustand im Code**, nur Modi des Koordinators (`menu`, `preview`, `race`, `final`, `results`) und Hooks. Start, Duell und Sieg sind **nirgends benannt**; wer sie braucht, müsste das Rennen selbst lesen | Code |
| F-2 | **Die Rennmusik beginnt mit dem Rennbild** (`race_start` in `session.new`), nicht mit dem Start; das Intro und die Zählung ducken sie. `GO` ist ohne Wirkung (idempotent) | `tests/music.lua` („GO restarted intro“), Engine: `MUSIC_STATE` PRE_RACE→RACE zeigt beim Start schon `<strecke>_continuous` |
| F-3 | **Die letzte Runde wartet immer 2 s** (keine Marken), dann eine 0,8-s-Kreuzblende **ohne Taktgitter**; bei Iron Chorus gibt es kein Final-Lap-Stück: die Phrase läuft weiter, `FINAL_LAP` ist nur eine Zustandsänderung (und +1 dB) | Engine (§10.5): Lauf Stück 2,0 s nach dem Moduswechsel; Iron Chorus: keine neue Cue-Zeile |
| F-4 | **Die Ergebnismusik beginnt mit der Flagge des letzten Menschen** (Solo: im selben Bild); der Stinger `victory` kommt später aus der Shell (`results_flow.lua`), nicht aus dem Rennen | Engine: Ergebniscue 0,0 s nach dem Moduswechsel |
| F-5 | **Nach der Flagge schreitet die Rennsitzung nicht mehr**: die Shell pausiert das Rennen (Zeitschritt 0), sobald die Ergebnisse feststehen. **Alles, was auf der Zeit der Rennsitzung läuft, bleibt dort stehen.** Das habe ich selbst erlebt: die erste Fassung dieses Plans lebte in der Sitzung und blieb in `FINISH` hängen (Engine-Lauf, `superseded_*`); er lebt jetzt im Koordinator | Engine (zwei Fassungen) |
| F-6 | Das **Pausenmenü** setzt den Zeitschritt der Rennwelt auf 0 **und** ruft `session.pause(true)`: die Sitzung schreitet auch dann nicht; was in der Pause weiterlaufen muss, braucht die Uhr der Shell. Der Koordinator bekommt die Pause über `music.pause` | `app/flow.lua` |
| F-7 | **Ein Neustart ist ein harter Schnitt:** `start_race_music(…, Zwang)` stoppt die laufende Stimme **sofort** und blendet die neue in 0,8 s aus der Stille ein (keine Kreuzblende). Das ist heute so gewollt (ein neues Rennen beginnt bei 0); ob es klickt, entscheidet das Ohr; die Pause/Neustart-Prüfung im Übergang gehört zu S4-29 | `tests/music_state.lua` §9 (festgehalten, wie es ist) |
| F-8 | **Co-op:** die letzte Runde wird mit der **ersten** letzten Runde eines Menschen gemeldet (`shared.final_lap`), die Ergebnisse erst, wenn **alle** Menschen im Ziel sind (`participants.finished`); dazwischen läuft die Rennmusik weiter | Code; Plan: `FINISH` hält, bis der letzte Mensch fertig ist |
| F-9 | **Es gibt kein Duell-Signal für die Musik.** Das Spiel hat aber alles, was nötig ist: den Groll (`ai/rivalry.lua`, Stufe 3 = „Rivale“, HUD-Ruf), und den Abstand entlang der Strecke (`near_gap` 120 m): CHASE ist daraus gelesen, ohne neuen Detektor | §10.4 |
| F-10 | **Das Entprellen des Duells ist nötig, nicht Theorie:** im Engine-Rennen (zwölf Karts, sieben Runden, fünf gesetzte Grollpaare) gab es **sechs** Duellphasen und in einer **2,9 s** zwischen Ende und neuem Beginn; mit nur Verzögerung und Haltezeit hätte der Zustand (und mit ihm der Mix von S4-30) so geflattert. Dazu kam der Abstand `CHASE_REARM` von 6 s | Engine (`superseded_*` und §10.5) |

### 10.4 Änderungen

**`game/core/audio/music_state.lua` (neu).** Der Zustandsplan, **lesend**: er spielt, stoppt, blendet und duckt nichts. Sieben Zustände nach Priorität (`PRE_RACE` < `RACE` < `CHASE` < `FINAL_LAP` < `FINISH` < `RESULTS` < `VICTORY`) und zwei Zustände außerhalb des Rennens (`OUT`, `CHAMPIONSHIP`); alle außer `CHASE` folgen aus **eingerasteten** Tatsachen (Start, letzte Runde, Flagge) und flattern deshalb nicht; `CHASE` hat Entprellung (2 s halten, 4 s weg, mindestens 6 s, 6 s Pause bis zum nächsten); die Pause friert die Rennzähler ein, **nicht** die Haltezeit der Ergebnisse (1,5 s, die Länge der Ergebnisblende). Dazu `read` (liest aus der Sitzung: letzte Runde, Flaggen, Sieger, Duell; schreibt nichts), `context` (Szene → `CHAMPIONSHIP`/`OUT`) und `route` (der Cue eines Zustands und seine **Rückfälle auf die alten Pfade**). Alle Zahlen, Übergänge und die Schnittstelle: `music-state-contract.md`.

**`game/core/audio/music.lua`.** Der Plan **lebt hier** (`M.plan`, `M.situation()`): der Koordinator läuft auf der Wanduhr in der Shell und überlebt die Pause des Rennens; die Rennsitzung veröffentlicht ihre Eingaben je Audioschritt über den Hook `plan`. `start_race_music` und `enter_final_lap` nehmen ihren Cue **über die Route** (dieselben Entscheidungen wie vorher: `continuous` sonst `main`; das Final-Lap-Stück nur, wenn es registriert und nicht `main` ist) und merken eine fehlende Stelle (`M.route_gap`). `M.pause` merkt die Pause für den Plan (der Koordinator pausiert weiter nur `race` und `final`). Ein neues Rennen (`race_start` mit Zwang) ist ein neuer Plan; solange die Rennsitzung noch nichts veröffentlicht hat, wartet der Plan in `PRE_RACE` (kein Flackern über `OUT`).

**`game/core/audio/session.lua`.** Ein Aufruf je Audioschritt, auch in der Pause: `music_state.read(session, eingaben)` und der Hook `plan` (eine wiederverwendete Tabelle, keine neue je Bild).

**Entwicklerzeile** (`racing.audio_state=1`): `MUSIC_STATE <Wanduhr>,<Rennuhr>,<von>,<nach>,<Grund>,<chase>,<Modus>,<Cue>` bei jedem Wechsel. **`world_mix.py capture`** bekommt die Modi `music` (das Rundenfixture der Baseline AB-09: ein Kart, zwei Runden) und `musicfield` (zwölf Karts, die KI fährt den Spieler, sieben Runden, Groll gesetzt mit `--set racing.rivalry_preset=…`); sie beenden den Lauf 10 s nach der Ergebnismusik, weil der eigene End-Marker der Probe (`MUSIC_PROBE_PASS`) den Ergebnisbildschirm braucht, den dieser Build nicht erreicht (`12-performance.md` F-02).

### 10.5 Messungen (VERIFIED, echte Engine 1.14.1)

Drei Läufe der App-eigenen Soundtrack-Probe (`game/app/music_probe.lua`, Aufnahme `world_mix.py capture --mode music|musicfield`, Entwicklerzeile `MUSIC_STATE`; Fixture `tests/fixtures/music_state_engine_1_14_1.json`, erzeugt von `tools/audio_pipeline/music_evidence.py`): die **Rundenfixtures** auf Iron Chorus (kein Final-Lap-Stück: der Rückfall) und Razorline Riot (mit Stück), und das **ganze Feld** auf Razorline Riot (zwölf Karts, die KI fährt den Spieler, sieben Runden, fünf Grollpaare gesetzt mit `racing.rivalry_preset`, damit es Duelle gibt: die KI allein bildet in einem Rennen keinen Groll der Stufe `rival`). Die Läufe liefen neben einer Fremdlast (`llama-server`, in einem Teil die Validierung).

| Lauf | Zustände gesehen | Duellphasen (Länge in s) | Abstände zwischen zwei Duellphasen (s) | Duell bis in die letzte Runde | Haltezeit FINISH → Ergebnis (s, Wanduhr) | Endzustand | Final-Lap-Stück nach dem Moduswechsel (s) | Ergebnismusik nach dem Moduswechsel (s) | Musikstimmen (Spitze) | Skriptfehler |
|---|---|---|---|---|---:|---|---:|---:|---:|---:|
| Razorline Riot, zwölf Karts, 7 Runden, Groll gesetzt | PRE_RACE, RACE, CHASE, FINAL_LAP, FINISH, RESULTS | 4 (63.7, 11.3, 29.9, 280.8) | 23.9, 8.0, 16.9 | nein | 1.505 | RESULTS | 2.04 | 0.00 | 2 | 0 |
| Razorline Riot, Rundenfixture (ein Kart, 2 Runden) | PRE_RACE, RACE, FINAL_LAP, FINISH, VICTORY | 0 (–) | – | nein | 1.503 | VICTORY | 2.03 | 0.00 | 2 | 0 |
| Iron Chorus, Rundenfixture (ein Kart, 2 Runden) | PRE_RACE, RACE, FINAL_LAP, FINISH, VICTORY | 0 (–) | – | nein | 1.671 | VICTORY | kein Cue (Iron Chorus) | 0.00 | 1 | 0 |

**Razorline Riot, zwölf Karts, 7 Runden, Groll gesetzt** (`musicfield_duel_razorline_riot`)

| Rennuhr | Wechsel | Grund | Duell | Modus des Koordinators | Cue in diesem Augenblick |
|---:|---|---|---|---|---|
| 0.0 s | PRE_RACE → RACE | start | nein | race | `razorline_riot_continuous` |
| 2.0 s | RACE → CHASE | duel held | ja | race | `razorline_riot_continuous` |
| 65.7 s | CHASE → RACE | duel gone | nein | race | `razorline_riot_continuous` |
| 89.6 s | RACE → CHASE | duel held | ja | race | `razorline_riot_continuous` |
| 100.9 s | CHASE → RACE | duel gone | nein | race | `razorline_riot_continuous` |
| 108.9 s | RACE → CHASE | duel held | ja | race | `razorline_riot_continuous` |
| 138.8 s | CHASE → RACE | duel gone | nein | race | `razorline_riot_continuous` |
| 155.7 s | RACE → CHASE | duel held | ja | race | `razorline_riot_continuous` |
| 436.5 s | CHASE → RACE | duel gone | nein | race | `razorline_riot_continuous` |
| 450.0 s | RACE → FINAL_LAP | last lap | nein | final | `razorline_riot_continuous` |
| 528.7 s | FINAL_LAP → FINISH | flag | nein | results | `results_main` |
| 530.2 s | FINISH → RESULTS | results | nein | results | `results_main` |

**Razorline Riot, Rundenfixture (ein Kart, 2 Runden)** (`music_razorline_riot`)

| Rennuhr | Wechsel | Grund | Duell | Modus des Koordinators | Cue in diesem Augenblick |
|---:|---|---|---|---|---|
| 0.0 s | PRE_RACE → RACE | start | nein | race | `razorline_riot_continuous` |
| 74.0 s | RACE → FINAL_LAP | last lap | nein | final | `razorline_riot_continuous` |
| 145.9 s | FINAL_LAP → FINISH | flag | nein | results | `results_main` |
| 145.9 s | FINISH → VICTORY | winner | nein | results | `results_main` |

**Iron Chorus, Rundenfixture (ein Kart, 2 Runden)** (`music_iron_chorus`)

| Rennuhr | Wechsel | Grund | Duell | Modus des Koordinators | Cue in diesem Augenblick |
|---:|---|---|---|---|---|
| 0.0 s | PRE_RACE → RACE | start | nein | race | `iron_chorus_continuous` |
| 69.2 s | RACE → FINAL_LAP | last lap | nein | final | `iron_chorus_continuous` |
| 138.1 s | FINAL_LAP → FINISH | flag | nein | results | `results_main` |
| 138.1 s | FINISH → VICTORY | winner | nein | results | `results_main` |

**Was die Läufe belegen**

* **Alle Hauptzustände in einem Rennen.** Das Feldrennen durchläuft `PRE_RACE → RACE → CHASE → FINAL_LAP → FINISH → RESULTS` (der Mensch wurde nicht Erster); die Rundenfixtures enden in `VICTORY` (Erster). `OUT` und `CHAMPIONSHIP` sind Zustände außerhalb des Rennens (Lua mit dem echten Koordinator, §10.6); **ein Flackern über `OUT` am Rennstart** (eine frühe Fassung hatte es: der Plan sah ein Bild lang kein Rennen) gibt es nicht mehr, in keinem Lauf.
* **Das Duell ist entprellt, und die Entprellung war nötig.** Im Feldrennen vier Duellphasen von 63,7, 11,3, 29,9 und 280,8 s Länge, der Abstand zwischen zwei Phasen mindestens **8,0 s** (`CHASE_REARM` 6 s + `CHASE_IN` 2 s). **Die erste Fassung ohne `CHASE_REARM` hatte in demselben Rennen sechs Phasen und eine Lücke von 2,9 s** (Lauf `superseded_*`, nicht im Repository): ein Zustand, der so flattert, würde den Mix von S4-30 pumpen lassen. Die erste Duellphase beginnt **2,0 s** nach dem Start (`CHASE_IN`).
* **Das Duell in der letzten Runde** (die Überlagerung bei `FINAL_LAP`) kam im endgültigen Lauf nicht vor (die letzte Phase endete 13,5 s vor der letzten Runde); im ersten Lauf (`superseded_*`) begann die letzte Runde **während** eines Duells (`CHASE → FINAL_LAP`, Duell weiter wahr): der Zustand ist `FINAL_LAP`, das Duell bleibt bekannt (Lua-Test §1).
* **Plan und Koordinator stimmen bei jedem Wechsel überein** (die Spalte „Modus des Koordinators“; der Plan wechselt im selben Bild wie der Hook, die Schritte laufen in einem Update): `PRE_RACE`, `RACE`, `CHASE` im Modus `race`; `FINAL_LAP` im Modus `final`; `FINISH` bis `VICTORY` im Modus `results`.
* **Die Musik hat sich nicht geändert:** die Cue-Folge ist `none → <strecke>_continuous → <strecke>_final_lap → results_main` (Iron Chorus ohne die dritte), der Beginn des Stücks der letzten Runde **2,03 bis 2,04 s** nach dem Moduswechsel (die Wartezeit von 2 s; keine Marken), die Ergebnismusik im Bild der Flagge. Eine Stimme, während der Kreuzblende zwei (`peak_music` 2).
* **Das Ende der Ergebnisse: die Haltezeit läuft auf der Uhr des Koordinators.** Von der Flagge bis `RESULTS` / `VICTORY` **1,503 bis 1,671 s** Wanduhr (Soll 1,5 s; die Streuung ist ein Update der Shell unter Last), **obwohl die Shell das Rennen in der Zwischenzeit pausiert**: in den ersten Läufen, in denen die Rennsitzung den Plan führte, blieb er in `FINISH` stehen (Befund F-5).
* **Bestehende Menü-, Neustart- und Pausenwege** (Baseline AB-08, die App-Probe `music_menu_probe`: Streckenwahl, Vorschau, Übergang ins Rennen, Neustart der Musik, Pause und Fortsetzen): **dreimal `MUSIC_MENU_PASS`**, 0 Skriptfehler, alle Prüfungen des Laufs wahr; der Lauf wird von der Baseline-Regel **abgelehnt**, weil die Maschine nicht ruhig war (`quiet_start`, `other_cpu_low`: ein fremder `llama-server`), und der Koordinator-Schritt (`update_mean_ms` der Probe) liegt mit 0,033 bis 0,037 ms über dem der ruhigen Baseline (0,011 bis 0,015 ms): **nicht auf den Plan zurückzuführen** gemessen (Mikromessung unten), aber **nicht A/B belegt**: `NOT MEASURED`.
* **Kosten (Mikromessung, LuaJIT):** `music_state.step` **0,026 µs** je Aufruf, `music_state.read` (zwölf Karts, zwei Grollzeilen, die Rennsitzung) **0,271 µs** je Audioschritt. Bildzeit und GPU: `NOT MEASURED`.
* **Nicht in der Engine:** `CHAMPIONSHIP` (die Szenen der Meisterschaft: Lua mit dem echten Koordinator, §10.6), Co-op, die Riff-Rewind-Wiedergabe, Pause und Neustart **mitten im Übergang zur letzten Runde** (das ist S4-29).

### 10.6 Tests (VERIFIED)

| Prüfung | Befehl | Ergebnis |
|---|---|---|
| Zustandsplan, Routen, Koordinator auf fünf Strecken (`tests/music_state.lua`) | `python3 tools/validation/run_lua.py tests/music_state.lua` (LuaJIT und Lua 5.4: `tests/test_music_state.py`) | **PASS, 3718 Prüfungen** |
| Mutationen von `music_state.lua` und `music.lua` | 37 Änderungen (Verzögerungen, Haltezeit, Pause, Einrasten, Rangfolge, Schwellen und Richtungen des Duells, Routen, Wanduhr, Hänger-Grenze, Pausenmerker, kein Flackern über `OUT` …) mit je einem Lauf der Suite (Arbeitsskript, nicht im Repository) | **37 von 37 fallen auf** (vier überlebten zuerst: das Zurücksetzen der Abwesenheit des Duells, die Hänger-Grenze und die beiden Pausenmerker des Koordinators; jetzt direkt getestet) |
| Vertrag des Koordinators (`tests/music.lua`, `tests/rewind_music.lua`) | `python -m unittest tests.test_music` | **PASS, unverändert** (11 Tests) |
| Engine-Fixture und Registerprüfung | `python -m unittest tests.test_music_state` | **PASS, 13 Tests** |
| Matrixprüfung | `gap_matrix.py check` | **PASS** (GM-MUS-01, -03, -04 um den Zustandsplan ergänzt) |
| Build | `./tools/defold build` | **PASS** (5 min 14 s, mit dem endgültigen Code) |
| Engine, ein Rennen mit allen Hauptzuständen, drei Läufe | `world_mix.py capture --mode music|musicfield` (§10.8) | **PASS** (§10.5) |
| Engine, Menü/Neustart/Pause (AB-08) | `baseline.py run --only AB-08 --ungated` | `MUSIC_MENU_PASS` **3 von 3**, von der Baseline-Regel wegen Fremdlast abgelehnt (§10.5) |
| Vollvalidierung | `./tools/validate` | **PASS** (2026-11-26, mit dem endgültigen Code: Validierung der Strecken, Lizenzen, Quell-Hashes, 506 Lua-Dateien, Weltkonfiguration und Spielablauf; Lua-Suite 141 Module; 1047 Python-Tests in 100 Dateien OK; 739 s Wanduhr, nebenher lief eine Engine-Aufnahme) |
| Freeze-Beweis | die drei Befehle aus `00-scope-and-safety.md` §5 (Ausdruck um die neuen Dateien erweitert) | nur die bekannten Ausnahmen (S4-E1 bis S4-E6, A-13); Gameplay-Zeile: `game.project` und `game/core/rewind/audio.lua` (S4-E4), nichts Neues |

### 10.7 Risiken, Nicht-Gemessenes, Freigaben

* **Der Plan steuert nichts.** Das ist die Grenze dieses Pakets: die Musik klingt in jedem Zustand wie vor S4-28; ob die letzte Runde stärker (S4-29), das Duell dramatischer (S4-30) und das Ende hochwertiger (S4-31) klingt, hängt an den Folgepaketen, die jetzt `music.plan` lesen.
* **Die Duell-Schwellen sind Daten des Spiels, die Entprellung sind meine Zahlen** (2 s, 4 s, 6 s, 6 s): die Wirkung im echten Rennen ist gemessen (vier Phasen, Abstand ≥ 8 s), **ob das hörbar ruhig genug ist**, entscheidet erst S4-30 mit dem Mix. Ein Rennen ohne gesetzten Groll bildet in dieser Probe **kein** Duell (KI allein, 529 s: keine Phase): in der Praxis entsteht CHASE also erst mit Rempeleien, die einen Groll der Stufe `rival` aufbauen; das ist das Duell-Signal, das das Spiel hat (`HUD`: derselbe Schwellwert), kein neues.
* **Die Zeit des Plans ist die Wanduhr des Koordinators** (ein Update zählt höchstens 0,25 s): im Zeitlupe-/Rewind-Betrieb zählt die Entprellung Wandsekunden; die Pause friert nur die Rennzähler ein. Bei Last streuen die 1,5 s der Haltezeit um ein Update (1,503 bis 1,671 s gemessen).
* **Die Eingaben stammen aus der Rennsitzung** und kommen nur, solange sie schreitet (nicht in der Pause des Spielermenüs mit Zeitschritt 0, nicht nach der Flagge): was der Plan dort braucht, lässt sich daraus nicht neu ableiten; deshalb hält er die letzten Tatsachen eingerastet und zählt nur die Haltezeit weiter. **Ein neuer Zustand, der in einer Pause entstehen soll, braucht eine andere Quelle** (Vertrag §6).
* **Der harte Schnitt beim Neustart (F-7)** ist festgehalten, nicht geändert; ob er klickt, ist `NOT MEASURED` (S4-29: „keine Clicks, keine harten Neustarts“).
* **`CHAMPIONSHIP`, Co-op, Riff-Rewind-Wiedergabe** in der Engine `NOT TESTED` (Lua mit dem echten Koordinator belegt Zustand und Route; die Szenen der Meisterschaft stehen unverändert in `music_scene.lua`).
* **Die Mikromessung der Kosten** (0,026 µs / 0,271 µs) ist eine Obergrenze der Rechnung, nicht die Bildzeit; der A/B der Probe unter ruhiger Last fehlt (die Maschine war nie ruhig, `NOT MEASURED`).
* **Freigaben:** keine nötig. `game.project`, App-Manifeste, Sprint-1/2/3-Dateien und Gameplay-Code sind unberührt; kein neuer Klang, keine neue Komponente. Die Anbindung in `music.lua` und `session.lua` liegt in S4-Pfaden (`game/core/audio/**`).

### 10.8 Befehle und Rollback

```bash
.cache/ui-qa/bin/python tools/validation/run_lua.py tests/music_state.lua          # der Plan, die Routen, der Koordinator, fünf Strecken
.cache/ui-qa/bin/python tools/validation/run_lua.py tests/music.lua                # der Vertrag des Koordinators (unverändert)
.cache/ui-qa/bin/python -m unittest tests.test_music_state tests.test_music
./tools/defold build
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py capture --track iron_chorus --mode music --out build/s428/music_iron_chorus
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py capture --track razorline_riot --mode music --out build/s428/music_razorline_riot
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py capture --track razorline_riot --mode musicfield --out build/s428/musicfield_duel_razorline_riot \
    --set racing.rivalry_preset=mika_blaze:jax_monroe:60,mika_blaze:tex_rivers:60,mika_blaze:kira_pulse:60,mika_blaze:zoe_volt:60,mika_blaze:nia_solara:60
.cache/ui-qa/bin/python tools/audio_pipeline/music_evidence.py fixture --run music_iron_chorus=build/s428/music_iron_chorus ... --out tests/fixtures/music_state_engine_1_14_1.json
```

Die Aufnahmen brauchen einen **entsperrten** Bildschirm (`capture` verweigert sonst mit `BLOCKED`). **Rollback:** den Commit zurücknehmen; nur der Code: `git checkout <Basis> -- game/core/audio/music.lua game/core/audio/session.lua` und `game/core/audio/music_state.lua` löschen (der Koordinator trifft seine Entscheidungen dann wieder selbst, wie vor S4-28; `tests/music_state.lua` und `tests/test_music_state.py` entfallen mit).
