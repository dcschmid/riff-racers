# Sprint 4 (Audio) — S4-02: Audioinventar und Befunde

Stand: 2026-11-22, Basis `HEAD` `de443b5` (Sprint 3 enthalten; nur S4-01 darüber). Paket S4-02 (Teilbereich A, Audit und Schutz). **Dieses Paket ändert keine Laufzeit-, Audio- oder Konfigurationsdatei**; es fügt Werkzeug, Test und Dokumentation hinzu. Kein Engine-Start, kein Hörtest.

Kennzeichnung: **VERIFIED** = in diesem Paket an Dateien/Daten/Läufen belegt; **DOCUMENTED** = aus einem Projektdokument übernommen und hier nicht neu geprüft; `NOT TESTED`, `NOT MEASURED`, `NOT INVENTORIED`, `BLOCKED` wie in den gemeinsamen Regeln.

Zugehörige Lieferungen (alle in `docs/engineering/audio-sprint-4/`):

| Datei | Inhalt |
|---|---|
| `audio-inventory.csv` | **eine Zeile je Audiodatei** (209 Zeilen, 31 Spalten) |
| `audio-registry-usage.csv` | eine Zeile je Klang-ID des Registers (87) |
| `audio-music-assignments.csv` | Musik-Cue → Datei → Szene/Strecke (24 Cues): die **Schutzliste der Musikzuordnung** |
| `inventory-findings.json` | maschinenlesbare Befunde F-001…F-026 mit Zählungen der geprüften Bestände |
| `audio-routing-map.md` | Architekturübersicht: Gruppen, Banken, Stimmen, Ereignisse, Musik, UI, Rewind, Lebenszyklus |
| `tools/audio_pipeline/inventory.py`, `inventory_spotcheck.py`, `tests/test_audio_inventory.py` | der wiederholbare Scan, die unabhängige Stichprobe und ihr Test |

## 1. Kurzbefund

1. **209 Audiodateien** gefunden: 197 in Git, 12 lokale, von Git ignorierte Quell-WAVs der GAF-Musiklieferung (`assets/audio/source/gaf/*-v2.wav`, 332,9 MB). **102** davon spielt das Spiel (Ogg Vorbis, 44,1 kHz, 90 mono / 12 stereo); 72 sind erhaltene WAV-Master dieser Ogg-Dateien, 26 sind Quellen, 7 unbenutzte Altlasten, 2 Dokumentbelege (Tabelle in §2).
2. **Alle Referenzketten sind intakt (VERIFIED):** 174 `.sound`-Komponenten, 171 Bank-Tabelleneinträge, 87 Klang-IDs (102 Asset-Pfade), 24 Musik-Cues, 87 + 72 + 12 Manifesteinträge. **0 defekte Links, 0 Hash-Abweichungen, 0 Dauerabweichungen, 0 Loop-/Gruppen-Widersprüche, 0 Dekodierfehler** in 207 dekodierten Dateien.
3. **Pegel (VERIFIED, gemessen):** Musik `−19,5…−17,9 LUFS` (sehr gleichmäßig um `−18`), SFX/Ambience zwischen `−38` und `−17 LUFS`; höchster True Peak aller Laufzeitdateien **`−3,7 dBTP`** (kein Material über `−3 dBTP`).
4. **Musik:** 12 Ogg-Dateien tragen alle 24 Cues. **Alle sind vorläufig** (lokal erzeugtes ACE-Step, Hörtest ausstehend, **DOCUMENTED**). Die fünf Strecken haben **kein eigenes Final-Lap-Stück** (`final_lap = null`), nur einen Energieanstieg (+1 dB).
5. **Unbenutzte Altlasten:** 7 Ogg-Dateien der ersten Musiklieferung (`music/metal/*/continuous.ogg`), seit `d8eea34` (2026-10-06) unverändert, von keinem Cue mehr benutzt, als „preserved processed audio“ geschützt. Ihre 7 Original-Master (`LicenseRef-Project-Original`) liegen **nicht** auf dem Datenträger und sind per `.gitignore` aus dem Repository ausgeschlossen: nur ihre SHA-256 stehen im Lizenzregister.
6. **Ein Klang ohne Aufrufer:** `industrial_hum` (Bank `iron_chorus`; die Entsprechung `mw_industrial_hum` wird genutzt). Zwei Cues (`menu_continuous`, `results_continuous`) hängen in keinem Slot.
7. **Code-Beobachtungen (VERIFIED):** das Registerfeld `positional` wird von keinem Laufzeitmodul gelesen; die Musik-Stinger (`victory`, `new_record`, `reward_unlock`) haben **keinen Inhalt** in der Welt `metal`; die Audiodokumentation nennt noch Defold 1.14.0/1.13.2 (Pin ist 1.14.1).
8. **Offene Befunde anderer Pakete (DOCUMENTED):** Pegeldifferenz F-13 (−0,11…−0,13 dB RMS, Sprint 3, Ursache offen), Bestätigungston bei jedem Fahrerwechsel (G-09, Sprint 2), kein Hörtest und keine Audio-Aufnahme je Lauf (alle Probe-Läufe mit Null-Gerät).

