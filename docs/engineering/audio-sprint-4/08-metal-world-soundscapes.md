# Sprint 4 (Audio) — Metal World 1: Soundlandschaften (`08-metal-world-soundscapes.md`)

Stand: 2026-11-25, Branch `feat/sprint4-audio-forge`, Basis `HEAD` `202727e` (S4-21 samt Nachträgen, A-17/A-18). Dieses Dokument trägt **S4-23 (Razorline Riot, §1 bis §12)** und **S4-24 (Into the Cathedral, §13)**. **S4-22 (Iron Chorus: Arena und Konzertpublikum) ist nicht begonnen**;
sein Abschnitt kommt hierher, wenn du es freigibst. Berührt werden das Welt-Profil `game/content/audio/worlds/razorline_riot.{json,lua}`, `game/core/audio/ambience.lua` (ein **gemeinsames** Modul: die Stimmen der Emitter, siehe §4.3),
`game/core/audio/session.lua` (nur Entwicklerzeilen und ein Entwicklerschalter), ein neues Werkzeug, Tests und Doku. **Keine** Gameplay-Datei, **kein** `game.project`, keine Strecken-, Kollisions-, Drift- oder Pit-Logik, kein neues Asset.

Kennzeichnung: **VERIFIED** = gemessen oder an Dateien/Code belegt; `NOT MEASURED` / `NOT TESTED` nach den gemeinsamen Regeln. **Gehört ist nichts** (auch nicht von mir): jedes „klingt“ unten ist eine Rechnung oder eine Zahl, kein Hörurteil.

## 1. Kurzfassung

1. **Befund:** Razorline Riot hatte keine eigene Soundfarbe, nur einen lauteren Iron Chorus. Sechs der neun Klänge des Profils sind **dieselben Dateien** wie die von Iron Chorus (Menge, Tunnel, Hum, Maschine, Klonk, ferne Menge); die eigene Bettschicht `ambient_scrapyard` lag 10 bis 14 dB unter der Menge, und weil sich die globale und die Zonen-Schicht **addieren** (Soll 1,42 in der Arena), war das Bett der Arena **2,6 dB** und das des Finales **2,0 dB lauter als das lauteste Bett von Iron Chorus** (Modell; in der Engine 3,3 und 1,7 dB). In Knife Alley war ein Zufallsakzent (`spark_zap`) derselbe Klang wie die **Ankündigung der Riot-Pyro** (ein falsches Warnsignal).
2. **Änderung** (nur Daten und eine Zuteilung): Menge je Zone statt global (Arena und Finale unter Iron Chorus), das eigene Bett hörbar (+3,5 dB), Wind auf der Brücke, **Feuer an den 30 Brennerpylonen** und **Kettenrasseln an den drei Ketten im Core Pit** (Emitter an vorhandenen Landmarken, keine neuen Objekte), der falsche Akzent in Knife Alley entfällt. Dazu behebt `ambience.lua` einen Fehler der Stimmenzuteilung der Emitter (69 und 68 abgewiesene Starts in 130 s auf 0 und 1; Iron Chorus 33 auf 0).
3. **Gemessen** (echte Engine 1.14.1, OpenAL-Soft-`wave`-Aufnahme, nur das Bett hörbar): das Modell trifft die Engine auf **−1,8 bis +1,0 dB** in allen Zonen, in denen die Runde länger als drei Sekunden bleibt (Iron Chorus: −0,6 bis +0,3 dB). Die Beete von Razorline liegen nachher in **jeder** Zone unter dem lautesten von Iron Chorus (Arena −36,1 gegen −35,5 LUFS; vorher −32,2).
4. **Spitzen und Spam:** kein Übersteuern in zehn Aufnahmen (Spitze der ganzen Mischung −5,9 dBFS in der Runde, −7,8 im Feld; das Bett allein −24,4); im dichten Feld (zwölf KI-Karts, 130 s) 1014 Kontakt-Ereignisse, **0 unmögliche**, davon nur 24 über der leichten Klasse, und die Audiolage macht daraus **einen** Schlag der Rivalen; Drift 11 Drifts, 8 Stimmenstarts.
5. **Offen / nicht belegt:** **nicht gehört** (Hörproben liegen bereit, §8); der Spieler berührte im Feld-Lauf nichts (seine Kontakte und Drifts sind in S4-17/S4-19 auf dieser Strecke bewiesen); die drei anderen Metal-Welten mit dem geänderten Emitter-Code `NOT MEASURED` in der Engine (die Lua-Suiten laufen); der Pyro-Schlag bleibt vorerst ein Dampfzischen: drei freie Flammen-Aufnahmen liegen als Kandidaten bereit und sind **verdrahtet, aber stumm bis zu deinem Urteil** (Nachtrag §12).
6. **Status: PARTIAL** (alles Messbare belegt, die Soundfarbe selbst braucht dein Gehör).

## 2. Ausgangslage: Designbibel und Klangzonen (VERIFIED)

Quelle der Strecke: `docs/worlds/razorline-riot.md` (Thrash, 176 BPM, 372 Knoten, 1906 m, drei Runden); die acht Klangzonen des Profils sind genau die acht Kunstzonen der Strecke (`track.json` `art_zones`, geprüft von `tools/audio_pipeline/content.py check_profile`). Die Objekte sind die der Strecke: **keine neuen Levelobjekte**.

| Zone (HUD-Name) | Knoten | Was die Designbibel dort baut | Landmarken, die schon da sind (Auswahl) | Gefahren mit eigenem Klang |
|---|---|---|---|---|
| `pit` START GRID | 367–372 | Aufstellung unter dem RIFF-RACERS-Portal | `grid_stand` 4 | — |
| `arena` RIOT ARENA | 1–31 | 178 m Start, Gerüsttribünen, Brennerpylonen, Banner, Lautsprechertürme, Riot Kicker | `arena_stand` 18, `arena_pylon` 8, `kicker_pylon` 2, `arena_tower` 9 | — |
| `alley` KNIFE ALLEY | 32–70 | sechs schnelle Wechsel zwischen Stahlwänden, Publikumsplattformen | `alley_wall` 13, `alley_jet_*` 4 | **2 Riot-Pyros** (`flame`: Ankündigung `spark_zap`, Schlag `steam_vent`) |
| `bridge` RAZOR BRIDGE | 71–144 | erhöhte Stahlbrücke (8 m), Fahnen, Stahlbögen | `bridge_truss` 48, `bridge_flag` 28, `bridge_pylon` 1 | — |
| `core` CORE PIT | 145–221 | überdachte Anlage, hängende Pressen, Ketten und Ballast im Dach | `press_frame` 6, `core_chains` 3, `core_roof` 3 | **6 Pressen** (Ankündigung `structure_creak`, Schlag `press_thud`) |
| `detour` CATWALK CUT | 222–254 | sichere Schleife oder schmaler Catwalk über der Maschinengrube | `detour_pylon` 4, `cut_*` | — |
| `ring` DRIFTWALL RING | 255–320 | drei schnelle Bögen an der bemalten Driftwand | `ring_stand` 11, `ring_pylon` 10, `crowd_fence` 13 | — |
| `finale` RIOT FINALE | 321–366 | Gerade, Schikane, letzte Kurve, Flammen | `finale_stand` 12, `finale_pylon` 5, `finale_banner` 10 | — |

`razorline_dress.py pylon()`: *„every flame on the circuit stands on a visible emitter“*: die 30 Pylonen (8+2+1+4+10+5) sind sichtbare Brenner mit animierter Flamme (`riot-flame-pylon.glb`, Sprint 3). Das Profil vor S4-23 (HEAD `202727e`, Datei unverändert seit S4-02):
globale Schichten `mw_crowd_stage` 0,42 und `ambient_scrapyard` 0,4; je Zone eine bis zwei Schichten; **ein** Emitter (`press_frame` → `mw_machinery_hard`, Radius 30); Akzente `mw_spark_zap` (alley, ring, finale), `mw_metal_clank` + `mw_spark_zap` (core, detour).

## 3. Befunde (alle VERIFIED, `tools/audio_pipeline/world_mix.py`)

