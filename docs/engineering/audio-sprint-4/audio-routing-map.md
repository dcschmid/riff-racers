# Sprint 4 (Audio) — S4-02: Architekturübersicht und Routing-Karte

Stand: 2026-11-22, Basis `HEAD` `de443b5` (Sprint 3 ist enthalten). Gelesen wurden die tatsächlichen Dateien (Modul in Klammern); **nichts davon wurde geändert und nichts davon wurde in einem Engine-Lauf gehört** (`NOT TESTED`: kein Engine-Start in diesem Paket). Zahlen aus Dateien/Daten sind gezählt; Verhalten steht so, wie der Code es beschreibt.

Zu diesem Dokument gehören: `01-audio-audit.md` (Befunde, Schutzliste), `audio-inventory.csv` (eine Zeile je Datei), `audio-registry-usage.csv` (eine Zeile je Klang-ID), `audio-music-assignments.csv` (Musik-Cue → Datei → Szene) und `inventory-findings.json` (Befunde F-001…F-026).

## 1. Schichten

```
Inhalt (von Hand gepflegt)                        Erzeugt (nicht von Hand ändern)                 Laufzeit (game/core/audio)
─────────────────────────                         ────────────────────────────────                ───────────────────────────
content/audio/sounds.json  (87 Klang-IDs)    ──►  sounds.lua, banks.lua, banks/*.sound (171)  ──► service.lua   Kategorien, Spielen, Schleifen, Hooks
content/audio/music.json   (24 Cues, 5 Tracks)──► music.lua, music_banks/*.collection (34)    ──► voices.lua    Stimmen-Pool, Prioritäten, Pause
content/audio/surfaces.json, engines.json    ──►  surfaces.lua, engines.lua                   ──► session.lua   bindet Rennen: Motor, Feedback, Ambience, Wetter, Reifen
content/audio/worlds/<track>.json            ──►  worlds/<track>.lua                          ──► music*.lua    Koordinator, Player, Bank-Lader, Szenenrouting
assets/audio/recipes.json, processed/*.wav   ──►  processed/*.ogg + vorbis-manifest.json
tools/audio_pipeline/content.py, vorbis.py, music.py, dsp.py, bell.py, skid.py   (Generatoren)
```

Der Generator (`tools/audio_pipeline/content.py`) schreibt aus `sounds.json` und `music.json` die Lua-Tabellen, die Bank-Tabelle und je Stimme eine `.sound`-Komponente (`a_<id>_<variante>_<stimme>.sound`, Musik `m_<cue>.sound`); `tools/audio_pipeline/vorbis.py` erzeugt aus den WAV-Mastern die Ogg-Laufzeitdateien (`libvorbis`, Qualität 6, 44,1 kHz). **Die Laufzeit spielt nie ein WAV**: alle 102 von `.sound`-Komponenten referenzierten Dateien sind Ogg (`audio-inventory.csv`, Rolle `runtime`/`runtime_music`; Befund `wav_at_runtime`: 0).

## 2. Gruppen und Pegel

Defold-Gruppen sind die vier Kategorien plus die native Hauptgruppe; Gruppenname = `group:` in der `.sound`-Komponente.

| Gruppe | `.sound`-Komponenten (gezählt) | Wer setzt den Pegel | Ausgeliefert als |
|---|---:|---|---|
| `master` | — (native Gruppe, kein Komponentenfeld) | `service.set_category_volume("master")` → `sound.set_group_gain(hash("master"))`; **0 bei unfokussiertem Fenster**, wenn `audio.mute_unfocused` (`service.focus_gain`, `preferences/runtime.lua`) | Einstellung `audio.master` |
| `sfx` | 97 (+1 `game/ui/common/cue.sound`) | `set_category_volume("sfx")`; weitergegeben erst, wenn eine angehängte Bank die Kategorie trägt | `audio.sfx` |
| `ambience` | 42 | wie `sfx` | `audio.ambience` |
| `ui` | 8 | `set_group_gain(hash("ui"))` direkt | `audio.ui` |
| `music` | 24 (+2: `game/main/music.sound`, `game/ui/common/pulse.sound`) | `set_group_gain(hash("music"))` direkt; zusätzlich `state.mix` (0, wenn „Menümusik“ aus und Menü-Szene) | `audio.music`, `audio.menu_music`, `audio.dynamic_music` |