**Status: PASS** (Abnahmekriterien in §9). Einschränkung: keine Engine-/Hörprüfung (ausdrücklich nicht Teil von S4-02).

## 2. Der Bestand in Zahlen (alles aus `audio-inventory.csv`, gemessen)

### 2.1 Dateien nach Rolle

| Rolle | Dateien | Bedeutung |
|---|---:|---|
| `runtime` | 88 | Ogg, von einer `.sound`-Komponente gespielt (SFX 51, Ambience 28, UI 8, direkte Komponente `cue` 1) |
| `runtime_music` | 14 | 12 Musik-Ogg (Cues) + 2 alte Direktkomponenten (`iron-chorus.ogg` Prototyp, `menu-pulse.ogg` Intro) |
| `master_preserved` | 72 | WAV-Master (16 bit mono, 44,1 kHz) zu den Ogg-Dateien (`vorbis-manifest.json`), geschützt |
| `source_generated` | 17 | GAF-Quellen `assets/audio/source/gaf/*_phrase-v2.wav` (24 bit stereo/mono, 48 kHz-Linie), davon **12 nur lokal** |
| `source_external` | 9 | 3 Freesound-MP3 (CC0), 4 OpenGameArt-WAV (CC0), 2 Kenney-ZIP (CC0, nicht dekodiert) |
| `unreferenced` | 7 | `music/metal/*/continuous.ogg` (siehe F-001…F-007) |
| `doc_evidence` | 2 | `docs/ui-fifth-iteration/evidence/*.wav` (Belege, nicht produktiv) |
| **Summe** | **209** | 197 in Git, 12 ignoriert |

Codecs: Vorbis 109, PCM 16 bit 78, PCM 24 bit 17, MP3 3, ZIP 2. Gesamtgröße 429,8 MB (Laufzeitdateien 30,6 MB, davon Musik 28,1 MB). **Alle** Laufzeitdateien: 44,1 kHz; Kanäle 90 mono, 12 stereo (genau die 12 GAF-Musikstücke; die Direktkomponenten `iron-chorus.ogg`, `menu-pulse.ogg` und alle SFX/Ambience sind mono). Bitraten 86…192 kbit/s.

### 2.2 Laufzeitdateien nach Kategorie (je Datei einmal je Kategorie gezählt)

| Kategorie | Dateien | davon Schleife | Dauer (s) | Integrierte Lautheit LUFS (min / Median / max) | True Peak max (dBTP) | KiB |
|---|---:|---:|---|---|---:|---:|
| sfx | 51 | 14 | 0,18–2,00 | −36,6 / −30,0 / −18,2 (n = 30) | −9,4 | 554 |
| ambience | 28 | 20 | 0,40–16,00 | −38,4 / −30,9 / −17,5 (n = 27) | −8,7 | 1836 |
| ui | 8 | 0 | 0,16–0,40 | −29,5 / −28,4 / −27,2 (n = 2) | −11,9 | 56 |
| music (Cues) | 12 | 10 | 36,92–199,58 | −19,5 / −18,0 / −17,9 (n = 12) | −3,7 | 27 342 |
| music (alte Direktkomponenten) | 2 | 1 | 0,75–6,49 | −28,8 / −26,6 / −24,4 | −3,8 | 67 |
| sfx (Direktkomponente `cue`) | 1 | 0 | 0,07 | nicht messbar (< 0,4 s) | −14,6 | 4 |

