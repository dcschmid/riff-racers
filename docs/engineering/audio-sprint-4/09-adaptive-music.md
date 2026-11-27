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

## 11. S4-29 — Letzte Runde: musikalische Intensität ohne hörbaren Bruch

Stand 2026-11-26, nachgebessert am selben Tag (§11.9). Berührt: `game/core/audio/music.lua` (der Wechsel zur letzten Runde, das Verlassen des Stücks und der Weg zurück), `music_player.lua` (Einstieg in die Datei, Überblendung mit gleicher Leistung, der Neustart als Ausblendung), `service.lua` (`start_time`), `session.lua` (ein Entwicklerschalter), die **Daten** `game/content/audio/music.json` (je Strecke `transition_markers`, `final_lap_entry`, `final_lap_trim_db`, `final_lap_leave`, `final_lap_return`), `tools/audio_pipeline/{final_lap_plan,final_lap_evidence,kweight,music}.py`, Tests, Doku. **Keine** Audiodatei ersetzt oder geschnitten, **kein** neuer Cue, **kein** Wechsel der Musikzuordnung, **kein** `game.project`, keine Gameplay-Datei. Der Zustandsplan aus S4-28 (`music.plan`) ist unverändert; dieses Paket ändert, **wie** der Koordinator in `FINAL_LAP` die Musik wechselt und das Stück wieder verlässt.

### 11.1 Kurzfassung

**Status: PARTIAL.** Der Wechsel zur letzten Runde ist auf **allen fünf** Strecken messbar besser, ohne harten Bruch und ohne harten Neustart, und die letzte Runde ist am Wechsel auf allen fünf Strecken **stärker** (Engine, K-gewichtet, alt → neu: Iron +1,4 → +0,7 dB, Razorline +1,9 → +2,9 dB, Cathedral −2,0 → +1,6 dB, Thunderforge −4,0 → +1,6 dB, Frostfire −8,9 → +3,1 dB; bei Iron Chorus lag die alte Regel an dem einen Ort der Aufnahme besser, die Simulation über 40 Orte nicht). **Neu seit Runde 4/5 (auf Ihre Anweisung „ja mach das bitte“):** Iron Chorus hat ein Final-Lap-Stück (`t9`, GAF) und Thunderforge ein zweites (`t18`, GAF, als Ganzes +2,3 LU über dem Rennstück statt +0,4); beide sind **provisorisch eingebaut, bevor Sie sie gehört haben** (`review_status: provisional`, nirgends als Freigabe geführt, das gehörte Thunderforge-Stück bleibt als Rückfall im Build). **Daher bleibt der Status PARTIAL:** nichts davon ist gehört, und CHAMPIONSHIP, Koop und die Rewind-Wiedergabe sind nicht in der Engine geprüft.

* Der Wechsel geschieht auf einer **Marke** des Takt- oder Schlagrasters des Rennstücks, nach 1,3 bis 3,3 s (alle Läufe), mit **bereiter Bank**, in **gleicher Leistung**; das Stück beginnt an dem **Takt, an dem es mit voller Stärke einsetzt** (Cathedral 12,6 s, Frostfire 7,5 s, Iron Chorus 0,0 s, Thunderforge 8,0 s, Razorline 14,4 s; gewählt nach dem **simulierten** Tief und dem lokalen Schritt), mit einem **Trim**, der den Schritt am Wechsel auf 1,5 dB bringt, und wird **verlassen**, wo seine Datei auszuklingen beginnt (`final_lap_leave`), zurück zu einem lauten Takt des Rennstücks, nicht zu dessen Anfang.
* Alle Pegel sind jetzt **K-gewichtet** (BS.1770) statt ungewichtetem RMS: das ändert die Zahlen der ersten Fassung (Cathedral alt: +3,8 → −2,0 dB).
* Der Neustart schneidet die laufende Stimme nicht mehr ab (Ausblendung 0,2 s); Pause und Fortsetzen in Wartezeit und Blende ohne Schritt über die Musik hinaus.
* Das **Taktraster** wird nur noch beansprucht, wo drei unabhängige Merkmale es tragen (Frostfire 3 von 3, Iron Chorus 2 von 3 mit Vorsprung 1,32 und Konsistenz 1,00, Cathedral und Razorline an der Schwelle, Thunderforge nicht: dort sind die Marken Schläge).

### 11.2 Ausgangslage: was freigegeben und verträglich ist (VERIFIED, `final_lap_plan.py plan`, an den ausgelieferten Dateien)

Freigegeben sind vier Final-Lap-Stücke (S4-09, vom Inhaber gehört); `iron_chorus` hat keines. Gemessen sind die **ausgelieferten** Ogg-Dateien (`plan.json`, mit den Hashes der Dateien):

| Strecke | Tempo Rennstück / Stück | Tonart (Beziehung) | LUFS Rennstück → Stück (Schritt) | Bass 20–200 Hz / Höhen > 2 kHz (dB, Stück gegen Rennstück) | Länge des Stücks / letzte Runde |
|---|---|---|---|---|---|
| Iron Chorus | 110,0 / 113,0 BPM (same pulse, +2,7 %) | B minor → B minor (same) | −18,0 → −16,0 (**+2,0**) | −1,6 / +0,5 | 89,8 s / 76,1 s |
| Razorline Riot | 100,0 / 100,0 BPM (same pulse, +0,0 %) | B minor → F# minor (close) | −19,0 → −16,6 (**+2,4**) | +0,5 / −1,7 | 90,0 s / 79,0 s |
| Cathedral Circuit | 95,0 / 95,1 BPM (same pulse, +0,1 %) | F minor → C# major (close) | −18,1 → −16,0 (**+2,1**) | +0,9 / −4,7 | 90,0 s / 99,5 s |
| Thunderforge | 60,0 / 60,0 BPM (same pulse, +0,0 %) | A minor → A minor (same) | −18,0 → −16,0 (**+2,0**) | −1,2 / −3,6 | 89,6 s / 100,5 s |
| Frostfire Run | 79,0 / 160,0 BPM (double time, +1,3 %) | C# minor → C# major (parallel) | −19,1 → −16,0 (**+3,1**) | −0,2 / −8,5 | 59,6 s / 103,7 s |

Lesart: **Tempo** und **Tonart** sind verträglich (S4-08), wie gemessen; was **nicht** verträglich war, ist der **Pegel am Wechsel** (+2,1 bis +3,1 LU in drei Paaren, **−1,8 LU** bei Thunderforge) und der **Anfang** der Stücke (§11.3). Die Rundenzeit kommt aus den Engine-Läufen von S4-27 (die letzte Runde von der Kante bis zur Flagge).

### 11.3 Befunde (alle VERIFIED: Messung oder Test genannt)

| Nr. | Befund | Beleg |
|---|---|---|
| F-11 | **Das Final-Lap-Stück von Frostfire beginnt mit einem Becken und dünner Musik**: der Wechsel von 0 s an war ein **Loch von 11,1 dB** (Bass −9,9 dB), in dem die Musik der letzten Runde leiser war als die davor | Simulation „alt“; Engine `old_frostfire_run`: −8,9 dB, Bass −8,7 dB |
| F-12 | **Das Final-Lap-Stück von Thunderforge ist leiser und im Bass schwächer als sein Rennstück**: −19,8 gegen −18,0 LUFS (das Stück, das der Inhaber gehört hat: S4-08 `t3`, ein Cover), Bass −6,2 dB, Höhen −6,2 dB. Der Trim kann es wegen der Spitze (−2,5 dBTP) nur auf +0,4 LU heben: **als Ganzes nicht stärker** (das war der Grund für §11.10) | `plan.json` (`step_lufs_now`, `trim_db`) |
| F-13 | **Der Pegelsprung am Wechsel war nicht gewollt**: Iron +2,0, Razorline +2,4, Cathedral +2,1, Frostfire +3,1 LU bei gleichem Pegelfaktor 0,8; er sollte „stärker“ sein, nicht ein Satz | `plan.json` |
| F-14 | **Der Ort des Wechsels war beliebig**: in der ruhigen Einleitung der Kathedrale wurde der Wechsel ein Sprung von bis **+10,3 dB** (Bass **+24,9 dB**), bei Razorline bis +5,4 dB | Simulation „alt“ (40 Orte je Strecke) |
| F-15 | **Die Überblendung aus Kosinus-Amplituden lässt zwei unabhängige Aufnahmen einbrechen** (in der Mitte fällt die Summe der Leistungen theoretisch um 3 dB): gemessen hebt die Blende gleicher Leistung das Tief um **2,0 dB (Cathedral)** und **2,1 dB (Thunderforge)**; bei Razorline und Frostfire ändert sie nichts (dort ist das Tief die Musik: das Stück öffnet leise) | Simulation „alt“ gegen „+ gleiche Leistung“ |
| F-16 | **Das Final-Lap-Stück ist auf drei von vier Strecken kürzer als die letzte Runde**, und danach lief das Rennstück **von seinem Anfang** (`play(main)`): ein harter Neustart des Songs mitten in der letzten Runde (Längen in §11.2) | Rundenzeiten aus `crowd_engine_1_14_1.json`; Engine: Cue-Folge `…_final_lap` → `…_main` |
| F-17 | **Der Neustart** (Pausenmenü: Neustart; `race_start` mit Zwang) schnitt die laufende Stimme **sofort** ab (F-7 aus §10) | Engine `final_restart_steady_old`: −44,4 dB nach 0,1 s |
| F-18 | **Das Taktraster der Rennstücke war eine Schätzung aus einem Merkmal** (der Anschlag der Onsets, Vertrauen 0,2 bis 0,6): gesichert war ein Schlag, kein Takt. Drei Merkmale (Anschlag, Bass-Anschlag, Harmoniewechsel) **widersprechen sich bei Thunderforge** (kein Merkmal teilt die Phase der Summe), bei Razorline und Cathedral trägt nur eines | `plan.json` (`beat.bar_phase`) |
| F-19 | **Die Dateien fallen an ihrem Ende ab** (Pegel der letzten 14 s: Thunderforge −31 → −47 dB, Razorline −21 → −43 dB, Cathedral −17 → −25 dB, Frostfire in den letzten 3 s; ungewichtet): der Weg zurück, zwei Sekunden vor dem Dateiende, kam bei Thunderforge aus fast Stille (−49 dB) und endete bei **+23,9 dB** am Rennstück | Engine, erste Fassung (`MUSIC_FINAL_BACK`); jetzt behoben, §11.5 |
| F-20 | **Der ungewichtete RMS der ersten Fassung hat Vorzeichen verdreht**: die alte Regel bei Cathedral war +3,8 dB (RMS), K-gewichtet **−2,0 dB**; Frostfire −7,6 → −8,9; Razorline +1,6 → +1,9; Thunderforge −3,1 → −4,0 | dieselben Aufnahmen, mit `kweight.py` neu gemessen |

### 11.4 Änderungen

**Daten** (`music.json`, aus `final_lap_plan.py plan --write`; `tests/test_final_lap.py` prüft, dass sie das sind, was der Plan aus den ausgelieferten Dateien ableitet):

| Strecke | `final_lap_entry` | `final_lap_trim_db` | `final_lap_leave` | `final_lap_return` | Marken (Zahl; Raster; erste fünf) | Takt-Raster (Spanne / Konsistenz / Merkmale einig) |
|---|---:|---:|---:|---:|---|---|
| Iron Chorus | 0,0 s | +0,8 dB | 81,8 s | 44,7 s | 63 von 65 (Takte; 3,2, 5,4, 7,6, 9,8, 12,0 …) | 1,32 / 1,00 / 2 von 3: **Takt beansprucht** |
| Razorline Riot | 14,4 s | −1,3 dB | 83,5 s | 25,4 s | 69 von 70 (Takte; 20,6, 23,0, 25,4, 27,9, 30,2 …) | 0,52 / 0,50 / 1 von 3: **Takt beansprucht** |
| Cathedral Circuit | 12,6 s | −1,3 dB | 85,0 s | 72,9 s | 56 von 65 (Takte; 44,8, 49,9, 54,9, 57,5, 60,0 …) | 0,45 / 0,50 / 1 von 3: **Takt beansprucht** |
| Thunderforge | 8,0 s | +0,3 dB | 82,6 s | 68,0 s | 155 von 159 (Schläge; 14,0, 15,0, 16,0, 17,0, 18,0 …) | 0,05 / 0,25 / 0 von 3: **Takt NICHT beansprucht** |
| Frostfire Run | 7,5 s | −0,7 dB | 57,1 s | 51,2 s | 44 von 46 (Takte; 5,6, 8,6, 11,7, 14,7, 17,8 …) | 0,99 / 0,75 / 3 von 3: **Takt beansprucht** |

