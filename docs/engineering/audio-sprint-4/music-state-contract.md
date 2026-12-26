# Sprint 4 (Audio) — S4-28: Vertrag der Musikzustände (`music-state-contract.md`)

Stand: 2026-11-26, Branch `feat/sprint4-audio-forge`. Gilt für `game/core/audio/music_state.lua` (der Zustandsplan, **neu**), seine Anbindung in `game/core/audio/music.lua` (der Plan lebt im Soundtrack-Koordinator) und `game/core/audio/session.lua` (die Rennsitzung **veröffentlicht** nur, was das Rennen sagt). **Der Plan liest, er schreibt nie:** er spielt, stoppt, blendet und duckt **nichts**; die Musik klingt in jedem Zustand genau so wie vor S4-28. Keine Gameplay-Datei, kein `game.project`, keine Sprint-1/2/3-Datei geändert. Der Audit der bestehenden Pfade steht in `09-adaptive-music.md` §10.

Kennzeichnung: **VERIFIED** = gemessen oder an Code belegt (Test oder Engine-Lauf genannt); `NOT TESTED` / `NOT MEASURED` nach den gemeinsamen Regeln.

## 1. Wozu es das gibt

Die nächsten Pakete hängen ihre Änderungen an **einen** Zustand statt je das Rennen neu zu lesen: S4-29 (die letzte Runde klingt stärker), S4-30 (CHASE: Duell-Mix gegen das Pumpen), S4-31 (Ziel, Podium, Meisterschaftsende). Dieser Vertrag sagt, **welche Zustände es gibt, was sie auslöst, was sie ablöst, wie sie entprellt sind und was die Musik heute in ihnen tut**.

## 2. Die Zustände (VERIFIED, `tests/music_state.lua`)

Eine höhere Priorität gewinnt, wenn mehrere zugleich gelten. **Alle außer CHASE folgen aus eingerasteten Tatsachen des Rennens** (der Start, die letzte Runde, die Flagge) und können deshalb nicht flattern; CHASE ist der einzige Zustand mit Entprellung.

| Zustand | Prio | gilt, wenn … (gelesen aus) | die Musik heute | eigener Klang |
|---|---:|---|---|---|
| `PRE_RACE` | 1 | das Rennbild existiert und der Start ist nicht gefallen (`race.phase` `ready`, `countdown`) | Rennmusik **läuft schon** (`race_start` beim Anlegen der Sitzung: `continuous`, Pegel 0,8, Blende 0,8 s), vom Intro und von der Zählung gedämpft | – |
| `RACE` | 2 | `race.phase=="racing"` | dieselbe Schleife (`GO` startet nichts neu) | – |
| `CHASE` | 3 | `RACE` **und** ein Duell besteht (§4) | dieselbe Schleife, **seit S4-30 gesenkt: um 2,5 dB, seit SOUND-01 nur noch um 1 dB** (§11: `chase_mix.lua`; der Plan selbst steuert weiter nichts) | – |
| `FINAL_LAP` | 4 | ein Mensch hat die letzte Runde begonnen, keiner hat die Flagge | Modus `final`: nach **2 s** (`transition_markers` sind überall leer) das Final-Lap-Stück der Strecke, sonst dieselbe Phrase und +1 dB (nur mit `audio.dynamic_music`) | – |
| `FINISH` | 5 | ein Mensch hat die Flagge, bis `FINISH_HOLD` (1,5 s) nach der Flagge des **letzten** Menschen | Solo: Modus `results`, die Ergebnismusik blendet über 1,5 s ein; Co-op: die Rennmusik läuft, solange ein Mensch fährt | – |
| `RESULTS` | 6 | alle Menschen fertig, der erste Mensch nicht Erster | Ergebnismusik (Schleife) | – |
| `VICTORY` | 7 | alle Menschen fertig, der erste Mensch Erster | Ergebnismusik; **hier gehört der Stinger `victory`** (Shell, `results_flow.lua`; S4-31) | `victory_sting` (Shell) |
| `OUT` | – | kein Rennen: Menü, Vorschau, Riff-Rewind-Wiedergabe | Menümusik, Szene nach `music_scene.lua` | – |
| `CHAMPIONSHIP` | – | Modus `menu` in einer der Szenen `CHAMPIONSHIP_SETUP`, `CHAMPIONSHIP_STANDINGS`, `podium`, `champion` (`music_state.context`) | Garage / Meisterschaft / Podium / Champion nach `music_scene.cue` | – |