Dateien unter 0,4 s haben keine integrierte Lautheit (Messfenster 400 ms); ihr Peak steht in der Tabelle. Die Zählung „Dateien“ ist eine Sicht auf Dateien, nicht auf Klang-IDs (acht Ogg-Dateien tragen je zwei IDs, siehe F-017…F-024).

### 2.3 Register, Banken, Komponenten

* Register `sounds.json`: **87 IDs** (sfx 45, ambience 34, ui 8) auf 79 verschiedenen Asset-Pfaden; 5 IDs mit `variants` (`collision_light|medium|heavy`, `steam_vent`, `mw_steam_vent`). Status der statischen Suche (`audio-registry-usage.csv`): 80 direkt im Code/in den Daten benannt, 6 nur über dynamische Präfixe (`drift_charge_1..3`, `landing_light`, `landing_heavy`, `collision_light`: gebaut aus `"drift_charge_"..tier`, `"landing_"..weight`, `"collision_"..weight`), **1 ohne Aufrufer** (F-015).
* Komponenten: 174 `.sound` = 171 Bank-Komponenten (race 99, metal_world_1 28, iron_chorus 12, ui 8, Musik 24) + 3 Direktkomponenten (`game/main/music.sound`, `game/ui/common/cue.sound`, `game/ui/common/pulse.sound`). Anbringung je Collection: `audio-routing-map.md` §3.
* Gruppen der Komponenten: sfx 97+1, ambience 42, music 24+2, ui 8.

## 3. Fundorte

| Pfad | Inhalt |
|---|---|
| `assets/audio/processed/{kart,gameplay,race,weather,worlds,ui}/` | Laufzeit-Ogg + erhaltene WAV-Master, aus `assets/audio/recipes.json` |
| `assets/audio/processed/gaf/` | 5 GAF-Ambience-Ogg (`ambient_arena|scrapyard|cathedral|forge|frostfire`) |
| `assets/audio/processed/music/gaf/` | 12 Musik-Ogg (7 allgemein + 5 Strecken) |
| `assets/audio/processed/music/metal/<id>/continuous.ogg` | 7 Altdateien der ersten Lieferung (unbenutzt) |
| `assets/audio/source/{opengameart,freesound,kenney}/` | CC0-Rohquellen (unveränderlich laut `AUDIO_ASSETS.md`) |
| `assets/audio/source/gaf/` | GAF-Quell-WAVs (5 Ambience in Git, 12 Musik lokal ignoriert, 332,9 MB) |
| `assets/processed/{iron-chorus.*, ui/menu-*.*}` | Prototyp-/Intro-Klänge der Shell (Direktkomponenten) |
| `assets/audio/licenses/`, `assets/licenses/registry.json`, `docs/audio-production/` | Herkunft, Lizenzen, Erzeugungsdaten (Seeds, Prompts, Modell-Hashes), Schutzlisten |
| `game/content/audio/` | Register (`sounds.json`, `music.json`, `surfaces.json`, `engines.json`, `worlds/*.json`) und **generierte** Dateien (`*.lua`, `banks/`, `music_banks/`) |
| `game/core/audio/` | Laufzeit (19 Module, 1242 Zeilen); `presentation.lua` ist **kein Audio** (Shader-Palette, S4-01) |
| `game/core/rewind/audio.lua`, `game/ui/**/audio.lua`, `game/ui/*/cues.lua`, `game/app/{audio_startup,pause_flow,preferences}.lua` | Rewind-, UI- und Shell-Anbindung |
| `tools/audio`, `tools/audio_pipeline/`, `tools/soundtrack/`, `tools/defold_audio.py`, `tools/validation/audio_probe.py` | Erzeugung, Prüfung, Messung |

## 4. Schutzliste — vorhandene, funktionierende Musikzuordnung

**Diese Zuordnung darf kein Sprint-4-Paket ändern, ohne das hier zu begründen** (Stand: `audio-music-assignments.csv`, Hash = SHA-256, erste 12 Stellen). Quelle der Zuordnung: `game/content/audio/music.json` (`worlds.metal`, `tracks`, `cues`); Routing: `game/core/audio/music_scene.lua`.