| # | Befund | Beleg |
|---|---|---|
| F-1 | **Sechs von neun Klängen sind Dateien von Iron Chorus** (`mw_crowd_stage`, `mw_crowd_distant`, `mw_machinery`, `mw_tunnel_rumble`, `mw_industrial_hum`, `mw_metal_clank` liegen in `assets/audio/processed/worlds/iron_chorus/`). Eigen sind `ambient_scrapyard`, `mw_machinery_hard`, `mw_spark_zap`. | Tabelle der Asset-Pegel (`world-mix/asset-levels.json`, Pfade) |
| F-2 | **Anteil der eigenen Dateien an der Energie des Betts: 3 bis 23 %** (Arena 3 %, Finale 4 %, Brücke 21 %): die Zone klingt nach Iron Chorus. | Modell `world_mix.py table` |
| F-3 | **Die eigene Bettschicht ist 10 bis 14 dB unter der Menge** (`ambient_scrapyard` −47,5 LUFS wirksam gegen −33,1 bis −37,3 der Menge): sie ist maskiert, sie hält nur eine Stimme. | Modell, Engine (§6) |
| F-4 | **Die globale Menge addiert sich zur Zonen-Menge:** Arena 0,42 + 1,0 = 1,42, Finale 1,32, Ring 1,02; Arena **−32,9 LUFS**, Finale **−33,5** gegen das lauteste Bett von Iron Chorus **−35,5** (+2,6 und +2,0 dB). Echt aufgenommen: Arena −32,2, Finale −33,8 gegen −35,5. Das Razorline-Rennen war in den Tribünenzonen **lauter** als die Arena, deren Pegel das Projekt schon hat. | §6 |
| F-5 | **Ein Zufallsakzent ist die Ankündigung einer Gefahr:** Knife Alley spielt alle 6–12 s `mw_spark_zap` (Pegel 0,195), und die Riot-Pyros kündigen sich mit demselben `mw_spark_zap` an (`ambience.lua CUES.flame.telegraph`, Pegel 0,4 × Entfernung ≤ 0,12): der Akzent ist bis zu 4 dB **lauter** als die echte Warnung. Ein falsches Ereignis im Sinn des Abnahmekriteriums. | `world_mix.py check` R3 |
| F-6 | **Vorhandene Klänge, die zu Objekten der Strecke passen, liegen ungenutzt:** `mw_fire_crackle` (30 Brennerpylonen), `mw_chain_rattle` (3 Ketten im Core Pit), `mw_wind_high` (8-m-Stahlbrücke mit 28 Fahnen). In Cathedral, Thunderforge und Frostfire stehen sie als Emitter an Landmarken; Razorline hatte einen Emitter. | Profile der fünf Welten |
| F-7 | **Der Schlag der Riot-Pyro ist ein Dampfzischen** (`CUES.flame.strike` = `steam_vent`): im Bestand gibt es **keinen** Feuer-Einzelklang (`mw_fire_crackle` ist eine Schleife). Im Nachtrag §12 bearbeitet: drei freie Aufnahmen als Kandidaten, verdrahtet, stumm bis zum Hören. | `sounds.json` |
| F-8 | **Die Stimmen der Emitter wurden schlecht verteilt** (Fehler in `ambience.lua`, gilt für alle Welten): die zwei besten Emitter nach Pegel bekamen die zwei Stimmen, auch wenn der zweite einen Klang mit **einer** Stimme spielt (zwei Pylonen; eine Pressenmaschine neben einer Schicht desselben Klangs). Er wurde viermal je Sekunde angefragt und **jedes Mal abgewiesen** (Razorline-Runde 69, dichtes Feld 67 von `mw_machinery_hard`, Iron-Chorus-Runde 33 von `crowd_stage`), und ein Emitter eines anderen Klangs in Hörweite bekam keine Stimme. | §6, `tests/audio_emitters.lua` |
| F-9 | **Die Menge hat keine Rolle außerhalb der Tribünen:** auf der Brücke, im Core Pit und im Umweg lag die globale Menge bei −43,7 LUFS (maskiert, eine Stimme je Zone). | Modell |
| F-10 | **Das Modell ist die Engine** (die Voraussetzung, dass die Zahlen oben etwas bedeuten): Bett allein aufgenommen gegen das Modell: −1,8 bis +1,0 dB (§6). | Engine |

## 4. Änderungen

### 4.1 Das Profil (`game/content/audio/worlds/razorline_riot.json`, das `.lua` ist erzeugt: `presentation_assets.build()`)

| Teil | Vorher | Nachher | Warum |
|---|---|---|---|
| globale Schichten | `mw_crowd_stage` 0,42, `ambient_scrapyard` 0,4 | **nur** `ambient_scrapyard` **0,6** | F-4, F-9: die Menge gehört in die Tribünenzonen; das eigene Bett wird um +3,5 dB hörbar (F-3) |
| `pit` / `arena` / `alley` / `ring` / `finale` Menge (global + Zone) | 0,97 / **1,42** / 0,87 / 1,02 / **1,32** | **0,75 / 0,80 / 0,65 / 0,75 / 0,80** | F-4: kein Bett über Iron Chorus; das Gefälle der Zonen bleibt (Arena und Finale am lautesten) |
| `bridge` | `mw_crowd_distant` 0,5, `mw_industrial_hum` 0,25 | `mw_crowd_distant` 0,5, **`mw_wind_high` 0,6** | F-6: erhöhte Stahlbrücke; der Hum (−53 LUFS, 13 dB unter dem Bett) hielt nur eine Stimme: weg (Stimmenbudget, R4); 0,6 ist der Pegel der Thunderforge-Brücke |
| `core`, `detour` | unverändert (Schichten) | unverändert; ohne globale Menge | — |
| Emitter | `press_frame` (Radius 30, 0,7) | dazu **`arena_pylon`, `kicker_pylon`, `bridge_pylon`, `detour_pylon`, `ring_pylon`, `finale_pylon` → `mw_fire_crackle`** (Radius 28, 0,8) und **`core_chains` → `mw_chain_rattle`** (Radius 40, 0,6) | F-6: jede Flamme der Strecke steht auf einem sichtbaren Brenner; die Ketten hängen im Dach des Core Pit. Radius und Pegel in der Spanne der Welten, die diese Klänge schon als Emitter haben (Cathedral Fackel 0,45/18 m, Brasero 0,6/26 m, Glockenturm-Kette 0,5/40 m) |
| Akzente | `alley`: `mw_spark_zap` | **kein** Akzent in `alley` | F-5; die übrigen Akzente bleiben (core, detour: Klonk und Zap; ring, finale: Zap) |

Nicht angefasst: Zonen `pit`, `core`, `detour` (Schichten), `fade_seconds`, die Gefahren-Cues (GM-CON-05/06), `metal_routes`.

### 4.2 Was **nicht** geändert wurde und warum (Schritt 2 des Auftrags: „rauere Kontakt-/Driftvarianten mappen“)

Die Kontakt-, Drift- und Bodenklänge sind **nicht je Strecke gewählt, sondern je Material und Stärke** (S4-16/17/19): `contact.lua STYLES` wählt nach der Wand (`track/material.lua wall_style`; Razorline: `metal`, dieselbe Klangfamilie `collision_*` mit drei Klassen nach der Aufprallgeschwindigkeit 2/5/10 m/s), `ground.lua` nach der Klasse unter dem Kart (Asphalt, Kerb, Metall: `metal_routes: ["catwalk_cut"]` ist für den Catwalk gesetzt, Drift 0,65 statt 0,4 auf Metall). Die stärkeren Klassen (`collision_heavy`, `tyre_lockup`) gelten für **jede** Strecke gleich. Eine „rauere Variante für Razorline“ gibt es im Bestand nicht: `heavy` (Scrape 0,94) ist die Steinwand der Kathedrale, `stone`/`ice` sind Materialien. Sie je Strecke zu erzwingen hieße, eine Wand als etwas auszugeben, was sie nicht ist (und die Datei des Stils `vfx.json` gehört Sprint 3). **Entscheidung:** nicht ändern; die Rauheit von Razorline kommt aus dem Bett, den Emittern und den Gefahren, nicht aus einem anderen Aufprallklang. Wenn du nach dem Hören mehr Rauheit im Aufprall willst, ist das ein neues Asset (A-10) und kein Mapping.

### 4.3 `game/core/audio/ambience.lua`: die Stimmen der Emitter (F-8, gilt für alle fünf Welten)

Vorher: jeder Emitter besaß eine eigene Stimme; die zwei besten nach Pegel durften sie anfragen. Jetzt gehört eine Stimme zu einem **Platz des Klangs** (`state.emitter_slots[sound][i]`), und die zwei Stimmen gehen an die zwei besten Emitter, die **wirklich klingen können**: ein Klang hat `max_voices` Stimmen, eine laufende Schicht desselben Klangs hält eine. Fährt das Kart an einer Reihe Pylonen vorbei, **wandert** die eine Flammen-Stimme von Pylone zu Pylone: der Pegel gleitet (Zeitkonstante 0,3 s) auf den Pegel des neuen, das Panorama ist das des neuen. Nichts wird abgewiesen, nichts wird zweimal gestartet.

| | alt | neu |
|---|---|---|
| zwei Pylonen und eine Kette in Hörweite | eine Flamme (die Kette bekommt keine Stimme), 639 Abweisungen/min beim Vorbeifahren an zehn Pylonen | eine Flamme **und** die Kette, 0 Abweisungen |
| zwei Pressenmaschinen neben der Schicht `mw_machinery_hard` | beide gefragt, die zweite 4× je s abgewiesen | eine Stimme (die Schicht hält die andere), die Kette bekommt die zweite |
| Engine, Razorline, Runde / dichtes Feld | 69 / 67 `same_sound:mw_machinery_hard` (+1 `category_full:mw_crowd_stage`) | **0 / 0** (die eine Abweisung im Feld ist `same_sound:jump`, ein Gameplay-Klang) |
| Engine, Iron Chorus, Runde | 33 `same_sound:crowd_stage` | 0 |

Test `tests/audio_emitters.lua` (13 Prüfungen, echter Stimmendienst und echtes Ambience-Modul auf Ersatz-Natives; beide Interpreter-Spuren über `tests/test_world_mix.py`); **fünf gezielte Fehler** der Zuteilung (die Schicht hält keine Stimme, nur eine Emitter-Stimme, immer Platz 1, Stimmenlimit ignoriert, kein Gleiten) werden **5 von 5** erkannt. Iron Chorus bleibt in der Engine gleich (Bett nachher gegen vorher −0,4 bis 0,0 dB je Zone).

### 4.4 Entwicklerwerkzeug

`ambience.bed_line` (`AUDIO_BED epoch,race,zone,layers,emitters`, jede Sekunde, **nur** mit `racing.audio_state=1`) und der Schalter `racing.audio_bed_only=1` (nur mit `audio_state`: Effekte, UI und Musik auf 0, nur die Ambience ist hörbar). `tools/audio_pipeline/world_mix.py`: `measure` (Pegel und Spektrum der Dateien), `table`, `check` (die Regeln R1–R5), `capture`/`analyze`/`fixture` (echte Engine-Läufe), `render` (Hörproben). `docs/engineering/audio-sprint-4/world-mix/asset-levels.json`: die gemessenen Zahlen der 37 Dateien (mit SHA-256; ein geänderter Klang macht den Test rot).