`OUT` und `CHAMPIONSHIP` sind Zustände **außerhalb** eines Rennens; `music.situation()` liefert den Zustand des Rennens, solange ein Rennen veröffentlicht ist, sonst `CHAMPIONSHIP` oder `OUT`.

## 3. Eingaben (VERIFIED, `music_state.read`, `tests/music_state.lua` §7)

Die Rennsitzung liest die Eingaben **einmal je Audioschritt, auch in der Pause** und veröffentlicht sie über den Hook `plan` (`audio/session.lua`: eine wiederverwendete Tabelle, keine neue je Bild); der Koordinator schreitet den Plan auf **seiner** Uhr. Nichts davon wird beschrieben.

| Feld | Quelle | Bedingung (dieselbe wie bei …) |
|---|---|---|
| `race` | `session.race` vorhanden | – |
| `playback` | `session.rewind_playback` | eine Riff-Rewind-Wiedergabe ist kein Rennen: `OUT` |
| `paused` | `race.paused` | die Pause des Rennens, sei es das Spielermenü oder die Pause der Shell, wenn die Ergebnisse feststehen (Zeitschritt 0); der Koordinator bekommt sie zusätzlich aus `music.pause(paused)` |
| `phase`, `elapsed` | `race.phase`, `race.elapsed` | – |
| `humans`, `finished` | `session.humans`, `race.drivers[id].finished` | `participants.finished` (alle Menschen) |
| `final` | `drivers[id].laps >= track.laps − 1`, `track.laps > 1`, nicht fertig | die Kante von `cheer.lua` / `crowd.lua` (S4-27) und von `feedback.lua` (der Hook `final_lap`) |
| `winner` | `drivers[erster Mensch].position == 1` | gelesen im Schritt der **letzten** Flagge (der Rang eines Karts mit Flagge steht fest) |
| `duel` | siehe §4 | – |

## 4. CHASE: das Duell (VERIFIED, `tests/music_state.lua` §7, Engine §10.5 in `09-adaptive-music.md`)

Es gibt **keine neue Rivalitäts-KI und keinen neuen Detektor**: ein Duell ist, was das Spiel selbst „Rivale“ nennt und „nah“ nennt.

* **Rivale:** ein Mensch hat einen Groll (`session.rivalry.rows[a][b]`, **in beiden Richtungen**) mit `rivalry.level(v) >= 3`, d. h. `v >= 36` (`levels = [16, 36, 66, 86]`): die Schwelle, bei der das HUD den Groll ausruft (`hud/model.lua`: `to >= 3`).
* **Nah:** der Abstand **entlang der Strecke** `|progress_a − progress_b| / #checkpoints × track.length` ist kleiner als `near_gap` (**120 m**, `foundation/rivalry.json`): das Maß, mit dem `ai/rivalry.lua` selbst „dicht beieinander“ entscheidet.
* Der andere Kart fährt noch (keine Flagge), das Rennen läuft (`phase == "racing"`); ein Mensch mit Flagge hat kein Duell.

**Entprellung** (alle Zeiten Sekunden der Uhr des Koordinators; ein Update zählt höchstens 0,25 s: ein Hänger der App ist keine Minute Duell):

| Größe | Wert | Wirkung |
|---|---:|---|
| `CHASE_IN` | 2,0 s | das Duell muss 2 s **ununterbrochen** bestehen; ein Duell, das jedes Bild an- und ausgeht, wird nie `CHASE` (Test: 36 000 Bilder, kein einziger Wechsel nach CHASE) |
| `CHASE_OUT` | 4,0 s | das Duell muss 4 s **ununterbrochen** fehlen, damit `CHASE` endet |
| `CHASE_DWELL` | 6,0 s | `CHASE` dauert mindestens 6 s (Test: 20 Zufallsrennen à 15 Minuten, jede Dauer ≥ 6 s) |
| `CHASE_REARM` | 6,0 s | nach dem Ende einer `CHASE` darf die nächste 6 s nicht beginnen (danach muss das Duell wieder `CHASE_IN` halten): zwei Beginne liegen mindestens `CHASE_DWELL + CHASE_REARM + CHASE_IN` = **14 s** auseinander (Test: alle Abstände der Zufallsrennen ≥ 14 s). **Gemessen nötig:** im Engine-Rennen hatte die erste Fassung ohne diese Pause ein Ende und einen neuen Beginn im Abstand von 2,9 s; mit ihr ist der kleinste Abstand zwischen Ende und Beginn 8,0 s |
| Abwesenheit | – | kehrt das Duell für einen Augenblick zurück, **beginnt die Zählung der Abwesenheit neu** (3 s weg, 0,1 s da, 3 s weg sind keine 4 s) |
| in `FINAL_LAP` | – | das Duell bleibt bekannt (`plan.chase`, die Überlagerung), der Zustand bleibt `FINAL_LAP` |
| ab `FINISH` | – | die Überlagerung endet sofort |