| Ogg-Datei (`assets/audio/processed/music/gaf/`) | Dauer s | LUFS | TP dBTP | SHA-256 | Cues → Slot |
|---|---:|---:|---:|---|---|
| `w01_01_iron_chorus.ogg` | 146,72 | −18,0 | −4,1 | `c96a88b49685…` | `iron_chorus_continuous/_main/_preview` → Strecke Iron Chorus |
| `w01_02_razorline_riot.ogg` | 192,14 | −19,0 | −4,2 | `f4bb930acc68…` | `razorline_riot_*` → Razorline Riot |
| `w01_03_into_the_cathedral.ogg` | 199,58 | −18,1 | −5,2 | `b44a2dedc14f…` | `cathedral_of_ash_*` → **Into the Cathedral** |
| `w01_04_thunderforge.ogg` | 176,00 | −18,0 | −5,9 | `0eb0b2f956db…` | `machine_reign_*` → **Thunderforge** |
| `w01_05_frostfire_run.ogg` | 145,82 | −19,1 | −4,0 | `c2213539ab51…` | `frostfire_run_*` → Frostfire Run |
| `global_main_menu.ogg` | 36,92 | −17,9 | −4,6 | `db456ca2e4ee…` | `menu_main` (Slot `menu_music`), `menu_continuous` (kein Slot) |
| `global_garage.ogg` | 43,20 | −17,9 | −5,0 | `ed866f06db66…` | `global_garage` (`garage_music`) |
| `global_championship.ogg` | 41,74 | −18,3 | −4,0 | `1ebabd5fb232…` | `global_championship` (`championship_music`) |
| `global_results.ogg` | 37,18 | −18,0 | −4,7 | `dc29c190951e…` | `results_main` (`results_music`), `results_continuous` (kein Slot) |
| `global_podium.ogg` | 69,84 | −18,0 | −7,3 | `3e4ee92d549b…` | `global_podium` (`podium_music`), **ohne Schleife** |
| `global_champion.ogg` | 124,80 | −18,0 | −6,4 | `4b79401b6431…` | `global_champion` (`champion_music`), **ohne Schleife** |
| `global_riff_rewind.ogg` | 44,30 | −19,5 | −3,7 | `f944ac081082…` | `global_riff_rewind` (`rewind_music`) |

Alles weitere, das als funktionierend gilt und **erhalten** bleibt (Quelle: `docs/audio.md`, `docs/AUDIO_SOUNDTRACK_INTEGRATION.md`, `docs/audio-production/`, Code):

* **ACE-Step-Bestand:** die 12 Musik-Ogg oben, die 5 Ambience-Ogg `assets/audio/processed/gaf/*` und ihre Quellen `assets/audio/source/gaf/*` (Rohdaten und Master-Archiv in `../game-audio-forge/output/riff-racers-v2`). Erzeugung (Seeds, Prompts, Modell-Hashes, `gaf_commit` `35b45f1…`, ACE-Step `de858d8…`, SA3 `4259362…`) in `docs/audio-production/{catalog,takes,prepared,environment}.json`.
* **Überblendungen:** Zwei-Stimmen-Cosinus-Überblendung, Duck −3 dB, Stinger-Struktur, Menü-Bett halten, Vorschau (Details `audio-routing-map.md` §6.3).
* **Szenenrouting:** `music_scene.lua` (Szene → Slot, Erbe von `SETTINGS/ASSISTS/CONTROLS/HELP/CREDITS`, Ausnahme Podium/Champion/Rewind von `audio.menu_music`).
* **Riff-Rewind-Pfad:** Cue `global_riff_rewind` über `game/main/rewind.lua`, Klänge in `game/core/rewind/audio.lua`, Test `tests/rewind_music.lua`.
* **UI-Audiopfade:** 8 UI-IDs (`ui`-Bank), `game/ui/common/audio.lua`, `…/results/cues.lua`, `…/championship/audio.lua`, `…/coop/cues.lua`, Direktkomponenten `#pulse`/`#cue`.
* **Erhaltene Verarbeitungsergebnisse:** 82 + 7 ursprüngliche Ausgaben (`docs/audio-production/preserved-processed-audio.json`, `changed_original_files: []`).
* **Gruppen/Kategorien** mit gespeicherten Pegeln (`audio.master|music|sfx|ambience|ui`), `audio.menu_music`, `audio.dynamic_music`, `audio.mute_unfocused`.
* **Streaming bleibt aus** (`sound.stream_enabled = 0`, Entscheidung des Inhabers).