## 5. Unterschied zu Iron Chorus (VERIFIED, Modell und Engine)

| | Iron Chorus | Razorline Riot (vorher) | Razorline Riot (nachher) |
|---|---|---|---|
| Bank / Klangdateien | `iron_chorus` (eigene IDs) | `metal_world_1`, 6 von 9 Klängen = Dateien von Iron Chorus | 10 Klänge, **5 = Dateien von Iron Chorus** (Menge, ferne Menge, Maschine, Tunnel, Hum), **5 eigene** (Bett, Maschine hart, Feuer, Kette, Wind) + Zap und Klonk als Akzente |
| Anteil eigener Dateien an der Bettenergie je Zone | Bezug | 3–23 % | **20–79 %** (Arena 20, Alley 28, Brücke 79, Core 31, Umweg 71, Ring 23, Finale 21, Pit 23) |
| lautestes Bett (Engine, nur Ambience) | Arena **−35,5 LUFS** | Arena −32,2, Finale −33,8 | **Arena −36,1**, Ring −37,2, Finale −37,0 |
| Charakter der Zonen | Arena = Bühnenmenge; Canyon = Tunnelrumpeln; Schmiede = Dampf und Maschine; Rückseite leise | Menge überall, lauter als Iron | Menge nur in den Tribünenzonen (Arena, Alley, Ring, Finale, Pit); **Brücke = Wind**; **Core Pit = Tunnel, harte Maschine, Kette**; Umweg = Maschine + Bett |
| Emitter | `forge_furnace` (Maschine), `main_stage` (Menge; kann nie klingen, die Schicht hält die Stimme) | `press_frame` | `press_frame` (Maschine hart), **30 Pylonen (Feuer)**, **3 Ketten** |
| Zufallsakzente | Schmiede: Dampf, Klonk; Canyon, Rückseite: Klonk | Zap, Klonk | Zap, Klonk (ohne Alley) |
| eigene Gefahren-Klänge | Kolben (`steam_vent`), Dampf | Pressen (`structure_creak` / `press_thud`), Pyro (`spark_zap` / `steam_vent`) | unverändert |
| Stimmen gleichzeitig (Modell, ungünstigste Nachbarzonen plus Emitter) | 6 von 8 | 7 | 7 |

**Was ich nicht sagen kann:** wie das klingt. Die Unterschiede sind Dateien, Pegel und Orte; ob „Wind auf der Brücke“ und „Feuer an den Pylonen“ zu „rau und druckvoll“ passen, ist deine Entscheidung (§8).

## 6. Drift, Kollision, dichtes Feld und die Engine (VERIFIED)

**Bedingungen** (alle Läufe): Defold 1.14.1 Debug-Engine, Radeon 890M (Vulkan), Seed 731, Headliner, `racing.audio_state=1`, OpenAL Soft `wave` (die exakte Gerätemischung als Datei, nichts erreicht die Lautsprecher), Musik aus. `bed` = Lap-Fixture mit nur der Ambience hörbar (`racing.audio_bed_only=1`), `lap` = ein Kart, zwei Runden, das Feld steht, `field` = zwölf KI-Karts vom Stand, 130 s. Fenster einer Zone: ab 2,5 s nach dem Zonenwechsel (die Schichten sind zu 98 % eingeschwungen), bis zur letzten `AUDIO_BED`-Zeile in der Zone.

**Das Bett allein, echte Aufnahme gegen Modell** (LUFS, `ebur128`):

| Zone | Razorline vorher: Modell / **Engine** | Razorline nachher: Modell / **Engine** | Änderung (Engine) | Fenster nachher |
|---|---|---|---|---|
| pit | −36,1 / −37,8 | −37,5 / −40,5 | −2,7 | 2 s (Start, die Schleifen laufen an) |
| arena | −32,9 / **−32,2** | −37,1 / **−36,1** | **−3,9** | 7 s |
| alley | −36,9 / −37,8 | −38,4 / −40,2 | −2,4 | 10 s |
| bridge | −40,8 / −41,2 | −40,6 / −41,4 | −0,2 | 25 s |
| core | −37,5 / −37,6 | −38,0 / −38,3 | −0,7 | 27 s |
| detour | −41,1 / −40,7 | −42,5 / −42,7 | −2,0 | 7 s |
| ring | −35,7 / −35,8 | −37,5 / −37,2 | −1,4 | 17 s |
| finale | −33,5 / **−33,8** | −37,1 / **−37,0** | **−3,2** | 12 s |

Zum Vergleich Iron Chorus (Engine): Arena **−35,5**, Finale −36,0, Pit −37,6, Schmiede −37,5, Sprung −38,4, Canyon −38,9, Gitarre −41,0, Rückseite −42,6. **R1 gilt in der Engine:** die lauteste Razorline-Zone nachher (Arena −36,1) liegt **0,6 dB unter** der lautesten von Iron Chorus; vorher lag sie 3,3 dB darüber. Modell gegen Engine (vorher und nachher): −1,8 bis +1,0 dB (Pit ausgenommen: zwei Sekunden Start); die laufenden Schichten stimmen mit dem Soll überein (`gain_error` ≤ 0,007 je Zone), **keine** Schicht lief nicht. Spitze des Betts allein: −22,4 → **−24,4 dBFS**.

**Die Emitter klingen dort, wo ihre Objekte stehen** (Engine, `AUDIO_BED`): `mw_fire_crackle` in arena, alley, bridge, detour, ring, finale; `mw_chain_rattle` und `mw_machinery_hard` im core.

**Die ganze Mischung** (Motor + Effekte + Ambience, Musik aus; ein Kart, zwei Runden): vorher Spitze −5,85 dBFS, True Peak ≤ −5,8 dBTP, Zonen −21,0 bis −24,1 LUFS; nachher Spitze −5,87, True Peak ≤ −6,3, Zonen −21,0 bis −24,6; Iron Chorus −7,4 / −7,5 / −20,7 bis −22,8. **Die Mischung ändert sich um höchstens 0,5 dB je Zone**: das Bett liegt nachher 13 bis 20 dB unter ihr (vorher in der Arena nur 10) und der Motor trägt sie (Motorschleife bei voller Verstärkung −29,1 LUFS). Das ist auch der Beleg, dass das Rennen **akustisch lesbar** bleibt: nichts am Bett rückt an die Effekte heran. **Kein Übersteuern** (0 Abtastwerte bei Vollaussteuerung) in allen zehn Aufnahmen.

**Stimmenbudget** (Kategorie `ambience`, Grenze 8): Spitze in der Runde 7 / 7, im Feld 8 / 8 (vorher wie nachher am Limit; Iron Chorus ebenso 8); `category_full` vorher 1 (`mw_crowd_stage`), nachher 0.

**Das dichte Feld** (zwölf KI-Karts vom Stand, 130 s, Razorline Riot):

| | vorher | nachher |
|---|---|---|
| Kontakt-Ereignisse (Wand, Kart, Rampenkörper) | 1025 | 1014 |
| davon `significant_collision/barrier` / `/kart` / `wall_contact/barrier` | 381 / 256 / 388 | 376 / 252 / 386 |
| in der Arena (Startaufstellung) | 1005 | 994 |
| Ereignisse mit Aufprall ≥ 2 m/s (leichte Klasse) / ≥ 10 m/s | 24 / 2 | 24 / 2 |
| **unmögliche Ereignisse** (Wand mit mehr Aufprall als Kartgeschwindigkeit, Kart-Kontakt ohne Gegner, unbekannte Art) | **0** | **0** |
| Kontakte des Spielers (KI fährt ihn) | 0 | 0 |
| Schläge der Rivalen: gespielt / zurückgehalten (Lücke) / Budget / zu fern (> 50 m) | 1 / 11 / 2 / 9 | 1 / 11 / 2 / 9 |
| Drift: Drifts / Stimmenstarts / Wiederaufnahmen | 11 / 8 / 0 | 11 / 8 / 0 |
| Spitze, ganze Mischung | −7,14 dBFS | −7,80 dBFS |
| abgewiesene Starts | 68 (67 Emitter) | 1 (`jump`) |

Gelesen: 98 % aller Ereignisse sind das Gedränge der Startaufstellung (Zone `arena`), 98 % liegen **unter** der leichten Klasse (2 m/s) und sind deshalb stumm; was hörbar werden könnte, geht durch die Lücke, das Budget und die Entfernung (S4-19): aus 512 Ereignissen der Rivalen wird **ein** Schlag. Ein falsches Kollisionsereignis erzeugen die neuen Teile nicht: **kein** Akzent, Emitter oder Gefahren-Cue des Profils ist ein Kontaktklang (`collision_*`, `wall_*`: R3, Test), und kein Kontaktereignis der Aufnahme ist physikalisch unmöglich. Dass die Kontakte vorher und nachher gleich sind (±0,6 %), belegt, dass das Profil sie nicht berührt. Der Spieler selbst (Wand, Reiben, Drift auf dieser Strecke) ist in S4-17/S4-19 gemessen (`06-tires-and-physics-sfx.md`, 11 Runden des ganzen Felds auf Razorline Riot, Streifen und Grenzversuche).

## 7. Regeln (`world_mix.py check`, Test `tests/test_world_mix.py`)