## 5. Übergänge (deterministisch, VERIFIED)

Die Zeit ist die Summe der `dt`, die der Aufrufer gibt: **dieselben Eingaben ergeben dieselben Zustände und dasselbe Protokoll bis zur letzten Zeile** (Test §5: zwei Läufe, Zeile für Zeile gleich). Das Protokoll `plan.log` (die letzten 64 Wechsel: Zeit, von, nach, Grund) und `plan.transitions` sind die Auskunft.

| von | nach | Auslöser | Zeit | Grund im Protokoll |
|---|---|---|---|---|
| `OUT` | `PRE_RACE` | ein Rennen wird veröffentlicht | sofort | `race` |
| `PRE_RACE` | `RACE` | `phase == "racing"` | im Schritt des Starts | `start` |
| `RACE` | `CHASE` | Duell 2 s ununterbrochen, nicht innerhalb von `CHASE_REARM` nach dem Ende der letzten | `CHASE_IN` | `duel held` |
| `CHASE` | `RACE` | Duell 4 s weg **und** 6 s gedauert | `CHASE_OUT`, `CHASE_DWELL` | `duel gone` |
| `RACE`, `CHASE`, `PRE_RACE` | `FINAL_LAP` | `final` | sofort, eingerastet | `last lap` |
| `RACE`, `CHASE`, `FINAL_LAP` | `FINISH` | der erste Mensch hat die Flagge (oder `phase == "finished"` ohne Mensch) | sofort, eingerastet | `flag` |
| `FINISH` | `RESULTS` | der letzte Mensch hat die Flagge, `FINISH_HOLD` Sekunden **auf der Uhr des Koordinators, auch in der Pause**, nicht Erster | 1,5 s | `results` |
| `FINISH` | `VICTORY` | dasselbe, der erste Mensch ist Erster | 1,5 s | `winner` |
| beliebig | `OUT` | kein Rennen mehr (`music.reset_context`: Menü) oder eine Wiedergabe | sofort | `no race` / `playback` |

Gleichzeitige Tatsachen: die höhere Priorität gewinnt, **keine geht verloren** (die letzte Runde und die Flagge im selben Schritt: `FINISH`, `final_seen` bleibt gesetzt; Test §2). Eine Sitzung, deren erster gelesener Stand schon die letzte Runde ist, geht von `PRE_RACE` **direkt** nach `FINAL_LAP` (ein Wechsel).

## 6. Pause, Neustart, Wiedergabe, Co-op (VERIFIED)

| Fall | Verhalten | Beleg |
|---|---|---|
| **Pause** (Spielermenü) | die Rennuhr des Plans steht: kein Zähler läuft, ein Duell, das 1,9 s gehalten hat, wartet durch zehn Minuten Pause und zählt danach weiter | Test §3 |
| **Pause der Shell** (die Ergebnisse stehen fest, Zeitschritt 0) | die Rennsitzung schreitet nicht mehr; der Plan wird vom Koordinator weitergeschritten: `FINISH` endet nach 1,5 s Wanduhr, auch wenn das Rennen nie wieder läuft | Test §3 und §9; Engine (die erste Fassung, in der die Sitzung den Plan führte, blieb in `FINISH` stehen: **Befund F-5**, behoben) |
| **Neustart** (Pausenmenü: Neustart, `race_start` mit Zwang) | ein neuer Plan, `PRE_RACE`, nichts gemerkt | Test §9 |
| **Riff-Rewind-Wiedergabe** | `OUT` (kein Rennen); die Wiedergabe spielt `rewind_music` über die Menüroute | Test §6 |
| **Co-op** | `FINAL_LAP` mit der ersten letzten Runde, `FINISH` mit der ersten Flagge **und es bleibt `FINISH`**, solange ein Mensch fährt; `RESULTS`/`VICTORY` erst 1,5 s nach der letzten Flagge; `winner` ist der **erste Mensch** | Test §2 |
| **Kein Mensch** (nur KI) | `FINISH` beim Ende des Rennens, nie Ergebnisse | Test §2 |