Spalte `protection` in `audio-inventory.csv` weist je Datei die Schutzart aus: `preserved_processed_audio` (89 Dateien: die 82 ursprünglichen Ausgaben + 7 Altmusik; die Altmusik ist per Pfad zugeordnet, ihre Zahl 7 stimmt mit dem Schutzdokument überein, `NOT VERIFIED` per Hash, weil das Manifest sie nicht mehr listet), `immutable_source` (9), `ace_step_selected_take` (34).

## 5. Markierte Pfade

| Gesucht | Wo | Beleg |
|---|---|---|
| ACE-Step-Tracks | 12 Musik-Ogg + 12 Quell-WAVs (`provisional`), 5 Ambience (SA3, `provisional`) | `audio-inventory.csv` Spalten `generator`, `review_status`; `audio-music-assignments.csv` |
| Überblendungen | `game/core/audio/music_player.lua`, `music.lua`, `music_banks.lua` | `audio-routing-map.md` §6.3; Test `tests/music.lua` (`MUSIC CONTRACT PASS`) |
| Riff-Rewind | Musik `global_riff_rewind`; Klänge `game/core/rewind/audio.lua` | `audio-routing-map.md` §8; Test `tests/rewind_music.lua` (`REWIND MUSIC PASS`) |
| UI-Audio | `ui`-Bank (8 IDs), `game/ui/**`, `pause_flow.lua`, `audio_startup.lua` | `audio-routing-map.md` §7 |
| Gruppen/Loops/Pause | `service.lua`, `voices.lua`, `session.lua` | `audio-routing-map.md` §2–§4 |

## 6. Befunde

### 6.1 Aus dem Scan (VERIFIED, `inventory-findings.json`)

| ID | Art | Befund | Wirkung / Einordnung |
|---|---|---|---|
| F-001…F-007 | `orphan` (warn) | 7 Ogg `assets/audio/processed/music/metal/{cathedral_of_ash,frostfire_run,iron_chorus,machine_reign,menu,razorline_riot,results}/continuous.ogg`: von keinem `.sound`, Register-Eintrag oder Cue benutzt; seit `d8eea34` (2026-10-06) getrackt, 1 Commit | Altmusik der ersten Lieferung (`docs/music-handoff.md` nennt den Pfad); durch GAF-Cues ersetzt, aber **geschützt**. Nicht löschen. Größe zusammen **31,4 MB** im Repository; keine Collection referenziert sie, im Defold-Archiv sind sie daher voraussichtlich nicht enthalten (`NOT VERIFIED`: Archivinhalt nicht geprüft; S4-36) |
| F-008…F-014 | `source_missing` (warn) | 7 registrierte Master `assets/audio/source/mureka/**/*.wav` (`LicenseRef-Project-Original`) sind **nicht auf dem Datenträger**; der Pfad ist per `.gitignore:41` ausgeschlossen | Nur SHA-256 im Lizenzregister und in `music.json`. Für die Lizenz-Abnahme (S4-09, S4-40) entscheidend, ob die Originale beim Inhaber liegen. Bis dahin: keine Neuherstellung dieser Stücke möglich |
| F-015 | `unreferenced_sound_id` (warn) | `industrial_hum` (Bank `iron_chorus`) wird nirgends benannt (statische Suche über `game/`); Datei `iron_chorus/industrial_hum.ogg` wird von `mw_industrial_hum` weiterverwendet | zwei geladene, nie gespielte Komponenten in der Bank `iron_chorus` (`a_industrial_hum_0_0/1`). Dynamisch gebaute IDs würde die Suche nicht sehen |
| F-016 | `local_only_file` (info) | 12 GAF-Quell-WAVs nur lokal (ignoriert), Summe 332,9 MB (317,5 MiB) | kein Verlust: Roh-/Master-Archiv in `../game-audio-forge/output/riff-racers-v2`; SHA im Lizenzregister und `music/manifest.json` (Hash-Abgleich ohne Abweichung) |
| F-017…F-024 | `shared_asset` (info) | 8 Ogg-Dateien in `worlds/iron_chorus/` tragen je zwei Register-IDs (`crowd_distant`/`mw_crowd_distant` …) | gewollte Wiederverwendung (Iron-Chorus-Bank und `metal_world_1`); keine Dubletten im Dateisystem: **0 Dateien mit gleichem SHA-256** |
| F-025, F-026 | `unassigned_cue` (info) | `menu_continuous`, `results_continuous` hängen in keinem Welt-/Strecken-Slot | Dateien sind dieselben wie `menu_main`/`results_main`; die Bank `music_menu`/`music_results` lädt beide Komponenten |