| | Regel | Iron Chorus | Razorline vorher | Razorline nachher |
|---|---|---|---|---|
| R1 | kein Bett (Schichten + Emitter am Fuß) lauter als das lauteste von Iron Chorus, bei Welten ≠ Iron mit 1,0 dB Abstand (das Modell liest die Engine auf 1,0 dB genau) | pass (Bezug) | **fail** (Arena, Finale, Pit, Ring) | pass |
| R2 | alle Schichten, Emitter und Akzente sind registrierte Klänge der Bank; ein Emitter passt auf eine Landmarke der Strecke (keine erfundenen Objekte); eine Schicht ist eine Schleife, ein Akzent nicht | pass | pass | pass |
| R3 | kein Akzent einer Zone ist ein Klang, den eine Gefahr derselben Zone als Cue benutzt, und keiner ein Kontaktklang | pass | **fail** (alley) | pass |
| R4 | die Schleifen, die gleichzeitig klingen können (zwei Nachbarzonen im Überblenden plus die zwei Emitter-Stimmen), lassen eine der 8 Stimmen für einen Einzelklang frei | pass (6) | pass (7) | pass (7) |
| R5 | jede Zone hat eine Schicht oder einen Emitter aus einer Datei, die Iron Chorus nicht benutzt, höchstens 12 dB unter der lautesten Schicht | pass | **fail** (Arena, Finale) | pass |

Die Regeln sind meine Zahlen (die Grenze von R1 ist der Bestand von Iron Chorus; 12 dB und 1,0 dB sind meine Wahl); der Test zeigt für jede, dass sie das **findet, wofür sie da ist** (Profil von HEAD, ein Akzent `spark_zap` in alley, ein Emitter ohne Landmarke, zu viele Schichten, ein Profil ohne eigene Schicht).

## 8. Hören (nicht gehört, nicht freigegeben)

`~/dev/github/game-audio-forge/output/riff-racers-s4/listening/razorline-1/` (README.txt dort):

| Ordner | Inhalt | Was es ist |
|---|---|---|
| `beds-model/` | `{zone}_{before,after}.wav`, je 10 s, ein gemeinsamer Pegel für alle 16 Dateien (+13,4 dB) | das Bett jeder Zone: die Schichten der Zone aus den Dateien des Spiels, aufsummiert (**Modell**, kein Engine-Mitschnitt; ohne Emitter und Akzente) |
| `bed-engine/` | `before_bed.wav`, `after_bed.wav` | die **echte Engine**, nur die Ambience, zwei Runden, ein gemeinsamer Pegel (+16,4 dB; die Aufnahmen sind leise); enthält die Emitter |
| `lap-engine/` | `before_lap.wav`, `after_lap.wav` | die **echte Engine**, Motor + Effekte + Ambience, Musik aus, wie aufgenommen |

Gefragt: **(1)** klingt Razorline im Bett jetzt anders als Iron Chorus, und zu „rau und druckvoll“? **(2)** Passen Wind (Brücke), Feuer (Pylonen) und Kette (Core Pit)? **(3)** Ist die Menge in der Arena und im Finale noch genug „Spitze“ (sie ist 3,3 und 3,2 dB leiser als vorher, damit sie nicht über Iron Chorus liegt)? **(4)** Verwechselst du `mw_metal_clank` (Akzent in core und detour) mit einem Aufprall? Davon hängt ab, ob er bleibt: ich habe ihn nicht entfernt, weil der Bestand ihn zwar als Klang, aber nicht als Ereignis führt (R3 findet keinen Konflikt), und weil ich das Urteil nicht fällen kann, ohne es zu hören.

## 9. Tests (VERIFIED; Befehle in §11)

| Test | Prüfungen | Ergebnis |
|---|---|---|
| `tests/audio_emitters.lua` (über `tests/test_world_mix.py`, beide Spuren) | 13: zwei Pylonen und eine Kette, Schicht hält eine Stimme, Zwei-Stimmen-Klang, Alt-Regel (Rangfolge), Pylone außer Hörweite, eine Minute an zehn Pylonen (0 Abweisungen, Pegel gleitet < 0,06 je Bild, Stimme folgt) | PASS |
| `tests/test_world_mix.py` | 29: Asset-Zahlen aktuell, alle Schichten der fünf Welten gemessen, R1–R5 pass für Iron Chorus und Razorline und je ein gezielter Fehler pro Regel, Razorline ≠ Iron Chorus, Emitter stehen auf den Objekten der Dress-Datei (`riot-flame-pylon.glb`, Ketten), erzeugtes `.lua` folgt dem `.json`, Rekorderzeile, Feld-Bericht mit unmöglichem Ereignis, **Engine-Fixture** (Modell = Engine ±2 dB, R1 in der Engine, Emitter klingen, nichts übersteuert, Abweisungen, Iron Chorus unverändert, Feld sauber) | PASS |
| bestehende Suiten, die das Modul berühren (`audio_hazard_cues` 141, `audio_voice_lifecycle` 149, `audio` Vertrag) | wie vorher | PASS |
| Gegenprobe Emitter-Zuteilung | 5 gezielte Fehler | 5 von 5 erkannt |
| Engine-Läufe | Bett, Runde, dichtes Feld vorher und nachher, Iron Chorus vorher und nachher, `tests/fixtures/world_mix_engine_1_14_1.json` | 10 Aufnahmen, 0 Skriptfehler |

## 10. Risiken, Nicht-Gemessenes, Freigaben

* **Nicht gehört.** Alles hier ist Pegel, Ort und Dateiname. Eine Soundfarbe ist keine Zahl; PASS für das Kriterium „eigene Soundfarbe“ gibt es erst nach deinem Gehör (§8).
* **Die Dateien sind dieselben maskierten Bettschichten wie vorher**, nur anders verteilt: ihre Qualität (L13/L21 REVIEW für die SA3-Betten, A-10) ist nicht neu geprüft.
* **Der Schlag der Pyro bleibt ein Dampfzischen, bis du eine der drei Flammen gewählt hast** (F-7, §12). Die Quellen sind frei (CC0), ihre Herkunft ist nur teilweise belegt (eine mit Risiko `low-medium`).
* **Die Menge in Arena und Finale ist leiser als vorher.** Das ist die Folge der Regel „nicht über Iron Chorus“; wenn die Tribüne „riot“ sein soll, ist die Frage, ob **Iron Chorus** leiser sein müsste (S4-22), nicht Razorline lauter.
* **Der geänderte Emitter-Code gilt für alle fünf Welten.** Iron Chorus ist in der Engine nachgemessen (Bett ±0,4 dB, Abweisungen 33 → 0); Cathedral, Thunderforge und Frostfire: `NOT MEASURED` in der Engine (ihre Lua-Suiten laufen in der Validierung). Ihre Pakete (S4-24 bis S4-26) sollten ihre Emitter neu hören: dort wanderte bisher keine Stimme, jetzt tut sie es.
* **Das dichte Feld zeigt den Spieler nicht im Kontakt** (die KI fuhr ihn sauber): sein Wand- und Driftklang auf dieser Strecke ist in S4-17/19 belegt, nicht hier wiederholt.
* **Stimmenbudget:** die Kategorie `ambience` steht im dichten Feld bei 8 von 8 (vorher auch; Iron Chorus auch); R4 hält Razorline im Entwurf bei 7. Die Stimmen der Hazard-Cues und Akzente teilen sich diese 8.
* **Freigaben:** keine nötig (kein `game.project`, kein Freeze-Pfad). Offen aus früheren Paketen: A-10, A-12, A-14, A-15, A-16, A-19 (Hörentscheidung).
* **Messgrenze:** das Fenster einer Zone ist 2 bis 27 s; kurze Zonen (Arena 7 s, Umweg 7 s) haben eine Unsicherheit von etwa ±1 dB; das Modell liest sie auf −1,8 bis +1,0 dB.

## 11. Befehle und Rollback

```bash
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py table iron_chorus razorline_riot
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py check razorline_riot
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py measure                       # nur nach einer Änderung an einem Klang
./tools/defold build
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py capture --track razorline_riot --mode bed   --out build/s423/bed
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py capture --track razorline_riot --mode lap    --out build/s423/lap
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py capture --track razorline_riot --mode field  --out build/s423/field
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py analyze build/s423/bed
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py render --before <altes Profil.json> --out build/s423/listening
.cache/ui-qa/bin/python tools/validation/run_lua.py tests/audio_emitters.lua
```

**Rollback:** den Commit zurücknehmen. Das Profil allein (Daten) geht mit `git checkout <Basis> -- game/content/audio/worlds/razorline_riot.json game/content/audio/worlds/razorline_riot.lua` zurück, die Emitter-Zuteilung mit `ambience.lua` (der Rest ist Entwicklerwerkzeug). Außerhalb des Repositorys: `listening/razorline-1/` löschen; das Spiel ändert sich dadurch nicht.


## 12. Nachtrag: der Schlag der Riot-Pyro (Auftrag des Inhabers: „wenn das geht mach das bitte“, 2026-11-25)

**Ergebnis in einem Satz:** drei freie Flammen-Aufnahmen sind zugeschnitten, der Auslöser nimmt sie, sobald das Spiel eine kennt, und der **ganze Weg** wurde einmal in der echten Engine durchgespielt und wieder zurückgenommen; **registriert ist nichts**, weil das Spiel nichts Ungehörtes bekommt (wie beim Limiter, A-19). Sag mir, welche Flamme (oder alle drei im Wechsel, wie bei den Schlägen und der Menge), und es sind zehn mechanische Schritte (§12.6).

**12.1 Was der Schlag ist.** Die Riot-Pyros (`alley_jet_1`, `alley_jet_2`, Knife Alley, Knoten 46 und 61) kündigen sich 1,02 s lang an (`mw_spark_zap`), dann stehen 0,25 s Strike und 0,85 s Extended lang eine Flammensäule auf der Düse. Der Klang läuft **einmal zu Beginn des Strike** (`ambience.lua`, nur innerhalb 120 m); bisher war es das Dampfzischen `mw_steam_vent` (F-7). Ein Schlag von etwa einer Sekunde passt zur Säule.