## 7. Routen und Rückfälle auf die alten Pfade (VERIFIED, `music_state.route`, `tests/music_state.lua` §8 und §9)

Eine Route sagt, **welchen Cue ein Zustand spielt und woher er kommt**; ein Cue gilt nur, wenn `music.json` ihn **registriert**. `source`: `new` (das eigene Stück des Zustands), `old` (der Pfad, der vorher schon funktionierte), `keep` (die Musik läuft unverändert weiter: kein Stück, oder keines, das registriert ist), `none` (gar kein Cue).

| Zustand | Cue-Kette | Fehlt der neue Cue … |
|---|---|---|
| `PRE_RACE`, `RACE` | `tracks.<id>.continuous`, dann `main` | `main` (`missing="continuous"`); ohne beide `none`: der Koordinator spielt nichts, wie vorher |
| `FINAL_LAP` | `tracks.<id>.final_lap` (`new`), wenn es **registriert und nicht `main`** ist | `keep` (`missing="final_lap"`): **dieselbe Phrase läuft weiter, es wird nichts neu gestartet** (Iron Chorus heute) |
| `FINISH`, `CHASE` | – (`keep`) | – |
| `RESULTS` | `worlds.metal.results_music` | `none` |
| `VICTORY` | dasselbe, dazu `victory_sting` als **Überlagerung** | die Überlagerung entfällt (`missing="victory_sting"`), die Ergebnismusik bleibt |
| `CHAMPIONSHIP` | `music_scene.cue(world, scene, step)` | `world.menu_music` (der Pfad, den `play_menu_music` immer genommen hat) |

**S4-29 (die Daten der Route `FINAL_LAP`):** je Strecke mit Stück in `music.json`: `transition_markers` (die Zählzeiten des Rennstücks, an denen der Wechsel stattfinden darf), `final_lap_entry` (die Sekunde der Datei des Stücks, bei der es betreten wird), `final_lap_trim_db` (Pegel des Stücks gegenüber dem Rennstück), `final_lap_leave` (die Sekunde der Datei, bei der das Stück verlassen wird, wenn es vor der Runde endet; höchstens Dateiende − 2 s) und `final_lap_return` (die Sekunde des Rennstücks, zu der es dann zurückgeht). Der Wechsel wartet mindestens 1,0 s, nimmt die erste Marke mit bereiter Bank und spätestens nach 6,0 s; Herleitung, Zahlen und Belege: `09-adaptive-music.md` §11.

**Seit S4-29 Runde 4 haben alle fünf Strecken ein Final-Lap-Stück** (Iron Chorus `iron_chorus_final_lap`, Thunderforge `machine_reign_final_lap_v2`: provisorisch, ungehört, `09-adaptive-music.md` §11.11); der Fall „Strecke ohne Stück“ (die Route `keep`, die benannte Lücke `final_lap`) bleibt im Plan und in den Tests, nur nicht mehr in den Daten.

Ein **registrierter** Final-Lap-Cue, dessen Bank sich nicht laden lässt, ist derselbe Rückfall: der Koordinator behält die laufende Phrase (`player.play` verwirft die Anfrage), eine Stimme, kein Neustart (Test §9). Die Routen sind **die Entscheidungen des alten Codes**: `tests/music_state.lua` §8 vergleicht sie auf 600 zufälligen Registern mit entfernten Cues mit den alten Ausdrücken (`continuous or main`, `final_lap ~= main and cue(final_lap)`, `world.<name>_sting`, `results_music`); `music.lua` nimmt `RACE` und `FINAL_LAP` heute über die Route, das Ergebnis ist bei den gelieferten Daten dasselbe.

| Strecke | `RACE` | `FINAL_LAP` | `source` |
|---|---|---|---|
| Iron Chorus | `iron_chorus_continuous` | **`keep`** (kein Final-Lap-Stück: die Lücke, die S4-09 offen ließ) | `old` / `keep` |
| Razorline Riot | `razorline_riot_continuous` | `razorline_riot_final_lap` | `old` / `new` |
| Cathedral Circuit | `cathedral_of_ash_continuous` | `cathedral_of_ash_final_lap` | `old` / `new` |
| Thunderforge | `machine_reign_continuous` | `machine_reign_final_lap` | `old` / `new` |
| Frostfire Run | `frostfire_run_continuous` | `frostfire_run_final_lap` | `old` / `new` |

## 8. Schnittstelle für die Folgepakete