**Geprüft und ohne Befund** (jeweils mit Bestandsgröße, `inventory-findings.json` → `summary.checked`): defekte Verweise (`.sound`→Datei 174, Bank-Tabelle→`.sound` 171, Register→Ogg 102, Cue→Ogg 24, Manifeste 87 / 72 / 12), Hash- und Dauerabweichungen gegen die drei Manifeste, `peak_db`-Abweichung der 69 WAV-Manifesteinträge (> 0,15 dB), Loop- und Gruppen-Widersprüche zwischen Register und `.sound`, Dekodierfehler (207 Dateien), Laufzeit-WAV, True Peak über −1 dBTP, identische Dateiinhalte, getrackte Dateien, die fehlen.

### 6.2 Aus dem Code und den Daten (VERIFIED)

| ID | Befund | Beleg |
|---|---|---|
| C-01 | Das Register-Feld `positional` (29 IDs `true`) wird von **keinem** Laufzeit-Lua gelesen; Raumwirkung entsteht nur aus `pan`/`gain`, die Aufrufer berechnen | `grep positional game tools/audio_pipeline tests`: kein Treffer außer einem fremden Kommentar |
| C-02 | **Stinger ohne Inhalt:** Hooks `victory`, `new_record`, `reward_unlock` rufen `music.sting(name)`, das `world.<name>_sting` sucht; `music.json` → `worlds.metal` hat nur die 7 Slots `menu/results/garage/championship/podium/champion/rewind` | `music.lua` (`M.sting`), `music.json` |
| C-03 | **Kein Final-Lap-Stück:** `tracks.*.final_lap = null` bei allen 5 Strecken; die letzte Runde ändert nur die Energie (+1 dB, 0,4 s geglättet) und lädt die Ergebnis-Bank vor | `music.json`, `music.lua` (`enter_final_lap`) |
| C-04 | Pausenverhalten: Rennpause pausiert `race` + Weltbank und `music.pause` nur im Modus `race`/`final`; UI-Bank und Menümusik laufen weiter; `sound.pause("#music")` der Shell gehört zum Prototyp-Riff | `session.lua`, `music.lua`, `shell.lua:63` |
| C-05 | Das Intro-Pulsgeräusch (`menu-pulse.ogg`, `#pulse`) und die Streckenvorschau laufen in der Gruppe `music`; steht der Musik-Regler auf 0, entfallen sie (Wirkung der Gruppe, nicht gehört) | `pulse.sound` (`group: "music"`), `pause_flow.lua` |
| C-06 | Fester Stimmendeckel 33 (`voices.lua`) liegt unter `sound.max_sound_instances = 48`; Registerprioritäten 10…100 | `voices.lua`, `game.project` |
| C-07 | Dokumentationsstand: `docs/audio.md` nennt „Defold 1.14.0“, Kommentare in `service.lua` nennen 1.13.2; Pin ist 1.14.1 | `docs/audio.md`, `service.lua`, `tools/defold-version.json` |
| C-08 | Überholte Aussage in `docs/audio-production/AUDIT.md` (2026-11-08): „Riff Rewind has no runtime implementation“, „pit duck absent“ — beides ist inzwischen vorhanden (`game/main/rewind.lua:14`, `game/core/rewind/audio.lua`, `game/core/audio/pit.lua`) | Dateien |
| C-09 | Fahrerwechsel/Ergebnis-Schritte bilden auf `confirm` bzw. `challenge_complete` ab (`championship/audio.lua`: `driver_selected`→`confirm`, Gain 0,55) | `game/ui/championship/audio.lua` |