* **`transition_markers`:** die Zeiten im Rennstück, an denen gewechselt werden darf: Takte des Rennstücks, **wo drei Merkmale das Raster tragen** (Zählzeit 1: Anschlag, Bass-Anschlag und Harmoniewechsel, Summe ihrer z-Werte mit 0,4 Vorsprung und 4 von 8 Teilen des Stücks einig), sonst jeder **Schlag**; davon die, an denen das Rennstück zum Einstieg passt (in den 2 s danach höchstens 1 dB lauter, in den 2 s davor höchstens 5 dB leiser als der Einstieg nach dem Trim), **und** deren simulierter Wechsel (Blende, Einstieg und Trim des Koordinators) höchstens 2 dB einbricht und nicht unter −1 dB abfällt (mindestens 8 bleiben).
* **`final_lap_entry`:** der Takt des Stücks, an dem es betreten wird: unter den **dichten** Takten der ersten 20 s (85 % der 100-ms-Rahmen der folgenden 8 s innerhalb von 9 dB des Medians) der erste, an dem der simulierte Wechsel im Median höchstens 1 dB einbricht **und** der Trim, der den lokalen Schritt auf 1,5 dB bringt, höchstens 1,5 dB von dem abweicht, den der integrierte Pegel verlangt (ein leise öffnendes Stück würde sonst einen zu lauten Trim brauchen, ein hart öffnendes einen zu leisen). Die Datei bleibt, wie sie ist; nur der Einstieg ändert sich (`start_time` der Engine, §11.5: belegt).
* **`final_lap_trim_db`:** der Pegel des Stücks, der den Schritt **am Wechsel** (Median der simulierten Sprünge am Einstieg) auf 1,5 dB bringt, nie so laut, dass die Spitze (nach dem Trim und +1 dB Energieanhebung) −1 dBTP überschreitet.
* **`final_lap_leave`:** die Sekunde der Datei, bei der das Stück verlassen wird, wenn es vor der Runde endet: die **späteste**, an der das Rennstück an seinem Rückweg höchstens 3 dB lauter ist als die letzten 2 s des Stücks davor (mit Trim); frühestens 20 s nach dem Einstieg, spätestens 2 s vor dem Dateiende (das war die alte Regel).
* **`final_lap_return`:** der erste Takt des Rennstücks ab 15 s, ab dem es 20 s lang so laut ist wie sein Median: dorthin geht es zurück.

**Code** (`music.lua`, `music_player.lua`, `service.lua`):

* **Der Wechsel** (`enter_final_lap`): der Koordinator lädt zuerst die Bank des Stücks (`player.reserve` auf dem Cue), wartet **mindestens 1,0 s** (`FINAL_MIN_WAIT`), schaltet auf der **ersten Marke** um, an der die Bank **bereit** ist, und spätestens nach **6,0 s** (`FINAL_MAX_WAIT`, ohne Marke wie die alte Regel, nur später; ein Warten auf die Bank hat eine zweite Grenze von 2 s). Die Marken laufen auf der Schleifenuhr des Rennstücks (die Kreuzung eines Updates wird mit dem Umbruch der Schleife gelesen).
* **Die Überblendung** des Wechsels und des Rückwegs ist **gleicher Leistung** (`fade.law="power"`); alle anderen Überblendungen bleiben die komplementären Kosinus-Amplituden von vorher.
* **Der Einstieg:** das Stück beginnt bei `final_lap_entry` (`start_time` der Engine) mit dem Pegelfaktor `0,8 × 10^(trim/20)`; seine Uhr (`current.time`) beginnt dort.
* **Der Weg zurück:** das Stück wird bei `min(Dateiende − 2 s, final_lap_leave)` verlassen (nur das Final-Lap-Stück, nur in der neuen Regel); in einer Überblendung gleicher Leistung von 1 s **zu `final_lap_return`** des Rennstücks, nicht zu seinem Anfang.
* **Der Neustart:** eine laufende Stimme **desselben Klangs** wird nicht mehr abgeschnitten: sie blendet über `RETIRE` (0,2 s) aus, **dann** beginnt die neue und blendet in 0,8 s ein (Pause: die Zeit der Ausblendung steht).
* **Entwicklerschalter** (nur Debug-Builds, im Release inert): `racing.music_final=old` stellt in **demselben Build** die Regel von S4-09 her (feste 2 s, Kosinus-Amplituden, Stück von 0 mit Pegelfaktor 0,8, Rückweg zum Anfang, harter Neustart, `final_lap_leave` ungenutzt) für Vorher/Nachher-Aufnahmen; `racing.audio_music_only=1` stummt alles außer der Musik; `racing.music_script="p30:restart,s0.3:pause,s2.3:resume"` löst Neustart, Pause und Fortsetzen aus (`p` = nach dem Rennstart, ohne Buchstaben = nach dem Beginn von `FINAL_LAP`, `s` = nach dem Start des Stücks). Entwicklerzeilen: `MUSIC_FINAL`, `MUSIC_FINAL_STARTED`, `MUSIC_FINAL_BACK`, `MUSIC_SCRIPT`.

**Werkzeuge:** `kweight.py` (K-Gewichtung nach BS.1770: Hochregal + Hochpass, Leistung je Probe, LUFS ungeprüft/ungegatet), `final_lap_plan.py` (`plan [--write]`: messen und ableiten; `simulate`: der Wechsel an 40 Orten in vier Schritten; `check`: die Daten in `music.json` sind die des gespeicherten Plans, Hashes), `final_lap_evidence.py` (die Aufnahme der Engine: Pegel vor und nach dem Wechsel in LUFS, das Tief in der Blende, der Bass, **wo in der Datei das Stück spielt** (Korrelation an der erwarteten Sekunde neben der besten irgendwo, weil Schleifenmusik sich wiederholt), der Neustart, der Weg zurück bis zur Flagge).

### 11.5 Messungen (VERIFIED, echte Engine 1.14.1, nur Musik: `racing.audio_music_only=1`, OpenAL-Soft-Wave-Aufnahme, ein ganzes Rennen mit zwölf Karts je Strecke; Pegel K-gewichtet)

**Simulation** (`final_lap_plan.py simulate`: 40 Orte der Schleife je Strecke, der Wechsel auf den ausgelieferten Dateien gerendert, Fenster von 400 ms; in vier Schritten von der alten zur neuen Regel, damit jede Änderung ihren Anteil hat):

| Strecke | Regel | Sprung (Median / schlimmster) | Tief in der Blende (Median / schlimmster) | Bass-Sprung (Median / schlimmster) | Orte |
|---|---|---|---|---|---:|
| Iron Chorus | alt (2 s, Amplituden, Anfang, 0 dB) | +0,8 / +2,2 | 1,3 / 3,9 | −1,8 / −3,8 | 40 |
| Iron Chorus | + gleiche Leistung | +0,8 / +2,2 | 0,2 / 3,0 | −1,8 / −3,8 | 40 |
| Iron Chorus | + Einstieg + Trim | +1,6 / +3,0 | −0,3 / 2,9 | −1,0 / −3,0 | 40 |
| Iron Chorus | + Marken (neu) | +1,5 / +3,4 | −0,3 / 0,6 | −0,8 / −3,0 | 40 |
| Razorline Riot | alt (2 s, Amplituden, Anfang, 0 dB) | +1,0 / +5,4 | 2,3 / 3,3 | +2,4 / +6,8 | 40 |
| Razorline Riot | + gleiche Leistung | +1,0 / +5,4 | 2,3 / 3,3 | +2,4 / +6,8 | 40 |
| Razorline Riot | + Einstieg + Trim | +1,4 / +5,9 | 0,3 / 1,5 | +0,6 / +5,0 | 40 |
| Razorline Riot | + Marken (neu) | +1,5 / +2,8 | 0,2 / 1,7 | +0,7 / +1,8 | 40 |
| Cathedral Circuit | alt (2 s, Amplituden, Anfang, 0 dB) | −2,2 / +10,3 | 1,7 / 3,0 | +4,5 / +24,9 | 40 |
| Cathedral Circuit | + gleiche Leistung | −2,2 / +10,3 | −0,3 / 0,8 | +4,5 / +24,9 | 40 |
| Cathedral Circuit | + Einstieg + Trim | +1,2 / +13,7 | −0,3 / 2,1 | +4,2 / +24,7 | 40 |
| Cathedral Circuit | + Marken (neu) | +1,6 / +3,8 | −0,5 / 0,8 | +4,2 / +8,7 | 40 |
| Thunderforge | alt (2 s, Amplituden, Anfang, 0 dB) | −3,9 / −5,7 | 1,9 / 3,7 | −9,9 / −11,5 | 40 |
| Thunderforge | + gleiche Leistung | −3,9 / −5,7 | −0,2 / 1,7 | −9,9 / −11,5 | 40 |
| Thunderforge | + Einstieg + Trim | +1,6 / +5,2 | 0,3 / 1,5 | −1,4 / +7,1 | 40 |
| Thunderforge | + Marken (neu) | +1,4 / +3,1 | −0,1 / 0,7 | −1,2 / −3,1 | 40 |
| Frostfire Run | alt (2 s, Amplituden, Anfang, 0 dB) | −11,1 / −11,7 | −6,1 / −6,1 | −9,9 / −10,6 | 40 |
| Frostfire Run | + gleiche Leistung | −11,1 / −11,7 | −6,1 / −6,1 | −9,9 / −10,6 | 40 |
| Frostfire Run | + Einstieg + Trim | +1,7 / +1,8 | −0,3 / 0,9 | +3,1 / +4,6 | 40 |
| Frostfire Run | + Marken (neu) | +1,6 / +1,9 | −0,2 / 0,6 | +2,9 / +3,9 | 40 |

**Engine, fünf Strecken × das Ereignis der letzten Runde, alte gegen neue Regel im selben Build** (`racing.music_final=old`): die Wartezeit läuft vom Hook (die letzte Runde beginnt) bis zum Wechsel der Stimmen; „Sprung“ = Pegel der 2 s nach dem Wechsel minus der 2 s davor (LUFS); „Tief“ = der leiseste 400-ms-Rahmen der Blende gegen den leiseren der beiden Enden; Bass 20–200 Hz; „spielt ab“ = die Dateisekunde, in der das Stück laut Korrelation der Hüllkurven mit der Datei spielt (8 s, an der erwarteten Stelle gemessen):

| Strecke | Regel | Wartezeit Hook → Wechsel (s) | Marke (Songuhr) / Abstand (ms) | Bank bereit | Pegel vor → nach (LUFS) | Sprung | Tief in der Blende | Bass-Sprung | spielt ab Dateisekunde (Hüllkurven-Korrelation) | Stimmen | Fehler |
|---|---|---:|---|---|---|---:|---:|---:|---|---:|---:|
| Iron Chorus | alt | 2,00 | – (feste 2 s) | – (nicht erfasst) | −22,7 → −21,2 | +1,4 | 1,8 | −3,2 | Soll 0,0: Treffer −0,1, r 0,75 | 2 | 0 |
| Iron Chorus | **neu** | 3,12 | 75,233 / +2 | ja | −22,0 → −21,4 | +0,7 | −0,7 | −5,4 | Soll 0,0: Treffer −0,1, r 0,61 | 2 | 0 |
| Razorline Riot | alt | 2,00 | – (feste 2 s) | – (nicht erfasst) | −24,2 → −22,3 | +1,9 | 1,8 | +1,9 | Soll 0,0: Treffer −0,1, r 0,86 | 2 | 0 |
| Razorline Riot | **neu** | 1,35 | 78,251 / +6 | ja | −24,5 → −21,6 | +2,9 | −1,0 | +1,7 | Soll 14,4: Treffer 14,3, r 0,75 | 2 | 0 |
| Cathedral Circuit | alt | 2,00 | – (feste 2 s) | – (nicht erfasst) | −21,7 → −23,7 | −2,0 | 1,8 | +4,0 | Soll 0,0: Treffer 0,0, r 0,99 | 2 | 0 |
| Cathedral Circuit | **neu** | 2,22 | 98,186 / +4 | ja | −21,3 → −19,7 | +1,6 | −0,6 | +3,5 | Soll 12,6: Treffer 12,5, r 0,94 | 2 | 0 |
| Thunderforge | alt (Stück t3, gehört) | 2,01 | – (feste 2 s) | – (nicht erfasst) | −22,3 → −24,0 | −1,8 | 4,6 | −1,9 | Soll 0,0: Treffer 0,0, r 0,99 | 2 | 0 |
| Thunderforge | neu (Stück t3, gehört) | 1,29 | 96,967 / +1 | ja | −22,3 → −19,8 | +2,5 | 0,7 | +1,3 | Soll 4,0: Treffer 3,9, r 0,89 | 2 | 0 |
| Thunderforge | alt (Stück t18) | 2,01 | – (feste 2 s) | – (nicht erfasst) | −22,3 → −26,2 | −4,0 | 1,0 | −9,6 | Soll 0,0: Treffer 0,0, r 0,97 | 2 | 0 |
| Thunderforge | **neu (Stück t18)** | 1,30 | 96,967 / +6 | ja | −22,3 → −20,7 | +1,6 | −0,4 | +0,8 | Soll 8,0: Treffer 7,9, r 0,94 | 2 | 0 |
| Frostfire Run | alt | 2,00 | – (feste 2 s) | – (nicht erfasst) | −24,1 → −33,0 | −8,9 | −4,4 | −8,7 | Soll 0,0: Treffer −0,1, r 0,98 | 2 | 0 |
| Frostfire Run | **neu** | 1,40 | 99,788 / +12 | ja | −24,6 → −21,6 | +3,1 | −1,9 | +5,7 | Soll 7,5: Treffer 7,4, r 0,95 | 2 | 0 |