**12.2 Freie Pakete zuerst.** Im Projekt gibt es nichts (Kenney: Aufprall und Schritte; `mw_fire_crackle` ist eine Schleife von 7,9 s). Freesound, CC0-Filter, acht Suchen (Flammenwerfer, Gasbrenner, Feuer-Whoosh, Flammenstoß, Feuerball, Feuerstoß, Fackel, Propan), 89 Treffer; von den 8 mit passender Länge, deren Seite ich gelesen habe oder deren Datei ich gemessen habe:

| Quelle | was die Seite sagt | Entscheidung |
|---|---|---|
| `637533` kyles „flame burst ignite bbq barbecue“ (1,0 s) | „recorded with Sony PCM-D50, Tascam DAP1 DAT with AT835 stereo mic, or Zoom H2“, 1,2 K Downloads | **genommen** (Risiko low) |
| `459884` LilMati „Flamethrower“ (2,3 s) | Tags propane, shot, game; keine Angabe zur Entstehung | **genommen** (Risiko low-medium) |
| `412558` GrimGrum „Combust.wav“ (3,0 s) | „Fire consuming a cardboard Box“, 1,4 K Downloads | **genommen** (Risiko low) |
| `831929` 1bob „Flamethrower“ (1,0 s) | „processed audio of blowing onto the mic“ | **nicht genommen**: es ist kein Feuer, sondern ein Hauch, der wie das Dampfzischen klänge |
| `525273` TheSupremeMuffinPooter „Turning on Gas Stove“ (4,1 s) | ein Küchenherd; Zündklick, Zischen | nicht genommen (Herd, kein Strahl) |
| `592572`, `244926`, `431174` (Flame Burst 6,9 s; fire-whoosh 3,9 s; Fireball Explosion 1,1 s) | Spektrum fast nur unter 100 Hz (Schwerpunkt 21 bis 68 Hz): Dröhnen, kein Flammenrauschen | nicht genommen (Messung, nicht Gehör) |
| `855898` qubodup „Fire Explosion“, `447941` Breviceps „Blast + Flamethrower cooldown“, `260554/5` LookIMadeAThing „Basic Fire Whoosh“, `442871/2` qubodup „Fire Spell/Magic“, 8-Bit-Treffer | Spiel-Effekte; ob aufgenommen oder erzeugt, belegt die Seite nicht | nicht genommen (Herkunft nicht belegbar) |

**12.3 Die drei Kandidaten** (`recorded_sources.py`, Stück `pyro-strike`; nur Ausschnitt, Blenden, Pegel; Fenster aus der 50-ms-Hüllkurve und dem Spektrum gewählt, **nicht nach Gehör**; die Dateien liegen im Kandidatenspeicher, `owner_heard: null`):

| Schnitt | Quelle | Fenster | Länge | LUFS / Spitze | was die Zahlen sagen |
|---|---|---|---|---|---|
| `pyro-strike-r1` | 637533 | 0,00 s | 0,90 s | −18,0 / −1,0 dBTP | Gasflamme: ein tiefes Wummern (57 % der Energie unter 250 Hz) mit Knistern; fällt bis 0,9 s um 45 dB |
| `pyro-strike-r2` | 459884 | 0,00 s | 1,10 s | −17,0 / −0,6 dBTP | Propan-Strahl: beginnt auf der Spitze, das Rauschen (meist 250 Hz bis 2 kHz) fällt in 1,1 s um 13 dB: eine Säule, die steht |
| `pyro-strike-r3` | 412558 | 0,30 s | 1,20 s | −16,0 / −3,1 dBTP | brennende Pappe: 0,1 s leises Zischen (−20 dB), das Whoosh erreicht die Spitze 0,25 s später, fällt bis 0,5 s auf −17 dB, brennt dann weiter; 90 % unter 250 Hz |

**12.4 Die Verdrahtung (stumm bis ein Klang registriert ist).** Neuer Profilschlüssel `cue_overrides` (`ambience.lua`): ein Welt-Profil darf für eine Stufe eines Cue-Satzes einen eigenen Klang nennen. `razorline_riot.json`: `{"flame": {"strike": ["flame_burst", 1.05]}}`. **Hat die Bank den Klang** (`mw_flame_burst`), spielt der Strike ihn; **sonst** spielt die Stufe das, was der Satz immer hatte (`mw_steam_vent`). Die Ankündigung bleibt der Zap. **Nur Razorline:** Iron Chorus und Frostfire haben dieselbe `flame`-Gefahr und bleiben beim Dampf (ihre Pakete S4-22 und S4-26 entscheiden selbst). Test `tests/audio_hazard_cues.lua` Abschnitt 3 (8 Prüfungen, beide Spuren): nichts registriert → Zap und Dampf; registriert → Zap und Flamme, Pegel 1,05 an der Düse, ein Cue je Stufe wie zuvor; eine Welt ohne Schlüssel → Dampf. **Fünf gezielte Fehler** (Override ignoriert, kein Rückfall, Override für jede Welt, falscher Pegel, Override auch auf der Ankündigung) werden **5 von 5** erkannt. `world_mix.py` R3 kennt die Overrides (ein Akzent mit dem Klang des Strike wäre wieder ein falsches Ereignis).

**12.5 Das Tor** (`asset_gate.py` `MOMENTS['pyro-strike']`: Bank `metal_world_1`, Kategorie `ambience`, Klang `mw_flame_burst`, Dateien `flame_burst_r1..3`, 1 Stimme, Priorität 65, Abklingzeit 1 s, Tonhöhe 0,98–1,02, Pegel 0,3 wie `mw_spark_zap`; **die Zahlen sind mein Vorschlag**): `apply_sfx` schreibt für ein Stück ohne gehörten Schnitt nichts (der Lauf ändert keine Datei). Test im Temporärbaum mit von Hand gesetztem Hörergebnis: ein Eintrag, drei Varianten, die richtige Bank, drei Rezepte, drei Registry-Packs; im Spiel selbst steht kein `flame_burst`.

**12.6 Der Probelauf der Registrierung in der echten Engine** (im Arbeitsbaum, **vollständig zurückgenommen**; Messwerte in `tests/fixtures/pyro_strike_dry_run_engine_1_14_1.json`). Schritte: `owner_heard` von Hand gesetzt; `asset_gate.py apply-sfx` (24 Rezepte, 23 Quellen, 9 Klänge); `.cache/ui-qa/bin/python tools/audio process --only worlds/metal_world_1/flame_burst_` (**mit dem QA-Interpreter**: `./tools/audio` startet das System-Python ohne scipy und bricht ab); `tools/audio generate`; `presentation_assets.build()` und `shell_assets.build()`; eine Credits-Gruppe; `./tools/defold build` (der Kapazitätsprüfer läuft mit: PASS); zwei Engine-Läufe auf Razorline Riot (Bett allein, ganze Mischung; je zwei Runden).

| Befund des Probelaufs | |
|---|---|
| Strikes der beiden Pyros in zwei Runden | **9**, alle `mw_flame_burst` (die drei Varianten reihum), Ankündigungen 8, alle `mw_spark_zap`; kein `mw_steam_vent` mehr an den Pyros |
| Pegel am Strike (`min(1,5, 1,05 × Abstandskurve)`) | 0,05 bis 1,0 je nach Abstand (120 m Hörweite) |
| Abweisungen / Skriptfehler | 0 / 0 in beiden Läufen |
| technische Prüfung des Tors (echte Decoder) | alle drei PASS: Spitze −11,5 bis −12,1 dBTP, −27,9 bis −29,0 LUFS (Effekte des Projekts liegen bei −12 dBFS), Ränder 0,0004 und besser, 0,9 / 1,1 / 1,2 s |
| Zusammenfassung | der erste Bett-Lauf stürzte nach 99 s mit `VK_ERROR_DEVICE_LOST` ab (GPU-Fehler im Treiber `radv/amdgpu`, **kein Audiofehler**); der Wiederholungslauf war vollständig |
| Rennkollektionen und Kapazität | die vier Welten der Bank `metal_world_1` bekommen je drei `.sound`-Komponenten (je eine Stimme je Variante). `sound.max_component_count` (Razorline Riot, `riff-capacity`): **153 → 156 von 192** (79,7 % → 81 %): der Prüfer meldet ab 80 % eine **Warnung** (`suggested 208`), keinen Fehler; `game.project` bleibt gesperrt und wird nicht angefasst; `sound.max_sound_data` 113 → 116 von 160 |

**Was nach deinem Ja geändert werden muss** (der Probelauf lief mit „DRY-RUN“ als Hörergebnis und fiel erwartungsgemäß an diesen Stellen um):

1. `owner_heard` der gewählten Schnitte in `recorded_sources.py` (`OWNER_HEARD_PYRO`, Datum, Wortlaut), Manifest neu bauen; nicht gewählte Schnitte bleiben `null` (das Tor nimmt nur gehörte).
2. `asset_gate.py apply-sfx`, `.cache/ui-qa/bin/python tools/audio process --only worlds/metal_world_1/flame_burst_`, `tools/audio generate`, `presentation_assets.build()` und `shell_assets.build()`, `asset_gate.py manifest`.
3. **Credits** (S4-E1): die Packs `audio-fs-637533`, `audio-fs-459884`, `audio-fs-412558` (je nach Wahl) in `game/content/credits.json` (neue Gruppe „Flame recordings“); sonst bricht die Credits-Prüfung („external registry coverage mismatch“). `tests/credits_ui.lua:7` zählt die Gruppen: die Zahl dort wächst um eins.
4. **Lückenmatrix:** die ID `mw_flame_burst` in `existing_assets` der Zeile GM-CON-05 (sonst „registry id … is named by no matrix row“); das Zählen in `tests/test_asset_gate.py` (21 → 24 Dateien, 7 → 8 Klänge) und die „noch leer“-Prüfungen (`test_a_heard_pyro_strike…`, `test_the_pyro_strike_candidates…`, `test_the_game_is_still_without_the_sound`, der Abschnitt 3 von `tests/audio_hazard_cues.lua`: Fall „nichts registriert“) auf „registriert“ umstellen.
5. **Lizenzliste** (`14-licenses.md`): eine neue Zeile (Quellen, Stufe REVIEW wie L36, Rückbau), `license-matrix.csv`; die Zeile `L36` im Tor-Manifest (fest verdrahtet) verweist sonst auf die Publikumsquellen.
6. Engine-Lauf mit dem registrierten Klang (`world_mix.py capture --mode bed`), Freeze-Prüfungen, `./tools/validate`.