```lua
local music=require "game.core.audio.music"
music.plan.name            -- PRE_RACE | RACE | CHASE | FINAL_LAP | FINISH | RESULTS | VICTORY (nach OUT: der letzte Zustand)
music.situation()          -- der Zustand des Rennens, solange eines veröffentlicht ist, sonst CHAMPIONSHIP oder OUT
music.plan.chase           -- das Duell (Überlagerung, auch in FINAL_LAP und bis zur Flagge)
music.plan.final_seen, .finish_seen, .all_done, .winner, .results_wait, .rearm, .time, .dwell, .log, .transitions
music.route_gap            -- der Name des letzten fehlenden Cues einer Route ("final_lap", "continuous") oder nil
local states=require "game.core.audio.music_state"
states.route(name, {track=, world=, cues=, scene=, step=})    -- {cue=, source=, overlay=, missing=}
states.PRIORITY, states.CHASE_IN / CHASE_OUT / CHASE_DWELL / CHASE_REARM / FINISH_HOLD / DUEL_LEVEL
```

Entwickleraufnahme (`racing.audio_state=1`, nur Debug-Builds): jede Zeile `MUSIC_STATE <Wanduhr>,<Rennuhr>,<von>,<nach>,<Grund>,<chase>,<Modus des Koordinators>,<Cue>`.

**Grenzen für Folgepakete:** der Plan **steuert nichts**; wer Musik ändert (S4-29: Übergang und Intensität der letzten Runde, S4-30: Pegel in CHASE, S4-31: Flagge, Stinger, Podium), tut es im Koordinator oder im Mix und liest dafür `music.plan.name` / `music.plan.chase`. Eine neue Konstante der Entprellung ist eine Änderung dieses Vertrags (und seines Tests).

**S4-30 hat sich daran gehalten:** der Duell-Mix (§11) liegt im Koordinator (`music.lua`, `chase_step`) und im Mix-Modell (`chase_mix.lua`), liest `music.plan.name` und `music.plan.chase`, und keine Konstante der Entprellung (§4) ist geändert (geprüft und belassen: `09-adaptive-music.md` §12.4).

## 9. Was dieses Paket **nicht** ändert

Alle Cues, alle Überblendungen (Kosinus, 0,8 / 1 / 1,5 s, Pegel 0,8 / 0,65), die Reihenfolge der Hooks, `transition_markers`, die Ducks, die Energie (`dynamic_music`), die Stinger, die Menü- und Szenenrouten, die Pause (`music.pause` pausiert weiter nur `race` und `final`), den Neustart (seit S4-29 eine Ausblendung der alten Stimme über 0,2 s statt eines harten Schnitts, siehe `09-adaptive-music.md` §11), die Überblendung des Wechsels zur letzten Runde und des Rückwegs (seit S4-29 gleiche Leistung; die anderen Überblendungen sind unverändert). `tests/music.lua` (der Vertrag des Koordinators) läuft **unverändert** grün.

## 10. Tests und Rollback

`tests/music_state.lua` (`tests/test_music_state.py`, beide Interpreter) und `tests/music.lua` (`tests/test_music.py`); die Befehle und die Zahlen stehen in `09-adaptive-music.md` §10.6 und §10.8. **Rollback:** den Commit zurücknehmen; nur der Code: `git checkout <Basis> -- game/core/audio/music.lua game/core/audio/session.lua`, `game/core/audio/music_state.lua` löschen (dann ohne Plan, ohne Route: der Koordinator trifft seine Entscheidungen wieder selbst, wie vorher).

## 11. S4-30: was der Mix in CHASE tut (VERIFIED, `tests/music_chase.lua`, `tests/test_music_chase.py`, Engine `09-adaptive-music.md` §12)

Der Plan sagt **wann** (`CHASE`, oder `FINAL_LAP` mit der Überlagerung `plan.chase`); `game/core/audio/chase_mix.lua` sagt **wie viel und wie schnell**; `music_player.lua` setzt es auf jede Musikstimme. Kein Registerschlüssel, keine Datei, kein Detektor.