### 6.3 Aus Projektdokumenten (DOCUMENTED, nicht neu geprüft)

| ID | Befund | Quelle |
|---|---|---|
| D-01 | **F-13:** RMS auf HEAD (Sprint 3) liegt 0,11…0,13 dB unter der Basis, Ursache offen, Spitzen überlappen, 0 übersteuerte Samples | `docs/engineering/vfx-sprint-3/10-regression-tests.md` A.5.4/A.6, `11-open-issues.md` D-08, M-05 |
| D-02 | **G-09:** Fahrerwechsel spielt `confirm` bei jedem Schritt, bei gehaltener Taste bis zu 10×/s; „nicht gehört, nicht geändert“ | `docs/engineering/ui-ux-sprint-2/11-open-issues.md` |
| D-03 | Alle UI-Sprint-2-Läufe mit `sound.device=null`; kein Hörtest | `…/ui-ux-sprint-2/11-open-issues.md` |
| D-04 | OPEN-10: `audio-smoke` wurde im Defold-1.14.1-Sprint ausgelassen (Standard-Audiogerät), Per-Voice-Probe separat belegt | `docs/engineering/defold-1.14.1/09-open-issues.md` |
| D-05 | Der Defold-Recorder nimmt unter Linux **kein Audio** auf; Ton läuft über eine PipeWire-Null-Senke (`rr_capture`) | `docs/engineering/sprint-6/08-audio-capture.md` |
| D-06 | **Alle** GAF-Takes sind vorläufig: Genre, Stimmenreste (Vokal/Growl/Chor), Riff-Identität, Phrasenschleifen nicht freigegeben; 72 konvertierte Bestandsklänge und 5 Ortsbetten „still require human comparison“; keine Steam-Deck- und keine subjektive Hörfreigabe | `docs/audio-production/LISTENING.md`, `docs/AUDIO_SOUNDTRACK_INTEGRATION.md` |
| D-07 | `sound.stream_enabled = 0` ist Beschluss des Inhabers; frühere Streaming-Freigabe nicht wiederverwenden | Projektnotiz zur Audiolieferung 2026-11-08 |

## 7. Nachweise und Tests (Messbedingungen)

Umgebung: Fedora 44, Kernel 7.3.4-200, Ryzen AI 9 HX 370 (Wayland-Sitzung), Python 3.14.10 (Systempython), ffmpeg/ffprobe 8.1.3; Arbeitsverzeichnis `/home/danielschmid/dev/github/riff-racers` auf Branch `feat/sprint4-audio-forge`.

| # | Prüfung | Befehl | Ergebnis |
|---|---|---|---|
| 1 | Dateiscan, Messung, Registerabgleich | `python3 -I tools/audio_pipeline/inventory.py` | 209 Dateien, 207 dekodiert, 26 Befunde (warn 15, info 11, **fail 0**); Laufzeit ≈ 30 s (4 Threads) |
| 2 | Wiederholbarkeit | Scan zweimal, `md5sum -c` der vier Ausgabedateien | **identisch** (4/4 OK) |
| 3 | Unabhängige Stichprobe | `python3 -I tools/audio_pipeline/inventory_spotcheck.py` | 83 WAV mit dem Standardbibliotheksmodul `wave` (Format, Dauer, Sample-Peak, SHA-256): **0 Abweichungen**; 22 von 109 Ogg per Rohdekodierung (Dauer, Peak): **0 Abweichungen** |
| 4 | Werkzeugtest | `python3 -W error -m unittest tests.test_audio_inventory` | 3 Tests OK: Messung/Rollen, **eingeschleuste Fehler** (veralteter Manifest-Hash, defekter `.sound`-Verweis, gelöschte getrackte Datei, unbenutzte Datei werden gefunden), Byte-Gleichheit zweier Läufe |
| 5 | Bestehende Audio-Python-Tests | `.cache/ui-qa/bin/python -m unittest tests.test_audio_pipeline tests.test_audio_pit tests.test_defold_audio tests.test_music tests.test_soundtrack_catalog tests.test_tyre_sounds tests.test_vorbis tests.test_audio_inventory` | 27 Tests **OK** (10,6 s). Im Systempython scheitern `test_music`/`test_vorbis` am fehlenden Modul `soundfile`: Umgebungs-, kein Spielfehler (die Prüfumgebung ist `.cache/ui-qa`, wie `./tools/validate`) |
| 6 | Bestehende Audio-Lua-Module | Lauf über `tools/validation/lua_suite.run_source` | `audio` PASS (Lebenszyklus, Stimmenlimits, Pause, Kontakte, Motorglättung, Hooks), `audio_tyres` PASS, `music` + `rewind_music` PASS, `weather_audio` PASS (20 Prüfungen) |
| 7 | Schnellvalidierung | `./tools/validate --quick` (mit allen Dateien dieses Pakets im Baum) | **PASS** (kein Release-Gate): „VALIDATION PASS (QUICK …)“, 575 Python-Tests OK (572 + 3 neue), 269 s Wandzeit; 17 langsame Simulationsmodule und 2 lange Testdateien laut Ausgabe übersprungen |
| 8 | Freeze-Prüfung | die drei Befehle aus `00-scope-and-safety.md` §5, gegen den gestageten Stand | **0 / 0 / 0 Treffer** (keine Datei außerhalb der S4-Pfade, keine Datei in Sperrzonen, keine in Gameplay-Pfaden); `game.project` SHA-256 `ce8129984f02d4da…` unverändert |