**Lesart:**

* **Alle vier Wechsel sind auf einer Marke** (Abstand 1 bis 14 ms, die Update-Rate des Koordinators), mit bereiter Bank (das Stück beginnt im selben Update) und nach 1,3 bis 3,3 s (alle Läufe mit dem neuen Wechsel), nicht nach der festen Wartezeit von 2,0 s mit dem Laden *nach* dem Wechsel; **`start_time` der Engine wird eingehalten**: das Stück spielt an dem Einstieg der Daten (Korrelation 0,61, 0,75, 0,94, 0,94, 0,95; Razorline und Frostfire sind Schleifenmusik, die Stelle ist an der erwarteten Sekunde gemessen).
* **Stärker am Wechsel auf allen vier Strecken** (alt → neu, K-gewichtet): Iron +1,4 → **+0,7** dB; Razorline +1,9 → **+2,9** dB; Cathedral −2,0 → **+1,6** dB; Thunderforge −4,0 → **+1,6** dB; Frostfire −8,9 → **+3,1** dB. Der Schritt liegt über dem Ziel von 1,5 dB, weil die Engine an **einer** Marke misst (2-s-Fenster), die Simulation den Median über 40 Orte (400 ms): beide zeigen "stärker", nicht denselben Wert.
* **Das Tief in der Blende** (alt → neu): Iron 1,8 → −0,7; Razorline 1,8 → −1,0; Cathedral 1,8 → −0,6; Thunderforge 1,0 → −0,4; Frostfire −4,4 → −1,9 dB; ein negatives Tief heißt: die Blende bricht nirgends unter die Enden ein. **Razorline**, in der ersten Fassung ein Gegenbefund (2,0 → 3,1 dB), ist jetzt −1,0 dB: die Ursache war die leise öffnende Stelle des Stücks (Einstieg 0 s), nicht die Blende.
* **Bass-Sprung** (alt → neu): Iron −3,2 → −5,4; Razorline +1,9 → +1,7; Cathedral +4,0 → +3,5; Thunderforge −9,6 → +0,8; Frostfire −8,7 → +5,7 dB; bei Frostfire bleibt der Bass-Sprung über dem Pegelsprung, die Ursache ist nicht isoliert (offene Ohrenfrage).
* **Thunderforge:** das **gehörte** Stück (`t3`) war am Wechsel schon stärker (−4,0 → +2,5 dB), blieb als Ganzes aber nur +0,4 LU lauter als sein Rennstück. Das **neue** Stück (`t18`, provisorisch) ist am Wechsel +1,6 dB (alte Regel auf demselben Stück −4,0 dB) und als Ganzes +2,3 LU lauter. Das Raster der Marken sind Schläge, weil die Merkmale für die Zählzeit 1 sich widersprechen.
* **Iron Chorus** (neues Stück `t9`, provisorisch): am Wechsel +0,7 dB in dieser Aufnahme (alte Regel auf demselben Stück +1,4 dB: sie traf nach 2,0 s zufällig einen guten Ort; die Simulation über 40 Orte: alt +0,8, neu +1,5 dB, schlimmster Ort alt +2,2, neu +3,4). Das Tief fällt von 1,8 auf −0,7 dB. Der **Bass** sinkt am Wechsel (−5,4 dB; das Stück hat 1,6 dB weniger Bass als das Rennstück): der Wechsel klingt eher heller, nicht wuchtiger im Bass. Das Taktraster von Iron Chorus ist das sicherste aller Rennstücke (Vorsprung 1,32, Konsistenz 1,00).

**Neustart im laufenden Rennen** (`p30:restart`, Razorline Riot, die einzige Stimme der Musik): alt: Pegel 0,03 / 0,1 / 0,2 / 0,3 / 0,5 s danach −0,2 / −44,4 / −21,8 / −17,1 / −5,4 dB gegen vorher, größter 10-ms-Schritt 0,51 des Pegels (die Stimme ist nach rund 0,1 s weg, die neue blendet danach aus der Stille ein); neu: −1,3 / −1,4 / −11,7 / −54,0 / −18,3 dB, größter 10-ms-Schritt **0,28**: die alte Stimme blendet über 0,2 s aus (kein Schnitt), **die Stille um 0,3 s ist länger** als vorher, weil die neue Stimme erst beginnt, wenn die alte weg ist (ein Klang hat nur **eine** Stimme): der Neustart beginnt rund 0,2 s später und ist dafür **ohne Schnitt**.

**Neustart 0,3 s nach dem Start des Stücks (in der Überblendung, Razorline):** neu: Pegel 0,0 / 0,06 / 0,1 / 0,15 / 0,2 / 0,3 s danach +0,7 / +0,2 / −0,6 / −1,0 / −9,2 / −60,6 dB gegen vorher (die laufenden Stimmen blenden über 0,2 s aus, dann beginnt die neue); alt (Wechsel der ersten Fassung): −1,5 / +2,3 / +0,7 / −7,3 / −12,0 / −10,2 dB.

**Pause/Fortsetzen** (2,0 s Pause): in der Überblendung (0,3 s nach dem Start des Stücks) still nach 70 ms, in der Pause −120,7 dB, danach +0,3 dB gegen vor der Pause, größter 10-ms-Schritt 0,87 (die Musik selbst macht in 60 Fenstern ihrer Rennphase 0,59 bis 1,57); in der Wartezeit vor dem Wechsel (0,3 s nach dem Hook): still nach 50 ms, danach −0,7 dB, Schritt 0,87 (Musik 0,73 bis 1,72). Das Fortsetzen ist kein Schritt über die Musik hinaus; der Wechsel kam in beiden Läufen nach der Pause auf der nächsten Marke (1,35 / 1,35 s Wartezeit auf der Uhr des Koordinators). Das Maß ist schwach: die Musik selbst springt in 10 ms um bis zu das 1,7-fache ihres Pegels, ein Knacks wäre damit nicht sicher zu erkennen.

**Der Weg zurück** (das Stück endet vor der Runde; `MUSIC_FINAL_BACK`): Frostfire (verlässt das Stück bei 57,1 s der Datei, 41,4 s vor der Flagge): Pegel −23,5 → −23,4 dB (**+0,0**), spielt ab Dateisekunde 51,0 (Soll 51,2, r 0,81; eine Wiederholung bei 64 s passt gleich gut: die Stelle ist nicht eindeutig); Cathedral (verlässt das Stück bei 85,0 s der Datei, 15,8 s vor der Flagge): Pegel −24,5 → −21,8 dB (**+2,7**), spielt ab Dateisekunde 72,7 (Soll 72,9, r 1,00); Thunderforge (verlässt das Stück bei 72,0 s der Datei, 23,0 s vor der Flagge): Pegel −24,6 → −22,8 dB (**+1,7**), spielt ab Dateisekunde 67,7 (Soll 68,0, r 0,57; eine Wiederholung bei 45 s passt gleich gut: die Stelle ist nicht eindeutig). In der ersten Fassung kam er bei Thunderforge aus **−49,4 dB** und endete bei **+23,9 dB** (ungewichtet) am Rennstück, 3 s vor der Flagge: das war F-19.

**Stimmen:** in allen Läufen höchstens **zwei** Musikstimmen gleichzeitig (`peak_music` im Protokoll, auch bei Neustart und Pause); kein Skriptfehler (`script_errors` 0).

### 11.6 Tests (VERIFIED)

| Test | Was | Ergebnis |
|---|---|---|
| `tests/music_final.lua` (neu, beide Interpreter) | der echte Koordinator auf vier Strecken mit Stück: Marke, frühester Moment, Umbruch der Schleife (auch in **einem** Update), Einstieg, Trim, gleiche Leistung, Bank nicht bereit, spätester Moment, Iron ohne Stück, Hook zweimal, Pause und Neustart in der Wartezeit und in der Blende, Weg zurück, **Verlassen bei `final_lap_leave`** (alt: ignoriert), alte Regel (`music_final=old`) | **111 Prüfungen PASS** |
| `tests/test_final_lap.py` (neu) | die Lua-Suite beider Interpreter; die Daten in `music.json` sind die des Plans aus den ausgelieferten Dateien; Marken, Einstieg, Trim, Verlassen, Weg zurück je Strecke; die Zählzeit nur, wo die Merkmale sich einig sind; Iron ohne; Trim und Spitzengrenze; die Simulation; das Werkzeug an Signalen mit bekannter Wahrheit (Beat-Tracker mit Tempodrift, Zählzeit aus einem und aus drei Merkmalen, Harmoniewechsel auf Akkorden, Einstieg und Trim, Verlassen, Leistung gegen Amplitude, **K-Gewichtung gegen den Wert der Norm**); **die Engine-Aufnahmen** (`final_lap_engine_1_14_1.json`: Marke und Bank bei jedem Wechsel, `start_time`, das Loch von Frostfire, stärker am Wechsel, Neustart, Pause/Fortsetzen, der Weg zurück) | **43 PASS** |
| `tests/music.lua`, `tests/music_state.lua`, `tests/test_music_state.py` | die Verträge aus S4-09/S4-28 laufen weiter; zwei Prüfungen mussten sich ändern (Neustart ist eine Ausblendung, keine harte Abschaltung; die Marken sind nicht mehr leer, wo ein Stück ist) | PASS (3718 Prüfungen in `music_state`) |
| Mutationen (Wegwerfskript, nicht im Repo) | 22 Mutanten der Wechsellogik (frühester Moment, Bank, spätester Moment, Einstieg, Trim, Gesetz, Weg zurück, Umbruch, `start_time` an zwei Stellen, `RETIRE`, Pause der Ausblendung, **Verlassen**: ignoriert / auch in der alten Regel u. a.) | **21 gefangen**; 1 ist äquivalent (das Rennstück läuft in einer Schleife, die Bedingung `not current.loop` schließt es schon aus) |
| `./tools/validate`, `./tools/defold build` | das ganze Projekt | **PASS** (2026-11-26, 550 s: Inhalt/Lua 141 Module PASS, Python-Tests 0 Fehler, erster Lauf, inklusive Kapazitätsprüfung); `./tools/defold build` mit dem endgültigen Spielcode und den Daten dieses Standes (22:35) |

### 11.7 Risiken, Nicht-Gemessenes, Freigaben