* Speicherung/Vorschau: Schieberegler stehen in `game/core/preferences/schema.lua` (Schlüssel `audio.master|music|sfx|ambience|ui|menu_music|dynamic_music|mute_unfocused`); `game/app/preferences.lua` ruft `set_category_volume` je Kategorie (Eigentümer: Sprint 2, nur lesen). Beim Hängen einer Bank setzt `service.attach` den Gruppenpegel jeder in der Bank vorkommenden Kategorie (`bank.categories`).
* **Gain-Kette einer Stimme** (`service.play`): Registry-Gain × Zufallsstreuung (`gain_min..gain_max`, deterministischer Zufall `voices.random`, Seed 731) × Aufrufpegel (`options.gain`, 0..2) → Komponenten-Gain; Gruppenpegel danach durch Defold; `sound.use_linear_gain=1` (`game.project`) → die Werte sind linear. **Einmalklänge** setzen Gain/Pan/Speed in `sound.play(...)`; **gesteuerte** Stimmen (Schleifen und Musik) setzen sie mit `go.set(url,"gain"|"speed"|"pan")` auf ihrer eigenen Komponente (eine Komponente je Stimme, weil Gain/Pan/Speed sonst für jeden Klang der Komponente gelten, `voices.lua`-Kopfkommentar).
* Pegel der Klang-Daten (gemessen, `audio-inventory.csv`; Details in `01-audio-audit.md` §2): Musik `-19,5…-17,9 LUFS`, SFX `-36,6…-18,2 LUFS` (30 messbare von 51), Ambience `-38,4…-17,5 LUFS`; höchster True Peak aller Laufzeitdateien `-3,7 dBTP`.

## 3. Banken, Komponenten, Lebensdauer

Eine **Bank** ist eine Menge von Komponenten in einer Collection; `service.attach(bank, prefix)` merkt Präfix und Kategorien, `release_bank` stoppt ihre Stimmen. Komponentenzahlen aus `banks.lua`, Anbringung aus den `.collection`-Dateien (gezählt).

| Bank | Klang-IDs | Komponenten | Hängt in | Gebunden von / gelöst von |
|---|---:|---:|---|---|
| `ui` | 8 | 8 | `game/app/app.collection` (dauerhafte Shell) | `game/app/controller.script` `audio.attach("ui","app:/app#")` / `audio.detach("ui")` beim Beenden |
| `race` | 47 (45 SFX + 2 Ambience: `wx_rain_light`, `wx_rain_heavy`) | 99 | `game/main/main.collection` und alle vier `race_*.collection` | `audio/session.lua` `audio.attach("race","main:/main#")` / `session.stop` → `audio.detach("race")` |
| `iron_chorus` | 9 | 12 | `game/main/main.collection` (Iron Chorus) | `session.new`: Bank-Name aus `session.world.audio.bank` |
| `metal_world_1` | 23 | 28 | `race_cathedral_of_ash`, `race_frostfire_run`, `race_machine_reign`, `race_razorline_riot` | wie `iron_chorus` |
| `music_<cue>` (17 Banken) | 24 Cues | 24 (1–2 je Bank) | **dynamisch** (`collectionfactory`) in der Shell, Präfix `app:/app#` | `music_banks.lua`: `ensure` lädt async, `release` löscht, Entladen 2 Frames später; `retain` behält nur Banken des laufenden/auslaufenden/Menü/Sting/Preload-Cues |

* Je Rennen sind gleichzeitig angehängt: `ui` (8) + `race` (99) + Weltbank (12 bzw. 28) + die geladenen Musikbanken ⇒ **119 bzw. 135 statische Komponenten** plus 1–2 je geladener Musikbank. Das Projekt erlaubt `sound.max_component_count = 192`; ob dieses Limit pro Collection oder pro Welt zählt und wie viele Komponenten **zur Laufzeit** leben, ist **`NOT MEASURED`** (Messung: S4-14/S4-39; keine `game.project`-Änderung).
* `iron_chorus` und `metal_world_1` tragen dieselben acht Ogg-Dateien unter je einer eigenen ID (`crowd_*`/`mw_crowd_*` …): 8 geteilte Assets, Befunde F-017…F-024.