Nicht getestet: `./tools/defold build`, `./tools/defold audio-smoke`, Engine-Start, Hörtest (**NOT TESTED**; Baseline ist S4-03).

## 8. Offene Punkte, Risiken, Übergaben

| Thema | Übergabe an |
|---|---|
| Lebende Komponenten-/Stimmenzahlen, `max_component_count`-Semantik, Spitzenlast | S4-03 (Baseline), S4-14/S4-15, S4-39 |
| Ereigniskatalog vollständig (Auslöser, Nutzdaten, Besitzer) | S4-10 |
| Fehlende Klänge (Sprung/Flug getrennt, Publikum je Strecke, Boxenstopp-Details, Menü-Varianten …) und Prioritäten | S4-05 (Lückenmatrix auf Basis von `audio-registry-usage.csv` und §6) |
| 7 fehlende Original-Master (F-008…F-014), 12 lokale Quell-WAVs | S4-09 (Lizenz-/Quellenprüfung), S4-40 (Rollback) |
| Altmusik 31,4 MB (F-001…F-007), Archivgröße prüfen | S4-36 (nur nach Freigabe, geschützt) |
| Stinger-Inhalt (C-02), Final-Lap (C-03), `positional` (C-01) | S4-31 / S4-29 / S4-13 |
| F-13 Pegelunterschied, G-09 Bestätigungston | S4-03 (Baseline), S4-32 |
| Aktualisierung von `docs/audio.md` (Defold-Etikett) und `docs/audio-production/AUDIT.md` (überholte Aussagen) | S4-40 (Abschlussbericht) — **hier nicht geändert**, weil ältere Lieferdokumente erhalten bleiben |

Freigaben: **keine nötig** (kein `game.project`, kein Manifest, keine fremde Datei).

## 9. Abnahmekriterien

* [x] **Ein Inventareintrag pro produktiver Audiodatei** — `audio-inventory.csv`: 209 Zeilen, davon 102 Laufzeitdateien; 207 dekodiert und vermessen, 2 ZIP-Archive nur gelistet. **Architekturübersicht** — `audio-routing-map.md`.
* [x] **Bestehende funktionierende Musikzuordnungen als Schutzliste** — §4 und `audio-music-assignments.csv` (24 Cues, 12 Dateien mit SHA-256).
* [x] Reproduzierbarer Dateiscan (Prüfung 1, 2, 4) und Stichproben-Dekodierung (Prüfung 3).
* [x] Dubletten, defekte Links, fehlende Sounds, bekannte Bugs als Befunde mit Beleg statt Vermutung (§6).

## 10. Rollback

Dieses Paket fügt nur Dateien hinzu (Werkzeug, Test, Dokumente, CSV/JSON). Zurück mit `git revert <Commit>`; es gibt keine Laufzeitfolge. Die Ausgaben lassen sich jederzeit mit `python3 -I tools/audio_pipeline/inventory.py` neu erzeugen (überschreibt nur die vier Ausgabedateien im Ordner `docs/engineering/audio-sprint-4/`).