1. **Nichts gehört.** Alle Aussagen sind Messungen; ob die letzte Runde sich besser *anfühlt*, ist offen. Ohren-Fragen: der Schritt von +1,5 dB am Wechsel (`STEP_DB`); **die Einstiege überspringen den Anfang der Stücke** (Cathedral 12,6 s, Razorline 14,4 s, Frostfire 7,5 s, Thunderforge 8,0 s, Iron Chorus 0,0 s: wollen Sie deren Aufbau/Becken?); Wartezeit bis zu 6 s (gemessen 1,3 bis 3,3 s in den Läufen mit dem neuen Wechsel); **die zwei neuen Stücke (Iron Chorus `t9`, Thunderforge `t18`) sind nicht von Ihnen ausgesucht oder gehört**, sie sind die Ersten der Rangfolge (§11.10/§11.11).
2. **Das Taktraster** ist nur dort beansprucht, wo es die Merkmale tragen: Frostfire sicher (3 von 3), **Cathedral und Razorline an der Schwelle** (Vorsprung 0,45 / 0,52, Konsistenz 0,50 / 0,50; nur ein Merkmal einig: bei Razorline ist die halbe Takt-Phase mehrdeutig), **Thunderforge nicht** (Marken sind Schläge, der Einstieg am Takt des Stücks kann auf einer anderen Zählzeit des Rennstücks liegen). Es gibt keine Wahrheit zum Vergleich: die Merkmale sind unabhängig, nicht geprüft gegen eine Notation.
3. **Die Pegel sind K-gewichtet (BS.1770), aber nicht gegatet und nicht psychoakustisch weiter** (keine Verdeckung, keine Tonhöhe, 400-ms-Fenster); die Tiefs und Sprünge der Engine sind **ein Lauf je Strecke** (Razorline zwei Läufe der ersten Fassung: ±0,3 dB), nicht die Streuung über viele Läufe.
4. **Thunderforge und Iron Chorus:** die Lücken sind mit GAF-Stücken **provisorisch geschlossen** (§11.10/§11.11): Iron Chorus hat jetzt ein Stück, Thunderforge ein zweites, als Ganzes +2,3 LU statt +0,4 LU über dem Rennstück; beide **ungehört** (Genre, Stimmen/Artefakte, ob `t18` dumpf klingt, ob der Wechsel bei Iron Chorus wegen 1,6 dB weniger Bass wuchtig genug ist), Status der Stücke `provisional`; das gehörte Thunderforge-Stück bleibt als Rückfall im Build.
5. **Der Neustart** (`RETIRE` 0,2 s) gilt für **alle** Neustarts der Musik, nicht nur den der letzten Runde; die einzige Folge ist, dass die neue Stimme 0,2 s später beginnt; geprüft in `tests/music.lua`, `music_state.lua` und in der Engine. **CHAMPIONSHIP, Koop und die Rewind-Wiedergabe** sind nicht in der Engine geprüft.
6. **Der Weg zurück** ist in der Engine bei Cathedral (Korrelation 1,00), Frostfire (0,81) und dem neuen Thunderforge-Stück (`v4`: Wechsel +1,9 dB) gemessen; **Razorline** und **Iron Chorus** erreichen das Ende ihres Stückes in der Aufnahme nicht vor der Flagge (nur im Test belegt).
7. **Freigaben/Ausnahmen:** `game.project` unverändert; die Freeze-Regel in `00-scope-and-safety.md` §5 kennt `music_final`, `test_final_lap` und `final_lap_engine*.json`; die vier Dateien in `game/core/audio/` und `music.json` wurden **mit Absicht** geändert (Auftrag), keine Gameplay-Datei, keine Audiodatei.

### 11.8 Befehle und Rollback

```bash
.cache/ui-qa/bin/python tools/audio_pipeline/final_lap_plan.py plan [--write]    # messen und ableiten (3 Minuten); simulate (1 Minute); check (Sekunden)
(cd tools/asset_import && ../../.cache/ui-qa/bin/python generate.py)             # music.json -> game/content/audio/music.lua
.cache/ui-qa/bin/python tools/validation/run_lua.py tests/music_final.lua        # der Wechsel im echten Koordinator, vier Strecken mit Stück und Iron
.cache/ui-qa/bin/python -m unittest tests.test_final_lap tests.test_music tests.test_music_state
./tools/defold build
for t in iron_chorus razorline_riot cathedral_of_ash machine_reign frostfire_run; do
  .cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py capture --track $t --mode music --out build/s429/v3_new_$t --set racing.audio_music_only=1
  .cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py capture --track $t --mode music --out build/s429/old_$t --set racing.audio_music_only=1 --set racing.music_final=old
done
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py capture --track razorline_riot --mode music --out build/s429/v2_restart_in_fade --set racing.audio_music_only=1 --set racing.music_script=s0.3:restart
.cache/ui-qa/bin/python tools/audio_pipeline/final_lap_evidence.py fixture --run old_razorline_riot=build/s429/old_razorline_riot ... --out tests/fixtures/final_lap_engine_1_14_1.json
```

Die Aufnahmen brauchen einen **entsperrten** Bildschirm. **Rollback:** den Commit zurücknehmen. Nur die Daten: `git checkout <Basis> -- game/content/audio/music.json game/content/audio/music.lua`; nur der Code: `git checkout <Basis> -- game/core/audio/{music,music_player,service,session}.lua tests/music.lua tests/music_state.lua`. Im laufenden Spiel stellt der Entwicklerschalter `racing.music_final=old` die alte Regel her. Zurück zur ersten Fassung dieses Pakets (ohne `final_lap_leave`, mit ungewichteten Pegeln): `git revert` des Nachbesserungs-Commits.

### 11.9 Verlauf: erste Fassung (`f5794b79`, `4fabd1c9`) und Nachbesserung

Auf die Risikoliste der ersten Fassung (Tief bei Razorline, F-19, Taktraster, ungewichtete Pegel) hin nachgebessert; **nicht** nachgebessert (neue Stücke nötig): Thunderforge als Ganzes, Iron Chorus; dafür hat GAF Kandidaten erzeugt (§11.10).

| Punkt | erste Fassung | jetzt |
|---|---|---|
| Pegelmaß | ungewichteter RMS (Fenster 2 s, 400 ms) | K-gewichtet (BS.1770): `kweight.py`, Plan, Simulation, Engine-Auswertung |
| Zählzeit 1 | ein Merkmal (Anschlag), Vertrauen 0,2 bis 0,6, Takte behauptet | drei Merkmale (Anschlag, Bass-Anschlag, Harmoniewechsel), Vorsprung und Konsistenz über 8 Teile; **kein Takt, wo sie sich widersprechen** (Thunderforge: Schläge) |
| Einstieg | Dichte der nächsten 8 s (Frostfire 6,0 s, sonst 0) | Dichte **und** simulierter Wechsel: Tief ≤ 1 dB, Trim nahe dem integrierten |
| Trim | integrierte LUFS der Dateien | der Trim, der den Schritt **am Wechsel** auf 1,5 dB bringt |
| Marken | fitting levels | fitting levels **und** simuliertes Tief ≤ 2 dB, kein Abfall |
| Weg zurück | Dateiende − 2 s (F-19: aus dem Ausklang) | `final_lap_leave`: spätestens der Sprung ≤ 3 dB am Rückweg |

| Strecke | Einstieg | Trim | Marken | Verlassen bei |
|---|---|---|---|---|
| Razorline Riot | 0,0 → **14,4** s | −0,9 → **−1,3** dB | 71 → **69** | 88,0 → **83,5** s |
| Cathedral Circuit | 0,0 → **12,6** s | −0,6 → **−1,3** dB | 62 → **56** | 88,0 → **85,0** s |
| Thunderforge | 0,0 → **8,0** s | +2,4 → **+0,3** dB | 31 → **155** | 87,6 → **82,6** s |
| Frostfire Run | 6,0 → **7,5** s | −1,6 → **−0,7** dB | 46 → **44** | 57,6 → **57,1** s |

Engine, erste Fassung (ungewichtet, 2-s-Fenster) → jetzt (K-gewichtet, 2-s-Fenster; einzelne Läufe, Razorline zwei Läufe der ersten Fassung: −0,3 / −0,1 dB): Sprung Razorline −0,3 → +2,9, Cathedral +3,4 → +1,6, Thunderforge −0,4 → +1,6, Frostfire +3,4 → +3,1; Tief Razorline 3,6 → −1,0, Cathedral −1,4 → −0,6, Thunderforge 4,6 → −0,4, Frostfire 3,1 → −1,9 dB (Iron Chorus hatte in der ersten Fassung kein Stück). Die Maße sind nicht dieselben (RMS gegen LUFS): der Vergleich mit `old_*` im selben Maß steht in §11.5.

### 11.10 Runde 4 und 5: neue Final-Lap-Stücke für Iron Chorus und Thunderforge (GAF; Einbau provisorisch, §11.11)

**Auftrag (Korrektur des Inhabers, 2026-11-26):** reine Musik entsteht mit `game-audio-forge`, nicht aus freien Paketen; meine Aussage „neues Stück, nach Ihrer Richtlinie zuerst CC0“ war für Musik falsch (die Richtlinie „freie Pakete zuerst“ gilt für Klänge). Die beiden Lücken, die §11.1 offen ließ, sind deshalb mit GAF angegangen: **Iron Chorus** (kein Stück, `tracks.iron_chorus.final_lap` ist leer) und **Thunderforge** (das Stück im Spiel ist als Ganzes nur 2,3 LU lauter als sein Rennstück).

**Was getan wurde** (VERIFIED: Job-Liste, Warteschlangen-Protokoll, Messungen):

* **30 Takes** in zwei Runden über die serielle Warteschlange (`gaf_jobs.py run --jobs docs/engineering/audio-sprint-4/music-candidates/gaf-jobs.s4-29.json`; je 16,6 bis 20,4 s Wandzeit, +4317 bis +4319 MiB VRAM, die RTX 5070 war frei; Seeds aus den Job-IDs, 90 s Länge, Preset `music-final-lap` v2 und `music-final-lap-cover`). Runde 4: je 8 Text-Takes für Iron Chorus (`t4`–`t11`) und Thunderforge (`t4`–`t11`; mit der Klausel „dicht, laut, alle Instrumente ab dem ersten Schlag“); Runde 5: 8 Text-Takes (`t12`–`t19`) und 6 Cover des eigenen Stücks (`t20`–`t25`, Stärke 1,0) für Thunderforge, weil alle acht der Runde 4 in unverwandten Tonarten standen. **Bis auf die zwei ranghöchsten Takes (§11.11) liegt nichts davon in `game/` oder `assets/`**; die Takes liegen im Kandidatenspeicher von GAF (`~/dev/github/game-audio-forge/output/riff-racers-s4/candidates/music-final-lap/`, Hashes im Ledger).
* **Messung** (`tools/audio_pipeline/final_lap_candidates.py measure`, Ledger `music-candidates/s4-29-round4.json`): Tempo und Tonart gegen das Rennstück nach der Regel von S4-08 (Tempo auf 3 %, halbe/doppelte Zeit zählt; Tonart: mindestens sechs von sieben Tonleitertönen gemeinsam); jedes **verträgliche** Take wird dann durch den Plan von S4-29 geschickt, als wäre es das Stück (auf 44,1 kHz und −16 LUFS gebracht wie der Export von S4-09: Einstieg, Trim, Marken, Verlassen, simulierter Wechsel).

| Strecke | Takes | verträglich | davon gleiche Tonart | was die Tonart traf |
|---|---:|---:|---:|---|
| Iron Chorus | 8 | **6** | 4 | h-Moll ×4 (gleich), D-Dur ×2 (relativ); früher in S4-08: 0 von 3 |
| Thunderforge | 22 | **5** | 5 | a-Moll ×5 (gleich): Text 2 von 16, Cover 3 von 6; die acht dichten Takes der Runde 4: 0 von 8 |