## 4. Stimmen, Prioritäten, Pause (`voices.lua`, `service.lua`)

| Regel | Wert / Verhalten |
|---|---|
| Stimmen je Kategorie (`voices.limits`) | `sfx 20`, `ambience 11` (8 bis zum Nachtrag zu S4-25: Platz für das Wetter, `08-metal-world-soundscapes.md` §16.4), `ui 2`, `music 3`; **fest 33 in Summe** (`allocate`: `M.count()>=33`; die Grenzen ergeben 36, der Deckel bleibt) |
| Stimmen je ID (`max_voices`) | 49 IDs mit 1, 34 mit 2, 2 mit 3 (`wx_splash`, `tyre_lockup`), 1 mit 4 (`tyre_skid`), 1 mit 6 (`engine_opponent`: vier Rivalen auf voller Stärke und zwei Reservestimmen für die, die gerade ausblenden, S4-15) |
| Verdrängung | ist die Kategorie oder die Summe voll, wird die Stimme mit **niedrigster Priorität** unter der neuen gestoppt (bei voller Kategorie nur in ihr); gibt es keine, wird der **neue** Aufruf verworfen (`evictions` gezählt) |
| Prioritäten (`priority`) | 100 Motor (`engine_low/high`); 95 Countdown/Go/Runde/Ziel; 90 alle UI; 80 Boost; 70 Oberfläche, Glocke, Boxen; 65 Drift/Sprung/Landung; 64 `tyre_skid`; 62 nasse Reifen/Schnee; 60 Kollision, Spritzer; 58 Lockup; 48 Bremsscheibe; 45 Schleifen der Bande (`scrape`); 30 Gegnermotor; 15/12/10 Ambience |
| Cooldown | je Schlüssel `bank:id[:owner]`, nur Einmalklänge (`cooldown` 0…6 s) |
| Eigentümer-Schleifen | `start_loop(id, owner)`: gleiche ID + Eigentümer **nutzt dieselbe Stimme** wieder (`voices.owners`); Aufrufe ohne Eigentümer sind nicht erlaubt (`assert`) |
| Lebensdauer Einmalklang | `expires = Zeit + duration/Pitch + 0,15 s`; **Musik** endet über den nativen Abschluss-Callback |
| Pause | `pause_bank(bank, paused)` pausiert alle aktiven Stimmen der Bank (`sound.pause`) und verlängert deren `expires`; neue Aufrufe in eine pausierte Bank liefern nichts. Rennpause pausiert **`race` und die Weltbank**, die Shell pausiert `"#music"` (alter Prototyp) und `music.pause`; **UI-Bank und Musik der Menüs bleiben aktiv** (`docs/audio.md`) |
| Zufall | deterministisch (`seed 731`, LCG) → Gain-/Pitch-Streuung `0,96…1` / `0,98…1,02` ist reproduzierbar |
| `positional` im Registry | 29 IDs tragen `positional=true`, **kein Laufzeitmodul liest das Feld** (`grep`, Befund in `01-audio-audit.md` §6); Raumwirkung entsteht allein aus dem `pan`/`gain`, das die Aufrufer berechnen (`weather.spatial`, `ambience.spatial`, `engine.lua`) |
| Projektgrenzen | `sound.max_sound_instances = 48`, `sound.max_component_count = 192`, `sound.stream_enabled = 0` (`game.project`; **gesperrt**) |

## 5. Rennen: Quelle → Klang (`audio/session.lua` ruft je Frame `engine`, `feedback`, `ambience`, `weather`, `tyres`, `pit`)