**12.7 Hören** (`~/dev/github/game-audio-forge/output/riff-racers-s4/listening/razorline-1/pyro/`, README dort): `single/pyro_strike_flame_{1,2,3}.wav` (so, wie das Spiel sie spielen würde) neben `pyro_strike_old_steam_{1,2,3}.wav` (was heute spielt); `engine/alley_before_steam.wav` und `engine/alley_after_flame_burst.wav` (die echte Engine, Knife Alley, 15 s, nur die Ambience, ein gemeinsamer Pegel; nachher mit den drei Flammen im Wechsel). Gefragt: **klingt eine davon wie eine Gasflamme, die kurz aufsteht, und passt sie zu „rau und druckvoll“? Welche, oder alle drei im Wechsel?** Und: ist ein tiefes Wummern (r1, r3) oder ein Rauschen (r2) das, was du von einer Pyro erwartest?

**12.8 Risiken.** Nicht gehört. Die Fenster sind aus Zahlen. Herkunft: eine Quelle mit `low-medium`, die Seite sagt nicht, wie sie entstand; keine Urheberkette geprüft (wie L36). Das tiefe Wummern (r1, r3: 57 bis 90 % unter 250 Hz) wird von kleinen Lautsprechern kaum wiedergegeben; r2 trägt auch dort. Die Strike-Stufe spielt einen Schlag je Strike (0,25 s), die Säule steht danach noch 0,85 s ohne Klang (Stufe `extended` hat im Satz keinen Cue): ein längerer Klang als etwa 1,2 s würde sie decken, ein Rauschen darüber hinaus wäre eine Schleife und eine neue Änderung am Cue-System. Iron Chorus und Frostfire: unverändert.
**Kapazität:** jede registrierte Variante kostet eine der 192 Sound-Komponenten (jetzt 153, mit drei Varianten 156 = 81 %: die Warnung des Kapazitätsprüfers erscheint ab 80 %, schon eine einzige Variante bringt sie auf 154 = 80,2 %). Das ist ein Hinweis, kein Fehler; ein Anheben von `sound.max_component_count` (Vorschlag des Prüfers 208) ist eine Änderung an `game.project` und bräuchte deine ausdrückliche Freigabe, die ich nicht verlange: 156 von 192 reichen.


## 13. S4-24 — Into the Cathedral (Cathedral Circuit, `cathedral_of_ash`): gotische Räumlichkeit

Berührt werden das Profil `game/content/audio/worlds/cathedral_of_ash.{json,lua}`, `game/core/audio/ambience.lua` (gemeinsames Modul: drei kleine Profilschlüssel und die Stimmenzuteilung der Emitter), `session.lua` (nur Entwicklerzeilen), neue Werkzeuge (`hall_render.py`), Tests und Doku. **Keine** Gameplay-Datei, **kein** `game.project`, **kein** neues Asset im Spiel, **keine** Sprach- oder Fahrermimik.

### 13.1 Kurzfassung

1. **Es gibt keinen Laufzeit-Hall, und die Engine zeigt es selbst:** die Zeile `AUDIO_API` (echte Engine 1.14.1, beim Rennstart) listet die Funktionen des `sound`-Moduls: `get_group_gain`, `get_group_name`, `get_groups`, `get_peak`, `get_rms`, `is_music_playing`, `is_phone_call_active`, `pause`, `play`, `set_gain`, `set_group_gain`, `set_pan`, `stop`. Keine für Hall, Filter oder Effekt; die Komponente `.sound` kennt Pegel, Pan und Tempo (was `service.lua` benutzt); im Engine-Binär stehen die Wörter reverb, lowpass, biquad, convolution nicht. **Das Paket benutzt keine solche API.** Räumlichkeit kann nur in Dateien (vorgerendert) und in Pegeln liegen.
2. **Befund:** die Kathedrale hatte **Hall, wo er den Motor verschleierte, und kaum Raum, wo er hätte sein sollen.** Die Betten sind die leisesten der fünf Strecken (−43 bis −46 LUFS gegen −35,5 bei Iron Chorus), aber **im Glockenturm, in der Ruine und in der Apsis ist das Bett in der echten Engine 8 bis 16 dB lauter als das Modell** (Glockenturm −27,3 gegen −43,1 LUFS): die **Glocke** (Pendel-Cue und Zufallsakzent, 4,6 s Nachklang) liegt dort nur 3,6 dB unter der ganzen Mischung in den Bändern des Motors (125 bis 500 Hz). Dazu zwei falsche Warnungen (Akzent = Cue der Gefahr) und eine Kategorie `ambience`, die bei 8 von 8 Stimmen steht.
3. **Änderung:** Glocke leiser (Akzent 0,65 → 0,3, Pendel-Cue 1 → 0,35), zwei Akzente weg, die Warnungen waren, drei Schichten weg, die nur Stimmen hielten, das eigene Bett `ambient_cathedral` um +3,5 dB; die Emitter weichen einer Schicht, die die Zone braucht. Das Bett der drei lauten Zonen sinkt in der Engine um **3,8 bis 8,9 dB**, **keine Zone liegt mehr über dem lautesten Bett von Iron Chorus**, und das Bett liegt in allen Zonen **mindestens 9 dB unter der Mischung** in den Motorbändern (Glockenturm vorher 3,6 dB).
4. **Räumlichkeit:** drei vorgerenderte Hall-Akzente (der vorhandene Metall-Klonk mit einem Hall, den ich offline gerechnet habe) und eine echte Aufnahme (ein Stein in einem Brunnen) liegen als Kandidaten bereit; **nichts davon ist im Spiel**, weil es nicht gehört ist. Das Profil dafür steht geplant und gegen die Regeln geprüft.
5. **Mono/Kopfhörer:** Mono-Abmischung der Runde verliert höchstens **0,42 dB**, Korrelation der Kanäle ≥ 0,83; das Bett allein ist zentriert (Korrelation ≥ 0,994, Verlust ≤ 0,04 dB). **Kopfhörer: `NOT TESTED`** (kein Gehör); der Ersatz sind diese Zahlen und die Pan-Tests von S4-13.
6. **Nicht gehört; Status PARTIAL.**

### 13.2 Ausgangslage: Zonen (VERIFIED)

Quelle: `docs/worlds/cathedral-of-ash.md` (Doom Metal 74 BPM, 394 Knoten, 2521 m, drei Runden), `track.json`; Profil von `HEAD` `bb06551`.

| Zone | Knoten | Raum der Designbibel | Gefahr mit Klang | Schichten vorher (Soll global + Zone) | Akzente vorher |
|---|---|---|---|---|---|
| `nave` | 1–23 | Schiff zwischen Arkaden, Rippenbögen, Rosenfenster | — | Dom, Höhle 0,4, ferne Menge 0,3 | Knarren |
| `north_transept` | 24–63 | gebrochene Seitenhallen, **Steinwand** | **2 fallende Blöcke** (`ruin_fall`: Knarren, dann Schlag) | Dom, Höhle, Windböe | **Knarren** |
| `grand_apse` | 64–97 | Halbkreis auf dem Viadukt, 15 Glasfenster | — | Dom, Böe, Höhle, Feuer, Wind hoch | Knarren, Glocke |
| `south_transept` | 98–122 | Gegenkurven, Ruinenwände | **2 Wasserspeier** (Dampf) | Dom, Tunnel, Höhle | Knarren |
| `cloister` | 123–147 | Kreuzgang, Brunnen | — | Dom, Böe, Feuer | — |
| `ruined_gallery` | 148–285 | Galerie, Plateau 15 m | — | Dom, Böe 0,5, Höhle, Wind hoch | Knarren, Glocke |
| `bell_tower` | 286–321 | Abstieg, Glockenturm | **das Glockenpendel** (Läuten im tiefsten Punkt) | Dom, Kette 0,6, Böe | **Knarren, Glocke**, Klonk |
| `final_nave` | 322–388 | Lauf nach Westen, Schikane | — | Dom, ferne Menge, Höhle, Feuer | — |
| `pit` | 389–394 | Boxengasse | — | Dom, ferne Menge, Feuer | — |

Dazu 10 Emitter-Regeln (69 Fackeln, 6 Apsis-Becken, 2 Wasserspeier, Glockenturm und -portal, 2 Windtore, Tribünen, Balkone) und die Wandstile `stone`/`rail`/`heavy` (Aufprallklänge: S4-19). Das globale `mw_machinery` (0,15) lag bei −63,8 LUFS.

### 13.3 Die Reverb-Frage (VERIFIED, echte Engine)

| Beleg | Ergebnis |
|---|---|
| Entwicklerzeile `AUDIO_API sound=…` (`session.lua`, nur mit `racing.audio_state=1`), echte Engine 1.14.1, in jedem der Läufe | die 13 Funktionen oben, **gleich in allen Läufen** |
| Zeichenketten des Debug-Engine-Binärs (`strings`): reverb, lowpass, low_pass, highpass, biquad, convolution, equalizer, DSPEffect | **kein Treffer** |
| Komponente `.sound` (von `service.lua` benutzt) | Pegel (`gain`), Pan (`pan`), Tempo (`speed`) |
| Test | `tests/test_world_mix.py::CathedralEngine::test_the_engine_has_no_reverb_or_filter_function` |