| Größe | Wert | Bedeutung |
|---|---:|---|
| `DEPTH_DB` | −1 dB (bis SOUND-01 −2,5 dB) | die Musik in `CHASE`: hörbar (über 1 dB), unter dem 3-dB-Duck des Projekts (Boxenstopp, Intro, Zählung) |
| `FINAL_DEPTH_DB` | −0,5 dB (bis SOUND-01 −1,5 dB) | `FINAL_LAP` mit Duell: das Stück der letzten Runde ist mit Absicht stärker (S4-29), die Musik bleibt über dem Pegel des Rennstücks |
| `ATTACK` / `MAX_DOWN` | 0,6 s / 1,6 dB/s | Weg nach unten: 90 % nach 1,8 s; nie steiler als das steilste Zehntel der Eigenbewegung des ruhigsten Rennstücks (Frostfire, 1,65 dB/s) |
| `RELEASE` / `MAX_UP` | 1,5 s / 0,7 dB/s | Weg zurück: 90 % nach 4,2 s; langsamer als der Median der Eigenbewegung des ruhigsten Rennstücks (0,74 dB/s) |
| `SNAP` | 0,05 dB | was näher am Ziel liegt, ist dort (ein Zwanzigstel der kleinsten hörbaren Pegeländerung) |

**Regeln:** (1) Der Gain ist `min(duck, chase)`, **nie das Produkt**: der Boxenstopp (3 dB) unter einem Duell (2,5 dB) ist 3 dB, nicht 5,5 dB. (2) Der Mix wirkt nur im Modus `race` und `final` des Koordinators (Ergebnismusik, Menü, Vorschau: Ziel 0 dB, er lässt los). (3) Pause: der Gain steht mit der Musik (`M.state.paused`), und läuft danach von dort weiter. (4) Neustart und Weg ins Menü behalten die Stimmen: der Mix lässt mit seiner Steigung los, **ohne Sprung**; ein vollständiger Stopp setzt ihn auf 0 dB. (5) Eine Riff-Rewind-Wiedergabe hat keinen Plan (`OUT`): Ziel 0 dB.

**Entwickler** (nur Debug-Builds, ohne Wirkung in einer Release): `racing.music_chase=off` (der Stand ohne Mix, für A/B), `racing.music_script="p6:duel,p20:noduel,..."` (`duel`, `noduel`, `free`: das rohe Duell, das der Plan liest, wird erzwungen; die Tabelle des Rennens bleibt unberührt), mit `racing.audio_state=1` die Zeilen `MUSIC_DUEL` (jedes Umschalten des rohen Duells), `MUSIC_CHASE` (jede Änderung des Ziels) und `MUSIC_CHASE_G` (der Gain alle 0,1 s, solange er sich bewegt).

## 12. S4-31: die Stinger der Präsentation (VERIFIED, `tests/music_presentation.lua`, `presentation-audio-events.md`)

Die drei Hooks `victory`, `reward_unlock`, `new_record` tragen die **Kennung des Ergebnisses** (`{result=<race_id oder instance_id>}`) und kommen von dem **sichtbaren Moment** (`ui/championship/finish.lua` bei 2,2 s, `ui/championship/ceremony.lua` bei 4,4 s und 7,4 s, `ui/results/cues.lua` an den Stufen der Enthüllung, `app/results_flow.lua` nur in Co-op), nicht von einem Zustand des Rennens. Der Koordinator spielt sie nach drei Regeln: **ein Stinger zugleich** (ein späterer verfällt nach `STING_LATE` = 2 s; Priorität `victory` > `reward_unlock` > `new_record`), **einmal je Ergebnis** (`sting_ledger`, geleert mit einem neuen Rennen), **nur in der Ergebnismusik und in den Szenen `podium` und `champion`**; ein laufender Stinger blendet bei einem Wechsel der Musik in `STING_OUT` = 0,25 s aus. Der Plan (`music_state.lua`) ändert sich dadurch **nicht**: `FINISH`, `RESULTS`, `VICTORY` sind weiter dieselben Zustände, `VICTORY` ist weiter der Zustand, **in dem** der Stinger gehört (Solo: im 3D-Finish, nach dem Plan schon `OUT`, weil die Szene `podium` des Menüs übernommen hat). Die Momente der Anzeigen (`moments.lua`) kennen drei Arten: lebend, **übersprungen** (der Sieg wird einmal ausgerufen) und **wiederholt** (still). Der Jubel des Podiums (`crowd_podium_cheer`: die Schnitte des Zielstrich-Jubels in der Bank `ui`) kommt mit dem Sieger und dem Meister. Entwickler: `racing.music_script` kennt die Schritte `results`, `victory`, `record`, `unlock`, `cheer`, `podium`, `champion`, `rewind`, `menu`, `newrace` und die Uhr `t`; Zeilen `MUSIC_CUE`, `MUSIC_STING` (`racing.audio_state=1`).