| Modul | Auslöser (gelesen aus) | Klang-IDs | Art |
|---|---|---|---|
| `engine.lua` | `session.karts[i].speed/throttle/boost_time/grounded`, Intro-`rev` | `engine_low`, `engine_high` (zwei Schleifen je Spielerkart, Gain aus Gas/Tempo, Pitch `0,92…1,58`); `engine_opponent` für die **lautesten ≤ 4 Gegner** (< 34 m, Hysterese 42 m; Rang nach dem Pegel `(1−d/42)²` mal Hinten-Faktor plus Halte-Bonus 0,2, Ein- und Ausblenden 0,15 s/0,25 s, `game/core/audio/field.lua`; Pan aus der Kamera, S4-13) | Schleifen |
| `feedback.lua` Ereignisbus | `drift_start`, `drift_charge{tier}`, `drift_boost`, `jump`, `land`, `wall_contact`, `significant_collision`, `remix_activated/ended`, `special_route_enter/failed/complete`, `pit_release` (nur `data.driver_id==Spielerkart`) | `drift_start`, `drift_charge_1..3`, `drift_boost`, `jump`, `landing_light/medium/heavy`, `amplify_start/end`, `solo_entry/success`, `shortcut_discovery`, `groove_ready` | Einmalklänge |
| `feedback.lua` Zustände | `race.countdown/phase`, `d.laps/finished`, `k.drifting/boost_time/surface/grounded/airtime/groove` | `countdown`, `go`, `new_lap`, `final_lap`, `finish`, `drift_release`, `boost_start/end`, `groove_ready/full`; Schleifen `surface_road/metal/offroad` (Klasse aus dem Sprint-3-Material `track/material.lua` über `ground.lua`, S4-16: Mindestdauer 0,10 s, Nachlauf 0,5 s; Gain aus Tempo/35, 0,15 s geglättet), `drift_loop`, `boost_loop`, `airtime` | Einmal + Schleifen |
| `contact.lua` (+ `rivals.lua`, seit S4-19) | `impact_speed`, `tangent_speed`, `contact_id`, `kind` | `collision_light/medium/heavy` (Klassen 2/5/10), `wall_stone_hit`, `wall_ice_hit` (Material der Wand), Schleife `scrape` (schwillt mit der Tangentialgeschwindigkeit, klingt aus) — ein Schlag je Druck (Episode 0,12 s, Abstand 0,25 s, die Zahlen der Sprint-3-Funken); die nächsten zwei Gegner bis 50 m positional im Budget der Landungen — „reaktiv, ändert nie die Kollision“ | Einmal + Schleife |
| `tyres.lua` | `session.tyres[i]` (Sicht-Zustand der Reifen, Sprint 3) | `tyre_skid` (Schleife, Gain aus Rauch), `disc_sizzle`, `tyre_lockup`; Gegner nur ≤ 34 m, **höchstens 2** | Schleifen + Einmal |
| `weather.lua` | `session.weather`, lokale Fahrbahn `session.surface` (`lines.state`: Nässe, Schnee, Eis; S4-16, Rückfall global), Klasse des einen Emitters, Ereignisse `puddle_splash`, `hydroplane` | `wx_rain_light`, `wx_rain_heavy` (Überblendung, Dach dämpft), `wx_tire_wet`, `wx_snow_swish`, `wx_splash` | Schleifen + Einmal |
| `ambience.lua` | `session.zone[i]` (Kunstzone), Landmarken, Wetter-Wind, Hindernis-Takt | je Strecke `worlds/<id>.json`: `global_layers`, `zones`, `emitters` (nächste 2, Radius/Pan), `accents` (alle 6–12 s zufällig), Hindernisse `mw_structure_creak`, `mw_press_thud`, `mw_steam_vent`, `mw_spark_zap`, `mw_bell_toll` (≤ 120 m) | Schleifen + Einmal |
| `pit.lua` | `kart.pit.state=="PIT_SERVICING"`, `service`-Zeit | `pit_wrench` (bei 0,14 und 0,76 des Service), `pit_mount` (0,74); Gain Mensch `0,75`, Gegner nach Abstand (`≤ 32 m`) | Einmalklänge + **Musik-Duck `pit_service`** |
| `clock.lua` | Taktgeber aus `config.bpm` | **kein Klang**: sendet `beat`, `music_section` (Sicht/Shader, nicht hörbar) | Ereignisse |

Karten-Hinweise: Ereignisnamen sind auf dem **Bus des Rennens** (`events.lua`); Rennzustand wird gelesen, nichts geschrieben (Kopfkommentar `contact.lua`, `tyres.lua`, `weather.lua`). Co-op: zweite Spielerkart bekommt `vehicle_mix_gain` und eigene Motor-/Feedback-Zustände.

## 6. Musik