Folge: **keine Hall-API**, keine Bank-Effekte, kein Tiefpass nach Entfernung. Was bleibt: der Pegel (je Zone), die Auswahl der Klänge, vorgerenderte Dateien, und der Abstand/Pan, den `listener.lua` schon rechnet (S4-13). Das ist die Lösung der Abnahme „keine erfundene Reverb-API-Abhängigkeit“.

### 13.4 Befunde (VERIFIED, `world_mix.py`, Engine-Aufnahmen)

| # | Befund | Beleg |
|---|---|---|
| C-1 | **Das Bett der Glocken-Zonen ist real viel lauter als das Profil:** Glockenturm −27,3, Ruine −31,9, Apsis −35,0 LUFS (Modell −43,1, −41,7, −42,3); die übrigen sechs Zonen stimmen auf ±0,7 dB. Die Differenz ist die Glocke. | Bett-Aufnahme `before_bed` |
| C-2 | **Die Glocke verschleiert den Motor:** Bett gegen Mischung im Glockenturm −3,9 / −3,6 / −4,9 dB bei 125 / 250 / 500 Hz (andere Zonen −11 bis −20 dB); der **Zufallsakzent** hebt die Mischung in diesen Bändern im Median um **2,6 / 4,6 / 3,4 dB** (bis 5,5), der **Pendel-Cue** um 2,0 bis 2,4 dB. `mw_bell_toll` ist 4,6 s lang bei einer Pendelperiode von 3,24 s: in Reichweite läutet es fast ununterbrochen, **auch der Cue als Zeitsignal verschwimmt**. Der Cue ist mit −23,6 LUFS am Pendel **5,5 dB über der Motorschleife** und der lauteste Cue des Spiels um etwa 16 dB. | `AUDIO_ACCENT`, Oktavbänder |
| C-3 | **Zwei Zufallsakzente sind die Warnung einer Gefahr in ihrer Zone:** Knarren in `north_transept` = Ankündigung der fallenden Blöcke; Glocke in `bell_tower` = der Cue des Pendels. Dasselbe Muster wie F-5 (Razorline). | R3 |
| C-4 | **Die Kategorie `ambience` steht bei 8 von 8:** je Runde 79 abgewiesene Starts (35 Feuer, 31 Ketten); dazu 54 `same_sound`-Abweisungen für die ferne Menge der Nave, weil ein Emitter (`stand`, `balcony`) die eine Stimme hielt, die die Schicht der Zone brauchte. | `denied`-Zähler |
| C-5 | **Schichten, die nur eine Stimme halten:** `mw_machinery` global bei −63,8 LUFS (17 dB unter der obersten Schicht der Zone, in jeder Zone), in der Apsis Feuer und Wind hoch (7,7 und 8,4 dB unter der obersten; die 69 Fackeln und 6 Becken sind Emitter). | Modell |
| C-6 | **Die Betten der Kathedrale sind die leisesten der fünf Strecken** (−41,7 bis −45,8 LUFS, 12 bis 17 dB unter der Motorschleife): Platz, den Raumcharakter zu tragen, ohne den Motor zu berühren. | Modell |
| C-7 | **Mono ist unkritisch:** Bett und Mischung falten ohne Verlust (§13.8). | Engine |
| C-8 | **Nicht in diesem Paket, aber gefunden:** Machine Reign (`forge`: Dampf-Akzent = Kolben-Cue; bis 9 Stimmen) und Frostfire Run (`collapse`: dasselbe; bis 8 Stimmen) fallen durch R3/R4. Unangetastet (S4-25, S4-26). | `world_mix.py check` |

### 13.5 Änderungen

`cathedral_of_ash.json` (das `.lua` ist erzeugt):

| Teil | Vorher | Nachher | Warum |
|---|---|---|---|
| globale Schichten | `mw_machinery` 0,15, `ambient_cathedral` 0,4 | **nur** `ambient_cathedral` **0,6** | C-5 (Stimme frei), C-6 (+3,5 dB für das eigene Bett: es ist 91 % unter 250 Hz, in den Motorbändern bleibt es ≥ 9 dB unter der Mischung) |
| `grand_apse` | + Feuer 0,3, Wind hoch 0,2 | ohne beide | C-5 (die Becken sind Emitter) |
| Akzente | `north_transept`: Knarren; `bell_tower`: Knarren, Glocke, Klonk | `north_transept`: **keiner**; `bell_tower`: Knarren, Klonk | C-3 |
| `accent_levels` (neu) | (alle Akzente 0,65) | `mw_bell_toll`: **0,3** | C-2: −27,4 → −34,1 LUFS wirksam |
| `cue_overrides.swing.swing` (neu) | (Cue 1,0) | `["bell_toll", 0.35]` | C-2: −23,6 → −32,7 LUFS am Pendel; das Läuten bleibt hörbar (≈ 10 dB über dem Bett) |

`ambience.lua`: (a) `accent_levels` (Pegel eines Zufallsakzents je Klang, sonst 0,65); (b) `cue_overrides.swing.swing` (Pegel des Pendel-Läutens); (c) **Stimmenzuteilung:** ein Emitter weicht einer Schicht, die laufen **will** (vorher nur einer, die schon lief): die Menge der Nave wurde von einem Emitter verdrängt (54 Abweisungen); (d) Entwicklerzeile `AUDIO_ACCENT`. Test `tests/audio_hazard_cues.lua` Abschnitt 4 (19 Prüfungen, beide Spuren), **5 von 5** gezielten Fehlern erkannt (Akzentpegel ignoriert, Cue-Pegel ignoriert, Cue-Klang ignoriert, ein Pegel für alle Akzente, Cue-Pegel immer 1); `tests/audio_emitters.lua` bleibt 13/13.

**Nicht geändert:** der Pendel-Cue selbst (er bleibt ein Gameplay-Signal, nur leiser), alle anderen Cues (Knarren, Schlag, Dampf: ≤ 0,5 dB Anhebung der Mischung gemessen), die Musik, die Aufprallklänge, die Emitter.

### 13.6 Räumlichkeit: die Kandidaten (ungehört, nichts im Spiel)

Freie Pakete zuerst (Freesound, CC0, elf Suchen, 144 Treffer: Kathedrale, Kirche, Echo, Stein, Halle, Tropfen, Orgel, Glocke). Gesichtet und gelesen:

| Quelle | Beschreibung der Seite | Entscheidung |
|---|---|---|
| `528525` SinewaveLab „Stone on Dry Well“ (3,4 s) | keine Beschreibung; Tags impact, reverb, stone, well | **Kandidat** `cathedral-accent-r1` (Risiko low-medium): Einschlag mit sauberem Hall (−30 dB nach 0,65 s, −60 dB nach etwa 2,4 s) |
| `507934` wlabarron „reverberating clap“ | „A single clap in a large hall … Recorded on iPhone X“ | nicht genommen: ein Händeklatschen (menschlich, erkennbar) |
| `264058`, `392233` Kirchentüren | Türen in Kirchen | nicht genommen: aufprallähnlich (falsches Kollisionsereignis, wie bei S4-23) |
| `166326` Tropfen mit Echo (37,9 s) | „A pipe dripping into a barrel with a lovely natural echo“, Konto gelöscht | nicht genommen: ein Tropfen alle halbe Sekunde (ein Bett, kein Akzent), keine Kathedrale |
| `703248` Schutt | „Recorded outdoor“ | nicht genommen: draußen aufgenommen |
| Orgel, Chor, Stimmen | — | **nicht gesucht und nicht genommen**: Orgel hat eine Tonhöhe gegen die Musik, Stimmen sind ausgeschlossen |

**Vorgerenderter Hall** (`tools/audio_pipeline/hall_render.py`, Werkzeug und Test): der **vorhandene** Metall-Klonk (`mw_metal_clank`, 0,5 s, CC0) bekommt einen Hall aus einer **eigenen, synthetischen Impulsantwort** (Vorverzögerung 25 ms, acht frühe Reflexionen, ein später Schwanz aus festem Rauschen in vier Bändern mit eigener Nachhallzeit: tiefe Bänder 1,35fach, hohe 0,35fach; die hohen sterben zuerst, wie in einer Steinhalle). Der Originalklang bleibt voll erhalten; der Hall liegt darunter. Keine Aufnahme eines Raums, keine Faltung mit fremdem Material.

| Datei | Nachhallzeit (500 Hz) | Hall unter dem Klonk | Länge | Schwanz bis −30 dB | LUFS | Spitze |
|---|---|---|---|---|---|---|
| `hall-clank-r1` | 1,6 s | −12 dB | 1,6 s | 0,60 s (der Klonk allein 0,22 s) | −28,6 | −12,0 dBFS |
| `hall-clank-r2` | 3,0 s | −12 dB | 2,4 s | 0,96 s | −29,4 | −12,0 dBFS |
| `hall-clank-r3` | 3,0 s | −18 dB | 2,4 s | 0,66 s | −28,9 | −12,0 dBFS |
| `cathedral-accent-r1` (Brunnen) | (echt) | — | 2,4 s | 0,65 s | −27,0 | −0,6 dBTP |

**Das geplante Profil** (`docs/engineering/audio-sprint-4/world-mix/cathedral_of_ash.planned.json`, **nicht** das des Spiels; unterscheidet sich vom Spiel **nur** in `accents`): `mw_hall_clank` in `nave`, `cloister`, `final_nave`, `ruined_gallery`, `bell_tower` (dort statt des trockenen Klonks), `mw_hall_stone` in `grand_apse` und `ruined_gallery`; **kein** Akzent in `north_transept`, **keine** Glocke in `bell_tower`. Der Test prüft es gegen R1–R7 mit den zwei Klängen angenommen: bestanden (die Akzente liegen bei etwa −45 LUFS wirksam, 16 dB unter der Motorschleife).