**Was sich zeigte:** die Tonart im Prompt hält, wenn sie **als Akkordnamen** steht (Iron Chorus: „riffs built on the power chords Bm, G, A and F#“: 6 von 8); bei Thunderforge hielt sie erst mit dem Satz „the tonic is A throughout … Am, F, G and E“ und nur zum Teil (2 von 8 Text-Takes dieser Runde), die Cover des eigenen Stücks hielten sie in 3 von 6 Fällen. Die Trefferquote je Take ist also **gering und zufällig** (der LM-Lauf von ACE-Step ist nicht wiederholbar: die Dateien sind das Ergebnis, nicht das Rezept); das Ledger hält deshalb Datei und SHA-256 fest. Das Tempo traf bei **allen** Takes (halbe/doppelte Zeit), wie in S4-08.

**Die drei besten je Strecke** (Rangfolge: gleiche Tonart zuerst, dann das Stück als Ganzes lauter; nur Takes, deren simulierter Wechsel höchstens 2 dB einbricht und nirgends mehr als 6 dB springt). „Schritt“ = integrierte Lautheit des Stücks über dem Rennstück nach dem Trim (das Stück im Spiel: Thunderforge +2,3 LU); Simulation: Sprung / Tief / Bass-Sprung im Median über 30 Marken:

| Take | Art | Tonart | Tempo (Abweichung) | Schritt | Einstieg / Trim / Verlassen | Raster | Sprung / Tief / Bass (Simulation) |
|---|---|---|---|---:|---|---|---|
| iron-chorus-t9 | Text | B minor (same) | 113,0 BPM (+2,7 %) | +2,8 LU | 0,0 / +0,8 dB / 81,8 s | Takt | +1,6 / −0,5 / −1,1 |
| iron-chorus-t7 | Text | B minor (same) | 111,0 BPM (+0,9 %) | +1,2 LU | 0,0 / −0,8 dB / 80,7 s | Takt | +1,6 / −0,4 / +0,5 |
| iron-chorus-t8 | Text | B minor (same) | 110,5 BPM (+0,5 %) | +1,1 LU | 0,0 / −0,9 dB / 87,3 s | Takt | +1,6 / −0,4 / −4,8 |
| machine-reign-t18 | Text | A minor (same) | 60,0 BPM (+0,0 %) | +2,2 LU | 8,0 / +0,2 dB / 82,6 s | Schlag | +1,5 / −0,1 / −1,0 |
| machine-reign-t13 | Text | A minor (same) | 60,0 BPM (+0,0 %) | +1,8 LU | 12,0 / −0,3 dB / 86,6 s | Schlag | +1,1 / 0,1 / +3,6 |
| machine-reign-t25 | Cover | A minor (same) | 60,0 BPM (+0,0 %) | +1,3 LU | 8,0 / −0,7 dB / 78,5 s | Schlag | +1,1 / 0,6 / −3,2 |

* **Thunderforge `t18`** (a-Moll, genau 60 BPM): als Ganzes **+2,2 LU** über dem Rennstück gegen +2,3 LU des Stückes im Spiel, Einstieg bei 8,0 s; die Höhen liegen 3,3 dB unter denen des Rennstücks (ob das dumpf klingt, hören Sie). **`t25`** ist ein Cover des eigenen Stücks (wiedererkennbar, aber nur +1,3 LU).
* **Iron Chorus `t9`** ist das lauteste (+2,8 LU, h-Moll), aber mit **113,0 BPM** +2,7 % über dem Rennstück (die Grenze sind 3 %): nach dem Wechsel läuft nur noch das Stück, der Unterschied ist erst im Wechsel selbst hörbar. `t7` (111,0 BPM, endet mit Ausklang) und `t8` (110,5 BPM) sind genauer, aber leiser.
* **Aufbau des Wechsels** wie in §11.4: Marke auf dem Raster des Rennstücks (bei Iron Chorus **Takte**, bei Thunderforge Schläge), Einstieg und Trim aus dem simulierten Wechsel, gleiche Leistung; alle Takes enden ausklingend (ausgeblendet oder mit Ausklang), das Verlassen (`final_lap_leave`) liegt davor.

**Zum Anhören (Sie müssen hören):** `~/dev/github/game-audio-forge/output/riff-racers-s4/listening/music-2/` (außerhalb des Repositorys; `README.txt` dort): je Take `final_lap_<strecke>_<take>_transition.wav` (das Rennstück 14 s, dann das Stück **so, wie das Spiel es nach dem Wechsel spielt**: Marke, Einstieg, Trim, Kreuzblende gleicher Leistung, 16 s des Stückes) und `…_cue.wav` (das Stück ab dem Einstieg im Spielpegel). Gefragt: klingt es nach dem Lied der Strecke und wuchtiger? Stört der Wechsel? Stimmen/Artefakte? Ermüdet es? Bei Thunderforge: ist `t18` dumpf? **Gemessen sind Tempo, Tonart und Pegel, nicht der Klang.**

**Freigabe:** die Hörfreigabe des Inhabers (Gate von S4-09: `listening-approvals.json`, `approved-assets.csv`) steht **aus**. Auf die Frage „soll ich die besten Takes einbauen?“ antwortete er „ja mach das bitte“ (2026-11-26) ohne ein Take zu nennen: das ist eine **Anweisung zum Einbau, kein Hörergebnis**. §11.11 beschreibt den provisorischen Einbau der Takes auf Platz 1 und was er **nicht** behauptet.

**Risiken:** ungehört; Tempo und Tonart sind geschätzt (Krumhansl, Power-Akkorde mehrdeutig; das Ledger zeigt jede Schätzung); Gesang/Artefakte NOT MEASURED; die Takes sind nicht bitgenau wiederholbar; Iron Chorus hätte ein einziges Final-Lap-Stück (keine Abwechslung); `t9` ist 2,7 % schneller; der Hörordner zeigt den Wechsel **an einer** Marke, nicht an allen.

**Befehle:**

```bash
python3 -I tools/audio_pipeline/gaf_jobs.py plan|run --jobs docs/engineering/audio-sprint-4/music-candidates/gaf-jobs.s4-29.json [--only ID,ID]
.cache/ui-qa/bin/python tools/audio_pipeline/final_lap_candidates.py measure    # 12 Minuten (jedes verträgliche Take läuft durch den Plan)
.cache/ui-qa/bin/python tools/audio_pipeline/final_lap_candidates.py select     # die Rangfolge aus den gespeicherten Messungen
.cache/ui-qa/bin/python tools/audio_pipeline/final_lap_candidates.py listen     # die Hördateien
```

**Rollback der Kandidaten:** `gaf-jobs.s4-29.json`, `s4-29-round4.json`, `final_lap_candidates.py`, die Klasse `Round4` in `tests/test_final_lap.py` löschen; der Hörordner und der Kandidatenspeicher liegen außerhalb des Repositorys. Rollback des Einbaus: §11.11.

### 11.11 Der provisorische Einbau (Iron Chorus `t9`, Thunderforge `t18`)

**Was ihn auslöste:** „ja mach das bitte“ (2026-11-26) auf mein Angebot, die besten Takes nach dem Ablauf von S4-09 einzubauen. Eingebaut sind die **Ersten** der Rangfolge (§11.10), weil der Inhaber keine anderen genannt hat: Iron Chorus `t9`, Thunderforge `t18`. **Das ist nicht das Gate von S4-09:** es gibt kein Hörergebnis, also **keine** Zeile in `approved-assets.csv` und `listening-approvals.json`, **kein** `review_note` „owner listening“; die Masters stehen auf `review_status: provisional` (wie die zwölf Rennstücke und Menüstücke, die auf das Hören warten), mit dem Vermerk „owner instruction 2026-11-26 … BEFORE the owner has listened … listening result pending“.

| Strecke | Take | Master (`music.json`) | Cue | Gain (−16 LUFS, ≤ −2 dBTP) | Dauer |
|---|---|---|---|---:|---:|
| Iron Chorus | `t9` (Text, h-Moll, 113,0 BPM) | `w01_01_iron_chorus_final_lap_v1` | `iron_chorus_final_lap` (**neu**: die Strecke hatte keinen) | −3,6 dB | 89,8 s |
| Thunderforge | `t18` (Text, a-Moll, 60,0 BPM) | `w01_04_machine_reign_final_lap_v2` | `machine_reign_final_lap_v2`; `tracks.machine_reign.final_lap` zeigt darauf | −4,7 dB | 89,6 s |

* **Das gehörte Thunderforge-Stück bleibt im Build** (`machine_reign_final_lap`, Master `…_v1`, der Hörfreigabe vom 2026-11-23, Zeile in `approved-assets.csv`): **eine Zeile** (`tracks.machine_reign.final_lap`) geht zurück. Seine Datei ist git-ignoriert (`assets/audio/source/gaf/w01_*.wav`) und im ersten Lauf des Einbauwerkzeugs **versehentlich überschrieben** worden (ein Fehler in der Namensvergabe: das neue Take bekam den Namen des alten Masters); sie wurde aus dem GAF-Speicher mit demselben ffmpeg-Rezept neu erzeugt und **hashgleich** (`7c6332d0…`) mit dem Eintrag in `music.json` wiederhergestellt; die Namensvergabe nimmt seither nie einen vorhandenen Master und ist wiederholbar (zweiter Lauf: gleiche Namen).
* **Schritte** (`asset_gate.py apply-music-provisional`, neu; getrennt vom Gate `apply-music`): Master (44,1 kHz Stereo PCM16, ffmpeg, bitgenau), `music.json` (Master, Cue, `tracks.<id>.final_lap`, Notiz), Registerpaket in `assets/licenses/registry.json` (Lizenz `LicenseRef-Project-Generated`, Quelle, SHA-256, Seed, Prompt, `gaf_commit`, Provenienz `s4-29-round4.json`; `music.py` kennt die Provenienz jetzt); `./tools/audio music-process` (Vorbis q6, Spitze höchstens −2 dBTP); `generate.py` (Bänke, `music.lua`); `final_lap_plan.py plan --write` (Marken, Einstieg, Trim, Verlassen, Rückweg **aus den Vorbis-Dateien**); Build.
* **Daten der beiden Stücke:** siehe die Tabelle in §11.4 (Iron Chorus: Einstieg 0,0 s, Trim +0,8 dB, Verlassen bei 81,8 s, 63 Marken auf dem Taktraster; Thunderforge: Einstieg 8,0 s, Trim +0,3 dB, Verlassen bei 82,6 s, 155 Marken auf Schlägen). Die Marken von Cathedral wurden dabei enger gefasst (Sprung höchstens 4,5 dB statt unbegrenzt: 56 statt 64 Marken; der schlimmste Ort der Simulation fiel von +6,4 auf +3,8 dB).
* **Gemessen in der Engine** (§11.5, Läufe `v4_*`): beide Stücke starten an einer Marke mit bereiter Bank, am Einstieg der Daten, ohne Skriptfehler und mit höchstens zwei Musikstimmen. Thunderforge: Sprung +1,6 dB, Weg zurück Pegel −24,7 → −22,8 dB (+1,9), 16,4 s vor der Flagge. Iron Chorus: Sprung +0,7 dB, Tief −0,7 dB, Bass −5,4 dB.
* **Tests:** `tests/music_final.lua` (111 Prüfungen: alle fünf Strecken, der Rückfall „kein Stück“ an einem geleerten Eintrag), `tests/music.lua` und `tests/music_state.lua` (der Fall „kein Stück“ an einem geleerten Eintrag statt an Iron Chorus), `tests/test_final_lap.py` (43 Tests, `Round4.test_exactly_the_first_ranked_take_of_each_track_is_in_the_game_and_marked_provisional`), `tests/test_asset_gate.py` (die Hörfreigaben bleiben die sieben vom 2026-11-23; die neuen Masters sind `provisional`), `tests/test_music_state.py`.
* **Risiken:** **ungehört** (Genre, Stimmen/Artefakte, ob `t18` dumpf klingt, ob Iron Chorus' Wechsel weniger Bass hat als das Rennstück: gemessen −1,6 dB); die Stücke sind vom Inhaber **weder ausgesucht noch gehört**: sie sind die Ersten meiner Rangfolge, nicht seine Wahl; **Iron Chorus `t9` läuft 2,7 % schneller** als sein Rennstück; zwei Dateien (1,8 und 2,0 MB) und zwei Bänke mehr im Build (`./tools/defold build` mit seiner Kapazitätsprüfung lief ohne Fehler durch, `./tools/validate` PASS).
* **Rollback:** Thunderforge: `tracks.machine_reign.final_lap` in `music.json` auf `machine_reign_final_lap` zurücksetzen (dann `final_lap_plan.py plan --write` und `generate.py`); beides: den Einbau-Commit zurücknehmen (`git revert`), die Masters liegen git-ignoriert in `assets/audio/source/gaf/` und sind mit `asset_gate.py apply-music-provisional` aus dem Kandidatenspeicher reproduzierbar.

## 12. S4-30 — CHASE: Duell-Mix und Anti-Pumping

Stand 2026-11-27. Berührt: das neue reine Modell `game/core/audio/chase_mix.lua` (Tiefe, Attack, Release), `game/core/audio/music.lua` (`chase_step`, die Entwicklerschalter und die Skriptschritte `duel`, `noduel`, `free`), `game/core/audio/music_player.lua` (der Pegel jeder Musikstimme: das tiefere der beiden Ducks), Kommentare in `music_state.lua` (**keine Konstante**), Tests, Werkzeug, Daten der Nachweise, Doku. **Nicht berührt:** `engine.lua`, `field.lua`, `listener.lua` (die Motoren und Reifen der Rivalen bleiben, wie sie sind), jede Datei des Gameplay-Freeze, `game.project`, `music.json` (kein neuer Schlüssel, keine neue Klangdatei).

Kennzeichnung wie oben: **VERIFIED** = gemessen oder an Code belegt (Test oder Lauf genannt); `NOT MEASURED` / `NOT TESTED` nach den gemeinsamen Regeln. **Gehört ist nichts.** Jedes „klingt“ unten ist eine Zahl; ob die Duelle dramatischer *wirken*, ist die Hörprobe des Inhabers (§12.7).

### 12.1 Kurzfassung

**Status: PARTIAL.** Der Duell-Mix ist gebaut, getestet und in der echten Engine gemessen; **gehört hat ihn niemand**, und was die Duelle „dramatischer“ macht, ist eine Hörfrage.

1. **Änderung:** in `CHASE` (der Plan von S4-28, **unverändert**, kein neuer Detektor) sinkt die Musik um **2,5 dB**, in einem Duell der letzten Runde um **1,5 dB**; der Weg nach unten ist nie steiler als **1,6 dB/s** (90 % nach 1,8 s), der Weg zurück nie steiler als **0,7 dB/s** (90 % nach 4,2 s). Beide Deckel liegen unter der **Eigenbewegung der Rennstücke** (§12.3). Der Pegel der Musik ist das **tiefere** von Ereignis-Duck und Duell-Mix, nie das Produkt (Boxenstopp im Duell: −3,0 dB, nicht −5,5).
2. **Anti-Pumping:** Simulation, zwölf Rennen zu 15 Minuten je Strom: das Duell jedes Bild an und aus 9 559 → **0** Wendepunkte der Musik im schlimmsten Rennen, schnelle Wechsel 573 → **0**, Rudel 169 → 62, der Rhythmus des echten Feldes 51 → 48; der steilste Weg 5,9 → **1,6 dB/s**. **Beim echten Rhythmus schützt der langsame Weg mehr als die Entprellung** (§12.4). Die Entprellung des Plans wurde gegen sieben Nachbarn geprüft und **bleibt**; ein Halten des Mixes wirkt erst ab 8 s und kostet Präsenz: nicht eingebaut.
3. **Engine** (zwei Strecken, je ein A/B-Paar mit demselben Duellskript, und ein echtes Zwölf-Kart-Rennen): die aufgenommene Tiefe ist **−2,50 und −2,49 dB** (Soll −2,5) und **−1,49 und −1,37 dB** in der letzten Runde (Soll −1,5); der gemeldete Gain und die Aufnahme stimmen auf 0,41 und 0,53 dB (Effektivwert) überein; die Musik ohne Mix im selben Lauf ist unberührt (Median 0,00 dB); der steilste Weg ist **1,60 dB/s**; **fünf Flackerer machen keine `CHASE`**; die Pause von 2 s im Plateau bewegt den Gain nicht; höchstens zwei Musikstimmen, 0 Skriptfehler. Im echten Rennen: 13 rohe Wechsel, **vier** Phasen, die Musik wendet sich 7-mal statt 11-mal.
4. **Tests:** `tests/music_chase.lua` **23 952 Prüfungen** auf beiden Interpretern, **22 von 22 Mutanten gefangen**, 13 Engine-Prüfungen gegen die aufgezeichneten Läufe; alle Verträge von S4-09, S4-28, S4-29 laufen unverändert grün.
5. **Offen:** **nichts gehört** (A/B-Hörprobe liegt bereit: §12.7); Boxenstopp im Duell, `CHAMPIONSHIP`, Koop und die Rewind-Wiedergabe nicht in der Engine; die Aufnahmen sind nur die Musik, der Mix mit Motoren und Reifen ist nicht aufgenommen.

### 12.2 Ausgangslage (VERIFIED, Code und S4-28-Läufe)

| Teil | Befund |
|---|---|
| Das Duell | existiert seit S4-28: der Plan `CHASE` (`music_state.lua`), mit der Entprellung 2 s ein, 4 s aus, 6 s mindestens, 6 s Pause bis zum nächsten; in der letzten Runde bleibt es als Überlagerung `plan.chase`. **Die Musik änderte sich in ihm nicht** (Route `keep`) |
| Der Duck | `music.lua` `duck`: ein Ziel von −3 dB, Zeitkonstante 0,12 s, für den Boxenstopp (`pit_service`), das Intro (`race_intro`) und kurze Ereignisse (Zählung, Los, letzte Runde, Ergebnis, Gefahrenhinweis); **ein Wert, der Pegel jeder Musikstimme war `mix × energy × duck × sting_duck`** (`music_player.lua`, drei Stellen) |
| Die Motoren der Rivalen | S4-15: ein Rivale unter 12 m hat vor allen weiteren Rivalen eine Stimme (Stufe), weiche Kanten 0,15 s / 0,25 s, der Spieler wird nie verdrängt (Priorität 100). **Das ist die Priorisierung naher Motoren; sie ist schon da** und bleibt unverändert |
| Reifen | S4-17 (Rollen, Drift, Bremsen): eigene Schichten des Spielers; Rivalen haben keine Reifenstimme (Budget, S4-15 §3) |
| Das Rohsignal | im Engine-Rennen von S4-28 (zwölf Karts, fünf gesetzte Grollpaare, sieben Runden) vier Duellphasen von 11 bis 281 s, Abstände 8,0 bis 23,9 s (§10.5) |

### 12.3 Entwurf (VERIFIED: jede Zeile hat einen Test oder eine Messung)

| Entscheidung | Wert | Warum |
|---|---|---|
| **Wer erkennt das Duell** | der Plan von S4-28, unverändert | Auftrag Schritt 1: vorhandene Duell-/Näheereignisse, keine neue Rivalitäts-KI. `chase_mix.lua` kennt nur den Namen des Zustands und die Überlagerung |
| **Was wird verändert** | die **Musik** sinkt; die Motoren und Reifen bleiben | der Auftrag nennt „Musik absenken **bzw.** nahe Motor-/Reifensounds priorisieren“; die nahen Motoren sind seit S4-15 priorisiert (Stimmenvergabe), eine zweite Anhebung wäre eine Mischentscheidung für S4-34. Relativ steigt jeder Motor gegenüber der Musik um die Tiefe: **+2,5 dB** (Rechnung, keine Messung des Mixes) |
| **Tiefe** | −2,5 dB im Rennen, −1,5 dB in der letzten Runde | mehr als 1 dB, damit es hörbar ist; unter dem 3-dB-Duck des Projekts, damit „Musik bleibt präsent“ gilt und der Boxenstopp (3 dB) tiefer bleibt als ein Duell. In der letzten Runde ist das Stück die stärkere Musik mit Absicht (S4-29: +0,4 bis +2,8 LU über dem Rennstück, dazu +1 dB Energie): ein Duell dort ist der Höhepunkt, die Musik soll nicht unter das Rennstück fallen (−1,5 dB + 1 dB Energie = −0,5 dB gegen das Rennstück ohne Duell) |
| **Attack** | Zeitkonstante 0,6 s, höchstens 1,6 dB/s (90 % nach 1,8 s) | der Weg nach unten ist nie steiler als das steilste Zehntel der Eigenbewegung des **ruhigsten** Rennstücks (Frostfire, 1,65 dB/s; Tabelle unten): was der Mix tut, tut die Musik selbst auch |
| **Release** | Zeitkonstante 1,5 s, höchstens 0,7 dB/s (90 % nach 4,2 s) | der Weg zurück ist langsamer als der Median der Eigenbewegung des ruhigsten Rennstücks (0,74 dB/s) und langsamer als der Weg nach unten: ein beendetes Duell wird nicht von der Musik angekündigt, die zurückspringt |
| **Form** | Einpol in dB mit Deckel der Steigung | kein Knick am Anfang (die Steigung folgt dem Abstand zum Ziel), keine Stufe am Ende (`SNAP` 0,05 dB), und ein langes Bild kann keinen Sprung machen (der Deckel gilt je Bild: ein Bild von 0,3 s bewegt höchstens 0,48 dB) |
| **Zusammenspiel der Ducks** | **das tiefere** von `duck` und `chase`, nie das Produkt | der Boxenstopp (3 dB) in einem Duell (2,5 dB) bleibt 3 dB; als Produkt wären es 5,5 dB, ein Zustandswechsel mitten im Duell ein Sprung von 2,5 dB |
| **Pause** | der Gain steht mit der Musik (`state.paused`) | der Plan steht ohnehin (S4-28); nach der Pause läuft der Mix von dort weiter, ohne Sprung |
| **Neustart, Weg ins Menü** | der Mix lässt mit seiner Steigung los; nur ein vollständiger Stopp setzt ihn auf 0 dB | die Stimmen bleiben (Ausblendung 0,2 s seit S4-29): ein Sprung von +2,5 dB auf einer ausblendenden Stimme wäre zu hören (die erste Fassung der Tests sah das nicht: Mutant `restart snaps the mix`, §12.6) |
| **Ergebnismusik** | der Mix gilt nur im Modus `race` und `final`; in `results` ist das Ziel 0 dB | in dem einen Bild, in dem der Koordinator schon `results` ist und der Plan die Flagge noch nicht gelesen hat, liegt die Ergebnismusik nicht unter dem Duell (Test, Mutant `mix outside a race`) |
| **Kein Registerschlüssel** | die Zahlen stehen in `chase_mix.lua` | der Mix ist Eigenschaft der Mischung, nicht eines Stücks: dieselben Werte auf allen fünf Strecken (Test: kein `chase`-Schlüssel in `music.json`) |

**Die Eigenbewegung der Rennstücke** (VERIFIED, `chase_evidence.py natural`, die ausgelieferten Dateien; Pegel K-gewichtet nach BS.1770, ungegatet, Fenster 400 ms alle 100 ms, Änderung über 0,5 s; `chase-mix/natural-slope.json`):

| Rennstück | Länge | LUFS | Eigenbewegung: Median (dB/s über 0,5 s) | 90. Perzentil |
|---|---:|---:|---:|---:|
| cathedral_of_ash_continuous | 199,6 s | −18,4 | 0,97 | 2,69 |
| frostfire_run_continuous | 145,8 s | −19,1 | 0,74 | 1,65 |
| iron_chorus_continuous | 146,7 s | −18,0 | 1,16 | 3,90 |
| machine_reign_continuous | 176,0 s | −18,0 | 1,73 | 3,72 |
| razorline_riot_continuous | 192,1 s | −19,0 | 1,47 | 3,64 |
| **das ruhigste** | | | **0,74** | **1,65** |

Der Maßstab ist der Pegelverlauf der Musik selbst: ein Weg, der nicht steiler ist als das, was das ruhigste Stück in 90 % der Zeit allein tut, ist keine hörbare Regelung, sondern eine weitere Bewegung der Musik. Der Maßstab ist **meine** Wahl; ob er trägt, entscheidet das Ohr (§12.7). `tests/test_music_chase.py` hält die zwei Deckel unter diesen Zahlen.

### 12.4 Anti-Pumping: was die Entprellung leistet und was nicht (VERIFIED, `tests/music_chase.lua` mit `CHASE_SWEEP=true`)

Zwölf Rennen zu 15 Minuten je Strom des rohen Duells (die Zufallsreihe ist fest), die echte Entprellung des Plans (`music_state.step`) und das echte Modell (`chase_mix.step`) bei 10 ms Schritt. „Dem Duell sofort gefolgt“ ist das, was ein weiterer Grund im bestehenden Duck wäre: das rohe Duell, −3 dB, Zeitkonstante 0,12 s. Ein Wendepunkt ist eine Umkehr des Pegels um mindestens 0,5 dB.

| Strom des rohen Duells | Wendepunkte der Musik je Minute: dem Duell sofort gefolgt → Plan + Mix | Pegelwege nach unten, schlimmstes Rennen | Wege nach unten in den schlimmsten 30 s | steilster Weg (dB/s) |
|---|---|---|---|---|
| Flackern (das Duell jedes Bild an und aus, 0,02 bis 0,12 s) | 632,12 → **0,00** | 4780 → **0** | 175 → **0** | 4,04 → **0,00** |
| schnelle Wechsel (0,3 bis 3 s an und aus) | 36,31 → **0,00** | 287 → **1** | 14 → **1** | 5,91 → **1,60** |
| Rudel (1 bis 15 s an, 0,5 bis 6,5 s aus) | 10,36 → **3,56** | 85 → **32** | 6 → **3** | 5,91 → **1,60** |
| der Rhythmus des echten Feldes (5 bis 45 s an, 3 bis 33 s aus) | 2,79 → **2,64** | 26 → **25** | 2 → **2** | 5,91 → **1,60** |

* **Gegen Flackern und schnelle Wechsel schützt die Entprellung des Plans:** das Duell jedes Bild an und aus bewegt die Musik **nie** (im schlimmsten Rennen von 15 Minuten 9 559 Wendepunkte → 0); schnelle Wechsel von 0,3 bis 3 s machen einen einzigen Weg nach unten, dem Duell sofort gefolgt wären es 287 (573 Wendepunkte → 0).
* **Gegen steile Wege schützt das Modell:** der steilste Weg fällt von 5,9 auf 1,6 dB/s. **Beim Rhythmus des echten Feldes ändert die Entprellung allein wenig** (51 → 48 Wendepunkte): dort sind die Phasen lang. Die Zeile ist die ehrlichste: für das, was im Rennen vorkommt (S4-28: vier Phasen in einem Rennen), kommt der Schutz aus dem langsamen Weg, nicht aus der Entprellung.
* **Rudel** (viele Duelle kurz hintereinander) bleiben die engste Stelle: im schlimmsten Rennen drei Wege nach unten in 30 s, im Mittel 3,56 Wendepunkte je Minute, das ist die Untergrenze der Entprellung (zwei Beginne mindestens 14 s auseinander) mit Wegen von höchstens 1,6 dB/s.

**Die Entprellung des Plans wurde geprüft und bleibt** (`CHASE_IN` 2 s, `CHASE_OUT` 4 s, `CHASE_DWELL` 6 s, `CHASE_REARM` 6 s; Zahlen: Wendepunkte je Minute · Wege nach unten in den schlimmsten 30 s · Anteil der Zeit, in der die Musik um die halbe Tiefe oder mehr gesenkt ist):

| Entprellung (ein/aus/Dauer/Pause, s) | schnelle Wechsel: Wendepunkte/min · Wege in 30 s · Anteil gesenkt | Rudel | echtes Feld |
|---|---|---|---|
| 1/2/3/0 | 10,72 · 6 · 92 % | 7,71 · 5 · 87 % | 2,77 · 2 · 64 % |
| 1/2/3/3 | 8,13 · 4 · 68 % | 7,41 · 4 · 79 % | 2,77 · 2 · 64 % |
| 2/4/6/0 | 0,00 · 1 · 99 % | 4,21 · 3 · 91 % | 2,65 · 2 · 66 % |
| 2/4/6/3 | 0,00 · 1 · 99 % | 3,98 · 3 · 84 % | 2,65 · 2 · 66 % |
| 2/4/6/6 **(S4-28, behalten)** | 0,00 · 1 · 99 % | 3,56 · 3 · 75 % | 2,64 · 2 · 65 % |
| 2/4/6/10 | 0,00 · 1 · 99 % | 3,12 · 2 · 67 % | 2,59 · 2 · 62 % |
| 3/6/8/8 | 0,00 · 0 · 0 % | 0,84 · 2 · 91 % | 2,40 · 2 · 66 % |
| 3/6/10/12 | 0,00 · 0 · 0 % | 0,81 · 2 · 88 % | 2,33 · 2 · 63 % |

Eine kürzere Entprellung (1/2/3) lässt das Rudel und die schnellen Wechsel pumpen (10,7 Wendepunkte je Minute bei schnellen Wechseln). Eine längere (3/6/8/8) senkt das Rudel auf 0,84, **hört aber schnelle Wechsel gar nicht mehr** (kein Duell hält 3 s) und verschiebt den Beginn des Mixes um eine Sekunde; sie würde den Vertrag von S4-28 und seine Tests ändern und ist beim Rhythmus des echten Feldes (2,40 gegen 2,64) kein Gewinn. **Ein Halten des Mixes nach dem Ende von CHASE** (der Mix bleibt unten, bis das nächste Duell kommt) wirkt erst ab 8 s, der kleinsten Lücke der Entprellung (Beginn minus Ende ist `CHASE_REARM` + `CHASE_IN`), und kostet die Präsenz:

| Halten des Mixes nach dem Ende von CHASE | schnelle Wechsel | Rudel | echtes Feld |
|---|---|---|---|
| 0 s (ohne, so ausgeliefert) | 0,00 · 1 · 99 % | 3,56 · 3 · 75 % | 2,64 · 2 · 65 % |
| 2 s | 0,00 · 1 · 99 % | 3,56 · 3 · 81 % | 2,64 · 2 · 69 % |
| 4 s | 0,00 · 1 · 99 % | 3,56 · 3 · 87 % | 2,64 · 2 · 74 % |
| 6 s | 0,00 · 1 · 99 % | 3,56 · 3 · 94 % | 2,64 · 2 · 78 % |
| 8 s | 0,00 · 1 · 99 % | 1,30 · 2 · 97 % | 2,04 · 2 · 82 % |
| 10 s | 0,00 · 1 · 99 % | 0,83 · 2 · 98 % | 1,84 · 2 · 85 % |

Ab 8 s Halten fällt das Rudel auf 1,30, aber die Musik ist dort in 97 % der Zeit gesenkt und im echten Feld in 82 % statt 65 %: sie bliebe **nach** dem Duell unten, und die Präsenz ist der andere Teil der Abnahme. Das Halten ist nicht eingebaut (`tests/music_chase.lua` hält die Zahlen für die Tabelle; im ausgelieferten Modell gibt es kein Halten).

### 12.5 Messungen (VERIFIED, echte Engine 1.14.1)

**Bedingungen:** Defold 1.14.1 (Debug-Engine), Vulkan Radeon 890M, 1280 × 720, Bildschirm entsperrt, `racing.audio_music_only=1` (die Aufnahme **ist** der Soundtrack: OpenAL Soft `wave`), ein Neubau mit dem endgültigen Code vor allen Läufen. Die Rohdaten liegen in `build/s430/` (nicht im Repository); die Auswertung steht in `tests/fixtures/chase_mix_engine_1_14_1.json` (`chase_evidence.py fixture`). Ein Paar ist **dasselbe Skript** `racing.music_script` einmal mit `racing.music_chase=off` (A) und einmal mit dem Mix (B); die Musik ist dieselbe, die Differenz der K-gewichteten Pegel (400 ms alle 100 ms), auf den Start und nach dem Stück der letzten Runde je getrennt ausgerichtet (das Stück begann in den zwei Läufen eines Paares 0,1 und 0,5 s auseinander: die Rennrunde ist nicht bildgenau), ist der Gain, den die Engine angewandt hat. Fenster in der Pause und die drei Sekunden des Einblendens der Musik sind ausgenommen.

**Das Skript** (Rennuhr der Koordinators, `p` = Sekunden seit dem Start): `p6` Duell an, `p20` aus, **`p32` bis `p35,5` fünf Flackerer zu 0,5 s**, `p38` an, `p44` Pause, `p46` weiter, `p50` aus, `p62` an (läuft in die letzte Runde), 14 s nach dem Beginn der letzten Runde aus.

| | Razorline Riot (mit Stück der letzten Runde) | Iron Chorus (S4-29 Runde 4: Stück provisorisch) |
|---|---|---|
| Musik im Duell, aufgenommen (Median, Spanne 10. bis 90. Perzentil; Soll −2,5 dB) | **−2,50 dB** (−2,55 bis −1,35, 252 Fenster) | **−2,49 dB** (−2,53 bis −0,35, 223 Fenster) |
| Musik im Duell der letzten Runde, aufgenommen (Soll −1,5 dB) | **−1,49 dB** (−1,52 bis −0,66, 139 Fenster) | **−1,37 dB** (−1,51 bis −0,05, 137 Fenster) |
| aufgenommene Differenz B − A gegen den Gain, den der Koordinator meldet | Effektivwert 0,41 dB, 95 % der Fenster unter 0,69 dB, 94 % der Fenster innerhalb 0,5 dB (1543 Fenster) | Effektivwert 0,53 dB, 95 % der Fenster unter 1,46 dB, 88 % der Fenster innerhalb 0,5 dB (1449 Fenster) |
| Musik ohne Mix im selben Lauf (Differenz B − A, wo der Gain 0 dB ist) | Median 0,00 dB, 5. Perzentil −0,44 dB, 95. 0,06 dB | Median 0,00 dB, 5. Perzentil −0,09 dB, 95. 0,13 dB |
| steilster Weg des gemeldeten Gains (0,5-s-Fenster) | **1,60 dB/s** (Deckel 1,6) | **1,60 dB/s** (Deckel 1,6) |
| größter 10-ms-Schritt an den Rändern des Mixes, B gegen A (Anteil des Pegels; < 1 = kein zusätzlicher Schritt) | Median 0,89, größter 0,98 (7 Ränder) | Median 0,91, größter 1,13 (7 Ränder) |
| Duellphasen (Beginn, Länge, beendet durch) | 8,0 s, 16,0 s, RACE; 40,0 s, 14,0 s, RACE; 64,0 s, 10,0 s, FINAL_LAP | 8,0 s, 16,0 s, RACE; 40,0 s, 14,0 s, RACE; 64,0 s, 5,2 s, FINAL_LAP |
| rohes Duell: Wechsel (fünf Flackerer zu 0,5 s inbegriffen) → Wendepunkte der Musik, wenn sie ihm sofort folgte → mit dem Mix | 15 → 13 → **5** (Wege nach unten 7 → **3**) | 15 → 13 → **5** (Wege nach unten 7 → **3**) |
| Pause von 2 s im Plateau: bewegter Gain in der Pause / Gain davor und danach | 0 Proben / −2,44 und −2,49 dB | 0 Proben / −2,45 und −2,49 dB |
| Ausrichtung der zwei Aufnahmen (Korrelation der Hüllkurve: Start, nach dem Stück der letzten Runde) | 0,95 / 0,97; Stück begann 0,54 s auseinander | 0,98 / 0,92; Stück begann 0,10 s auseinander |
| Musikstimmen (Spitze) / Skriptfehler | 2 / 0 | 2 / 0 |

**Die Zeitleiste** (beide Strecken, Rennuhr in s; Plan und Mix aus den Zeilen `MUSIC_STATE`, `MUSIC_CHASE`): Duell an 6,0 → `CHASE` 8,0 (`CHASE_IN` 2 s) → Ziel −2,5 dB; Duell aus 20,0 → `RACE` 24,0 (4 s) → Ziel 0; **die fünf Flackerer 32 bis 36 ergeben keine `CHASE`** (`CHASE_REARM` und `CHASE_IN`, kein Wechsel des Ziels); an 38,0 → `CHASE` 40,0; Pause 44,0 bis 46,0: der Gain steht; aus 50,0 → `RACE` 54,0; an 62,0 → `CHASE` 64,0; die letzte Runde beginnt bei 74,0 (Razorline) und 69,2 (Iron Chorus): der Zustand wird `FINAL_LAP`, das Duell bleibt Überlagerung, das Ziel geht auf −1,5 dB (der Mix steigt mit höchstens 0,7 dB/s von −2,5 auf −1,5 **während** das Stück der letzten Runde einblendet); 14 s nach dem Beginn der letzten Runde fällt das Duell weg, 4 s später ist die Überlagerung zu Ende, das Ziel 0.

**Das echte Rennen** (`musicfield`: Razorline Riot, zwölf Karts, die KI fährt den Spieler, fünf gesetzte Grollpaare wie in S4-28, 550 s Aufnahme, nur Musik): das rohe Duell wechselte 13-mal, der Plan machte daraus **vier** Phasen (63,7, 11,3, 29,9, 297,0 s), im Abstand von mindestens 14 s, die letzte trägt als Überlagerung durch die letzte Runde (Ziel −1,5 dB von 452,7 s bis zur Flagge bei 532,6 s). Die Musik hat sich in dem Rennen 7-mal gewendet (4 Wege nach unten); **ein Gain, der dem rohen Duell sofort gefolgt wäre, hätte sich 11-mal gewendet (6 Wege nach unten)**. Tiefster Gain −2,5 dB, höchster −0,02 dB, steilster Weg 1,60 dB/s, höchstens 2 Musikstimmen, 0 Skriptfehler. Dieselben vier Phasen wie in S4-28 (63,7 / 11,3 / 29,9 s und eine bis in die letzte Runde), also **bleibt das Verhalten des Plans in der Engine, wie S4-28 es gemessen hat**.

**Die bestehenden Probes der Baseline** (`baseline.py run --only AB-10,AB-08 --ungated`, je einmal; die Gate-Regel der Baseline lehnt die Läufe wegen Fremdlast ab (`quiet_start`, `other_cpu_low`), das ist ein **Funktionstest, keine Messung**): der Boxenstopp mit Mannschaft `AUDIO_PIT_NATIVE_PASS services=1 duck_gain=0.5664 restored_gain=0.8000` (0,5664 = 0,8 × 10^(−3/20): der Duck des Boxenstopps ist weiter −3 dB, danach wieder 0,8); Menüs, Neustart und Pause `MUSIC_MENU_PASS banks=3 voices=1`.

**Nicht in der Engine:** der Boxenstopp **innerhalb eines Duells** (das Skript erzwingt das Duell nur in den Musikläufen; Lua prüft es: −3,0 dB, nie −5,5), `CHAMPIONSHIP`, Koop (zwei Menschen: der Plan liest alle Menschen, der Mix hängt nur am Plan), die Riff-Rewind-Wiedergabe, ein Neustart mitten im Duell (Lua).

### 12.6 Tests (VERIFIED)

| Test | Was | Ergebnis |
|---|---|---|
| `tests/music_chase.lua` (neu, beide Interpreter) | das Modell (Ziele, Monotonie, kein Überschießen, Deckel der Steigung bei fünf Bildraten, ein langes Bild, Zeiten, dieselbe Kurve bei 30 bis 1000 Hz); der Pegel der Stimme (tieferer Duck, nie das Produkt); der **echte Koordinator** auf allen fünf Strecken: ein Duell senkt die Musik erst nach `CHASE_IN`, auf die Tiefe, mit dem Deckel, hält, lässt los; die erzwungene Eingabe schreibt nicht in die Tabelle des Rennens; Flackern bei fünf Raten und eine Überholfolge alle 3 s bewegen die Musik nicht bzw. einmal; Boxenstopp und Zeit-Duck im Duell (3 dB, nie 5,5 dB); die letzte Runde mit Duell (Tiefe −1,5 dB, Kreuzblende von S4-29 bleibt gleiche Leistung, beide Stimmen unter demselben Mix); Pause in Weg nach unten, Plateau und Weg zurück; Neustart in einem Duell (der Mix lässt los **und die ausblendende Stimme springt nicht**), Weg ins Menü, vollständiger Stopp, Riff-Rewind-Wiedergabe, Ergebnismusik, `racing.music_chase=off`; zufällige Rennen (12 × 15 Minuten je vier Ströme): nie steiler als der Deckel, höchstens zwei Umkehrungen je 14 s, Flackern bewegt die Musik nie, die Musik, die dem rohen Duell folgt, wendet mindestens viermal so oft | **PASS, 23 952 Prüfungen** (Referenz-Lua und LuaJIT `-joff`) |
| `tests/test_music_chase.py` (neu) | beide Lua-Spuren; der Maßstab ist das, was die ausgelieferten Dateien geben (`natural-slope.json`); die Deckel liegen unter dem Maßstab; der Plan kennt den Mix nicht und seine Konstanten sind S4-28's; der Mix liest den Plan und schreibt nicht ins Rennen; der Pegel ist an allen Stellen das tiefere der Ducks; die Entwicklerschalter gehen über `dev_config`, jede Ausgabe steht hinter dem Schalter, der einmal gelesen wird; kein Registerschlüssel; keine Datei außerhalb der erlaubten Pfade seit S4-29; die Engine-Läufe (§12.5); Doku | **PASS** |
| Mutationen (Wegwerfskript, nicht im Repo) | 22 Mutanten (Tiefe 0 und zu tief, letzte Runde so tief wie das Rennen, Überlagerung ignoriert, CHASE ohne Ziel, kein Deckel, Weg nach oben und unten unbegrenzt, Attack und Release vertauscht, kein `SNAP`, Überschwingen, Ducks addieren, der Spieler ignoriert den Mix, **die ausblendenden Stimmen eines Neustarts ignorieren den Mix**, Mix in der Pause, **Mix außerhalb des Rennens**, Schalter `off` ignoriert, Stopp behält den Mix, **Neustart setzt den Mix hart zurück**, erzwungenes Duell schreibt ins Rennen, Mix nie geschritten, Überlagerung nicht durchgereicht) | **22 von 22 gefangen**; die erste Fassung der Tests ließ vier überleben (die ausblendende Stimme, der Modus, die Wiedergabe, der harte Rücksetzer), zwei Tests wurden ergänzt (Stimme eines Neustarts in einem Duell, Ergebnismusik unter einem späten CHASE), die Kurve einer Probe enthält jetzt ihren Anfangswert (ein Sprung vor dem ersten Schritt blieb sonst unsichtbar), und die redundante Bedingung `not input.playback` ist entfernt (der Plan ist in einer Wiedergabe `OUT`) |
| `tests/music.lua`, `music_state.lua`, `music_final.lua`, `test_music*.py`, `test_final_lap.py` | die Verträge von S4-09, S4-28 und S4-29 | **unverändert grün** (3743 Prüfungen im Plan, 111 im Wechsel) |

### 12.7 Risiken, Nicht-Gemessenes, Freigaben

1. **Nichts gehört.** Die Zahlen sind Messungen am Ausgang der Engine, kein Urteil. **Hörprobe bereit** (nicht im Repository, `build/s430/listening/`): je Strecke drei Auszüge `A_without_n.wav` (kein Duell-Mix), `B_with_n.wav` (mit) und `AB_n.wav` (A, eine Sekunde Stille, B), 30 s ab 6 s vor dem Beginn von `CHASE`; die Aufnahmen sind **nur die Musik** der Engine. **Ohren-Fragen:** (a) sind 2,5 dB „dezent“ und doch zu hören, oder zu wenig/zu viel (`DEPTH_DB`)? (b) ist der Weg nach unten (1,8 s) und besonders der **zurück (4,2 s)** angenehm oder schleppend (`ATTACK`, `RELEASE`)? (c) bleibt die Musik in der letzten Runde mit Duell stark genug (−1,5 dB)? (d) hört man den Beginn von `CHASE` 2 s **nach** dem Beginn des Duells als verspätet? Alles steht in einem Block von `chase_mix.lua` und ist in einer Zeile zu ändern.
2. **Der Maßstab der Deckel ist meine Wahl** (die Eigenbewegung des ruhigsten Rennstücks, Frostfire: Median 0,74 / 90. Perzentil 1,65 dB/s). Er sagt, dass der Weg nicht auffälliger ist als die Musik selbst, nicht, dass er schön ist. Für Frostfire (das ruhigste Stück) liegt der Weg nach unten am Rand.
3. **Die Aufnahmen sind nur die Musik.** „Die Motoren und Reifen treten hervor“ ist eine Rechnung (+2,5 dB gegen die Musik), keine Aufnahme des Gesamtmixes; ein A/B des **ganzen** Mixes verlangt zwei gleiche Rennen, und die KI fährt nicht zweimal gleich. `NOT MEASURED`: der Gesamtmix im Duell; die Lautheit der Musik gegen die der Motoren im echten Duell.
4. **Das echte Feld ist dünn.** Das Rohsignal kennt nur die Läufe von S4-28 und diesem Paket (ein Rennen, fünf **gesetzte** Grollpaare: die KI allein bildet in einem Rennen keinen Groll der Stufe `rival`, S4-28 §10.5); wie oft Menschen im Spiel in `CHASE` kommen, ist `NOT MEASURED`. Dass die Entprellung beim echten Rhythmus kaum etwas ändert (§12.4), gilt für **diese** Daten.
5. **Der Mix setzt die Musik nach 2 s Duell + 1,8 s Weg**: bei einem Duell, das genau 2 s hält, klingt er erst 4 s nach dem Beginn nach, und er bleibt nach dem Ende des Duells noch ≥ 4 s plus Weg zurück (4,2 s): insgesamt etwa 8 bis 14 s Nachklang. Das ist die Entprellung, die S4-28 gewählt hat, und sie schützt vor dem Pumpen; ob sie sich **gut anfühlt**, ist Frage (b).
6. **S4-34** (dynamische Mix-Prioritäten, Peak-Schutz) ist nicht umgesetzt; die Regel „das tiefere der zwei Ducks gewinnt“ gilt nur für die Musik. S4-34 darf sie übernehmen oder ersetzen (`chase_mix.target`, `music_player.level`).
7. **Nicht in der Engine:** der Boxenstopp **im** Duell, `CHAMPIONSHIP` (kein Duell dort), Koop (der Plan liest alle Menschen; der Mix hängt am Plan), die Riff-Rewind-Wiedergabe (Plan `OUT`, Ziel 0), der Neustart mitten im Duell (Lua mit dem echten Koordinator, eine ausblendende Stimme springt nicht). Release-Build: der Mix ist Code, die Entwicklerschalter (`racing.music_chase`, `racing.music_script`, die Zeilen `MUSIC_*`) sind ohne Wirkung (`dev_config`, der Schalter des Rekorders wird einmal gelesen).
8. **Freigaben/Ausnahmen:** **keine nötig.** `game.project` unverändert, kein Gameplay-Freeze berührt, keine Datei außerhalb der Audio-Pfade (die Freeze-Regel in `00-scope-and-safety.md` §5 kennt `music_chase` und `chase_mix_*`); `music_state.lua` nur Kommentare.

### 12.8 Befehle und Rollback

```bash
.cache/ui-qa/bin/python tools/validation/run_lua.py tests/music_chase.lua                   # das Modell, der echte Koordinator, die zufälligen Rennen
printf 'CHASE_SWEEP=true\ndofile("tests/music_chase.lua")\n' > /tmp/sweep.lua && .cache/ui-qa/bin/python tools/validation/run_lua.py /tmp/sweep.lua   # die Tabellen von §12.4
.cache/ui-qa/bin/python -m unittest tests.test_music_chase tests.test_music tests.test_music_state tests.test_final_lap
.cache/ui-qa/bin/python tools/audio_pipeline/chase_evidence.py natural                         # der Maßstab: die Eigenbewegung der Rennstücke
./tools/defold build
S="p6:duel,p20:noduel,p32:duel,p32.5:noduel,p33:duel,p33.5:noduel,p34:duel,p34.5:noduel,p35:duel,p35.5:noduel,p38:duel,p44:pause,p46:resume,p50:noduel,p62:duel,14:noduel"
for t in razorline_riot iron_chorus; do
  .cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py capture --track $t --mode music --out build/s430/${t}_music_a --set racing.audio_music_only=1 --set "racing.music_script=$S" --set racing.music_chase=off
  .cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py capture --track $t --mode music --out build/s430/${t}_music_b --set racing.audio_music_only=1 --set "racing.music_script=$S"
done
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py capture --track razorline_riot --mode musicfield --out build/s430/razorline_riot_musicfield_b --set racing.audio_music_only=1 \
    --set racing.rivalry_preset=mika_blaze:jax_monroe:60,mika_blaze:tex_rivers:60,mika_blaze:kira_pulse:60,mika_blaze:zoe_volt:60,mika_blaze:nia_solara:60
.cache/ui-qa/bin/python tools/audio_pipeline/chase_evidence.py fixture --run razorline_riot_music=build/s430/razorline_riot_music_b:build/s430/razorline_riot_music_a ... --out tests/fixtures/chase_mix_engine_1_14_1.json
.cache/ui-qa/bin/python tools/audio_pipeline/chase_evidence.py listen --a build/s430/razorline_riot_music_a --b build/s430/razorline_riot_music_b --out build/s430/listening/razorline_riot   # die Hörprobe A/B
```

Die Aufnahmen brauchen einen **entsperrten** Bildschirm (`capture` verweigert sonst mit `BLOCKED`). **Rollback:** den Commit zurücknehmen. Nur der Mix, ohne die Werkzeuge: `git checkout <Basis> -- game/core/audio/music.lua game/core/audio/music_player.lua` und `game/core/audio/chase_mix.lua` löschen (die Musik klingt dann im Duell wieder wie vor S4-30: unverändert); **ohne Neubau** für einen Vergleich: `racing.music_chase=off` (nur Debug-Builds). Kein Spielstand, keine Asset- und keine Konfigurationsdatei und kein `game.project` sind berührt.

## 13. S4-31 — Finish, Podium und Meisterschaftsabschluss

Stand 2026-11-27. Die Tabelle aller Ereignisse (jedes mit Quelle, sichtbarem Moment, Überspringen, Wiederholung und Neustart), die Befunde F-21 bis F-28, die Messungen und der Rollback stehen in **`presentation-audio-events.md`**; hier nur, was den Koordinator betrifft:

* **Stinger** (`music.lua` `sting`): drei Regeln, geprüft in `tests/music_presentation.lua` — **ein Stinger zugleich** (`STING_LATE` = 2 s, Priorität `victory` > `reward_unlock` > `new_record`), **einmal je Ergebnis** (`sting_ledger`, Schlüssel `Kennung:Name`, geleert mit einem neuen Rennen), **nur** in der Ergebnismusik und in den Szenen `podium` und `champion` (vorher nur `results`, F-21). `player.release_sting`: ein Stinger, dessen Kontext endet, blendet in `STING_OUT` = 0,25 s aus (vorher `stop`, F-26).
* **Szenen:** `music_scene.defers("CHAMPIONSHIP_CEREMONY")`: der Wechsel in das Finale startet keine Musik (F-28); die Anzeige sagt `champion` oder `podium`.
* **Plan** (`music_state.lua`): unverändert. Der Plan ist im 3D-Finish schon `OUT` (die Szene `podium` des Menüs hat übernommen): die Stinger hängen **nicht** am Plan, sondern an den Momenten der Anzeigen.
* **Entwickler:** `racing.music_script` kennt `results`, `victory`, `record`, `unlock`, `podium`, `champion`, `rewind`, `menu`, `newrace` und die Uhr `t` (Sekunden seit der Flagge); Zeilen `MUSIC_CUE` und `MUSIC_STING` (`racing.audio_state=1`).

Status **PARTIAL** (nichts gehört, der Jubel im Podium nicht gebaut); Details, Zahlen, Risiken: `presentation-audio-events.md`.