**Koordinator** `music.lua` (Shell-Besitz, Befehle aus dem Rennen werden in `commands` eingereiht und im Shell-Update ausgeführt, weil `go.set`/`go.delete` nur dort erlaubt sind), **Player** `music_player.lua` (Cue-Uhren, Überblendung), **Bank-Lader** `music_banks.lua`, **Szenenrouting** `music_scene.lua`. Inhalt: `content/audio/music.json`.

### 6.1 Hooks (`service.music_hook(name, data)` → `audio.hooks[name]`, in `music.init` gesetzt)

| Hook | Aufrufer | Wirkung |
|---|---|---|
| `menu` {world_id, scene, step} | `game/app/flow.lua` (Szenenwechsel), `game/main/rewind.lua`, `ui/championship/ceremony.lua`, `…/finish.lua` | `play_menu_music` → Cue nach Szene (6.2); Szenen `SETTINGS/ASSISTS/CONTROLS/HELP/CREDITS` **erben** das laufende Bett |
| `world_preview` {track|world} | `ui/common/audio.lua` | Streckenvorschau nach 0,5 s Haltezeit, `preview_seconds` = 20 s, Menü-Cue wird mit `suspend_menu` gehalten |
| `stop_preview` | `ui/common/audio.lua`, `flow.lua` | zurück zum gehaltenen Menü-Cue (`resume_menu`, 0,8 s) |
| `race_start` / `race` | `audio/session.lua` / `feedback.lua` (GO) | `start_race_music(track, force)` → `track.continuous or track.main`, Gain 0,8, Fade 0,8 s |
| `final_lap` | `feedback.lua` (vorletzte → letzte Runde, einmal) | `enter_final_lap`: Energie 1, Ergebnis-Bank vorladen; **kein** Wechsel der Datei, weil `tracks.*.final_lap = null` bei **allen fünf** Strecken |
| `results` | `feedback.lua` (alle Menschen im Ziel) | `play_results_music(world)`: `results_main`, Gain 0,65, Fade 1,5 s |
| `amplify` / `groove_high` / `solo` | `feedback.lua` | Energie-Bus (`energy`): +1 dB bei Final-Runde/Remix, +0,5 dB bei hoher Groove, nur wenn `audio.dynamic_music` an; `solo` ohne Wirkung („bestehende SFX tragen es“) |
| `duck` {seconds|reason,active} | Countdown (0,3 s), GO (0,6 s), Final-Runde (0,6 s), Ergebnisse (0,8 s), Intro (`race_intro`), Boxenservice (`pit_service`), Hindernis-Telegraph (0,6 s), Rewind-Ende, Shell | −3 dB (`10^(−3/20)`), Glättung 0,12 s |
| `victory` / `new_record` / `reward_unlock` | `app/results_flow.lua`, `ui/results/cues.lua` | `music.sting(name)` sucht `world.<name>_sting` — **die Welt `metal` hat keinen solchen Eintrag**, es wird nichts gespielt (Befund in `01-audio-audit.md` §6) |

### 6.2 Szene → Cue (`music_scene.cue`, Welt `metal`, Daten `music.json` → `worlds.metal`)

| Szene / Zustand | Welt-Slot | Cue | Datei (Ogg, 44,1 kHz Stereo) | Dauer | Schleife |
|---|---|---|---|---:|:-:|
| Titel, Hauptmenü, Streckenwahl, Schwierigkeit, Einstellungen\*, Credits\*, Co-op-Lobby, übrige | `menu_music` | `menu_main` | `music/gaf/global_main_menu.ogg` | 36,92 s | ja |
| Meisterschaft: Fahrerwahl, Garage, Co-op-Auswahl | `garage_music` | `global_garage` | `…/global_garage.ogg` | 43,20 s | ja |
| Meisterschaft: Setup (außer Fahrerwahl), Wertung | `championship_music` | `global_championship` | `…/global_championship.ogg` | 41,74 s | ja |
| Ergebnis, nach dem Rennen | `results_music` | `results_main` | `…/global_results.ogg` | 37,18 s | ja |
| Podium | `podium_music` | `global_podium` | `…/global_podium.ogg` | 69,84 s | **nein** |
| Champion | `champion_music` | `global_champion` | `…/global_champion.ogg` | 124,80 s | **nein** |
| Riff Rewind | `rewind_music` | `global_riff_rewind` | `…/global_riff_rewind.ogg` | 44,30 s | ja |
| Rennen Iron Chorus | `tracks.iron_chorus` | `iron_chorus_continuous` / `_main` | `…/w01_01_iron_chorus.ogg` | 146,72 s | ja |
| Rennen Razorline Riot | `tracks.razorline_riot` | `razorline_riot_continuous` / `_main` | `…/w01_02_razorline_riot.ogg` | 192,14 s | ja |
| Rennen Into the Cathedral (`cathedral_of_ash`) | `tracks.cathedral_of_ash` | `cathedral_of_ash_continuous` / `_main` | `…/w01_03_into_the_cathedral.ogg` | 199,58 s | ja |
| Rennen Thunderforge (`machine_reign`) | `tracks.machine_reign` | `machine_reign_continuous` / `_main` | `…/w01_04_thunderforge.ogg` | 176,00 s | ja |
| Rennen Frostfire Run | `tracks.frostfire_run` | `frostfire_run_continuous` / `_main` | `…/w01_05_frostfire_run.ogg` | 145,82 s | ja |
| Streckenvorschau (je Strecke) | `tracks.*.preview` | `<id>_preview` (gleiche Datei, 20 s, `loop=no`) | wie Rennen | 20 s | nein |