**Was fehlt bis zum Spiel** (nach deinem Hörurteil): für den Stein ist der Weg bereit wie beim Pyro-Schlag (`asset_gate.py` `MOMENTS['cathedral-accent']`, Klang `mw_hall_stone`); für den gerenderten Klonk **nicht**: das Tor nimmt nur Ausschnitte aus Quellen. Der kleinste Weg wäre, die gerenderte Datei als Quelle **eigener Arbeit** in die Registry zu legen (Pack `audio-hall-clank`, Stufe wie L34/L35) und ein `approved`-Rezept daraus zu schneiden; das habe ich **nicht** gebaut, weil es die Auswahl voraussetzt. Dazu kommen die Schritte des Pyro-Nachtrags §12.6 (Credits, Matrix-ID, Zählungen, Lizenzzeile, Kapazität: **je Variante eine Sound-Komponente**, 153 von 192).

### 13.7 Messungen (VERIFIED, echte Engine)

Bedingungen wie §6 (Debug-Engine 1.14.1, Radeon 890M, Seed 731, Headliner, `racing.audio_state=1`, OpenAL Soft `wave`, Musik aus; Bett = `racing.audio_bed_only=1`, Runde = Lap-Fixture mit zwei Runden, Feld = zwölf KI-Karts 130 s). Das erste Lap-Lauf blieb beim Start der Sitzung stehen (600 s ohne Zeile, nicht audio-bedingt) und wurde einmal wiederholt.

**Das Bett allein** (LUFS, Fenster ab 2,5 s nach dem Zonenwechsel):

| Zone | Modell nachher | Engine vorher | **Engine nachher** | Bett gegen Mischung bei 125 / 250 / 500 / 1000 Hz nachher (vorher bei 125–500) |
|---|---|---|---|---|
| nave | −42,0 | −43,3 | **−41,8** | −14,2 / −14,8 / −13,8 / −12,1 (−16,9 / −15,9 / −14,5) |
| north_transept | −41,9 | −42,9 | **−41,7** | −13,3 / −13,4 / −16,0 / −14,7 |
| grand_apse | −41,6 | **−35,0** | **−38,8** | −12,9 / **−9,4** / −13,0 / −16,0 (−11,4 / −7,4 / −10,7) |
| south_transept | −42,0 | −43,5 | **−42,2** | −14,3 / −14,8 / −13,8 / −15,0 |
| cloister | −43,5 | −46,2 | **−44,0** | −17,3 / −17,1 / −19,7 / −22,1 |
| ruined_gallery | −40,7 | **−31,9** | **−37,5** | −14,2 / −12,0 / −13,4 / −15,0 (−11,7 / −9,3 / −10,0) |
| bell_tower | −41,7 | **−27,3** | **−36,2** | −10,0 / **−9,2** / −10,5 / −14,9 (**−3,9 / −3,6 / −4,9**) |
| final_nave | −42,0 | −43,8 | **−42,2** | −17,1 / −14,0 / −15,1 / −12,2 |

Iron Chorus (Engine): lautestes Bett −35,5. **Keine Zone der Kathedrale liegt jetzt darüber** (lautestes −36,2); das Bett liegt in jeder Zone (der Start `pit` dauert zwei Sekunden und wird nicht gemessen) **mindestens 9,2 dB unter der Mischung** in den Motorbändern, es fügt ihr höchstens 0,6 dB hinzu. Die Zonen ohne Glocke sind +1,2 bis +2,2 dB lauter (das +3,5 dB des Dom-Betts, gedämpft durch die zwei anderen Schichten).

**Akzente gegen die Mischung** (Anhebung der Oktavbänder des eigenen Abschnitts gegen die 1,8 s davor, Median über die Ereignisse; Bänder 125 / 250 / 500 Hz):

| Akzent | vorher | nachher |
|---|---|---|
| Glocke (5 Ereignisse) | +2,6 / **+4,6** / +3,4 (max +5,5) | +0,9 / +1,9 / +1,8 (max +2,8) |
| Knarren (13 → 9) | +0,2 / +0,1 / +0,4 | −0,3 / −0,3 / +0,5 |
| Klonk (2, nur nachher) | — | −0,9 / −0,1 / +0,8 |

**Mono und Kanäle** (Runde = ganze Mischung, Bett allein): Verlust der Mono-Abmischung der Mischung −0,05 bis **−0,42 dB**, Korrelation 0,83 bis 0,98; Bett allein ≥ −0,04 dB und Korrelation ≥ 0,994, Links/Rechts-Unterschied ≤ 1,5 dB (der Glockenturm +1,5 dB: das Pendel steht seitlich). **Grenzen (meine):** Verlust ≤ 1 dB, Korrelation ≥ 0,5.

**Stimmen und Abweisungen** (Bett-Lauf, `denied` = kein Bank/Pause/`same_sound`/`category_full`/keine Komponente): Basis vor dem Paket 0/0/**64**/**79**/0 (`same_sound:mw_crowd_distant` 54, `category_full` Feuer 35, Kette 31); mit der Zuteilungsänderung 12/78; **mit dem Profil 9/21** (`category_full` 13 Feuer, 3 Wind hoch). `ambience`-Stimmenspitze bleibt 8 von 8 (die Einzelklänge von Akzenten und Gefahren teilen sich die 8). Kein Übersteuern (0 Abtastwerte bei Vollaussteuerung) in allen acht Aufnahmen; Spitze der ganzen Mischung −6,0 dBFS (Runde), −8,0 (Feld).

**Dichtes Feld** (Cathedral, 130 s): 72 Kontakt-Ereignisse (303 in einem anderen Lauf mit demselben Profil, 404 vorher: das KI-Feld ist nicht deterministisch), **0 unmögliche**. Der Spieler berührt nichts.

### 13.8 Hören (nicht gehört, nicht freigegeben)

`~/dev/github/game-audio-forge/output/riff-racers-s4/listening/cathedral-1/` (README dort): `accents/` die Kandidaten einzeln und die Akzente von heute; `as_played/` alle acht so, wie das Spiel sie als Akzent spielen würde (Lautheit des Klonks angeglichen, ein gemeinsamer Pegel; dort steht auch die Glocke mit dem alten und dem neuen Pegel); `bed-engine/` und `lap-engine/` die echte Engine vorher und nachher. Gefragt: **(1)** Klingt die Kathedrale jetzt nach Raum, ohne dass der Motor weg ist? **(2)** Ist die Glocke im Glockenturm noch ein Zeitsignal (0,35) oder zu leise? **(3)** Hall-Klonk: r1 (kleine Halle), r2 (Kathedrale) oder r3 (Hall leiser); oder der echte Stein; oder keiner? **(4)** Tönt das Bett in der Nave (jetzt +1,5 dB) besser, zu laut oder wie vorher?

### 13.9 Risiken, Nicht-Gemessenes, Freigaben

* **Nicht gehört.** Räumlichkeit ist ein Klangeindruck; die Zahlen belegen nur, dass nichts den Motor verdeckt und nichts übersteuert.
* **Kopfhörer: `NOT TESTED`.** Der Ersatz (Kanalkorrelation, Mono-Abmischung, Links/Rechts) zeigt keine Auslöschung, aber nichts über den Raumeindruck im Kopf.
* **Die Hall-Impulsantwort ist meine Wahl** (Nachhallzeiten, Bänder, Wet-Pegel), nicht nach einem echten Raum; ein echtes Steinhallen-Material gab es unter den freien Aufnahmen nicht in brauchbarer Form.
* **Die Glocke ist leiser:** das Pendel läutet am Pendel noch bei −32,7 LUFS wirksam (≈ 10 dB über dem Bett); ob das als Warnung genügt, ist ein Hörurteil. Der Zufallsakzent der Glocke (0,3) ist ein ferner Klang.
* **Stimmenbudget:** weiter 8 von 8 bei Spitzen; 21 abgewiesene Starts je 208-s-Lauf (vorher 79), vor allem Feuer-Emitter bei vollen Kategorien.
* **Der geänderte Emitter-Code gilt für alle Welten** (wie in §4.3). Iron Chorus und Razorline: neue Zuteilung nur dann anders, wenn eine Schicht des Klangs anliegt; ihre Läufe wurden in diesem Paket nicht wiederholt (`NOT MEASURED`).
* **Machine Reign und Frostfire Run** fallen durch R3/R4 (C-8): für S4-25 und S4-26.
* **Freigaben:** keine nötig (kein `game.project`, kein Freeze-Pfad). Offen aus früheren Paketen: A-10, A-12, A-14, A-15, A-16, A-19, und die Wahl des Pyro-Schlags.

### 13.10 Befehle und Rollback

```bash
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py check cathedral_of_ash
.cache/ui-qa/bin/python tools/audio_pipeline/hall_render.py build        # die drei Hall-Kandidaten (Kandidatenspeicher), manifest.json
./tools/defold build
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py capture --track cathedral_of_ash --mode bed|lap|field --out build/s424/<mode>
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py analyze build/s424/<mode>
.cache/ui-qa/bin/python tools/validation/run_lua.py tests/audio_hazard_cues.lua
```

**Rollback:** den Commit zurücknehmen; das Profil allein (Daten) mit `git checkout <Basis> -- game/content/audio/worlds/cathedral_of_ash.json game/content/audio/worlds/cathedral_of_ash.lua`; die drei Profilschlüssel und die Zuteilung stehen in `ambience.lua`. Außerhalb des Repositorys: `listening/cathedral-1/` und `candidates/cathedral-hall/` im Kandidatenspeicher löschen; das Spiel ändert sich dadurch nicht.