\* erbt das laufende Bett. Menü-Szenen unterliegen der Option `audio.menu_music`; **Podium, Champion und Rewind sind davon ausgenommen** (`music_scene.menu_setting`). Die Cues `menu_continuous` und `results_continuous` hängen in keinem Slot (Befunde F-025, F-026). Alle Dateien sind **vorläufig** (ACE-Step, Hörtest ausstehend, `docs/audio-production/LISTENING.md`).

### 6.3 Überblendung und Übergänge (`music_player.lua`)

* **Zwei Stimmen, komplementäre Cosinus-Überblendung** (`k = 0,5 − 0,5·cos(π·t/T)`): neue Stimme `weight = k`, auslaufende `(1−k)·Startgewicht`; Dauer `T` je Aufruf: Menü 1 s (Gain 0,65), Rennen 0,8 s (0,8), Ergebnisse 1,5 s (0,65), Vorschau 0,8 s, Fallbacks 0,3 s. `music.json` führt `fade = overlap = 0` für **alle** 24 Cues (Dateien enthalten keine eingebauten Überblendungen).
* **Menü-Bett halten:** `suspend_menu`/`resume_menu` pausiert die Menüstimme statt sie zu beenden, damit Vorschau und Rückkehr nahtlos bleiben.
* **Stinger** (`overlay`): kurze Einmal-Cues über dem Bett, Bett wird −3 dB geduckt, Einblendung 0,08 s / Ausblendung 0,12 s — **nur Struktur, kein Inhalt** (s. o.).
* **Wiederholung/Ende:** läuft ein nicht-loopender Cue aus (`time ≥ duration − 2 s`, im Menü 0,8 s), folgt das Hauptbett (Rennen: `main`; Ergebnisse/Menü: `results_music`); fällt die Stimme aus (`valid(current)` falsch), wird mit 0,3 s neu gestartet.
* **Rennende Pause:** nur in `race`/`final` pausiert `music.pause` die Stimmen; Menü- und Ergebnismusik laufen weiter.
* **Vorladen:** `reserve(state, results_music)` lädt die Ergebnis-Bank in Rennmodus vor; der Lader arbeitet **einen Auftrag zugleich** (`state.loading`), alte Aufträge werden über `request`/`serial` ungültig.
* **Neustart:** `restart_music` stellt den Zustand je Modus wieder her (Rennen/Vorschau/Ergebnisse/Menü).

## 7. UI-Audiopfade

| Pfad | Datei(en) | IDs / Verhalten |
|---|---|---|
| Menüführung | `game/ui/common/audio.lua` (`M.play(id)`, `M.cue()`) mit Themenwerten (`ui_themes.lua` `ui_cues`: Pitch/Gain je `navigate/confirm/back/disabled`), `game/ui/*/screen.lua` | `navigate`, `confirm`, `back`, `disabled` aus der **ui**-Bank (`audio.play_ui`) |
| Einstellungs-Vorschau | `game/app/pause_flow.lua` | `navigate` (Pitch 0,9/1,12); direkt `sound.play("#pulse")` (Gruppe `music`) und `"#cue"` (Gruppe `sfx`, nur wenn `audio.volumes.sfx>0` und `apply_group("sfx")`) |
| Intro/Titel | `game/app/audio_startup.lua`, `flow.lua` | `sound.play("#pulse")` (`assets/processed/ui/menu-pulse.ogg`, 0,75 s); Web: Start erst nach Browser-Geste |
| Ergebnis-Enthüllung | `game/ui/results/cues.lua` | Tabelle Schritt → ID: `screen_transition` (0,4), `reward_unlock`, `personal_best`, `challenge_complete`, Ketten mit Verzögerung 0,28/0,56 s; sendet zusätzlich `new_record`/`reward_unlock`-Musik-Hooks |
| Meisterschaft | `game/ui/championship/audio.lua` | Ereignis → ID: `ui_navigate`→`navigate`, `ui_confirm`/`driver_selected`→`confirm` (Gain 0,55), `race_results`/`championship_victory`→`challenge_complete`, `championship_points`→`personal_best`, `trophy_unlocked`→`reward_unlock` |
| Co-op | `game/ui/coop/cues.lua` | Tabelle Schritt → Registry-ID (analog) |
| Szenenmusik | `flow.lua` → `music_hook("menu", …)` | siehe 6.2 |

Acht UI-IDs insgesamt: `navigate`, `confirm`, `back`, `disabled`, `screen_transition`, `challenge_complete`, `reward_unlock`, `personal_best` (alle Priorität 90, Kategorie `ui`, `max_voices` 1–2).

## 8. Riff-Rewind-Pfad

Zwei getrennte Wege, beide **Konsumenten** vorhandener Daten (Rewind-Logik gesperrt):

1. **Musik:** `game/main/rewind.lua:14` ruft `music_hook("menu",{world_id, scene="rewind"})` → Cue `global_riff_rewind` (44,30 s, Schleife; **unabhängig** von der Option „Menümusik“).
2. **Klang:** `game/core/rewind/audio.lua` (Wiedergabe-Szene): beim Clip-Wechsel `audio.play_ui("screen_transition",{gain=.3})`; Motor (`engine.new/step`) mit `0,45` (Zeitlupe) bzw. `0,72` Pegel; `drift_loop` (0,3 × Pegel), `airtime` (0,35 × Pegel); `landing_medium` (Gain 0,4); Pit-Takt über `audio/pit.lua`; Klang zum Clip-Ereignis: `collision_medium`, `collision_heavy` (Pile-up), `solo_success` (Shortcut) mit 0,55. Beim Beenden: `race`-Bank pausiert, `duck`-Grund `pit_service` aufgehoben. Test: `tests/rewind_music.lua`.

## 9. Lebenszyklus im Überblick

1. **Start:** `app/controller.script` hängt die UI-Bank, `audio_startup` initialisiert den Musik-Koordinator (`music.init("app:/app#", world)`), Menümusik beginnt mit dem ersten Szenen-Hook.
2. **Rennstart:** `session.new` setzt den Musikkontext, ruft `race_start`, hängt `race` und die Weltbank; Banken liegen schon in der Collection.
3. **Rennende:** `results`-Hook → Ergebnismusik; `session.stop` löst `race` und Weltbank (Stimmen werden gestoppt), `audio.music_context={}`.
4. **Neustart/Finalisierung:** `bootstrap` löst Bänke vor Neustart und Finalisierung; `music.finalize` stoppt, schließt Bank-Lader und entfernt die Hooks.
5. **Fokusverlust:** Master-Gruppe 0 (`mute_unfocused`), Wiederherstellung beim Fokus.

## 10. Was dieses Dokument nicht belegt

* Kein Hörtest, kein Engine-Lauf, keine Lautstärkemessung **im Spiel** (`NOT TESTED`; Baseline: S4-03).
* Lebende Komponentenzahl und Gleichzeitigkeit zur Laufzeit (`NOT MEASURED`; S4-14/S4-39).
* Vollständigkeit der Ereignisse (`NOT INVENTORIED`): Tabelle 5 listet die von den Audiomodulen **gelesenen** Ereignisse, nicht alle, die das Spiel sendet (Katalog: S4-10).
