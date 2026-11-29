# Sprint 4 (Audio) — Metal World 1: Soundlandschaften (`08-metal-world-soundscapes.md`)

Stand: 2026-11-26, Branch `feat/sprint4-audio-forge`, Basis `HEAD` `e6d87d10` (S4-26 samt Nachträgen). Dieses Dokument trägt **S4-23 (Razorline Riot, §1 bis §12)**, **S4-24 (Into the Cathedral, §13)**, **S4-22 (Iron Chorus: Arena und Konzertpublikum, §14, nachträglich geliefert)**, **S4-25 (Thunderforge: Schmiede und Maschinen, §15)**, **S4-26 (Frostfire Run, §17)** und **S4-27 (Publikumsreaktionen und Übergabe an Sprint 3, §18; der Vertrag selbst steht in `sprint3-audio-handoff.md`)**. Berührt werden die Welt-Profile `game/content/audio/worlds/{razorline_riot,cathedral_of_ash,iron_chorus,machine_reign}.{json,lua}`, `game/core/audio/ambience.lua` (ein **gemeinsames** Modul: die Stimmen der Emitter, siehe §4.3),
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

## 14. S4-22 — Iron Chorus: Arena und Konzertpublikum

Stand 2026-11-25. Berührt: das Profil `game/content/audio/worlds/iron_chorus.{json,lua}`, `game/core/audio/ambience.lua` (ein Profilschlüssel, der **nur** Iron Chorus hat), `game/core/audio/session.lua` (eine Entwicklerzeile), Werkzeuge, Tests, Doku. **Kein** neuer Klang, **keine** Gameplay-Datei, **kein** `game.project`; der Sprint-3-Schwall (`game/core/environment/cheer.lua`) wird nur gelesen.

### 14.1 Kurzfassung

1. **Befund:** Iron Chorus hatte **zwei Mengen-Aufnahmen gleichzeitig** in vier seiner acht Zonen (Arena, Gitarrenabschnitt, Rückseite, Sprung): `crowd_distant` lag als **globale** Schicht unter dem `crowd_stage` der Zone, jede Sekunde der Fahrt (Engine: 18 von 18, 36 von 36, 12 von 12, 12 von 12 Zeilen; Neustart-Läufe: beide im Register). Dazu **reagierte die Menge auf nichts**: ihr Ziel stand in der Arena konstant bei 1,0, obwohl das Spiel einen Schwall für Start, Überholen, letzte Runde und Ziel berechnet (Sprint 3), den nur Licht und Musikenergie lasen.
2. **Änderung** (Daten und ein Profilschlüssel): `crowd_distant` ist keine globale Schicht mehr, sondern nur noch in Canyon und Schmiede (die kein `crowd_stage` haben); die Menge der Tribünenzonen liegt in Ruhe 15 % tiefer (Arena, Finale, Start: 1,0/0,9/1,0 → 0,85); der neue Schlüssel `crowd_reaction` {`sound`, `gain` 0,5, `max` 1,32} hebt **die schon laufende** Schicht `crowd_stage` mit dem Schwall an (nie eine neue Stimme, nie über `max`).
3. **Gemessen** (echte Engine 1.14.1, vorher/nachher, dieselben vier Läufe): **genau eine Mengen-Schleife in jeder Zone in jeder Sekunde** (vorher zwei in vier Zonen); nach jedem von drei Neustarts **eine** Mengen-Stimme im Register (vorher zwei; 9 statt 10 Stimmen, 0 gestrandet); das Bett der Arena **−35,5 → −36,8 LUFS** (kein Bett lauter als vorher); die Menge hebt sich **am Start +2,0 dB, in der letzten Runde +1,4 dB, im Ziel +3,1 dB, beim Überholen +0,7 dB** über ihren Ruhepegel und ist nach etwa zehn Sekunden wieder unten (der Schwall ist in 5,0 % der Rennzeit über 0,15, am längsten 4,2 s am Stück); im 1-kHz-Band, in dem die Menge sitzt, liegt sie in Ruhe in der Arena **1,1 dB**, im Finale **2,2 dB**, in Gitarre und Rückseite **1,8 und 2,4 dB weiter unter dem Gesamtmix als vorher**, in keiner Zone näher; 0 Übersteuerungen, 0 Skriptfehler, 0 abgewiesene Starts in allen neun Läufen.
4. **Offen:** **nicht gehört** (Hörsatz liegt bereit, §14.6); der Neustart **mitten im Schwall** ist in der Engine `NOT MEASURED` (nur in der Lua-Suite mit den echten Modulen); Co-op und Riff-Rewind-Wiedergabe in der Engine `NOT TESTED`; die Kopplung an die Zugänglichkeits-Optionen (§14.8) braucht deine Entscheidung.
5. **Status: PARTIAL** (alles Messbare belegt; die Klangfarbe braucht dein Gehör).

### 14.2 Ausgangslage (VERIFIED, Dateien und Code)

| | Befund |
|---|---|
| Profil (HEAD `0ca6675`, unverändert seit S4-02) | global `crowd_distant` 0,55 und `ambient_arena` 0,4; Zonen: Arena `crowd_stage` 1, Gitarre 0,4, Rückseite 0,3, Sprung 0,7, Finale 0,9, Start (Pit) 1; Canyon Tunnel + Maschine; Schmiede Dampf + Maschine; Emitter `main_stage` (`crowd_stage`, 100 m) und `forge_furnace` (Maschine); Akzente nur in Schmiede, Canyon, Rückseite (Klonk, Dampf) |
| Mengen-Schleifen je Zone (Modell) | Arena, Gitarre, Rückseite, Sprung, Finale, Start: **zwei** (`crowd_distant` + `crowd_stage`); Canyon, Schmiede: eine (`crowd_distant`) |
| Der Emitter `main_stage` | kann nie klingen: sein Klang `crowd_stage` hat **eine** Stimme, die die Schicht der Zone hält (S4-23, F-8); nur wo die Zone keine Menge hat, könnte er klingen, und dort ist er außer Reichweite (Bühne bei z = 252: der Weg bleibt 56 bis 337 m von ihr; die 100-m-Reichweite deckt nur 25 der 53 Knoten der Arena, und dort hält die Schicht die Stimme) |
| Schwall (Sprint 3) | `session.cheer` 0 bis `cap` 1,6; Ereignisse Start 0,8, letzte Runde 0,45, Ziel 1,1, Überholen 0,25 (alle 6 s höchstens); wird von `presentation.lua` (Musikenergie), Licht, Flammen und Bannern gelesen, **nicht** von der Menge im Ton |
| Musik/Motor | Motor `engine_low` −29,1 LUFS bei voller Last; Rennstücke als Dateien −18,0 bis −19,1 LUFS (09-adaptive-music.md); im Lauf `racemusic` hebt die Musik den ganzen Mix um 2,6 LU; Menge `crowd_stage` −31,7 LUFS die Datei, Schwerpunkt 1184 Hz |

Zwei Dinge sind **nicht** Teil der Ausgangslage, obwohl der Auftrag sie nennt: eine „Bühnenatmo“ als eigener Klang gibt es nicht (das Bett `ambient_arena` ist die Arenaatmosphäre und läuft seit S4-02 unverändert, 0,4); ein Konzert-Einzelklang (Jubel, Pfiff, Gitarren-Nachhall) ist **kein** Teil von S4-22: die Jubel-Einzelklänge `crowd_start_swell`, `crowd_last_lap_swell`, `crowd_finish_swell` sind registriert, aber noch nicht verdrahtet; ihre Verdrahtung ist S4-27 (Zielpaket der Matrixzeile GM-AMB-06).

### 14.3 Befunde

| Nr. | Befund | Beleg |
|---|---|---|
| A-1 | **Doppelte permanente Mengen-Schleife** in vier Zonen (zwei Aufnahmen derselben Menge, die eine nur die leisere Kopie der anderen) | Engine: `crowd_loops` je Zone, Fixture `before_bed` / `before_race` |
| A-2 | Dieselbe Doppelung im Register vor jedem Neustart (`crowd_distant` + `crowd_stage` neben `ambient_arena`) | Engine, `before_restart`: 10 Stimmen |
| A-3 | **Die Menge reagiert auf nichts**: Ziel konstant 1,0 (Arena, Start, Finale) und 0,4 (Gitarre) über Start, letzte Runde, Ziel und Überholen | Engine: `lifts` der Läufe vorher |
| A-4 | Das Bett der Arena und des Starts war das lauteste Bett aller Welten (−35,5 LUFS) und hatte **keinen Platz über sich**: bei Ruhepegel 1,0 hätte eine Anhebung mit dem Schwall (größtes Ereignis 1,1 × 0,5, Faktor 1,55) die Menge auf **−32,3 LUFS** gebracht, 1,3 dB über die Grenze von R9 (4,5 dB unter der Motorschleife: −33,6) | Modell (`world_mix.py`), Rechnung §14.4 |
| A-5 | Die Menge liegt im 1-kHz-Band (Oktave 707 bis 1414 Hz), in dem auch Motorharmonische und Effekte leben, nur 3,1 dB (Arena) bis 10,2 dB (Gitarre) unter dem Gesamtmix | Engine, Bett allein gegen Mix, derselbe Flug |
| A-6 | Der Emitter `main_stage` ist wirkungslos (§14.2); nicht behoben, weil nichts darunter leidet und das Profil dort S4-23/S4-24 folgt | Code, Test `audio_emitters.lua` |
| A-7 | Keine Prüfregel kannte „eine Menge je Zone“ oder „die angehobene Menge bleibt unter dem Motor“ | `world_mix.py check` vorher |

### 14.4 Änderungen

**Profil `iron_chorus.json`** (das `.lua` wird erzeugt: `presentation_assets.build()`):

| | vorher | nachher | Grund |
|---|---|---|---|
| `global_layers` | `crowd_distant` 0,55, `ambient_arena` 0,4 | nur `ambient_arena` 0,4 | A-1 |
| Zone `canyon`, `forge` | ohne Menge (die globale Schicht trug sie) | `crowd_distant` 0,55 je Zone | die Ferne der Menge bleibt dort, wo es keine Tribüne gibt |
| Zone `arena`, `finale`, `pit` | `crowd_stage` 1 / 0,9 / 1 | 0,85 | A-4: Platz über dem Ruhepegel; die Anhebung bringt sie zurück auf etwa den alten Pegel |
| Zone `guitar`, `backstage`, `jump` | `crowd_stage` 0,4 / 0,3 / 0,7 | unverändert | die Zonen ohne Tribüne vor der Nase bleiben leise; sie verlieren nur die Kopie darunter (Engine: −1,4, −1,4, −0,4 dB) |
| `crowd_reaction` | – | {`sound` `crowd_stage`, `gain` 0,5, `max` 1,32} | A-3 |

**`ambience.lua`:** vor der Fade-Berechnung: gibt das Profil `crowd_reaction` und hat die Sitzung einen Schwall (`session.cheer` eine Zahl > 0), wird **das schon vorhandene Ziel** von `crowd_reaction.sound` um `1 + gain × Schwall` angehoben, höchstens auf `max`. Eine Zone ohne diese Schicht, eine Sitzung ohne Schwall (Strecke ohne Profil, Wiedergabe von Riff Rewind: dort stirbt der Schwall nur ab), eine Welt ohne den Schlüssel: **nichts ändert sich**; es entsteht nie eine neue Stimme. (Der Sprint-3-Schwall ist `session.cheer`; `calm()` in `cheer.lua` hat ihn bei den Zugänglichkeits-Optionen schon auf 40 % gesetzt, siehe §14.8.)

**`session.lua`** (nur mit `racing.audio_state=1`): die Zeile `AUDIO_CHEER <Wanduhr>,<Rennzeit>,<Schwall>,<Phase>` jedes Mal, wenn sich der Schwall um 0,01 bewegt.

**Werkzeuge:** `world_mix.py`: Regel **R8** (höchstens **eine** Mengen-Schleife je Zone: die Schichten und die Emitter in Reichweite), Regel **R9** (die Menge auf dem Gipfel des Schwalls bleibt mindestens 4,5 dB unter der Motorschleife, wie ein Akzent in R6; der Gipfel ist `crowd_reaction.gain` × das größte Ereignis aus `vfx.json`), die Referenz von R1 ist jetzt fest `CAP_REFERENCE_LUFS` (−35,5, das lauteste Bett von Iron Chorus zur Zeit von S4-23; Iron Chorus selbst ist seit S4-22 tiefer, die anderen Welten behalten ihren Abstand), die Ereigniserkennung (`race_edges` aus den `RR_EV`-Zeilen, `swell_events`, `swell_duty`, `reaction_report`, `masking`) und die Aufnahmemodi `race` (das ganze Rennen: zwölf Karts, drei Runden, die KI fährt den Spieler), `racebed` (dasselbe, nur die Ambience hörbar), `racemusic` (dasselbe mit Soundtrack, `racing.test_music=1`) und `restart` (dreimal Neustart aus dem Pausenmenü, `voice_probe.lua`). Neu: `arena_evidence.py` (Schleifen je Zone, Anhebung je Ereignis, Neustart-Bericht, Fixture) und `arena_listen.py` (Hörsatz).

### 14.5 Messungen (VERIFIED, echte Engine, `tests/fixtures/arena_engine_1_14_1.json`)

Bedingungen: Defold 1.14.1, Debug-Engine, Radeon 890M, Seed 731, `racing.audio_state=1`, OpenAL-Soft-`wave`-Aufnahme (nichts erreicht die Lautsprecher), Bildschirm entsperrt, Musik aus außer im Lauf `racemusic`; vorher = Profil von HEAD `0ca6675` (Build 20:46), nachher = Profil von S4-22 (Build 21:05); beide Male dieselben Läufe: `bed` (ein Flug, nur Ambience), `lap` (ein Flug, zwei Runden), `race` (das ganze Rennen, 265 s, Headliner), `restart` (drei Neustarts). Zusätzlich nachher: `racebed`, `racemusic`.

**Mengen-Schleifen (Sekunden pro Anzahl gleichzeitig laufender Mengen-Schleifen, nach dem Einschwingen von 2,5 s):**

| Zone | vorher (Flug / Rennen) | nachher (Flug / Rennen) |
|---|---|---|
| Arena | 2 in 18 von 18 s / 2 in 58 von 58 s | **1 in 18 von 18 s / 1 in 58 von 58 s** |
| Gitarre | 2 in 36 von 36 s / 2 in 51 von 51 s | **1** in allen / **1** in allen |
| Rückseite, Sprung | 2 in allen | **1** in allen |
| Canyon, Schmiede | 1 | 1 |

(Start- und Finalzone dauern unter 2,5 s: dort zählt die Engine nichts; das Modell zeigt eine.)

**Neustarts** (dreimal aus dem Pausenmenü, der echte `retry`-Weg; das Rennen steht dabei im Countdown):

| | vorher | nachher |
|---|---|---|
| Mengen-Stimmen im Register vor jedem Neustart | `crowd_distant` 1 + `crowd_stage` 1 | `crowd_stage` 1 |
| Stimmen im Register / freie Instanzen | 10 / 38 | **9 / 39** |
| gestrandete Instanzen, veraltete Rückrufe, unbeantwortete Stopps, Doppelte | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |

**Das Bett allein (Engine, LUFS der Zone, dann Abstand zum Modell):**

| Zone | vorher | nachher | Änderung |
|---|---|---|---|
| arena | −35,5 | −36,8 | −1,3 |
| pit | −38,1 | −39,3 | −1,2 |
| finale | −36,2 | −37,3 | −1,1 |
| guitar | −41,1 | −42,5 | −1,4 |
| backstage | −42,5 | −43,9 | −1,4 |
| jump | −38,4 | −38,8 | −0,4 |
| forge | −37,6 | −37,8 | −0,2 |
| canyon | −38,9 | −38,9 | 0,0 |

Die Engine nimmt in jeder Zone die Pegel, die das Modell nennt (Fehler der Schichtpegel höchstens 0,022; vorher 0,15 in der Arena); keine Schicht lief nicht.

**Die Menge antwortet dem Schwall** (Ziel und erreichter Pegel der Schicht `crowd_stage`, Lauf `race`, von einer Sekunde vor dem Anstieg bis sechs Sekunden danach):

| Ereignis (Rennzeit) | Zone | Schwall (Gipfel) | vorher Ziel | nachher Ziel (Ruhe → Gipfel) | nachher erreichter Pegel | über dem Ruhepegel | über dem alten festen Pegel |
|---|---|---|---|---|---|---|---|
| Start (0,5 s) | Start/Arena | 0,64 | 1,0 | 0,85 → **1,073** | 1,022 | +2,0 dB | +0,6 dB (Ziel) / +0,2 dB (erreicht) |
| Überholen (32,5 s) | Gitarre | 0,20 | 0,4 | 0,40 → **0,434** | 0,425 | +0,7 dB | +0,7 dB / +0,5 dB |
| Überholen (180,2 s) | Gitarre | 0,20 | 0,4 | 0,40 → 0,433 | 0,426 | +0,7 dB | +0,7 dB / +0,5 dB |
| letzte Runde (150,8 s) | Arena | 0,36 | 1,0 | 0,85 → **0,998** | 0,953 | +1,4 dB | 0,0 dB / −0,4 dB |
| Ziel (226,9 s) | Arena | 0,87 | 1,0 | 0,85 → **1,221** | 1,104 | +3,1 dB | +1,7 dB / +0,9 dB |

Der Schwall ist nie ein Dauerjubel: im Rennen (239 s Schwall-Spur) ist er **10,0 %** der Zeit über 0,05, **5,0 %** über 0,15, **1,1 %** über 0,5, die längste Strecke über 0,15 sind **4,2 s**; die Menge ist also mehr als 95 % der Zeit auf ihrem Ruhepegel.

**Verständlichkeit** (Bett allein gegen den Gesamtmix, **dieselbe** Runde, Oktavband 1 kHz, in dem die Menge sitzt; negativ = die Menge liegt unter dem Mix, größer im Betrag = besser):

| Zone | vorher | nachher |
|---|---|---|
| arena | −3,1 | **−4,2** |
| pit | −5,1 | **−6,9** |
| finale | −5,6 | **−7,8** |
| jump | −5,5 | −5,7 |
| forge | −6,8 | −7,3 |
| canyon | −9,2 | −9,2 |
| guitar | −10,2 | **−12,0** |
| backstage | −10,1 | **−12,5** |
| Ereignis Start (Anhebung) | −2,0 | −1,7 |
| Ereignis letzte Runde | −6,8 | **−10,2** |

In **keiner** Zone liegt die Menge nachher weiter vorn als vorher; nur im Moment des Starts ist sie 0,3 dB näher am Mix (der Gipfel des Schwalls stellt den alten Pegel kurz wieder her), im Ziel liegt ihr erreichter Pegel 0,9 dB über dem alten festen. **Ehrliche Grenze:** im 1-kHz-Band ist die Menge an Start, letzter Runde und Ziel nur 0,8 bis 5,6 dB unter dem Gesamtmix (Lauf `race`: Menge allein gegen Mix ohne Musik 0,8 / 1,2 / 1,7 dB, gegen Mix mit Musik 0,8 / 1,8 / 5,6 dB; Überholen 8,9 / 9,5 dB): das sind je rund drei Sekunden, in denen die Menge im Band hörbar neben dem Motor steht (das soll sie bei einem Jubel; ob es zu viel ist, sagt das Hören). Ein Vorher-Lauf des ganzen Rennens nur mit der Ambience (`racebed` vorher) existiert nicht (er brauchte den alten Build): der Vergleich mit vorher gilt für die Läufe `bed`/`lap`; für `race` gilt „nachher“, und die Menge ist dort höchstens so laut wie vorher (Erreichter Pegel 0,95 gegen 1,0 in der letzten Runde, 1,02 gegen 1,0 am Start).

**Gegen die Musik** (Lauf `racemusic`, Musik mit `racing.test_music=1` bei Lautstärke 0,8; alle anderen Läufe haben die Musik aus): ganze Aufnahme −27,1 LUFS ohne, **−24,5 LUFS mit Musik** (die Musik fügt 2,6 LU hinzu), Spitze −11,4 / −8,5 dBTP; die Menge allein liegt in jeder Zone **mindestens 12,4 LU unter dem Mix mit Musik** (Arena −37,3 gegen −24,4, Start −36,9 gegen −24,5, Finale −37,4 gegen −22,9, Jump −39,8 gegen −25,2; Gitarre, Rückseite, Canyon, Schmiede 14,2 bis 19,8 LU).

**Spitzen und Fehler:** Spitze −7,2 dBFS (Flug), −11,5 dBFS (Rennen), −8,7 dBFS (Rennen mit Musik) gegen die Grenze von −6 dBFS der Probe; vorher −7,3 / −12,4. **Der Spitzenwert des Rennens ist gestiegen (−12,4 → −11,5)**, aber nicht durch die Menge: er liegt vorher bei Rennzeit 39,5 s, nachher bei 226,6 s, 0,23 s nach dem `drift_end` des Spielers und 0,8 s **vor** der Ziellinie, also vor dem Anstieg der Menge; die Menge allein hat höchstens −25,4 dBFS Spitze (Lauf `bed`) und liegt in diesem Moment auf ihrem tieferen Ruhepegel. In den 1-s-Fenstern um die Linie ist der Effektivwert gleich (−28,5 gegen −28,6 dBFS). 0 Übersteuerungen, 0 Skriptfehler, 0 abgewiesene Starts (`denied` 0/0/0/0/0), Ambience-Stimmen in der Spitze 8 von 8 vorher und nachher (die Kategorie war schon voll; abgewiesen wird nichts). Stereo: Mono-Faltung höchstens 0,04 dB, Korrelation 0,983 bis 1,0, Balance höchstens 0,42 dB (Rennen), das Bett allein ≥ 0,996.

### 14.6 Hören (nicht gehört, nicht freigegeben)

`~/dev/github/game-audio-forge/output/riff-racers-s4/listening/arena-1/` (außerhalb des Repositorys; `README.txt` dort): je Ereignis ein Paar vorher/nachher aus dem ganzen Rennen (`*_mix_*`: Start, Überholen, letzte Runde, Ziel; ein Pegel für alle acht Dateien, +8,5 dB, größte Spitze −3 dBFS) und aus dem Flug nur mit der Ambience (`*_crowd_only_*`: Start, letzte Runde; +21,5 dB). Jedes Stück läuft von 2,5 s vor dem Anstieg bis 8 s danach, vorher und nachher zur selben Rennzeit. **Niemand hat sie gehört, auch ich nicht.** Worauf zu achten ist: (1) nachher **eine** Menge statt zwei übereinander; (2) sie hebt sich an den vier Stellen und ist nach etwa zehn Sekunden wieder unten; (3) Motor, Reifen und Effekte bleiben verständlich, wenn sie sich hebt. Die Anhebung beim Überholen (+0,7 dB) ist **bewusst klein**: ob sie zu klein ist, entscheidest du.

Stellschrauben, falls das Hören etwas anderes sagt: `zones.arena.crowd_stage` (der Ruhepegel; jeder dB hier ist ein dB für alle Ereignisse), `crowd_reaction.gain` (wie stark der Schwall hebt: 0,5; Faktor 1,0 verdoppelte jede Anhebung), `crowd_reaction.max` (die Obergrenze, die R9 gegen den Motor prüft).

### 14.7 Tests (VERIFIED)

| Test | Ergebnis |
|---|---|
| `tests/audio_arena.lua` (die echten Module: Stimmendienst, Ambience, Sprint-3-Schwall, das echte Profil; beide Interpreter über `tests/test_world_mix.py`) | **760 Prüfungen**: eine Mengen-Schleife in jeder der acht Zonen; ein Gang durch alle Zonen (höchstens zwei, nur solange der Fade überlappt, nach fünf Sekunden eine); der Emitter neben der Bühne macht keine zweite Stimme; Start, Flagge, ein Überholen alle 6 s zwei Minuten lang, die Obergrenze bei dem Schwall 1,6 der Strecke; die Schwall-Anhebung startet **nie** eine Stimme; Canyon, Sitzung ohne Schwall und Razorline Riot bleiben wie vorher; reduzierte Blitze = 40 % der Anhebung; sechs Neustarts, auch mitten im Schwall, jeweils eine Mengen-Schleife |
| Mutationen an `ambience.lua` und am Profil (sieben) | alle gefangen: keine Anhebung, doppelt starke Anhebung, Schicht in einer Zone ohne sie angelegt, keine Obergrenze, Obergrenze fest 2, globale `crowd_distant` zurück, kein Schutz gegen fehlenden Schwall |
| `tests/test_world_mix.py` | **67** Tests (vorher 45): dazu die Prüfung des Schlüssels in `content.py check_profile` (sechs Fehlerfälle: ohne `gain`, `gain` zu groß, `max` kein Zahlenwert, kein Klang der Bank, kein Objekt, Schicht ohne Zone), R8 (findet die zweite Menge des alten Profils in sechs Zonen) und R9 (findet einen Schwall, der den Motor überdeckt), die Ereigniserkennung gegen die `RR_EV`-Zeilen (zwei Runden bei einem Flug), die Fixture der Engine-Läufe (Schleifen, Neustarts, Anhebung, Dauerjubel, Bett, 1 kHz, Musik, Übersteuerung) |
| Mutationen an der Fixture (zehn) | alle von dem passenden Test gefangen (zweite Schleife, gestrandete Stimme, beide Mengen nach dem Neustart, keine Anhebung im Ziel, Anhebung über die Obergrenze, Dauerjubel, lautere Arena, 1 kHz wie vorher, Übersteuerung, abgewiesener Start) |
| `world_mix.py check` | iron_chorus, razorline_riot, cathedral_of_ash **PASS**; machine_reign (R3, R4) und frostfire_run (R3, R4, **R8**: `valhalla` hat zwei Mengen) **FAIL** wie vor dem Paket: S4-25/S4-26, nicht angefasst |
| bestehende Suiten | `audio_emitters`, `audio_hazard_cues`, `audio_voice_lifecycle`, `audio_engine_lifecycle`, `vfx_arena`, `vfx_crowd`: PASS |
| `./tools/validate --quick`, `./tools/defold build`, Freeze-Beweise | siehe §14.9 |

### 14.8 Risiken, Nicht-Gemessenes, Freigaben

* **Nicht gehört.** Alle Aussagen über Klang sind Zahlen. Die Hörstücke liegen bereit (§14.6).
* **Die Anhebung folgt dem Schwall, und der folgt den Zugänglichkeits-Optionen.** Bei REDUCED STAGE FLASHES oder REDUCED MOTION ist der Schwall nach `cheer.lua` schon auf 40 % gesetzt (`calm`); die Menge hebt sich dann nur noch 40 % so weit (Lua-Test, nicht in der Engine). Das ist dieselbe Kopplung, die die Musikenergie schon hat. Ob ein Ton-Reiz an eine **visuelle** Option gebunden sein soll, ist deine Entscheidung (Übergabe an S4-35: eigene Audio-Option statt der Kopplung); ich habe nichts daran geändert.
* **Neustart mitten im Schwall: `NOT MEASURED` in der Engine.** Der Neustart-Lauf stand im Countdown (Schwall 0). Strukturell kann nichts überleben: der Schwall gehört zur Sitzung, die Ambience-Zustände und Stimmen werden beim Neustart neu gebaut; die Lua-Suite lässt das echte Modul mitten im Schwall neu starten (sechs Mal).
* **Co-op und Riff-Rewind-Wiedergabe: `NOT TESTED` in der Engine.** Im Code gilt die Anhebung für das summierte Ziel beider Spieler (`g/count` je Spieler, die Anhebung danach einmal); in der Wiedergabe ist `session.cheer` nach `cheer.lua` nur noch ein Abklingen.
* **Das 1-kHz-Band der Menge** liegt an Start, letzter Runde und Ziel nur 0,8 bis 5,6 dB unter dem Gesamtmix (§14.5); das war im alten Profil dauerhaft so und ist nachher auf diese Momente begrenzt. Wer mehr Abstand will, senkt `crowd_reaction.gain`.
* **Die Spitze des Rennens** (−11,5 gegen −12,4 dBFS) stammt nicht von der Menge (§14.5); sie liegt 5,5 dB unter der Grenze der Probe von −6 dBFS. Ein Vorher/Nachher-Lauf des ganzen Rennens ist **kein** deterministischer Vergleich auf das Sample: die KI-Läufe stimmen in den Ereigniszeiten auf 0,1 s überein, nicht in jedem Fahrtgeräusch.
* **Der Emitter `main_stage`** ist wirkungslos geblieben (A-6, §14.2).
* **Nicht Teil des Pakets (Auftrag und Matrix):** Jubel-Einzelklänge (S4-27), Flammentürme mit Klang (GM-AMB-08 bleibt DEFERRED), eine eigene „Bühnenatmo“-Datei, ein Konzert-Nachhall (die Engine hat keinen Laufzeit-Hall, §13.3).
* **Andere Welten:** der neue Schlüssel steht nur in `iron_chorus.json`; in Razorline, Cathedral, Thunderforge und Frostfire bleibt `config.crowd_reaction` nil. Die Lua-Suiten laufen; in der Engine neu gemessen habe ich dort nichts außer den Läufen des Pakets selbst.
* **Freigaben:** keine nötig (`game.project`, Sprint-1/2/3-Dateien unberührt; es entsteht weder Klang noch Komponente).

### 14.9 Befehle und Rollback

```bash
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py check iron_chorus
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py table iron_chorus
./tools/defold build
for m in bed lap race racebed racemusic restart; do
  .cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py capture --track iron_chorus --mode $m --out build/s422/$m
  .cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py analyze build/s422/$m
done
.cache/ui-qa/bin/python tools/audio_pipeline/arena_evidence.py fixture --before-profile <altes Profil.json> --run after_race=build/s422/race ... --out tests/fixtures/arena_engine_1_14_1.json
.cache/ui-qa/bin/python tools/audio_pipeline/arena_listen.py --before <Lauf vorher> --after <Lauf nachher> --out <Ordner> --label mix
.cache/ui-qa/bin/python tools/validation/run_lua.py tests/audio_arena.lua
.cache/ui-qa/bin/python -m unittest tests.test_world_mix
```

Die Aufnahmen brauchen einen **entsperrten** Bildschirm (`world_mix.py capture` verweigert sonst mit `BLOCKED`: ein gesperrter Bildschirm drosselt das verschachtelte Fenster auf 1 fps). **Rollback:** den Commit zurücknehmen; das Profil allein (Daten) mit `git checkout <Basis> -- game/content/audio/worlds/iron_chorus.json game/content/audio/worlds/iron_chorus.lua` (dann ist `crowd_reaction` ohne Wirkung: der Code in `ambience.lua` greift nur mit dem Schlüssel); den Code mit `git checkout <Basis> -- game/core/audio/ambience.lua game/core/audio/session.lua`; der Hörsatz in `listening/arena-1/` liegt außerhalb des Repositorys und kann gelöscht werden.

## 15. S4-25 — Thunderforge: Schmiede und Maschinen

Stand 2026-11-25. Berührt: das Profil `game/content/audio/worlds/machine_reign.{json,lua}` (Strecke `machine_reign`, Anzeigename Thunderforge), `game/core/audio/service.lua` (eine Abspieloption), `game/core/audio/ambience.lua` (ein Profilschlüssel, nur Thunderforge hat ihn), `game/core/audio/session.lua` (ein Feld einer Entwicklerzeile), Werkzeuge, Tests, Doku. **Kein** neuer Klang, **keine** Gameplay-Datei, **kein** `game.project`; die Zeitgefahren der Strecke (Sprint 1) werden nur gelesen.

### 15.1 Kurzfassung

1. **Befund:** die Schmiede hatte **zu wenig Stimmen**: am Übergang Klippe→Schmiede brauchte das Profil 9 gleichzeitige Ambience-Stimmen bei einer Grenze von 8, und das Feuerknistern und die Höhlendrohne, die Identität der Schmiede, standen je Flug **21 bis 24 Mal** (Wiederholungen alle 0,25 s) ohne Stimme da (`category_full`; alle in der Schmiede). Dazu **verschluckte der Cooldown des Klangs die Gefahren-Hinweise**: von 184 angeforderten Cues in 60 s je Gefahr starteten **104**; der **Schlag** von Dampfdüse und Lichtbogen nie, die **Warnung** (das Knarren) von Hammer und Felssturz nur jedes zweite Mal. Zwei Zufallsakzente waren zugleich der Hinweis einer Gefahr ihrer Zone (falsche Warnung), und zwei Schichten hielten eine Stimme, ohne in irgendeinem Band hörbar zu sein.
2. **Änderung** (Daten, ein Profilschlüssel, eine Option): zwei verdeckte Schichten entfernt (`factory_hum` in der Klippe, `industrial_hum` im Tunnel), die zonenweite Maschinenschicht der Schmiede den zwei Emittern an `forge_portal` und `blast_furnace` überlassen (dort steht das Objekt), zwei Akzente umbesetzt, und das neue Profilfeld `cue_free` ({`steam_vent`, `spark_zap`, `structure_creak`}) lässt die Hinweise der Gefahren **ohne** den Cooldown des Klangs spielen. Nur Thunderforge hat das Feld: in Iron Chorus und Razorline Riot (fünf bis sechs Pressen, 3,2 bis 4,1 s) ist derselbe Cooldown ein Mengenbegrenzer gegen ein Dauerknarren.
3. **Gemessen** (echte Engine 1.14.1 und die echten Module in Lua): (a) die Hinweise der Gefahren: **184 von 184** statt 104 von 184 starten (Lua, 60 s je Gefahr); (b) der Zonenflug (drei Runden, 40 m/s): abgewiesene Schleifenstarts **45 → 8**, längste Wartezeit einer Schicht auf eine Stimme **2,55 s → 0,83 s**; (c) Regen (rund 70 % der Rennen): Abweisungen um 26 bis 45 % niedriger, **aber nicht null** (131 bei Regen 1,0, vorher 237): eine Frage der Kategoriegrenze, nicht des Profils, siehe §15.5 C; (d) keine zusätzliche Last: das Modell ändert die Betten um höchstens −0,3 dB; (e) in der Engine (Nachtrag 2026-11-26, §15.5 E): vorher 24, 21 und 33 abgewiesene Starts je Lauf, alle in der Schmiede; nachher **8** im Bett-Lauf mit dem Stand dieses Pakets allein (der Lua-Flug sagte 8) und **0** im Lap und im Rennen mit dem Nachtrag (Grenze 11, §16); Hinweise 71 von 71 und 107 von 107 gestartet, kein Leck.
4. **Offen / nicht belegt:** **nicht gehört** (Hörsatz bereit, §15.6); der „industrielle Charakter“ selbst ist eine Hörfrage (`NOT MEASURED`); Co-op und Riff Rewind in der Engine `NOT TESTED`; die Wirkung des Cooldowns in den anderen vier Welten war bei der Abgabe **nicht** behoben, nur benannt (§15.8); Nachtrag 2026-11-26: behoben, soweit R11 es freigibt (§16).
5. **Status: PARTIAL** (alles Messbare belegt, die Klangfarbe braucht dein Gehör).

### 15.2 Ausgangslage: was es gibt (VERIFIED, Dateien und Code)

Quelle: `docs/worlds/machine-reign.md`, `game/worlds/metal/machine_reign/track.json`, `game/content/audio/worlds/machine_reign.json`. Thunderforge: 3 Runden, 282 Knoten, zehn Zonen; **keine** Levelobjekte wurden hinzugefügt.

| Zone | Knoten | Länge | Maschinen-Landmarken der Zone (Zuordnung zum nächsten Streckenknoten) | Zeitgefahr |
|---|---|---|---|---|
| `start` START / FINISH | 1–17 | 196 m | `start_gate` 1 | — |
| `climb` LIGHTNING CLIMB | 18–54 | 264 m | `arc_coil` 1, `gorge_lava` 1 | **`arc_climb`** (Lichtbogen, Periode 5 s, Warnung 1,5 s) |
| `bridge` BROKEN BRIDGE | 55–83 | 236 m | `bridge_pier` 4, `bridge_truss` 2, `gorge_fall` 1, `gorge_lava` 1 | — |
| `cliff` CLIFF RUN | 84–109 | 232 m | `forge_portal` 1 (am Ende der Zone), `rock_ledge` 2 | **`rockfall_1`, `rockfall_2`** (Pressen, 6 s, Warnung 1,5 s) |
| `forge` THE FORGE | 110–133 | 173 m | `blast_furnace` 1, `crucible` 1, `lava_lake` 2, `stack` 3, `vent_stack` 2, `cut_machine` 3, `forge_rib` 5, `forge_wall` 9, `foundry_deck` 2, `hall` 3, `silos` 2, `pipe_bridge` 1, `crane` 1, `slag` 1 | **`steam_vent_1`, `steam_vent_2`** (Dampfdüsen, 4 s, um 2 s versetzt) |
| `drop` FORGE DROP | 134–157 | 214 m | keine der Maschinen-Landmarken (Wind, Fels, Ausläufer des Feuers der Schmiede) | — |
| `hammer` THE HAMMER | 158–193 | 292 m | `hammer_frame` 2, `hammer_gantry` 1, `hammer_beacon` 2, `loading_dock` 2, `dock_trestle` 4, `trestle` 7 | **`hammer_1`, `hammer_2`** (Pressen, 4 s, um 2 s versetzt) |
| `tunnel` MAINTENANCE TUNNEL | 194–228 | 222 m | `tunnel_segment` 3, `tunnel_portal` 1 | — |
| `thunder` THUNDER RUN | 229–261 | 300 m | keine der Maschinen-Landmarken | — |
| `pit` START GRID | 262–282 | 242 m | Boxengasse (`pit_*`) | — |

Das Profil vor S4-25 (HEAD `b5b25e8`, unverändert seit S4-02): 10 Zonen mit zwei bis vier Schichten, ein **globales** `mw_wind_gust` 0,2 und `ambient_forge` 0,4; 7 Emitter (Feuer an `crucible` und `lava_lake`, Maschine an `forge_portal` und `blast_furnace`, Dampf an `stack`, Tunnelrumpeln an `tunnel_segment`, Wind an `gorge_fall`); Akzente in acht Zonen (`spark_zap` in fünf, `steam_vent`, `press_thud`, `structure_creak`, `metal_clank`); Überblendung `fade_seconds` 1,1. Die Hinweise der Zeitgefahren kommen aus `ambience.lua` (`CUES`): Presse = Knarren (Warnung) und Schlag (`press_thud`), Dampf = Zischen als Warnung (0,45) und Schlag (1,2), Lichtbogen = Zap als Warnung (0,5) und Schlag (1,3).

### 15.3 Befunde

| Nr. | Befund | Beleg |
|---|---|---|
| T-1 | **Zu wenig Stimmen in der Schmiede:** Klippe→Schmiede braucht 9 Ambience-Stimmen (8 Schichten + die zweite Maschinenstimme des Emitters), die Kategorie hat 8; Folge: das Feuerknistern und die Drohne der Schmiede warten (Wiederholung alle 0,25 s) | Modell (R4: 9 von 8); Engine: 24 `category_full` im Flug nur mit Ambience, 21 im Flug, 33 im Rennen, **alle in der Schmiede** (im Rennen 31 und 2 im Tunnel) |
| T-2 | **Der Cooldown des Klangs verschluckt die Hinweise der Gefahren:** `mw_steam_vent`, `mw_spark_zap`, `mw_structure_creak` haben 6 s Cooldown, die Gefahren zyklieren alle 4 bis 5 s und fragen Warnung und Schlag mit demselben Klang im Abstand von 1,0 bis 1,5 s an: der Schlag fällt immer weg, bei kürzerer Periode als der Cooldown auch jede zweite Warnung. `play()` verwirft still, ohne Zähler | echte Module, 60 s je Gefahr allein: Dampfdüse 8 von 30, Lichtbogen 8 von 24, Hammer 23 von 30, Felssturz 15 und 19 von 20 (insgesamt **104 von 184**); der Zähler `denied` sieht das nicht |
| T-3 | Zwei Akzente waren der Hinweis einer Gefahr ihrer eigenen Zone: `mw_spark_zap` in `climb` (Warnung des Lichtbogens) und `mw_steam_vent` in `forge` (Hinweis der Düsen); beides eine falsche Warnung, und ein Akzent vor dem Hinweis nahm ihm obendrein den Cooldown | `world_mix.py` R3; Engine: 2 Akzente `steam_vent` in der Schmiede, 3 `spark_zap` in `climb` im Rennen |
| T-4 | **Zwei verdeckte Schichten** halten je eine Stimme, ohne in irgendeinem Oktavband hörbar zu sein, auch nicht im Regen der Strecke: `factory_hum` (Klippe, 8,8 dB unter dem Rest der Zone im schwächsten Band) und `industrial_hum` (Tunnel, 10,7 dB). Der Wind `wind_gust` ist in Schmiede und Tunnel **trocken** verdeckt (9,1 und 10,5 dB), im Regen der Strecke aber nur noch 5 bis 7 dB unter dem Rest: er bleibt | Spektrum der Dateien, mit dem Windaufschlag des Wetters (R10, neu) |
| T-5 | **Nicht** verdeckt, obwohl 12 bis 17 dB unter der lautesten Schicht: `fire_crackle` (Drop: −18 dB im Band über 4 kHz, es steht dort **18 dB über** dem Rest), `machinery` (Drop 2,4 dB, Donnerlauf −1,7 dB), `chain_rattle` (Hammer 5,6 dB). Das Lautheitsmaß allein hätte hörbare Schichten gestrichen | R10-Rechnung, `tests/test_world_mix.py::ForgeProfile` |
| T-6 | Überblendung 1,1 s heißt: eine Schicht braucht 5,3 s bis unter die Hörschwelle; bei 40 m/s überlappen rechnerisch in den kurzen Zonen (Start 5 s) bis zu **drei** Zonen, mehr als das Paarmodell von R4 rechnet | Lua-Flug mit den echten Modulen: Spitze 8 von 8 in 1042 von 15 228 Bildern |
| T-7 | Maschinenzone: die Maschinenschicht der Schmiede (`machinery_hard` 0,6) war die leiseste ihrer Zone (−50,8 LUFS, 12 dB unter dem Dampf, 6,2 dB spektral unter dem Rest) und trug zugleich die zweite Stimme von `machinery_hard`; die Objekte, die sie meint (`forge_portal`, `blast_furnace`), haben eigene Emitter | Modell, `loop_sets` |
| T-8 | Kein Leck, kein Ungleichgewicht der Schleifen: **0 von 70 / 113 Zeilen** mit einer Schicht, die 6 s nach dem Zonenwechsel noch läuft, obwohl ihr Ziel 0 ist; gestartete minus beendete Schleifen = die Schleifen des Registers in jeder Probe (Flug und Rennen) | Engine, `forge_evidence.py` |
| T-9 | **Im Regen der Strecke bleibt die Kategorie überbucht:** Thunderforge zieht sein Wetter aus einer Regenleiter (30 % trocken, 28 % leicht, 27 % Front, 15 % stark); die Regenschleifen des Wettermoduls (`wx_rain_light`/`wx_rain_heavy`, 1 bis 2 Stimmen) und das vom Wetter angefügte `mw_wind_high` (−52 bis −74 LUFS, im Tunnel nicht verdeckt) kommen zu den Schichten dazu: bei Regen 1,0 braucht `forge`→`drop` 9 bis 10 Schleifen | Modell (Schichten + Emitter + Regenschleifen), Lua-Flug §15.5 C; das Profil kann es nicht lösen, die Grenze der Kategorie oder die Prioritäten können es |

### 15.4 Änderungen

**Profil `machine_reign.json`** (das `.lua` ist erzeugt):

| | vorher | nachher | Grund |
|---|---|---|---|
| Zone `cliff` | + `mw_factory_hum` 0,25 | ohne | T-4 |
| Zone `forge` | `mw_machinery_hard` 0,6 | ohne (die Emitter `forge_portal`, `blast_furnace` bleiben) | T-1, T-7 |
| Zone `tunnel` | + `mw_industrial_hum` 0,3 | ohne | T-4 |
| Akzente `climb` | `spark_zap` | keiner (der Zap kommt vom Lichtbogen, am richtigen Ort) | T-3 |
| Akzente `forge` | `press_thud`, `steam_vent` | `press_thud`, `metal_clank` | T-3 |
| neu: `cue_free` | – | `steam_vent`, `spark_zap`, `structure_creak` | T-2 |

Die Betten ändern sich dadurch im Modell um höchstens −0,5 dB (Klippe −0,12, Schmiede −0,26, Tunnel −0,25; alle anderen 0,0). Der globale Wind bleibt, wie er war.

**`service.lua`:** `options.no_cooldown`: der Aufrufer plant den Klang selbst (die Gefahren folgen der Rennuhr); der Cooldown des Klangs hält ihn dann weder zurück noch wird er für den nächsten Akzent gesetzt. Ohne die Option ändert sich nichts.

**`ambience.lua`:** das Profilfeld `cue_free` (Liste von Hinweisnamen) wird beim Anlegen des Zustands zur Menge; ein Hinweis, dessen Name darin steht, spielt mit `no_cooldown`. Der Entwicklerhaken `on_cue` meldet zusätzlich, ob aus der Anforderung eine Stimme wurde. **`session.lua`:** die Zeile `AUDIO_CUE` trägt es als sechstes Feld (`contact_probe_run.py` liest es optional; die Zeilen mit fünf Feldern bleiben lesbar). **`content.py`:** prüft `cue_free` (Liste von Namen, je ein Einmalklang der Bank, von einer Gefahr der Strecke gefragt).

**Werkzeuge** (`world_mix.py`): Regel **R10** (keine Schicht ist in jedem Band, das sie trägt, mindestens 8 dB unter der Summe der übrigen Schichten ihrer Zone; gehalten für die Welten in `SPECTRAL_CLEAN`, das ist Thunderforge), Regel **R11** (die `cue_free`-Hinweise zweier Gefahren, die man von einem Ort hört, kommen nicht dichter als der Klang lang ist). Neu: `forge_evidence.py` (Stimmen je Zone, Lecks, Abweisungen je Zone, Hinweise angefordert/gestartet, Neustarts, Fixture) und `forge_listen.py` (Hörsatz).


### 15.5 Messungen

Bedingungen der Lua-Messungen (VERIFIED): die echten Module (Stimmendienst, Ambience, Wetter), das echte Profil und die echte Strecke auf Ersatz für die Defold-Natives; vorher = die Dateien von HEAD `b5b25e8` (`git show`), nachher = der Stand dieses Pakets; die Uhr ist die des Stimmendienstes, so wie im Spiel. Bedingungen der Engine-Messungen (VERIFIED, nur **vorher**): Defold 1.14.1, Debug-Engine, Radeon 890M, Seed 731, `racing.audio_state=1`, OpenAL-Soft-`wave`-Aufnahme, Musik aus, trocken (die Proben sind trocken, solange sie kein Wetter verlangen); Läufe `bed` (ein Flug, nur Ambience hörbar), `lap` (ein Flug, zwei Runden), `race` (das ganze Rennen, 324 s), `restart` (drei Neustarts aus dem Pausenmenü). Ein Flug-Lauf blieb einmal beim Start hängen (`SOCKET: Unknown result code 19` im privaten Netzwerk-Namespace, vor der ersten Skriptzeile) und wurde einmal wiederholt.

**A. Die Hinweise der Gefahren** (Lua, 60 s je Gefahr allein, das Kart am Knoten der Gefahr; angefordert → gestartet):

| Gefahr | Art, Periode | vorher | nachher |
|---|---|---|---|
| `arc_climb` | Lichtbogen, 5 s | 24 → **8** | 24 → **24** |
| `rockfall_1` / `rockfall_2` | Presse, 6 s | 20 → 15 / 20 → 19 | 20 → 20 / 20 → 20 |
| `steam_vent_1` / `steam_vent_2` | Dampfdüse, 4 s | 30 → **8** / 30 → **8** | 30 → 30 / 30 → 30 |
| `hammer_1` / `hammer_2` | Presse, 4 s | 30 → 23 / 30 → 23 | 30 → 30 / 30 → 30 |
| zusammen | | **184 → 104** (57 %) | **184 → 184** |

Vorher fiel von jeder Dampfdüse (15 in 60 s) und vom Lichtbogen (12) jeder **Schlag** weg, dazu jede zweite Warnung; vom Hammer jedes zweite **Knarren** (die Warnung) und vom Felssturz einzelne. Nachher startet jede Anforderung. Der Klang selbst, sein Pegel und seine Stimmenzahl (eine) sind unverändert: ein Schlag, der noch läuft, wenn der nächste kommt, würde abgewiesen (`same_sound`); die Gefahren sind so um eine halbe Periode versetzt, dass das nie geschieht (R11; das Zischen ist 0,8 s lang, der Abstand 1,0 s).

**B. Der Zonenflug** (Lua, drei Runden mit 40 m/s, 15 228 Bilder, Hinweise, Akzente, Emitter und die Überblendung jeder Grenze, trocken):

| | vorher | nachher |
|---|---|---|
| Spitze der Ambience-Kategorie | 8 von 8 | 8 von 8 |
| Bilder bei 8 von 8 | 1042 (6,8 %) | **706 (4,6 %)** |
| abgewiesene Starts (`category_full`) | 45 | **8** |
| längste Wartezeit einer gewollten Schicht auf eine Stimme | 2,55 s (`cavern_drone`) | **0,83 s** (`fire_crackle`) |
| Ende der Sitzung | 0 Stimmen | 0 Stimmen |

**C. Der Regen der Strecke** (Lua, dieselben drei Runden mit dem Wettermodul: Regenschleifen, Windaufschlag, `mw_wind_high` vom Wetter angefügt; Thunderforges Regenleiter gibt in rund 70 % der Rennen Regen):

| Regen | vorher: Bilder bei 8 / Wartezeit / Abweisungen | nachher: Bilder bei 8 / Wartezeit / Abweisungen |
|---|---|---|
| 0 (Wetter an, trocken) | 1042 / 2,55 s / 45 | 678 / 1,98 s / 10 |
| 0,3 | 4294 / 5,40 s / 236 | 3788 / 2,55 s / 131 |
| 0,6 | 6476 / 7,95 s / 513 | 5690 / 5,40 s / 380 |
| 1,0 | 4301 / 5,40 s / 237 | 3766 / 2,55 s / 131 |

Das Profil hilft auch im Regen (die Abweisungen sinken um 26 bis 45 %, die Wartezeit um ein Drittel bis auf die Hälfte), **löst es aber nicht**: im Regen stehen zugleich bis zu fünf bis sechs Schichten der Schmiede, ein bis zwei Emitter, die zwei Regenschleifen des Wettermoduls (`wx_rain_light`/`wx_rain_heavy`, dieselbe Kategorie, Priorität 12) und das vom Wetter hinzugefügte `mw_wind_high` (−52 bis −74 LUFS) da. Zwei Dinge sind **kein** Hebel: die Überblendzeit (bei Regen 1,0: 131 → 115 → 103 Abweisungen bei 1,1 → 0,8 → 0,6 s) und die Schichten des Profils (die übrigen sind hörbar, §15.3 T-5). Der Hebel ist die Grenze der Kategorie: mit **9** statt 8 Stimmen sinken die Abweisungen bei Regen 1,0 von 131 auf 29, mit **10** auf **2** (die Wartezeit auf 0,30 s; trocken genügen 9: 0 Abweisungen). Die Grenze steht in `voices.lua` (`limits.ambience`, S4-14/S4-15); ob sie steigt oder ob die Priorität der Schichten gegen den Regen neu geordnet wird, gehört in S4-33/S4-34 und ist **nicht** angewendet.

**D. Engine, vorher (HEAD `b5b25e8`):**

| Lauf | Aufnahme | Spitze | abgewiesen (`category_full`) | wo | Ambience-Stimmen Spitze | Lecks | Cues angefordert |
|---|---|---|---|---|---|---|---|
| `bed` | 204 s | −25,5 dBFS | **24** (`fire_crackle` 18, `cavern_drone` 6) | Schmiede 24 | 8 | 0 von 70 Zeilen | 71 |
| `lap` | 204 s | −4,9 dBFS | **21** (`cavern_drone` 18, `fire_crackle` 3) | Schmiede 21 | 8 | 0 von 67 | 71 |
| `race` | 324 s | −15,1 dBFS | **33** (`fire_crackle` 27, `cavern_drone` 4, `wind_gust` 2) | Schmiede 31, Tunnel 2 | 8 | 0 von 113 | 107 |
| `restart` | 42 s | −17,7 dBFS | 0 | – | 4 | – | 0 |

Die Betten (nur Ambience, LUFS der Zone, Engine): Brücke −41,4, Klippe −40,1, Klettern −41,0, Drop −41,2, Schmiede −39,0, Hammer −42,0, Aufstellung −45,9, Start −44,2, Donnerlauf −41,4, Tunnel −39,7; keine Zone kommt in die Nähe des lautesten Betts von Iron Chorus (−35,5). Neustart: vor jedem der drei Neustarts stehen 11 Stimmen im Register (4 der Ambience), 37 Instanzen frei, 0 gestrandet, 0 veraltete Rückrufe, 0 unbeantwortete Stopps. Kein Lauf übersteuert (0 Samples am Anschlag), keiner hat einen Skriptfehler, in keinem wurde ein Start aus einem anderen Grund als `category_full` abgewiesen.

**E. Engine, nachher (2026-11-26, gemessen).** Thunderforge, trocken, echte Engine 1.14.1 (`tests/fixtures/forge_engine_1_14_1.json`, Tests `ForgeEngine`). **Vorher** = HEAD b5b25e8, **nachher** = e52a201 (S4-25 allein, Grenze 8: nur das Bett) bzw. HEAD 82c40c7 (mit dem Nachtrag, Grenze 11, §16: Lap, Rennen, Neustart):

| Messung | vorher | nachher |
|---|---|---|
| abgewiesene Schleifenstarts im Bett-Lauf (S4-25 allein) | 24 | **8** (Schmiede 7, Hammer 1; der Lua-Flug sagte ebenfalls 8) |
| abgewiesene Schleifenstarts im Lap-Lauf | 21 | **0** (mit der Grenze 11, §16.4) |
| abgewiesene Schleifenstarts im vollen Rennen (zwölf Karts, drei Runden) | 33 | **0** |
| Hinweise der Gefahren gestartet (Sechstes Feld von `AUDIO_CUE`) | nicht erfasst (Lua: 104 von 184) | Lap **71 von 71**, Rennen **107 von 107** |
| Spitze der Ambience-Stimmen (Lap und Rennen) | 8 | 9 (Grenze 11) |
| Lecks (Schicht läuft nach dem Zonenwechsel weiter) | 0 von 250 Zeilen | 0 (Bett 0/67, Lap 0/75, Rennen 0/116) |
| Schleifenbilanz (gestartet − beendet = Register), Clipping, Skriptfehler | stimmt, 0, 0 | stimmt, 0, 0 |
| Neustart dreimal (Stimmen / davon Ambience / frei / verwaist) | 11 / 4 / 37 / 0 | 11 / 4 / 37 / 0 (gleich) |
| Pegel des Betts (LUFS je Zone, Bett-Lauf) | Schmiede −39,0, Tunnel −39,7, Klippe −40,1 | höchstens ±0,5 dB; die **Schmiede +0,5 dB lauter** (−38,5): das Feuerknistern und der Drone, die vorher keine Stimme bekamen, laufen jetzt. Das Modell hatte −0,26 dB erwartet, weil es die Abweisungen nicht kannte; −38,5 liegt 3 dB unter der Obergrenze (R1) |

**Regen: `NOT MEASURED` in der Engine.** Die Lap- und die Renn-Probe starten mit Wetter nicht: `game/core/pit/forecast.lua:40: table index is nil` (`session.seed` ist auf dem Probenpfad leer: `race_options.runtime(true)` liefert nur das Wetter, keinen Rennseed; `racing.race_seed` und `racing.weather_seed` ändern es nicht). Im echten Spiel gibt es immer einen Rennseed; der Mangel trifft nur Entwicklerproben mit Wetter und liegt in eingefrorenem Spielcode (`game/core/pit/`, `game/app/race_options.lua`), den ich ohne dein Wort nicht anfasse (§16.7). Der Regen bleibt eine Messung mit den echten Modulen in Lua (§15.5 C, §16.4).

**Last.** Während der Läufe der Nachher-Serie rechnete ein fremder `llama-server` (drei von 24 Threads, auf der NVIDIA-Karte; das Spiel läuft auf der Radeon). Die Dauer der Läufe war die der Vorher-Läufe (205 s im Lap), die mittlere Skriptzeit des Spiels lag bei 0,47 ms (0,37 ms vorher), p95 2 ms (1 ms vorher). Ich halte die Läufe für gültig, nenne die Last aber.

### 15.6 Hören (nicht gehört, nicht freigegeben)

Der Hörsatz liegt in `~/dev/github/game-audio-forge/output/riff-racers-s4/listening/forge-1/` (README dort): vier Momente aus dem Flug, vorher (b5b25e8) und nachher (82c40c7) zur selben Rennzeit geschnitten, ein Pegel für alle Dateien (+6,6 dB, höchste Spitze −3 dBFS): `1_arc` (Warnung des Lichtbogens, Rennzeit 17,3 s), `2_steam` (Warnung und Schlag der ersten Dampfdüse, 37,3 s), `3_hammer` (Warnung des ersten Hammers), `4_forge_entry` (Einfahrt in die Schmiede). **Niemand hat etwas davon gehört.** Worauf zu achten ist: (1) Dampf und Lichtbogen haben **einen Schlag** nach der Warnung, der Hammer knarrt **jedes** Mal; (2) in der Schmiede steht das Feuerknistern von Anfang an da, und das Bett ist 0,5 dB lauter; (3) ob die Maschine nur an Portal und Hochofen genügt. Messbar im Gesamtmix ist nur der Dampfschlag (+2 dB in den Bändern über 2,5 kHz); ein Funke und ein Knarren sind kurz und leise (3 dB oder mehr unter der Motorschleife, R7) und im Mix **nicht** zu sehen: das entscheidet das Ohr.

### 15.7 Tests (VERIFIED)

| Test | Ergebnis |
|---|---|
| `tests/audio_forge.lua` (die echten Module, das echte Profil und die echte Strecke; beide Interpreter über `tests/test_world_mix.py`) | **80 Prüfungen**: jeder Cue jeder der sieben Gefahren startet (184 von 184 in 60 s je Gefahr); Schlag und Warnung von Dampf und Lichtbogen; ein Akzent vor dem Hinweis frisst ihn nicht und ein Hinweis frisst dem Akzent danach nichts; **Iron Chorus behält den Cooldown** (37 Knarren angefordert, 10 gestartet); in jeder der zehn Zonen laufen genau die Schichten des Profils; sechs Sekunden nach jedem Zonenwechsel läuft nichts von der Zone davor; gestartete minus beendete Schleifen = Register; ein Neustart mitten in der Schmiede beendet jede Schleife und startet ihren Satz einmal; drei Runden mit 40 m/s: keine Schicht wartet länger als 1 s; der Regenflug ist nicht schlechter als HEAD (nicht null); der Haken `on_cue` meldet „gestartet“ so, wie der Dienst entschieden hat |
| Mutationen an `service.lua` und `ambience.lua` (sechs) | alle gefangen: `no_cooldown` beim Prüfen ignoriert, der Hinweis setzt den Cooldown doch, `cue_free` ignoriert, falscher Schlüssel, Cooldown überall aus (der Iron-Chorus-Abschnitt), der Haken meldet immer „gestartet“ |
| `tests/test_world_mix.py` | R10 und R11 (je ein Fall, der sie auslöst: das alte Profil, zwei Hämmer im Gleichschritt, Iron Chorus mit dem Schlüssel), das Profil gegen das von HEAD (Betten ≤ 0,6 dB, Wind unverändert, zwei Akzentkonflikte, 9 → 7 Stimmen), die Prüfung des Schlüssels in `content.py` (fünf Fehlerfälle), die Fixture der Engine-Läufe **vorher** (Abweisungen nur in der Schmiede, kein Leck, Neustart, Cues, Akzente) |
| `world_mix.py check` | machine_reign, iron_chorus, razorline_riot, cathedral_of_ash **PASS** (machine_reign mit R10 und R11); frostfire_run **FAIL** wie zuvor (R3, R4, R8): S4-26 |
| `./tools/validate --quick`, `./tools/defold build`, Freeze-Beweise | siehe §15.9 |

### 15.8 Risiken, Nicht-Gemessenes, Freigaben

* **Nicht gehört.** Alle Aussagen über Klang sind Zahlen. Der „industrielle Charakter“ der Schmiede, ob die Maschine nur an den zwei Emittern statt zonenweit genügt, ob der jetzt hörbare Schlag der Dampfdüse und des Lichtbogens zu laut oder zu leise ist (er steht 10 bis 11 dB unter der Motorschleife, R7), ob die Warnung jetzt in jedem Zyklus nervt: das sagt nur das Hören (§15.6).
* **Mehr Hinweise als vorher.** Wo der Cooldown früher 80 von 184 Hinweisen schluckte, sind es jetzt alle: Thunderforge hat in der Nähe einer Gefahr hörbar mehr Ereignisse. Die Pegel sind unverändert (der Schlag der Düse 1,2 × 0,26, der des Lichtbogens 1,3 × 0,30, der Presse 1,2 × 0,34, alle ≥ 10 dB unter der Motorschleife). Wer weniger will, nimmt einen Namen aus `cue_free`.
* **Die Maschine der Schmiede ist jetzt örtlich.** Die zonenweite Schicht `machinery_hard` (−50,8 LUFS, die leiseste der Zone) ist weg; die Maschine klingt an `forge_portal` (Reichweite 60 m) und `blast_furnace` (90 m). Zwischen den beiden Objekten und in den hinteren Metern der Schmiede steht sie nicht mehr. Wer sie zonenweit zurück will, setzt sie wieder ein; dann ist R4 mit 8 gegen 7 verletzt.
* **Im Regen bleibt die Ambience-Kategorie überbucht (T-9).** Mit dem Profil dieses Pakets sind es bei Regen 1,0 noch 131 abgewiesene Starts je drei Runden (vorher 237) und eine Wartezeit von 2,55 s (vorher 5,40 s); mit der Grenze 10 statt 8 wären es 2 und 0,30 s (Lua). Rund 70 % der Thunderforge-Rennen haben Regen. **Nachtrag 2026-11-26: entschieden und angewendet, die Grenze steht jetzt auf 11 (§16.4).**
* **Die Überblendung ist unverändert (1,1 s).** Mit ihr überlappen bei hoher Fahrt (40 m/s, kurze Zonen) bis zu drei Zonen; die Kategorie ist im Lua-Flug in rund 4,6 % der Zeit voll (706 von 15 228 Bildern, vorher 1042); eine kürzere Überblendung würde das weiter senken, ändert aber den Charakter aller Übergänge: nicht Teil des Pakets.
* **Der Cooldown der anderen Welten (Stand der Abgabe von S4-25; Nachtrag 2026-11-26: `cue_free` ist für vier Welten gesetzt, soweit R11 es freigibt, §16.2).** In Iron Chorus (Periode der Pressen 3,24 s, fünf Pressen und zwei Lifte), Razorline Riot (4,09 s, sechs Pressen), Cathedral und Frostfire gilt für Knarren, Zischen und Zap derselbe Cooldown von 6 s: dort verschluckt er ebenfalls jede zweite Warnung und den Schlag der Dampf- und Lichtbogengefahren, schützt aber zugleich vor einem Dauerknarren (R11 findet das für Iron Chorus). Ob das so gewollt ist, ist offen; `cue_free` ist der Schalter, ein Paket pro Welt.
* **Verdeckte Schichten der anderen Welten** (R10, bei der Abgabe von S4-25 nicht angefasst; Nachtrag 2026-11-26: entfernt, §16.3): Iron Chorus `machinery` in Canyon (14,0 dB) und Rückseite (8,4 dB), Razorline Riot `mw_machinery` in der Gasse (13,2 dB) und `mw_machinery_hard` im Finale (12,1 dB), Frostfire Run `mw_machinery` am Start (14,6 dB) und `mw_wind_gust` im Schlund (11,2 dB); Cathedral hat keine.
* **`mw_factory_hum` hat keinen Aufrufer mehr** (er hatte nur die Klippe): die Schicht ist registriert und geladen, wird nie gespielt (eine Komponente je Rennszene); Entfernen war nicht Teil dieses Pakets; Nachtrag 2026-11-26: aus der Registry genommen, §16.5.
* **Nicht gemessen / nicht getestet:** Co-op und Riff-Rewind-Wiedergabe in der Engine `NOT TESTED` (im Code liest `hazard_cues` nur `session.karts[1]`, das ist unverändert); ein Neustart mitten in der Schmiede in der Engine `NOT MEASURED` (der Neustart-Lauf steht im Countdown; die Lua-Suite lässt das echte Modul in der Schmiede neu laden); eine Partie mit zwölf Karts **an** der Düse oder dem Hammer: die Gefahren hören nur auf Karts[1].
* **Andere Welten:** `no_cooldown` und `cue_free` ändern dort nichts (die Abspieloption fehlt, das Feld fehlt); in der Engine neu gemessen habe ich dort nichts, die Lua-Suiten laufen.
* **Freigaben:** keine nötig (`game.project`, Sprint-1/2/3-Dateien unberührt; die Gefahren des Spiels werden gelesen, nicht geändert; es entsteht weder ein Klang noch eine Komponente).

### 15.9 Befehle und Rollback

```bash
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py check machine_reign
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py table machine_reign
./tools/defold build
for m in bed lap race restart; do
  .cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py capture --track machine_reign --mode $m --out build/s425/$m
  .cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py analyze build/s425/$m
done
.cache/ui-qa/bin/python tools/audio_pipeline/forge_evidence.py fixture --before-profile <altes Profil.json> --run after_race=build/s425/race ... --out tests/fixtures/forge_engine_1_14_1.json
.cache/ui-qa/bin/python tools/audio_pipeline/forge_listen.py --before <Lauf vorher> --after <Lauf nachher> --out <Ordner>
.cache/ui-qa/bin/python tools/validation/run_lua.py tests/audio_forge.lua
.cache/ui-qa/bin/python -m unittest tests.test_world_mix
```

Die Aufnahmen brauchen einen **entsperrten** Bildschirm (`world_mix.py capture` verweigert sonst mit `BLOCKED`); ein Lauf blieb einmal beim Start hängen (`SOCKET: Unknown result code 19` im privaten Netzwerk-Namespace, vor der ersten Skriptzeile) und wurde einmal wiederholt. **Rollback:** den Commit zurücknehmen; das Profil allein (Daten) mit `git checkout <Basis> -- game/content/audio/worlds/machine_reign.json game/content/audio/worlds/machine_reign.lua` (dann hat `cue_free` keine Wirkung mehr; die Hinweise laufen wieder durch den Cooldown); den Code mit `git checkout <Basis> -- game/core/audio/service.lua game/core/audio/ambience.lua game/core/audio/session.lua`; der Hörsatz in `listening/forge-1/` liegt außerhalb des Repositorys und kann gelöscht werden.

## 16. Folgearbeit zu S4-25 (2026-11-26, Auftrag des Inhabers: „ja machen bitte, das Wie überlasse ich dir“, „ja aufräumen bitte“)

Stand: Basis `e52a201`, Branch `feat/sprint4-audio-forge`. Der Inhaber hat die drei offenen Punkte aus §15.8 entschieden: die Ambience-Grenze und die Prioritäten im Regen (T-9), `cue_free` für die anderen Welten, das Aufräumen (`mw_factory_hum`, die verdeckten Schichten der anderen Welten). Dieser Abschnitt gehört zu S4-25; er ändert **keine** Gameplay-Datei und kein `game.project`.

### 16.1 Kurzfassung

1. **Hinweise der Gefahren in den anderen vier Welten** (Lua, echte Module, je Gefahr allein 60 s): Cathedral 73 von 73 Hinweisen der freigegebenen Klänge starten (ohne `cue_free` werden 18 verschluckt), Razorline Riot 59 von 59 (28), Iron Chorus 59 von 59 (28), Frostfire Run 69 von 69 (22). Freigegeben ist, was R11 freigibt, nicht mehr (§16.2).
2. **Fünf verdeckte Schichten entfernt** (Iron Chorus 2, Razorline Riot 2, Frostfire Run 1; in jedem Band verdeckt, in der Trockenheit **und** im schwersten Wetter der Strecke). Die Betten ändern sich um höchstens −0,25 dB; R10 hält jetzt alle fünf Welten (§16.3).
3. **Regen: die Ambience-Kategorie hat jetzt 11 statt 8 Stimmen** (`voices.lua`). Bei Regen 0,6 (beide Regenschleifen spielen) sanken die abgewiesenen Starts je drei Runden mit 40 m/s in Thunderforge von 380 auf 2 (Wartezeit 4,6 → 0,30 s), in der Cathedral von 391 auf 0 (4,8 s → 1,13 s, siehe §16.4), in Iron Chorus von 37 auf 0, in Razorline Riot von 126 auf 0. Die harte Summe von 33 Stimmen bleibt (§16.4).
4. **`mw_factory_hum` und `industrial_hum` (Iron-Bank) aus der Registry genommen** (kein Aufrufer, GM-AMB-11 und GM-AMB-10): eine Sound-Komponente weniger je Metal-Rennszene, zwei weniger in `main.collection` (`sound.max_component_count`; die Werte stehen in §16.6); die Audiodateien und ihre Lizenzeinträge bleiben (§16.5).
5. **Engine, nachher: gemessen, trocken** (§16.7, §15.5 E): in allen acht Laps sind die freigegebenen Hinweise vollständig gestartet (z. B. Iron Chorus `steam_vent` 6/13 → 13/13), die abgewiesenen Kategorie-Starts der Cathedral fielen von 21 auf 0, Lecks 0. **Regen in der Engine** nachgeholt (§16.7): Thunderforge 79 → 0 und Cathedral 273 → 0 abgewiesene Starts bei Grenze 8 gegen 11. Nicht gehört.

### 16.2 `cue_free` in den anderen Welten

Die Regel ist die von S4-25: ein Hinweis darf ohne den Cooldown seines Klangs spielen, wenn R11 zeigt, dass sich zwei Hinweise desselben Klangs von Gefahren in Hörweite nirgends näher als die Länge des Klangs kommen. Gemessen mit `world_mix.cue_clashes` auf den echten Strecken:

| Welt | freigegeben | bleibt unter dem Cooldown (R11: sie überlagern sich) |
|---|---|---|
| Iron Chorus | `spark_zap`, `steam_vent` | `structure_creak` (547 Überlagerungen), `press_thud` (255): fünf Pressen auf 3,24 s, zwei Lifte |
| Razorline Riot | `spark_zap`, `steam_vent` | `structure_creak` (345), `press_thud` (114): sechs Pressen auf 4,09 s |
| Cathedral | `press_thud`, `steam_vent`, `structure_creak` | – (keine Überlagerung) |
| Frostfire Run | `spark_zap`, `structure_creak`, `press_thud` | `steam_vent` (55: die zwei Düsen fragen 0,86 s auseinander an, der Klang ist 0,97 s lang) |
| Thunderforge (S4-25) | `steam_vent`, `spark_zap`, `structure_creak` | – |

Lua (`tests/audio_world_budget.lua`, jede Gefahr allein, 60 s, summiert über die Gefahren der Strecke): Iron Chorus 59 Hinweise der freigegebenen Klänge gefragt, 59 starten (ohne `cue_free` 28 verschluckt); Razorline Riot 59/59 (28); Cathedral 73/73 (18); Frostfire Run 69/69 (22). In den Pressenfeldern von Iron Chorus und Razorline Riot bleibt der Cooldown: 30 und mehr Knarren in einer Minute angefragt, höchstens 11 starten. **Frostfire Run:** die zwei Düsen bleiben überlagert (der zweite Hinweis wird auch ohne Cooldown vom einen Stimmplatz des Klangs abgewiesen); das gehört in S4-26 (Frostfire Run, eigene Gefahren), nicht hierher. `planned.json` der Cathedral trägt das Feld ebenfalls (der Test vergleicht es mit dem Profil).

### 16.3 Verdeckte Schichten (R10 hält jetzt alle fünf Welten)

R10 verlangt jetzt, dass eine Schicht **in der Trockenheit und im schwersten Wetter** der Strecke verdeckt ist (bisher nur im Wetter; eine Schicht, die nur der Sturm verdeckt, ist im Trockenen zu hören und bleibt). Der Wind ist der des schwersten Zustands der Regenleiter der Strecke (`weather.lua`: Regen × 0,55, Schnee × 1,2): 0,55 für Iron Chorus, Razorline Riot und Thunderforge, 0,36 für die Cathedral, 1,2 für Frostfire Run.

| Welt, Zone | Schicht (Gewicht) | unter dem Rest der Zone, im schwächsten Band | Pegel des Betts (Modell) |
|---|---|---|---|
| Iron Chorus, Canyon | `machinery` (0,15) | 14,0 dB | −39,02 → −39,04 |
| Iron Chorus, Rückseite | `machinery` (0,35) | 8,4 dB | −43,94 → −44,20 (−0,25) |
| Razorline Riot, Gasse | `mw_machinery` (0,30) | 13,2 dB | −38,40 → −38,46 |
| Razorline Riot, Finale | `mw_machinery_hard` (0,25) | 12,1 dB | −36,49 → −36,51 |
| Frostfire Run, Boxen | `mw_machinery` (0,12) | 14,6 dB (18,1 im schweren Schnee) | −41,29 → −41,30 |

`mw_wind_gust` im Schlund von Frostfire (11,2 dB im Trockenen) bleibt: im Schneetreiben wird er um das 2,2-fache angehoben und ist nicht mehr verdeckt. Dass im schweren Schnee viele andere Schichten vom Wind verdeckt werden (Publikum in `split` und `rift`), ist kein Befund: sie sind im Trockenen zu hören. Die gleichzeitigen Schleifen (R4) ändern sich nirgends (Iron 6, Razorline 7, Cathedral 7, Frostfire 8). **Frostfire fällt weiter an R3, R4 und R8** (S4-26).

### 16.4 Regen: 11 Stimmen für die Ambience-Kategorie

**Messung** (Lua, die echten Module, Wettermodul und Profil, drei Runden mit 40 m/s, Profile **vor** der Bereinigung; abgewiesene Starts / längste Wartezeit einer Schicht bei Grenze 8 → 9 → 10 → 11):

| Welt, Wetter | 8 | 9 | 10 | 11 |
|---|---|---|---|---|
| Iron Chorus, Regen 0,6 | 37 / 1,15 s | 6 / 0,58 s | 0 / 0 | 0 / 0 |
| Razorline Riot, Regen 0,6 | 126 / 0,87 s | 23 / 0,58 s | 2 / 0 | 0 / 0 |
| Cathedral, Regen 0,6 | 391 / 4,83 s | 100 / 3,42 s | 21 / 1,72 s | 0 / 1,13 s |
| Thunderforge, Regen 0,6 | 380 / 4,60 s | 131 / 2,57 s | 29 / 0,87 s | 2 / 0,30 s |
| Thunderforge, Regen 1,0 | 131 / 2,55 s | 29 / 0,87 s | 2 / 0,30 s | 0 / 0 |
| Frostfire Run, Schnee 1,0 | 5 / 0,57 s | 0 / 0,57 s | 0 / 0,57 s | 0 / 0,57 s |

Regen 0,6 ist der schlechteste Punkt, nicht 1,0: zwischen 0,30 und 0,85 spielen die leichte und die schwere Regenschleife gleichzeitig (die Überblendung), dazu der Wind, den die Ambience-Schicht im Wetter anhebt (`mw_wind_high`), und die sieben Schleifen des Profils. Die 1,13 s der Cathedral stehen bei jeder Grenze, auch im Trockenen und mit 0 Abweisungen der Kategorie: dort wartet `mw_crowd_distant` auf die **einzige Stimme seines Klangs** (`max_voices` 1), die ein Emitter derselben Aufnahme noch hält (`same_sound`, 12 Abweisungen im Flug, außerdem 3 von `mw_fire_crackle` und 1 der Glocke); das ist nicht das Wetter und nicht die Kategorie, und es ist nicht angefasst.

**Entscheidung: die Grenze, nicht die Priorität.** Ich habe beides gemessen. Die Priorität des Klangs `mw_wind_high` auf 8 zu senken (er ist der leiseste der Zone, der Wetter-Zusatz) ließ die längste Wartezeit eines Profil-Layers in Thunderforge bei Regen 1,0 von 2,55 auf 1,97 s sinken und bei 0,6 von 4,55 auf 2,55 s, nicht darunter; die Abweisungen bleiben (Wetter-Wind wartet), und der Klang ist in vier Profilen eine echte Schicht (Thunderforge, Frostfire, Razorline, Cathedral): eine Priorität je Klang würde sie mitsenken. Eine Priorität je Stimme wäre neuer Code für einen Effekt, den die Grenze bereits liefert. Die Grenze kostet keine Engine-Stimme: die **harte Summe von 33 bleibt** (`allocate`: `M.count()>=33`; die Kategoriegrenzen ergeben jetzt 36, das Projekt erlaubt 48 Instanzen, `tests/test_voice_call_sites.py` und `tests/audio_voice_lifecycle.lua` prüfen beides). Findet eine Kategorie mit Platz die Summe voll, nimmt die höhere Priorität die Stimme der niedrigsten (Ambience 10 bis 15 gegen 60 und mehr bei Effekten, 90 bei UI): `tests/audio_world_budget.lua` Abschnitt 4 beweist es mit gefüllten Kategorien und fängt die Mutation „Summe 40“ und „Verdrängung aus“. Gemessene Spitzen im echten 12-Fahrer-Rennen (Engine, `10-mixing.md`): sfx 14, Ambience 8, UI 1 (Summe 20): bei Ambience 11 sind es im ungünstigen Fall 14 + 11 + 1 + 3 (Musik) = 29.

Danach (Profile **nach** der Bereinigung, Grenze 11, `tests/audio_world_budget.lua`): Iron Chorus Regen 0,6: 0 abgewiesen, Spitze 10 Ambience-Stimmen, alle Stimmen 11; Razorline Riot 0 / Spitze 11 / 12; Cathedral 0 / 1,13 s / 11 / 12; Thunderforge Regen 0,6: 2 / 0,30 s / 11 / 12; Regen 1,0: 0 / 0 / 11 / 12; Frostfire Schnee 1,0: 0 / 0,57 s / 9 / 10. Mit der alten Grenze 8 sind es in Thunderforge bei Regen 0,6 380 Abweisungen (Wartezeit 4,0 bis 5,4 s: bei gleicher Priorität hängt die Wahl des Opfers von der Hash-Reihenfolge ab) und in der Cathedral 435 (4,8 bis 6,0 s); der Test hält „mindestens 100 und mindestens 2 s“ fest.

R4 (`world_mix.py`) zählt jetzt: `AMBIENCE_VOICES 11 − WEATHER_VOICES 3 − ONE_SHOT_ROOM 1 = 7` Schleifen des Profils, wie bisher; ein Test hält die Konstante an `voices.lua`.

### 16.5 `mw_factory_hum` und `industrial_hum` entfernt

**`mw_factory_hum`** war der einzige Aufrufer der Thunderforge-Klippe (S4-25 hat ihn dort entfernt). Entfernt: der Eintrag in `sounds.json`, die erzeugten `sounds.lua`/`banks.lua`, die Sound-Komponente `a_mw_factory_hum_0_0.sound` und ihre Zeile in den vier Rennkollektionen der Metal-Welten (erzeugt von `tools/audio generate`), die Zeile in `audio-registry-usage.csv`, die Matrixzeile GM-AMB-11. **Bleibt:** die Audiodatei `factory_hum.ogg` mit Rezept und Lizenzeintrag (Sprint-1-Herkunft; ob die Datei aus dem Repository geht, gehört in die Lizenz- und Bestandsarbeit S4-36), `docs/audio-production/baseline-hashes.json` (historischer Snapshot). Rückgängig: der Eintrag steht in `git show e52a201:game/content/audio/sounds.json`; `tools/audio generate` und `presentation_assets.build()` erzeugen den Rest. Der Test `tests/test_world_mix.py` trägt den Registry-Eintrag als Geschichtsdatum, weil er das Profil von HEAD b5b25e8 nachbaut.

**`industrial_hum`** (Bank `iron_chorus`, Befund F-015, GM-AMB-10) hatte seit Sprint 1 keinen Aufrufer: kein Profil, kein Code, kein Test. Der Inhaber hat im Anschluss entschieden, ihn zu entfernen („wenn wir das nicht mehr brauchen“). Entfernt wie oben: Registry-Eintrag, erzeugte Listen, Komponente `a_industrial_hum_0_0.sound`, die Zeile in `game/main/main.collection` (dort hängt die Iron-Bank, zwei Komponenten weniger), die Zeile in `audio-registry-usage.csv`, die Matrixzeile GM-AMB-10; der Matrixtest nutzt `airtime` als Beispiel für „eine Registry-ID ohne Zeile“. **Die Audiodatei bleibt und läuft weiter:** `industrial_hum.ogg` ist dieselbe Datei wie die von `mw_industrial_hum`, der in Razorline Riot (Zone `detour`) gespielt wird. Rückgängig: `git show e52a201:game/content/audio/sounds.json`, dann `tools/audio generate`.

### 16.6 Tests (VERIFIED)

| Test | Ergebnis |
|---|---|
| `tests/audio_world_budget.lua` (neu; beide Interpreter über `tests/test_world_mix.py`) | **115 Prüfungen**: `cue_free` jeder Welt = was R11 freigab; jeder Hinweis der freigegebenen Klänge startet; ohne das Feld werden sie verschluckt; Pressenfelder behalten den Cooldown; Regen/Schnee je Welt (Wartezeit, Abweisungen, Spitze, Summe unter 33); die alte Grenze 8 war schlecht; die harte Summe 33 und die Verdrängung |
| Mutationen (scratch `mut.py`) | 6 von 6 gefangen: Summe 33 → 40, Grenze zurück auf 8, `cue_free` ohne Wirkung, Iron gibt das Knarren frei, Cathedral verliert ein Feld, Verdrängung aus |
| `tests/audio_forge.lua` | 81 Prüfungen (Iron gibt Dampf und Funken frei, nicht Knarren und Schlag; Regen 1,0 und 0,6 festgehalten: höchstens 5 Abweisungen und 1 s; trockener Flug: 0 Abweisungen) |
| `tests/test_world_mix.py` | Klasse `OtherWorlds` (R10 an allen fünf Welten mit dem Wind aus `weather.json`; die entfernten Schichten waren verdeckt und die Betten bewegten sich unter 0,7 dB; `cue_free` = R11-Ergebnis; was nicht freigegeben ist, würde sich überlagern; erzeugte `.lua` folgt der JSON; die Konstante der Grenze = `voices.lua`) |
| `tests/test_audio_gap_matrix.py`, `test_riff_capacity.py`, `test_voice_call_sites.py`, `test_audio_inventory.py`, `test_asset_gate.py` | angepasst bzw. grün (97 Registry-IDs statt 99) |
| `./tools/defold build` (Kapazitätsprüfer), `./tools/riff-capacity scan` | Build grün; Sound-Komponenten **152** in allen vier Metal-Welten (vorher 153) von 192, kein neuer Befund; `./tools/validate --quick`: **931 Tests OK** (vorher 924) |

### 16.7 Engine, nachher (gemessen, 2026-11-26)

Echte Engine 1.14.1, trocken, ein fliegender Lap je Welt (ein Kart, zwei Runden; `tests/fixtures/worlds_followup_engine_1_14_1.json`, Tests `WorldsFollowUpEngine`). **Vorher** = `e52a201` (die Spieldateien dieses Commits wurden in den Arbeitsbaum zurückgeholt, gebaut, aufgenommen und wieder durch `HEAD` ersetzt), **nachher** = `HEAD 82c40c7`. Das Sechste Feld von `AUDIO_CUE` sagt, ob aus einer Anforderung eine Stimme wurde; je Klang `[angefordert, gestartet]`:

| Welt | freigegebene Klänge: vorher → nachher | bleibt unter dem Cooldown (vorher = nachher) | abgewiesene Starts der Kategorie |
|---|---|---|---|
| Iron Chorus | `spark_zap` 6/13 → **13/13**, `steam_vent` 6/13 → **13/13** | Knarren 10/47, Schlag 37/49 | 0 → 0 |
| Razorline Riot | `spark_zap` 4/8 → **8/8**, `steam_vent` 4/9 → **9/9** | Knarren 6/29, Schlag 21/28 | 0 → 0 |
| Cathedral | `steam_vent` 6/13 → **13/13**, `structure_creak` 3/6 → **6/6**, `press_thud` 6/6 → 6/6 | Glocke 8/9 (nicht freigegeben, unverändert) | **21 → 0** (vor allem `mw_fire_crackle` 13, `mw_wind_high` 3 im Trockenen) |
| Frostfire Run | `spark_zap` 2/5 → **5/5**, `structure_creak` 2/8 → **8/8**, `press_thud` 7/7 → 7/7 | `steam_vent` 6/22 (die zwei Düsen) | **3 → 0** |

Im Ganzen starten von den Hinweisen: Iron Chorus 59 → 73 von 122, Razorline Riot 35 → 44 von 74, Cathedral 23 → 33 von 34, Frostfire Run 17 → 26 von 42. Die Lua-Zahlen (§16.2) waren richtig: alle freigegebenen Klänge starten vollständig, die Pressenfelder bleiben gedrosselt. **Lecks 0, Schleifenbilanz stimmt, kein Clipping, kein Skriptfehler** in allen acht Läufen. Die `same_sound`-Abweisungen (Cathedral 9, Frostfire 12 bzw. 13: die einzige Stimme von `mw_crowd_distant`, `mw_crowd_stage`, `mw_furnace_steam`, die ein Emitter hält) sind vorher wie nachher dieselben und nicht angefasst.

**Regen in der Engine (2026-11-26, nachgeholt; `tests/fixtures/weather_engine_1_14_1.json`, Tests `WeatherEngine`).** Möglich erst mit der Korrektur S4-E6 (`game/app/race_options.lua`, siehe unten): bis dahin stoppten Lap- und Renn-Probe mit Wetter beim Start an `game/core/pit/forecast.lua:40` (`session.seed` leer auf dem Probenpfad). Ein Lap (ein Kart, zwei Runden), Wetter vom Start erzwungen, **Grenze 8** (nur `voices.lua` geändert, sonst HEAD) gegen **Grenze 11**:

| | Grenze 8 | Grenze 11 |
|---|---|---|
| Thunderforge, Regen 1,0 (`heavy_rain`): abgewiesene Schleifenstarts | **79** (Hammer 34, Schmiede 21, Abfahrt 16, Tunnel 8; `cavern_drone` 21, `chain_rattle` 18, `fire_crackle` 18) | **0** |
| Thunderforge: Spitze der Ambience-Stimmen / aller Stimmen | 8 / 13 | 10 / 14 |
| Cathedral, Regen 0,65 (Wetterzustand `rain`): abgewiesene Schleifenstarts | **273** (Glockenturm 112, Ruinengalerie 47, Mittelschiff 54, Querschiffe 24 und 22, Kreuzgang 14; `fire_crackle` 136, `crowd_distant` 53, `chain_rattle` 39) | **0** |
| Cathedral: Spitze der Ambience-Stimmen / aller Stimmen | 8 / 15 | **11 von 11** / 16 |

Die Lua-Messung (§16.4) hatte für Regen 0,6 380 und 391 Abweisungen gesagt und 2 und 0: die Engine bestätigt die Richtung und die Größenordnung (79 und 273 gegen 0). In der Cathedral ist die Grenze im Regen **voll ausgeschöpft** (11 von 11 bei 0 Abweisungen): mehr Luft hat sie nicht; die harte Summe liegt bei 16 von 33. Kein Leck, keine Schleifenbilanz-Abweichung, kein Clipping, kein Skriptfehler. **Ein erster Cathedral-Lauf mit dem Preset `heavy_rain` war ein bewölkter Tag** (die Leiter der Cathedral endet bei `rain`; das Spiel wich auf `stable_cloudy` aus, Nässe 0,00): er ist nicht Teil der Messung, `world_mix.py capture --weather state=rain` nimmt jetzt den Zustand statt des Presets. Das Wetter jedes Laufs steht in der Fixture (`weather.scenario`, Nässe und Schnee des Spiels, Zischen der Reifen).

**Die Korrektur S4-E6** (auf dein Wort „falls du da was verbessern und fixen kannst, hast du meine Freigabe, ich vertraue dir“, 2026-11-26): `race_options.runtime(true)` gibt für eine Probe mit Wetter jetzt auch einen Rennseed zurück (`racing.race_seed`, sonst 1). Eine Probe ohne Wetter behält `{}`, ein echtes Rennen läuft nicht über diesen Pfad; `game/core/pit` ist unverändert. Test `tests/race_options_probe.lua` (10 Prüfungen, stellt den Absturz mit dem echten Laufzeit-Modul auf Frostfire Run nach, zwei gezielte Fehler werden erkannt); die Ausnahme steht in `00-scope-and-safety.md`.

**Hörsatz** (`listening/worlds-1/<welt>/`, README dort): für jede Welt zwei Momente, an denen der Vorher-Lauf einen Hinweis verschluckt hat und der Nachher-Lauf ihn spielt, zur selben Rennzeit geschnitten. Im Gesamtmix messbar sind die Dampfschläge (+1,6 bis +3,3 dB in den Bändern über 500 Hz: Cathedral +2,6, Iron +2,1, Razorline +1,6 und +3,3) und der Funke in Razorline (+2,4 dB); die Funken in Iron und Frostfire und die Knarren in Cathedral und Frostfire sind im Mix **nicht** zu sehen. **Nicht gehört.**

### 16.8 Risiken, Nicht-Gemessenes, Freigaben

* **Nicht gehört.** Ob die jetzt hörbaren Dampfstöße und Funken in Iron Chorus, Razorline Riot, Cathedral und Frostfire lästig sind, ob die Cathedral mit drei freigegebenen Klängen zu viele Ereignisse hat (73 Hinweise der drei Klänge in einer Minute, summiert über ihre Gefahren, je Gefahr allein; der Pegel ist unverändert), ob die fünf entfernten Schichten fehlen: sagt nur das Hören. Die Entfernung ist eine Aussage des Modells (Bänder der Dateien), keine des Ohrs; die Rückseite von Iron Chorus (8,4 dB, knapp über der Schwelle 8) ist die unsicherste.
* **Mehr Stimmen im Regen.** Bis zu drei Schleifen mehr, nur wenn es regnet oder schneit; die Summe bleibt bei 33, im echten Rennen lag die Spitze bei 20. Der Mischer-Aufwand je Stimme ist klein; **gemessen** (Engine, `AUDIO_DEBUG update_ms`) ist er im Regen nicht (§16.7).
* **Frostfire Run** fällt weiter an R3, R4 und R8; die Düsen überlagern sich. S4-26.
* **Dein Wort fehlt noch für** (offen aus dem Paket, hier nicht neu): Hören der Hörsätze der Pakete S4-22 bis S4-25.
* **Freigaben:** keine nötig. `game.project` und Sprint-1/2/3-Dateien sind unberührt (die Registry und die Rennkollektionen der Metal-Welten gehören zu Sprint 4; `factory_hum.ogg` bleibt). Die Kapazität sinkt (153 → 152 von 192 Komponenten).

### 16.9 Befehle und Rollback

```bash
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py check <welt>      # iron_chorus razorline_riot cathedral_of_ash machine_reign (frostfire_run: R3/R4/R8 bis S4-26)
.cache/ui-qa/bin/python tools/validation/run_lua.py tests/audio_world_budget.lua
.cache/ui-qa/bin/python -m unittest tests.test_world_mix tests.test_audio_gap_matrix tests.test_riff_capacity tests.test_voice_call_sites
./tools/defold build
```

**Rollback:** den Folge-Commit zurücknehmen (`git revert`). Nur die Grenze: `limits={sfx=20,ambience=8,...}` in `voices.lua` (und `AMBIENCE_VOICES 8`, `WEATHER_VOICES 0` in `world_mix.py`). Nur die Hinweise: `cue_free` aus den vier Profil-JSON nehmen, `.lua` mit `presentation_assets.build()` neu erzeugen. Nur `mw_factory_hum` und `industrial_hum`: Einträge aus `git show e52a201:game/content/audio/sounds.json` zurück, `tools/audio generate`, `presentation_assets.build()`.

## 17. S4-26 — Frostfire Run: Wind, Schnee und Eis

Stand 2026-11-26, Basis `HEAD eda4a6f`. Berührt: das Profil `game/content/audio/worlds/frostfire_run.{json,lua}`, `game/core/audio/ambience.lua` (zwei Profilschlüssel, die **nur** Frostfire hat), `game/core/audio/weather.lua` (das Eis), Werkzeuge (`world_mix.py` R12/R13, `content.py`, `surface_matrix.py`, neu `frost_evidence.py`, `frost_listen.py`), Tests, Doku. **Kein** Gameplay-Code, **kein** `game.project`, keine Sprint-1/2/3-Datei, **kein neuer Klang und keine neue Sound-Komponente** (alles mit vorhandenen Assets).

### 17.1 Kurzfassung

1. **Windteppich zu Böen.** Der Wind lief in fünf der acht Zonen in 94 bis 100 % der Zeit auf seiner Spitze; in Fang, Split und Valhalla **war** er das Bett (0,2 bis 1,4 dB unter dem Gesamtpegel), und die Kurzzeit-Lautheit bewegte sich in einer Zone nur um 1,0 bis 1,9 LU. Jetzt hebt **eine Uhr** die Windschichten alle 8 bis 15 s aus einem Boden (40 %) zu einer Bö (1,2 s hoch, 0,8 s oben, 2,8 s zurück): in der Engine liegt der Wind nur noch in 17 bis 29 % der Zeit nahe der Spitze, die Kurzzeit-Spanne einer Eiszone steigt auf 4,9 bis 7,6 LU (§17.5).
2. **Kein Wind im heißen Teil.** Der globale hohe Wind, der in jeder Zone lief (auch im Lava-Riss), ist weg; Drachenschlund und Riss haben keinen eigenen Wind: der Wechsel von Frost zu Glut ist jetzt hörbar (Wind in Zonen mit Eis, keiner in der Lava).
3. **Der Schneesturm begräbt die Reifen nicht mehr.** Der schwerste Schnee hob den Wind auf das 2,2-Fache (Bett am Böen-Gipfel −33,4 bis −33,7 LUFS in Fang, Split und Valhalla, 4,4 dB unter der Motorschleife); jetzt nimmt der Wind 35 % der Anhebung (Faktor 1,42): −36,6 bis −37,1 LUFS, unter der Grenze von −36,5 (R13, Modell).
4. **Eis hat einen Klang.** In den drei festen Frostzonen (gefrorener See, Eisplatte, Eisglasur; Eis bei jedem Wetter) und auf Wetter-Eis rollt das **vorhandene** Schneerauschen mit dem Pegel des vollen Schneerauschens (zuerst 0,7, dann 1,0) und +30 % Tonhöhe (GM-DRF-08 „Bestand zuerst“, C-04 und E-01 der Oberflächenmatrix jetzt `COVERED`). In der Engine: 6 s im Lap, 8 s im Rennen, nur in den drei Zonen, Pegel 0,99. **Im Gesamtmix auch bei 1,0 nicht von der Schwankung zweier Runden zu unterscheiden** (≤ 0,5 dB): ob man es hört, entscheidet das Ohr.
5. **Die Regeln R3, R4, R8 sind behoben** (vier falsche Warnungen, acht Schleifen statt sieben, der zweite Chor in Valhalla); neu R12 (kein Windteppich) und R13 (Sturm-Bett). `world_mix.py check frostfire_run`: **PASS** (vorher FAIL).
6. **Schnee in der Engine gemessen** (nachgeholt, §17.5, möglich durch die Korrektur S4-E6, §16.7): der Wind im schwersten Schnee lag vorher bei einem Gain von 3,19 (Fang) und im Mix **4,4 dB** unter der Motorschleife am Dauergipfel (−33,4 LUFS), jetzt Gain 1,99 und −37,3 LUFS an der Spitze einer Bö; das Modell (R13) trifft den alten Wert auf 0,1 dB. Nicht gehört.

### 17.2 Ausgangslage: was es wirklich gibt (VERIFIED, Dateien und Daten)

| | Befund |
|---|---|
| Strecke | 344 Knoten, drei Runden, acht Zonen: `start` 1–17 (Tor), `fang` 18–62 (Eispass, gefrorene Wasserfälle, gefrorener See), `split` 63–114 (Hoher oder Niedriger Weg um den Wasserfall), `maw` 115–129 (Drachenschlund: Frost wird dunkler Fels und erste Glut), `rift` 130–205 (Lavaflüsse, Höllenfeuer-Sprung), `collapse` 206–280 (Eiswände neben Lava, Dampf, Gletscherschnitt), `valhalla` 281–329 (Gipfel, Abstieg), `pit` 330–344 |
| Frostzonen (Griffzonen `kind="frost"`, Eis bei **jedem** Wetter) | `ice_lake` Knoten 27–46 (Grip 0,74), `ice_shelf` 211–219 (0,70), `ice_glaze` 298–300 (0,72) |
| Wetter | **nur** die Schneeleiter (`clear_cold`, `cloudy`, `flurries`, `light_snow`, `snow`, `heavy_snow`); **kein Regen** (nur Schmelzwasser im Tauwetter), keine Pfützen, kein Dach. Wetter-Eis: drei Flecken bei 0,17, 0,52 und 0,81 der Runde, nur bei Schnee ohne Tauwetter |
| Gefahren | `ice_fall_1/2` (Presse, Fang), `lava_vent_1/2` (Flamme, Riss), `steam_vent_1/2` (Dampf, Collapse) |
| Klänge | `mw_wind_high` (−29,8 LUFS, 9,9 s), `mw_wind_gust` (−30,5 LUFS, 11,9 s), das Bett `ambient_frostfire`; Reifen: `wx_snow_swish` (nur bei Schnee, −40,9 LUFS bei Pegel 1), `surface_road` u. a.; **kein Eisklang** |
| Was es **nicht** gibt | Regen (außer Schmelzwasser), Schotter, Sand, Gras (`material.lua`), ein Dach, Pfützen: nichts davon wird akustisch behauptet |

### 17.3 Befunde

| Nr. | Befund | Beleg |
|---|---|---|
| F-1 | **Windteppich:** die Windschichten standen in Start, Fang, Split, Collapse und Valhalla in 94 bis 100 % der Sekunden in 3 dB Abstand zu ihrer eigenen Spitze (Fang 0,97, Split 1,00); die Kurzzeit-Lautheit schwankte in einer Zone um 1,0 (Fang), 1,1 (Split), 1,9 LU (Valhalla) | Engine, Bett-Lauf (EBU R128, Fenster 3 s), `frost_engine_1_14_1.json` |
| F-2 | **Der Wind ist das Bett** in Fang, Split und Valhalla (der Wind allein 0,2, 0,5 und 1,4 dB unter dem Gesamtpegel), weil das Profil dort nichts anderes hatte als den Wind und das Platzbett | Modell |
| F-3 | **Der globale hohe Wind (0,3) lief in jeder Zone**, auch im Lava-Riss und im Schlund | Profil |
| F-4 | **Im schwersten Schnee** hebt `ambience.lua` jede Windschicht um `1 + Wind` (Wind 1,2: das 2,2-Fache) und fügt `mw_wind_high` hinzu: das Bett am Böen-Gipfel stieg auf −33,4 bis −33,7 LUFS (Start −35,4), **4,4 dB unter der Motorschleife** und 7 dB über dem Schneerauschen (−40,9) | Modell, R13 |
| F-5 | **Eis ohne Klang:** in den drei Frostzonen lief nur `surface_road`, das Ereignis `zone_enter` hat keinen Verbraucher und kein Austrittsereignis (GM-DRF-08, Matrix C-04/E-01) | Engine: `swish=0` in jedem Lauf vorher |
| F-6 | Vier Akzente waren der Hinweis einer Gefahr der eigenen Zone (R3: Knarren in Fang, Dampf und Funken im Riss, Dampf im Collapse); acht gleichzeitige Schleifen im Paar Split → Drachenschlund (R4); in Valhalla zwei Publikumsaufnahmen, weil die Startbühne 35 m vom Ende des Abstiegs steht (R8) | `world_mix.py check` |

### 17.4 Änderungen

* **Profil** (`frostfire_run.json`): kein globaler Wind; Wind nur in den Zonen mit Eis (`pit` 0,45 hoch, `start` 0,6, `fang` 1,0 hoch und 0,4 Bö, `split` 0,7 und 0,45, `collapse` 0,6, `valhalla` 0,8 und 0,45); kein Wind im Schlund und im Riss; das ferne Publikum aus dem Split (3,8 dB verdeckt) und die Windschicht aus dem Schlund (verdeckt) raus (eine Stimme weniger im Paar); die Akzente von Fang (nur Funke), Riss (Knarren) und Collapse (Knarren, Funke) sind nicht mehr der Hinweis der Gefahr; `start_stand` Reichweite 55 → 34 m und Pegel 0,5 → 0,65 (die Bühne steht 26 m vom Start und 35 m vom Ende des Abstiegs); `gusts` und `wind_lift` 0,35.
* **`ambience.lua`:** der Profilschlüssel `gusts` (`sounds`, `floor`, `every`, `rise`, `hold`, `fall`): **eine** Uhr, die Bö liegt auf der **Ausgangsstufe** der Schicht (`M.output_gain`), **nach** der Überblendung der Zone: auf dem Ziel hätte die Glättung (`fade_seconds` 1,4 s) die Bö auf 87 % ihrer Spitze abgerundet und den Anstieg verdoppelt (der Test fand das). `wind_lift` (Standard 1) skaliert, wie viel vom Wind des Wetters die Schichten nehmen. `AUDIO_BED` zeigt Ziel und Pegel beide unter der Bö.
* **`weather.lua`:** `frost_of` liest den Zustand `session.zone_state[1]` der Griffzonen (nur lesen) und `ICE_LEVEL` 1,0 (zuerst 0,7), `ICE_PITCH` 0,3: das Schneerauschen läuft in einer Frostzone auch ohne Wettersystem (eine Entwicklerprobe) und wird auf Wetter-Eis höher; nur auf der Straße, nur mit Tempo; die Tonhöhe gleitet in 0,4 s.
* **Regeln** (`world_mix.py`): **R12** (jede Windschicht einer Zone ist eine Bö oder mindestens 6 dB unter dem Rest; Boden höchstens 0,5, mittlere Energie mindestens 3 dB unter der Spitze, die Bö ist vorbei, bevor die nächste beginnen darf), **R13** (das Bett am Gipfel einer Bö im schwersten Wetter der Strecke unter der Obergrenze von R1 abzüglich der Modellgrenze), `GUST_CLEAN = (frostfire_run,)`; `content.py` prüft `gusts` und `wind_lift`.
* **`game/app/race_options.lua` (benannte Ausnahme S4-E6):** eine Zeile des Probenpfads gibt einer Probe mit Wetter einen Rennseed, sonst hielt jede Runden- und Renn-Probe mit Wetter beim Start an (§16.7). Ohne sie wäre der Schnee dieses Pakets nicht messbar gewesen.
* **Matrix:** `surface-audio-matrix.csv` C-04 und E-01 `COVERED` (vorher `RESERVED (S4-26)`), `audio-gap-matrix.csv` GM-DRF-08 und GM-AMB-04 fortgeschrieben.
* **Die erste Auslegung war zu leise** und ist nicht übernommen: Spitzen 2 bis 5 dB unter dem alten Teppich und Windanhebung 0,5 ließen den Median der Zone um 6,7 dB (Fang), 6,1 (Split) und 4,0 dB (Valhalla) fallen, die Spitzen um 2,4 bis 4,9 dB. „Kälte hörbar machen“ heißt nicht „die Eiszonen leiser machen“: die Spitzen der Böen liegen jetzt auf dem Niveau des alten Teppichs (−1,0 bis −2,5 dB), dazwischen ist es ruhiger.

### 17.5 Messungen

**Engine** (trocken, Bett-Lauf, EBU R128 Kurzzeit in 3-s-Fenstern einmal je Sekunde; `tests/fixtures/frost_engine_1_14_1.json`, Tests `FrostEngine`; vorher = `eda4a6f`):

| Zone | Wind nahe der Spitze (Anteil) | Kurzzeit-Lautheit Median (Spanne p10–p95) vorher → nachher | Spitze (max) vorher → nachher |
|---|---|---|---|
| pit | 0,25 → 0,17 | −42,6 (2,8 LU) → −45,0 (4,6 LU) | −40,6 → −42,4 |
| start | 1,00 → 0,29 | −40,7 (1,4) → −42,1 (3,1) | −39,8 → −41,0 |
| **fang** | 0,97 → **0,27** | −39,5 (1,0) → −44,8 (**7,6**) | −38,7 → −39,7 (−1,0 dB) |
| **split** | 1,00 → **0,22** | −40,6 (1,1) → −46,0 (**6,1**) | −39,5 → −42,0 (−2,5 dB) |
| maw | 0,33 → 0,17 | −40,6 (1,6) → −41,5 (3,0) | −39,6 → −40,2 |
| rift | 0,21 → **kein Wind** | −42,0 (1,2) → −42,7 (1,2) | −41,1 → −41,7 |
| collapse | 0,94 → 0,18 | −40,1 (1,3) → −41,3 (1,3) | −39,4 → −39,7 |
| **valhalla** | 0,97 → **0,26** | −40,2 (1,9) → −42,7 (**4,9**) | −38,5 → −40,8 (−2,3 dB) |

Ganze Runde: Spanne p10–p95 **3,2 → 6,6 LU**. Der hohe Wind ändert sich in den heißen Zonen (Schlund, Riss, Collapse) um weniger als 1,3 dB im Median; die Eiszonen sind im Median 2,5 bis 5,4 dB ruhiger und haben Böen bis fast zum alten Pegel (trocken; der Schneesturm unten).

| Weitere Engine-Messungen | vorher → nachher |
|---|---|
| abgewiesene Kategorie-Starts (Bett, Lap, Rennen) | 0 → 0 |
| abgewiesene Starts `same_sound` (die einzige Stimme eines Klangs, Lap / Rennen) | 13 / 19 → **6 / 8** (der zweite Chor in Valhalla fragt nicht mehr) |
| Spitze der Ambience-Stimmen | 9 → **8** |
| Eisrollen (`swish` > 0,05), Sekunden im Lap / im Rennen | 0 / 0 → **6 / 8** (Endpegel 1,0), nur in `fang` (4 / 5), `collapse` (1 / 2), `valhalla` (1 / 1); Pegel 0,99 / 0,94 (bei 0,7: 5 / 8 s, 0,69 / 0,66) |
| Lecks, Schleifenbilanz, Clipping, Skriptfehler | 0, stimmt, 0, 0 (alle Läufe) |

**Engine im schwersten Schnee** (nachgeholt; `tests/fixtures/weather_engine_1_14_1.json`, Tests `WeatherEngine`; Wetter `heavy_snow` vom Start erzwungen, Schnee 1,0; vorher = die Frostfire-Dateien von `eda4a6f`, nachher = HEAD; Bett-Lauf, EBU R128 Kurzzeit in 3-s-Fenstern):

| Zone | größter Gain der Windschichten | Median (Spanne p10–p95) vorher → nachher | **Spitze (max)** vorher → nachher |
|---|---|---|---|
| fang | 3,19 → 1,99 (nahe der Spitze 94 % → 33 %) | −33,7 (0,4 LU) → −41,3 (7,3 LU) | **−33,4 → −37,3 LUFS** |
| split | 3,06 → 1,64 (100 % → 21 %) | −34,1 (1,0) → −44,8 (6,5) | −33,6 → −39,3 |
| valhalla | 2,75 → 1,78 (97 % → 24 %) | −34,0 (1,2) → −42,5 (6,3) | −33,6 → −37,3 |
| start | 1,43 → 0,81 | −36,7 (0,8) → −42,2 (3,9) | −35,6 → −39,9 |
| collapse | 1,32 → 0,85 | −36,9 (0,9) → −41,0 (2,6) | −36,0 → −38,9 |

Die Spitze des Teppichs im Sturm (−33,4 bis −33,6 LUFS in den Eiszonen, **4,4 dB unter der Motorschleife** von −29,1) war das Problem, das R13 beschreibt; das Modell hatte −33,5, −33,4 und −33,7 gesagt: die Engine liegt auf 0,2 dB daneben (Test `test_the_model_reads_the_blizzard_to_within_a_decibel`). Jetzt liegen die Spitzen der Böen bei −37,3 bis −39,3 LUFS (Grenze −36,5, Modell −36,6 bis −37,1), die Spitze des Samples fällt von −24,0 auf −27,2 dBFS. Der Preis: der **Median im Sturm** sinkt um 4 bis 11 dB (Fang 7,6 dB), die Spanne wächst von rund 1 auf 6 bis 7 LU; im Sturm ist es jetzt im Median 3,5 dB lauter als trocken (Fang −41,3 gegen −44,8), vorher 5,8 dB. Der Sturm ist damit leiser, als er war, und weniger leise als der trockene Zustand: ob er **stürmisch genug** klingt, ist eine Hörfrage (`wind_lift` ist die Stellschraube, R13 die Grenze). Verweigerte Einzelstimmen im Schnee-Lap: 12 → 5; Kategorie 0 → 0, kein Leck, kein Clipping, kein Skriptfehler.

**Eis, Endpegel** (`ICE_LEVEL` 1,0, trocken; `after_frost_dry_lap`/`_race`): 6 s im Lap (Fang 4, Collapse 1, Valhalla 1) und 8 s im Rennen (5, 2, 1), Pegel der Schleife 0,99 und 0,94, nur in den drei Zonen; im Schneefall rollt das Schnee-Rauschen (44 s, 0,97) vor und nach dem Paket gleich. **Die Schätzung „1,0 trägt etwa 1 dB zum Oktavband um 2 kHz bei“ stimmt nicht**: im Eissee-Fenster (Rennzeit 18 bis 21 s, derselbe Lap ohne das Rollen als Vergleich) liegen die Unterschiede in den Oktavbändern 500 Hz bis 8 kHz bei **+0,1 bis −0,8 dB** (bei 0,7: +0,1 bis −0,6 dB), also in der Schwankung zweier Runden (±0,5 dB); der Dienst und das Raumpanning ziehen mehr ab, als meine Rechnung aus der Datei annahm (die Rechnung steht in der Doku des Commits). Das Rollen ist ein leises Detail, kein Hinweis; lauter heißt die Registry-Verstärkung von `wx_snow_swish` (0,3, S4-16, vom Schnee mitbenutzt) oder eine eigene Schleife.

**Modell** (`world_mix.py`; Spitze des Betts trocken / im schwersten Schnee, vorher → nachher, LUFS): start −38,1 / −35,4 → −38,2 / **−37,4**; fang −39,2 / −33,5 → −39,6 / **−36,6**; split −38,4 / −33,4 → −38,9 / **−37,0**; maw −38,2 / −36,9 → −38,6 / −38,5; rift −41,8 / −40,2 → −42,3 / −42,3; collapse −39,8 / −36,6 → −39,8 / −38,7; valhalla −39,5 / −33,7 → −39,5 / **−37,1**; pit −41,3 / −37,3 → −42,1 / −41,1. Die Grenze von R13 ist −36,5. Mittlere Energie der Bö: **−4,6 dB** unter der Spitze, 24 % der Zeit nahe der Spitze (Engine: 22 bis 29 %). Gleichzeitige Schleifen im ungünstigsten Paar: 8 → **7**.

**Lua** (echte Module, `tests/audio_frost.lua`, 95 Prüfungen): die Einhüllende (Boden, Anstieg, Halten, Abfall, Abstand der Böen 8 bis 15 s in zehn Minuten, mittlere Energie −4,6 dB, in den ersten Sekunden keine Bö); in jeder der acht Zonen laufen genau die Schichten des Profils, die Windschichten (und nur sie) folgen der Uhr; der schwerste Schnee hebt auf 1,42 (ohne `wind_lift` 2,2); das Eis rollt in einer Frostzone mit 0,7 und Tonhöhe 1,3, nicht stehend, nicht neben der Straße, nicht in Zonen anderer Art (Öl), nicht in Iron Chorus, endet nach der Zone ohne Leck; eine echte Runde mit 40 m/s: das Rauschen startet dreimal, nur in den drei Zonen, der Schlund hat am Ende kein Wind. Acht Mutationen der echten Module werden gefangen.

### 17.6 Hören (nicht gehört, nicht freigegeben)

Der Hörsatz liegt in `~/dev/github/game-audio-forge/output/riff-racers-s4/listening/frostfire-1/` (README dort): **wind** (trocken, nur die Ambience, vorher / nachher zur selben Rennzeit, ein Pegel für die Gruppe): `1_fang` (25 s), `2_split` (25 s), `3_valhalla` (20 s); **snow** (Schneesturm, nur die Ambience, ein eigener Pegel): `4_fang_blizzard`, `5_split_blizzard` (je 25 s; vorher der um das 2,2-Fache angehobene Teppich, nachher Böen mit 1,42); **ice** (das ganze Bild eines Laps, Eis-Pegel 1,0): `6_ice_lake` (3 s vor bis 9 s nach dem Einsatz des Rauschens). Gefragt: (1) klingt der Wind jetzt wie Böen und nicht wie ein Teppich, und sind sie als Kälte da, nicht zu leise? (2) ist es richtig, dass der heiße Teil (Schlund, Riss) keinen Wind hat? (3) klingt der Schneesturm **stürmisch genug** (er ist im Median 4 bis 11 dB leiser als der Teppich, die Spitzen 4 dB), oder soll `wind_lift` steigen? (4) hört man das Eisrollen im gefrorenen See, und trägt das umgepitchte Schneerauschen als Eis?

### 17.7 Tests (VERIFIED)

| Test | Ergebnis |
|---|---|
| `tests/audio_frost.lua` (neu; beide Interpreter über `tests/test_world_mix.py`) | **95 Prüfungen** (siehe §17.5) |
| `tests/audio_surface_matrix.lua` | 335 Prüfungen (zwei neu: Eis-Tonhöhe, Schnee ohne Eis hat die alte) |
| `tests/race_options_probe.lua` (neu, S4-E6; beide Interpreter über `ProbeSeed`) | **10 Prüfungen**: Probe ohne Wetter bleibt `{}`, mit Wetter trägt sie einen Seed; die echte Sitzung auf Frostfire Run startet damit und bricht ohne ihn an `forecast.lua:40` ab; zwei Fehler gefangen |
| `tests/test_world_mix.py`: `WeatherEngine` (8) | die Engine mit Wetter: Regen 79 und 273 → 0 abgewiesene Starts, die Spitzen im Schneesturm, das Modell trifft den alten Sturm auf 1 dB, das Wetter jedes Laufs ist das benannte |
| `tests/test_world_mix.py`: `FrostProfile` (10), `FrostEngine` (5) | R12/R13 finden das alte Profil (R3 ×4, R4, R8, R12 ×8, R13) und lassen das neue durch; Profilprüfung von `gusts`/`wind_lift`; der Wind ist eine Bö und kein Teppich; die Böen so präsent wie der Teppich (innerhalb 1 bis 2,6 dB), die Ruhe dazwischen ist der Preis; die Engine-Zahlen von §17.5 |
| `world_mix.py check frostfire_run` | **PASS** (vorher R3, R4, R8) |
| Mutationen | 8 von 8 gefangen (die Bö nicht auf der Ausgangsstufe, Tonhöhe 0, keine Frostzone gelesen, `wind_lift` ignoriert, stehendes Kart rollt, Eis neben der Straße, jede Griffzone ist Eis, der Abfall der Bö sofort); eine überlebte zuerst (jede Griffzone ist Eis: alle Zonen von Frostfire sind Frost) und fing einen neuen Test mit einer Zone der Art `oil` |

### 17.8 Risiken, Nicht-Gemessenes, Freigaben

* **Nicht gehört.** Jede Aussage über Klang ist Zahl. Besonders offen: ob die Eiszonen im Median 2,5 bis 5,4 dB ruhiger zu leise sind (die Böen erreichen fast den alten Pegel, das Dazwischen ist leiser), ob ein Eis-Rollgeräusch aus einem umgepitchten Schneerauschen trägt, und ob der heiße Teil ohne Wind „trocken“ klingt.
* **Das Eisrollen ist ein sehr leises Detail.** `wx_snow_swish` ist −40,9 LUFS bei Pegel 1; mit `ICE_LEVEL` 1,0 rollt es mit demselben Pegel wie das volle Schneerauschen, **12 dB unter der Motorschleife** (−29,1), und ist in keinem Oktavband des Mixes von der Schwankung zweier Runden zu unterscheiden (≤ 0,5 dB; gemessen im Eissee, §17.5). Meine erste Schätzung (+1 dB) war falsch und ist zurückgezogen. Das ist die Größenordnung, in der auch das Schneerauschen und das Straßenrollen (−46) seit S4-16 liegen. Ist es zu leise: die Registry-Verstärkung von `wx_snow_swish` (0,3; die der Schnee mitbenutzt, dort ungehört geändert) oder eine eigene Schleife; ein aufgenommenes Eis-Rollgeräusch (GM-DRF-08: ein Kandidat, `gaf_sa3`) ist **nicht** erzeugt und keine freie CC0-Quelle gesucht: erst das Hören.
* **Der Schneesturm ist jetzt leiser als er war.** Die Spitzen der Böen liegen 3,9 bis 5,7 dB unter dem alten Dauergipfel (−37,3 bis −39,3 gegen −33,4 bis −33,6 LUFS), der Median 4 bis 11 dB. Das war das Ziel (die Reifen und die Richtungsinformation nicht zudecken, R13), und es ist ein Eingriff in den Charakter des Schneesturms; `wind_lift` (0,35) ist die eine Zahl, die ihn zurückholt, R13 die Grenze (−36,5): bei 0,5 stiege die Spitze im Modell um 1,1 dB.
* **Schnee in der Engine ist gemessen** (§17.5, Lap und Bett im schwersten Schnee), **der Wetterwechsel während des Rennens und das Wetter-Eis** (drei Flecken, nur bei Schnee ohne Tauwetter) sind es nicht: die Läufe erzwingen `heavy_snow` vom Start. Beides ist in Lua belegt (`audio_frost.lua`, `audio_surface_matrix.lua` mit dem echten `lines`-Modul).
* **„Wechsel zwischen trockenen und frostigen Bereichen“** gibt es im Level räumlich (Eis in Fang, Split, Collapse und Valhalla, Glut in Schlund und Riss) und als Frostzonen (Eis bei jedem Wetter); beides ist belegt (Engine, trocken). Ein Wetterwechsel während des Rennens ist nur in Lua getestet.
* **Das Wetter-Eis** (drei Flecken, nur bei Schnee) ist im Test der Matrix mit dem echten `lines`-Modul belegt (Pegel und Tonhöhe), in der Engine nicht.
* **Co-op und Riff-Rewind-Wiedergabe:** `NOT TESTED` (das Eis liest `zone_state[1]`, also nur das erste Kart; die Bö ist an der Sitzung, nicht am Kart).
* **Die Bö-Uhr ist deterministisch** (`seed` des Mischers): zwei Läufe derselben Runde haben dieselben Böen; im Spiel hängt der Zeitpunkt vom Start des Rennens ab, nicht vom Ort. Ob das auffällt, ist eine Hörfrage.
* **Last.** Die Vorher-Läufe liefen unter fremder Last (ein `llama-server`), die Nachher-Läufe ebenfalls; Dauer gleich (213 s Bett und Lap, 331 s Rennen).
* **Freigaben:** keine nötig. `game.project`, Sprint-1/2/3-Dateien und Gameplay-Code sind unberührt; es entsteht kein Klang und keine Komponente.

### 17.9 Befehle und Rollback

```bash
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py check frostfire_run
.cache/ui-qa/bin/python tools/validation/run_lua.py tests/audio_frost.lua
.cache/ui-qa/bin/python -m unittest tests.test_world_mix.FrostProfile tests.test_world_mix.FrostEngine
./tools/defold build
for m in bed lap race; do
  .cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py capture --track frostfire_run --mode $m --out build/s426/$m
  .cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py analyze build/s426/$m
done
.cache/ui-qa/bin/python tools/audio_pipeline/frost_evidence.py fixture --run before_bed=... --run after_bed=build/s426/bed --loudness before_bed --loudness after_bed --out tests/fixtures/frost_engine_1_14_1.json
.cache/ui-qa/bin/python tools/audio_pipeline/frost_listen.py --before-bed ... --after-bed build/s426/bed --before-lap ... --after-lap build/s426/lap --out <Ordner>
```

Die Aufnahmen brauchen einen **entsperrten** Bildschirm (`capture` verweigert sonst mit `BLOCKED`); der Bildschirmschoner sperrt nach wenigen Minuten, eine Aufnahmeserie läuft deshalb unter einer Inhibit-Sperre (`org.freedesktop.ScreenSaver`). **Rollback:** den Commit zurücknehmen; nur das Profil (Daten): `git checkout <Basis> -- game/content/audio/worlds/frostfire_run.json game/content/audio/worlds/frostfire_run.lua` (dann hat `gusts` keine Wirkung mehr, der Wind ist wieder ein Teppich); nur das Eis: die Konstante `ICE_LEVEL` auf 0 setzen oder `game/core/audio/weather.lua` zurücknehmen; nur die Bö: `gusts` aus dem Profil nehmen.

## 18. S4-27 — Publikumsreaktionen und Übergabe an Sprint 3

Stand 2026-11-26. Berührt: das neue Modul `game/core/audio/crowd.lua`, zwei Profilschlüssel (`crowd_events` in allen fünf Weltprofilen, `crowd_reaction` neu in Razorline Riot und Frostfire Run), `game/core/audio/session.lua` (ein Einhängepunkt und Entwicklerzeilen), `game/core/audio/ambience.lua` (der Entwicklerschalter der Anhebung), die Werkzeuge `world_mix.py` (Regeln R14 bis R16) und `content.py`, zwei neue Werkzeuge, Tests, Doku. **Kein** neuer Klang (die drei Jubel-Einzelklänge sind seit S4-09 registriert), **keine** Gameplay-, Sprint-1-, -2- oder -3-Datei, **kein** `game.project`. Der Vertrag mit Sprint 3 steht in `sprint3-audio-handoff.md`.

### 18.1 Kurzfassung

1. **Befund:** Sprint 3 gibt dem Ton **kein einziges Ereignis** (nur Zustand: die Zahl `session.cheer`, drei Rennfelder, einen Entwicklungshaken; Quellen und Nutzlasten in `sprint3-audio-handoff.md` §2). Die drei Jubel-Einzelklänge aus S4-09 waren registriert, aber **nichts löste sie aus**; die Menge reagierte nur in Iron Chorus (S4-22), in vier von fünf Welten sprangen die Tribünen **stumm**.
2. **Änderung** (ein kleines Modul, Daten und Regeln, **kein** neuer Klang): `game/core/audio/crowd.lua` liest dieselben drei Rennzustände mit denselben Bedingungen wie `cheer.lua` (Start, letzte Runde, Ziel eines Menschen) und spielt je Kante **einen** Jubel; Pegel je Strecke im Profil (`crowd_events`, **fünf verschiedene Sätze**), gerechnet von `world_mix.py crowd` und gehalten von den neuen Regeln R14 (Decke: 4,5 dB unter dem Motor), R15 (Boden: nicht unter dem Bett der Zone) und R16 (Reihenfolge von Sprint 3). Dazu hebt der Schwall die Mengenschleife jetzt auch in Razorline Riot und Frostfire Run (Iron Chorus hatte es seit S4-22); in der Kathedrale und in Thunderforge nicht (die Menge liegt 6 bis 9 dB unter der Zone: unhörbar). **Überholen hat keinen Einzelklang** (kein Ereignis, kein zweiter Detektor im Ton): der Rückfall ist die Anhebung der Schleife über den Schwall.
3. **Ereignissimulation** (die echten Module `cheer.lua`, `passes.lua`, `ambience.lua`, `crowd.lua`, 600 s, zwölf Karts, ein Überholen alle 3 s): **196 Überholungen** → der Schwall von Sprint 3 nimmt **69** an (sein eigenes Maß: einmal je 6 s), **0 Einzelklänge durch Überholen** (nur die drei Kanten: 3 gespielt), und die Stimmen sind **dieselben wie bei 20 Überholungen** (Mengenstimmen höchstens 2, alle Stimmen 3, in Frostfire 4); Co-op mit zwei Menschen und 392 Überholungen: 1 Start, 2 letzte Runden, 2 Ziele = 3 gespielt, 2 zusammengelegt, keine verloren. Differenztest gegen die echten Sprint-3-Module auf zwölf zufälligen Rennen (172 800 Bilder): dieselben Kanten im selben Bild. **22 von 22 Mutationen** des Moduls fallen auf.
4. **5-Strecken-Smoke-Test** (echte Engine 1.14.1, ein Rennen mit zwölf Karts und drei Runden je Strecke, mit und ohne die Antwort im selben Build, zehn Läufe): **15 von 15 Kanten bekommen genau eine Antwort** im Bild der Kante (−9 bis −4 ms), **0** gehalten, zusammengelegt, zu weit, abgelehnt oder stumm, **0 Skriptfehler**, höchstens **1 Jubel zugleich**, Mengenstimmen höchstens 2 (Frostfire 3 für eine Sekunde: zwei Schleifen in der Blende, nicht vom Jubel), alle Stimmen höchstens 23 von 33. Der aufgenommene Mix hebt sich durch die Antwort **0,3 bis 0,9 dB** nach dem Start, **0,2 bis 0,8 dB** nach der letzten Runde und **0,9 bis 2,1 dB** nach dem Ziel (in den Bändern von 1 bis 4 kHz bis +8,6 dB): zu hören, aber nie vorn (die Decke R14). Der Audioschritt kostet nichts Messbares (0,46 bis 0,54 ms im Mittel, ohne Antwort 0,50 bis 0,65).
5. **Offen:** **nicht gehört** (Hörsatz mit 30 Dateien liegt bereit, §18.6); Co-op und Riff-Rewind-Wiedergabe in der Engine `NOT TESTED` (Lua-Suite mit den echten Modulen: grün); ob der Jubel an die Zugänglichkeits-Optionen gebunden sein soll (S4-35); drei Anfragen an den Besitzer von Sprint 3 (H-1 bis H-3, `sprint3-audio-handoff.md` §6), keine nötig.
6. **Status: PARTIAL** (alles Messbare belegt; Klangfarbe und Pegel brauchen dein Gehör).

### 18.2 Ausgangslage (VERIFIED, Dateien und Code)

| | Befund |
|---|---|
| Was Sprint 3 dem Ton gibt | **kein Ereignis**, nur Zustand: die Zahl `session.cheer`, drei Rennfelder (`race.go_serial`, `drivers[i].laps`, `drivers[i].finished`) und einen Entwicklungshaken der Tribünen (`crowd.lua` `M.log`). Alle Nutzlasten und Quellen: `sprint3-audio-handoff.md` §2 |
| Die Jubel-Einzelklänge | `crowd_start_swell`, `crowd_last_lap_swell`, `crowd_finish_swell` (S4-09: je zwei Varianten, die abwechselnd spielen, 3,2 bis 4,0 s, −25,1 bis −29,2 LUFS, Spitze −12 dBFS, Registerpegel 0,6, eine Stimme, Kategorie `sfx`, Bank `race`; CC0-Aufnahmen L36, von dir als Schnitte gehört). **Bis S4-27 löste sie nichts aus** (`tests/test_asset_gate.py` hielt das fest) |
| Die Menge bis S4-27 | nur Iron Chorus hob seine Schleife mit dem Schwall (S4-22); in Razorline Riot, Cathedral, Thunderforge und Frostfire sprangen die Tribünen (Sprint 3) **ohne** Ton |
| Die Mengen-Schichten am Start und an der Linie (Modell, `world_mix.py table`) | Iron Chorus `crowd_stage` −37,5 LUFS (Bett −37,2); Razorline `crowd_stage` −38,1 bis −38,6 (Bett −37,1 bis −37,5); Cathedral `crowd_distant` −49,3 bis −51,8 (Bett −42,0 bis −44,4: **6 bis 9 dB unter dem Rest der Zone**); Thunderforge `crowd_distant` −53,3 (Bett −46,6: **6,7 dB unter dem Rest**); Frostfire `crowd_stage` −43,1 bis −44,1 (Bett −40,7 bis −42,1; sie ist dort die oberste Schicht) |
| Die Strecken unterscheiden sich im Sprint-3-Profil | Stärke des Ziels 1,1 (Iron) gegen 0,8 (Razorline, Thunderforge, Frostfire) und 0,7 (Cathedral); Tribüne zur Linie 234 / 173 / 27 / 50 bis 61 / 211 m; Razorline hat zusätzlich den Schwall der Abkürzungslandung (0,9) |
| Der Motor | `engine_low` −29,1 LUFS bei voller Last: die Decke für alles, was reagiert (R9, R14) |

### 18.3 Befunde

| Nr. | Befund | Beleg |
|---|---|---|
| F-1 | Drei registrierte Jubel-Klänge, die **nichts auslöst**; ein Rennen hat Start, letzte Runde und Ziel, und kein Ton antwortet | Test `test_asset_gate` bis S4-27; `grep` über `game/core` |
| F-2 | In vier von fünf Welten **reagiert die Menge auf nichts** (auch nicht die Schleife) | Profile; S4-22 hatte nur Iron Chorus |
| F-3 | **Sprint 3 hat kein Ereignis**, das der Ton abonnieren könnte: Start, Runde und Ziel sind Rennfelder, der Schwall eine Zahl ohne Art, die Gruppenreaktionen ein Entwicklungshaken, das Überholen eine Funktion mit eigenem Zustand (`passes.lua`) | `sprint3-audio-handoff.md` §2 |
| F-4 | Eine Anhebung der Schleife ist in **Cathedral und Thunderforge unhörbar**: die Mengenschicht sitzt 6 bis 9 dB unter dem Rest der Zone, ein Schwall von 0,7 bis 0,8 hebt sie höchstens um 2,6 dB | `world_mix.py` (Tabelle in §18.2), Test `Profiles.test_the_lift_is_given_where_the_crowd_loop_can_be_heard` |
| F-5 | Ein Überholen ist **nur als Schwall** zu erfahren (`session.cheer`, Sprint 3 begrenzt auf einmal je 6 s); ein zweiter Detektor im Ton ist ausgeschlossen (Matrix GM-AMB-07) | `passes.lua` Kopf; Matrix |
| F-6 | Ein Jubel-Pegel braucht eine **Regel**: ohne sie wäre er eine Zahl nach Gefühl; die Decke ist der Motor (R14), der Boden das Bett der Zone, in der der Jubel zu hören ist (R15) | §18.4 |

### 18.4 Änderungen

**`game/core/audio/crowd.lua` (neu, 126 Zeilen).** Liest je Audioschritt dieselben drei Rennzustände mit denselben Bedingungen wie `cheer.lua` (`go_serial`, `laps`, `finished` eines Menschen) und spielt je Kante **einen** Jubel (`crowd_events` des Profils: ein Pegel je Ereignis). Regeln (Zahlen aus Sprint 3, wo es welche gibt): eine Kante einmal; je Art höchstens einmal in 20 s (`merged`); Abstand zum Hörer (voll bis 60 m, linear auf 0,25 bei 280 m, darüber stumm: `far`); Priorität Ziel 4 > Start 2 > letzte Runde 1 (`held`); höchstens 2 Jubel zugleich; nichts in der Pause und in der Riff-Rewind-Wiedergabe; der Zustand beim Anlegen zählt als gesehen. Entwicklerschalter `racing.audio_crowd=0|loop|oneshot` (nur Debug-Builds). Nichts wird zurückgeschrieben.

**Profile** (`game/content/audio/worlds/*.json`, die `.lua` sind erzeugt: `presentation_assets.build()`):

| Welt | `crowd_events` (Start / letzte Runde / Ziel) | `crowd_reaction` (Anhebung der Schleife) | warum so |
|---|---|---|---|
| Iron Chorus | 0,56 / 0,68 / 0,63 | **unverändert** (S4-22: `crowd_stage`, 0,5, höchstens 1,32) | die stärkste Arena (Sprint 3: Ziel 1,1) erreicht die Decke |
| Razorline Riot | 0,49 / 0,61 / 0,60 | **neu**: `mw_crowd_stage`, 0,5, höchstens 1,3 | eine Menge von −38 LUFS, die Anhebung liegt höchstens +3,2 dB darüber (R9: ≥ 4,5 dB unter dem Motor) |
| Cathedral Circuit | 0,37 / 0,48 / 0,47 | – (F-4) | die ruhigste Tribüne (Sprint 3: Ziel 0,7), ein leiser Jubel in einem leisen Bett |
| Thunderforge | 0,38 / 0,50 / 0,50 | – (F-4) | wenig Menge am Start (`crowd_distant` 0,25 in `pit`), ein kleiner Jubel |
| Frostfire Run | 0,43 / 0,54 / 0,54 | **neu**: `mw_crowd_stage`, 0,4, höchstens 1,5 | die Menge am Start ist dort die oberste Schicht, die Anhebung (+2,4 dB) ist zu hören |

Die Pegel sind **nicht** frei gewählt: `world_mix.py crowd` rechnet sie aus, und `world_mix.py check` (R14 bis R16) hält sie:

* **R14 (Decke):** die lauteste Variante des Jubels liegt mindestens **4,5 dB unter der Motorschleife** (−33,6 LUFS; dieselbe Zahl wie ein Akzent, R6, und die Anhebung, R9).
* **R15 (Boden):** die Varianten liegen im Mittel nicht unter dem Bett der Zone, in der der Jubel zu hören ist: der Start in `pit`, die letzte Runde und das Ziel in der **ersten Kunstzone** der Strecke (`arena` / `arena` / `nave` / `start` / `start`; die Engine bestätigt es für alle fünf, §18.5).
* **R16:** Ziel ≥ Start ≥ letzte Runde (Sprint 3 hat dieselbe Reihenfolge), jedes Ereignis ein Einzelklang der Bank `race` mit einer Stimme, nur die drei Ereignisse (kein `pass`).
* **Die Rechnung:** der Gipfel des Ziels liegt zwischen dem Bett seiner Zone und der Decke, im Verhältnis der Sprint-3-Stärke der Strecke (Iron 1,0, Razorline/Thunderforge/Frostfire 0,73, Cathedral 0,64); Start und letzte Runde 1 dB je Rang darunter. Der Pegel ist der, bei dem die beiden Varianten (sie spielen abwechselnd: so hast du es in S4-09 entschieden) **im Mittel** auf dem Ziel liegen, begrenzt so, dass die lauteste die Decke hält.
* **Die eine Stellgröße, die ein Ohr braucht:** `SWELL_STEP_DB` (1 dB je Rang). Alles andere ist aus Daten gerechnet.

| Welt | Ereignis | Zone | Bett (Boden) | Ziel (LUFS, Mittel) | Pegel Profil | lauteste / mittlere / leiseste Variante (LUFS) |
|---|---|---|---:|---:|---:|---|
| Iron Chorus | Start | `pit` | -37.2 | -34.6 | 0.56 | -34.6 / -34.6 / -34.6 |
| Iron Chorus | letzte Runde | `arena` | -37.2 | -35.6 | 0.68 | -34.2 / -35.6 / -37.0 |
| Iron Chorus | Ziel | `arena` | -37.2 | -33.6 | 0.63 | -33.7 / -34.2 / -34.8 |
| Razorline Riot | Start | `pit` | -37.5 | -35.7 | 0.49 | -35.7 / -35.7 / -35.7 |
| Razorline Riot | letzte Runde | `arena` | -37.1 | -36.6 | 0.61 | -35.1 / -36.5 / -37.9 |
| Razorline Riot | Ziel | `arena` | -37.1 | -34.6 | 0.60 | -34.1 / -34.6 / -35.2 |
| Cathedral Circuit | Start | `pit` | -43.4 | -38.2 | 0.37 | -38.2 / -38.2 / -38.2 |
| Cathedral Circuit | letzte Runde | `nave` | -42.0 | -38.7 | 0.48 | -37.2 / -38.6 / -40.0 |
| Cathedral Circuit | Ziel | `nave` | -42.0 | -36.7 | 0.47 | -36.2 / -36.7 / -37.3 |
| Thunderforge | Start | `pit` | -45.8 | -38.0 | 0.38 | -37.9 / -37.9 / -37.9 |
| Thunderforge | letzte Runde | `start` | -43.4 | -38.3 | 0.50 | -36.9 / -38.3 / -39.7 |
| Thunderforge | Ziel | `start` | -43.4 | -36.3 | 0.50 | -35.7 / -36.2 / -36.8 |
| Frostfire Run | Start | `pit` | -42.1 | -37.0 | 0.43 | -36.9 / -36.9 / -36.9 |
| Frostfire Run | letzte Runde | `start` | -40.7 | -37.6 | 0.54 | -36.2 / -37.6 / -39.0 |
| Frostfire Run | Ziel | `start` | -40.7 | -35.6 | 0.54 | -35.0 / -35.5 / -36.1 |

**`session.lua`:** `result.crowd=crowd.new(session)` (nil ohne Profilschlüssel), `crowd.step` nach `ambience.step`; Entwicklerzeilen (nur `racing.audio_state=1`): `AUDIO_CROWD` je Ereignis (Wanduhr, Rennuhr, Art, Fahrer, Klang, Pegel, Abstand, Ergebnis, Zone, Mengenstimmen) und `AUDIO_CROWD_COUNTS`. **`ambience.lua`:** die Anhebung der Schleife fragt `crowd.part("loop")` (Entwicklerschalter). **Werkzeuge:** `world_mix.py` (R14 bis R16, `crowd`, `capture --set KEY=VALUE`), `content.py` (`crowd_events`), `crowd_evidence.py`, `crowd_listen.py`.

### 18.5 Messungen (VERIFIED)

**Simulation** (`tests/audio_crowd.lua` §5, die echten Module, LuaJIT und Lua 5.4, 600 s Rennzeit zu 60 Bildern; ein Überholen alle 3 s gegen alle 30 s; die Abschnitte §1 bis §4 prüfen Kanten, Regeln und die Pegel gegen die Registry):

| Strecke (Lua) | Überholungen (viel / wenig) | vom Schwall angenommen | Einzelklänge | Jubel zugleich | Mengenstimmen (viel / wenig) | alle Stimmen (viel / wenig) |
|---|---|---|---:|---:|---|---|
| Iron Chorus | 196 / 20 | 69 / 18 | 3 | 1 | 2 / 2 | 3 / 3 |
| Razorline Riot | 196 / 20 | 69 / 18 | 3 | 1 | 2 / 2 | 3 / 3 |
| Frostfire Run | 196 / 20 | 69 / 18 | 3 | 1 | 2 / 2 | 4 / 4 |
| Iron Chorus, Zonenwechsel alle 20 s | 196 | 69 | 3 | 1 | 2 | 6 |
| Iron Chorus, Co-op (zwei Menschen) | 392 | 69 | 3 gespielt, 2 zusammengelegt | 1 | 2 | 3 |

Die Anhebung der Schleife bleibt in jedem Bild unter der Deckelung des Profils (`max`); sie steigt höchstens auf das **1,44fache** (Iron Chorus), **1,31fache** (Razorline), **1,25fache** (Frostfire) ihres Ruhepegels. Das Überholen wirkt **nur** über den Schwall und höchstens einmal je sechs Sekunden: zehnmal so viele Überholungen geben genau dieselben Stimmen.

**Engine** (`tests/fixtures/crowd_engine_1_14_1.json`, erzeugt von `tools/audio_pipeline/crowd_evidence.py`): zehn Läufe, `world_mix.py capture --mode race` (zwölf Karts, drei Runden, die KI fährt den Spieler, Seed 731, Vulkan auf der Radeon 890M, OpenAL-Soft-`wave`-Aufnahme, kein Soundtrack), je Strecke **mit** der Antwort (Standard) und **ohne** sie (`--set racing.audio_crowd=0`, derselbe Build). Die Läufe eines Paares stimmen auf **0,000 s der Rennuhr** in Start, letzter Runde und Ziel überein (die KI ist deterministisch), also ist der Unterschied der Aufnahmen der Jubel und die Anhebung. Dieselbe Maschine lief nebenher mit einem fremden `llama-server`; die Läufe dauerten 267 bis 337 s Wanduhr.

### A. Die Kanten und die Antworten (Engine, ein Rennen je Strecke)
| Strecke | Ereignis | Kante (Rennuhr) | Zone | Stimme | Pegel (Profil) | Ergebnis | Versatz zur Kante |
|---|---|---:|---|---|---:|---|---:|
| Iron Chorus | Start | 0.0 s | pit | crowd_start_swell | 0.56 | played | -0.006 s |
| Iron Chorus | letzte Runde | 150.4 s | arena | crowd_last_lap_swell | 0.68 | played | -0.007 s |
| Iron Chorus | Ziel | 226.5 s | arena | crowd_finish_swell | 0.63 | played | -0.009 s |
| Razorline Riot | Start | 0.0 s | pit | crowd_start_swell | 0.49 | played | -0.005 s |
| Razorline Riot | letzte Runde | 158.8 s | arena | crowd_last_lap_swell | 0.61 | played | -0.007 s |
| Razorline Riot | Ziel | 237.9 s | arena | crowd_finish_swell | 0.60 | played | -0.006 s |
| Cathedral Circuit | Start | 0.0 s | pit | crowd_start_swell | 0.37 | played | -0.006 s |
| Cathedral Circuit | letzte Runde | 196.7 s | nave | crowd_last_lap_swell | 0.48 | played | -0.005 s |
| Cathedral Circuit | Ziel | 296.2 s | nave | crowd_finish_swell | 0.47 | played | -0.006 s |
| Thunderforge | Start | 0.0 s | pit | crowd_start_swell | 0.38 | played | -0.005 s |
| Thunderforge | letzte Runde | 201.6 s | start | crowd_last_lap_swell | 0.50 | played | -0.005 s |
| Thunderforge | Ziel | 302.1 s | start | crowd_finish_swell | 0.50 | played | -0.004 s |
| Frostfire Run | Start | 0.0 s | pit | crowd_start_swell | 0.43 | played | -0.006 s |
| Frostfire Run | letzte Runde | 209.2 s | start | crowd_last_lap_swell | 0.54 | played | -0.004 s |
| Frostfire Run | Ziel | 312.8 s | start | crowd_finish_swell | 0.54 | played | -0.006 s |

### B. Stimmen, Ablehnungen, Fehler
| Strecke | Jubel gespielt | Jubel zugleich (Spitze) | Mengenstimmen (Spitze) | alle Stimmen (Spitze) | abgelehnt (Gründe) | Skriptfehler | Audio-Schritt Mittel / p95 / Spitze (ms) |
|---|---:|---:|---:|---:|---|---:|---|
| Iron Chorus | 3 | 1 | 2 | 21 | 0/0/0/0/0 | 0 | 0.53 / 2.0 / 10.4 |
| Razorline Riot | 3 | 1 | 2 | 16 | 0/0/0/0/0 | 0 | 0.52 / 2.0 / 10.6 |
| Cathedral Circuit | 3 | 1 | 2 | 23 | 0/0/14/0/0 | 0 | 0.54 / 2.0 / 9.6 |
| Thunderforge | 3 | 1 | 2 | 15 | 0/0/0/0/0 | 0 | 0.46 / 2.0 / 10.9 |
| Frostfire Run | 3 | 1 | 3 | 18 | 0/0/8/0/0 | 0 | 0.50 / 2.0 / 12.2 |

### C. Was der Jubel dem aufgenommenen Mix gibt (derselbe Build, dieselbe Saat; ohne gegen mit)
| Strecke | Ereignis | Anstieg ohne (dB) | Anstieg mit (dB) | **Zugabe (dB)** | 3 s nach der Kante: mit / ohne (LUFS) | Bänder 500 Hz / 1 kHz / 2 kHz / 4 kHz (dB) |
|---|---|---:|---:|---:|---|---|
| Iron Chorus | Start | +5.8 | +6.7 | **+0.9** | -26.7 / -27.3 | +4.1 / +4.6 / +2.9 / +0.8 |
| Iron Chorus | letzte Runde | -2.6 | -1.8 | **+0.8** | -26.8 / -27.2 | +1.1 / +2.4 / +1.9 / +2.6 |
| Iron Chorus | Ziel | -5.9 | -3.8 | **+2.1** | -28.3 / -30.2 | +4.9 / +6.2 / +8.6 / +5.1 |
| Razorline Riot | Start | +5.9 | +6.3 | **+0.4** | -26.7 / -27.5 | +2.5 / +4.1 / +2.8 / +2.1 |
| Razorline Riot | letzte Runde | +2.5 | +2.7 | **+0.2** | -26.8 / -27.1 | +0.0 / +0.9 / +1.0 / +0.7 |
| Razorline Riot | Ziel | -0.2 | +0.9 | **+1.1** | -28.6 / -29.8 | +1.2 / +3.6 / +7.1 / +3.6 |
| Cathedral Circuit | Start | +5.5 | +5.8 | **+0.3** | -27.6 / -27.8 | +1.8 / +6.3 / +4.3 / +1.6 |
| Cathedral Circuit | letzte Runde | +2.0 | +2.3 | **+0.3** | -27.0 / -27.3 | +0.4 / +1.2 / +1.0 / +0.3 |
| Cathedral Circuit | Ziel | -2.2 | -1.3 | **+0.9** | -29.6 / -30.6 | +1.8 / +2.8 / +6.4 / +7.1 |
| Thunderforge | Start | +5.9 | +6.4 | **+0.5** | -27.7 / -28.0 | +2.2 / +6.2 / +4.3 / +1.9 |
| Thunderforge | letzte Runde | +0.8 | +1.3 | **+0.5** | -26.9 / -27.3 | +1.4 / +3.4 / +5.1 / +3.4 |
| Thunderforge | Ziel | -2.1 | -1.1 | **+1.0** | -29.3 / -30.3 | +2.1 / +2.8 / +6.1 / +7.2 |
| Frostfire Run | Start | +5.8 | +6.1 | **+0.3** | -27.3 / -27.8 | +2.1 / +5.4 / +3.5 / +1.3 |
| Frostfire Run | letzte Runde | +0.2 | +0.7 | **+0.5** | -26.8 / -27.3 | +1.7 / +4.1 / +5.0 / +3.3 |
| Frostfire Run | Ziel | -3.0 | -1.6 | **+1.4** | -29.1 / -30.5 | +2.3 / +3.6 / +4.8 / +5.1 |

**Was die Läufe belegen**

* **Eine Kante, eine Antwort.** Alle 15 Kanten (5 Strecken × Start, letzte Runde, Ziel) haben genau eine Zeile `AUDIO_CROWD`, alle `played`, im selben Bild wie die Zeile `RR_EV` des Spiels (−9 bis −4 ms); kein Duplikat, keine verlorene Kante (§A). Das Spiel setzt die Kante, der Ton liest sie.
* **Die Zonen der Regel R15 stimmen**: der Start im `pit`, die letzte Runde und das Ziel in der **ersten Kunstzone** der Strecke (`arena`, `arena`, `nave`, `start`, `start`).
* **Stimmen.** Nie mehr als **ein Jubel zugleich**; höchstens zwei Mengenstimmen (eine Schleife und ein Jubel); in Frostfire einmal drei, **eine Sekunde lang**: die Zone `pit` hat dort für eine Sekunde zwei Mengenschleifen (die Schicht und der Emitter `valhalla_hall`, `crowd_loops`), das ist die Blende des Zonenwechsels und nicht der Jubel. Alle Stimmen höchstens 23 von 33 (Spitze `voices.peak` des Laufs: Motoren, Reifen, Wetter, Menge). **Kein Jubel wurde je abgelehnt** (`denied_top` nennt keinen Jubel). Die Ablehnungen, die es gibt, sind alt und nicht vom Jubel: Cathedral `same_sound:mw_crowd_distant` 14 (die bekannte Wartezeit des Emitters auf die eine Stimme, S4-24/S4-25), Frostfire `same_sound:mw_furnace_steam` 8.
* **Ein Mengen-Klang je Zone, wo die Zone eine hat** (R8 in der Engine): Iron Chorus und Razorline Riot haben in **jeder** Sekunde jeder Zone höchstens eine Mengenschleife.
* **Der Jubel ist zu hören und nicht vorn.** Gegen den Lauf ohne die Antwort liegt der Mix drei Sekunden nach der Kante um **0,3 bis 0,9 dB** (Start), **0,2 bis 0,8 dB** (letzte Runde) und **0,9 bis 2,1 dB** (Ziel) höher, am meisten in Iron Chorus (Ziel +2,1) und in Frostfire (+1,4); in den Bändern von 1 bis 4 kHz, in denen die Stimmen der Menge sitzen, bis **+8,6 dB** (Iron Chorus, Ziel, 2 kHz). Das ist die Rechnung der Decke (R14: 4,5 dB unter dem Motor): der Jubel ergänzt, er überdeckt nichts. Der Start ist am wenigsten zu spüren: die Motoren heben den Mix dort schon ohne Jubel um 5,5 bis 5,9 dB; ob das genug ist, entscheidet das Ohr.
* **Kosten.** Der ganze Audioschritt (`update_ms`, session.lua) liegt im Mittel bei **0,46 bis 0,54 ms mit** und 0,50 bis 0,65 ms ohne die Antwort (p95 2,0 ms in beiden): kein messbarer Aufwand, der Unterschied ist das Rauschen der fremden Last. `crowd.step` allein: 0,046 µs je Aufruf (LuaJIT, 2 Mio. Aufrufe, Mikromessung). Bildzeit und GPU: `NOT MEASURED`.
* **Neustart mitten im Jubel** und **Co-op / Riff-Rewind-Wiedergabe in der Engine**: `NOT TESTED` (die Lua-Suite lässt das echte Modul neu starten und simuliert Co-op mit zwei Menschen und die Wiedergabe mit `rewind_playback`).
* **Das Ziel eines Rennens und die Ergebnisseite.** Der Jubel des Ziels dauert bis 4 s; das Spiel pausiert die Bank `race`, sobald das Feld klassifiziert ist (`results_flow.lua`, `results_final`). In den fünf Läufen lagen zwischen dem Ziel des Menschen und dem Ende des Rennens (`phase finished`) **12 bis 35 s** (Frostfire 12,2 s, Thunderforge 16,8, Razorline 21,2, Iron Chorus 33,0, Cathedral 34,9): der Jubel wird dort nie abgeschnitten. Wie lange das Feld nach einem Menschen im Rennen bleibt, hängt von der Platzierung ab: fährt der Mensch als Letzter über die Linie, kann die Klassifizierung weniger als 4 s später folgen und der Jubel endet mit der Pause der Bank: `NOT MEASURED`.


### 18.6 Hören (nicht gehört, nicht freigegeben)

Der Hörsatz liegt außerhalb des Repositorys: `~/dev/github/game-audio-forge/output/riff-racers-s4/listening/crowd-1/` (`crowd_listen.py`: je Strecke Start, letzte Runde, Ziel, **ohne** und **mit** der Antwort, aus 2,5 s vor bis 8 s nach der Kante, ein gemeinsamer Pegel für alle Dateien). Was zu hören ist, nicht zu messen: ob der Jubel zur Strecke passt (die Kathedrale klein, die Arena groß), ob Start, letzte Runde und Ziel unterscheidbar bleiben (die zwei Varianten wechseln ab, der Schnitt der letzten Runde ist der leiseste: Spreizung 2,8 dB), ob die Anhebung der Schleife in Razorline und Frostfire zu viel ist, und ob der Jubel auf dem Ziel einer Siegerrunde mit der Ergebnisseite (die Pause der Rennbank) nicht abbricht. **Ein Drehknopf:** `SWELL_STEP_DB` in `world_mix.py` (die Pegel folgen aus `world_mix.py crowd`; die Profile danach neu schreiben und `presentation_assets.build()`); ein Pegel je Welt ist eine Zahl im Profil.

### 18.7 Tests (VERIFIED)

| Prüfung | Befehl | Ergebnis |
|---|---|---|
| Lua-Suite `tests/audio_crowd.lua` (LuaJIT und Lua 5.4) | `python3 tools/validation/run_lua.py tests/audio_crowd.lua` | **PASS**: Kanten, Regeln, Pegel gegen die Registry, Differenz gegen `cheer.lua`/`crowd.lua` auf 12 Rennen, Ereignissimulation, Neustart, Schalter; die Ausgabe nennt die Simulationszahlen von §18.5 |
| Mutationen des Moduls | 22 Änderungen von `crowd.lua`/`ambience.lua` (Kante je Bild, Off-by-one, ohne Abklingzeit, ohne Obergrenze, ohne Priorität, ohne Abstand, falscher Klang …), Lauf der Suite je Änderung (Arbeitsskript, nicht im Repository) | **22 von 22 fallen auf** (am Anfang waren 3 Überlebende: Obergrenze und gleiche Priorität waren im Ablauf nicht erreichbar, jetzt direkt getestet) |
| `tests/test_audio_crowd.py` (22 Tests: Lua auf beiden Interpretern, die fünf Profile gleich der Rechnung, R14 bis R16 mit Gegenbeispielen, Profilprüfung, die Engine-Fixture) | `python -m unittest tests.test_audio_crowd` | **PASS** |
| `tests/test_world_mix.py`, `tests/test_asset_gate.py`, `tests/test_audio_gap_matrix.py` | dieselbe Art | **PASS** (der Test der Registry, der die Jubel-Klänge „unverdrahtet“ festhielt, wurde auf „nur `crowd.lua` spielt sie“ umgestellt; der Arena-Test prüft jetzt die Kathedrale als Welt ohne Anhebung) |
| Regeln R1 bis R16 für alle fünf Welten | `world_mix.py check <welt>` | **PASS** ×5 |
| Matrixprüfung | `gap_matrix.py check` | **PASS** (GM-AMB-06 COVERED, GM-AMB-05/07 BLOCKED mit Rückfall, GM-AMB-08 DEFERRED) |
| Build | `./tools/defold build` | **PASS** (5 min 19 s, mit den endgültigen Pegeln) |
| Engine, 5 Strecken, zehn Läufe | `world_mix.py capture --mode race` (§18.9) | **PASS** (§18.5) |
| Vollvalidierung | `./tools/validate` | **PASS** (2026-11-26, nach den endgültigen Änderungen: Validierung der Strecken, Lizenzen, Quell-Hashes, 505 Lua-Dateien, Weltkonfiguration und Spielablauf; Lua-Suite 141 Module; 1041 Python-Tests in 99 Dateien OK; 625 s Wanduhr. Der erste Lauf desselben Tages fand genau einen Fehler, den Registry-Test, der die Jubel-Klänge als unverdrahtet festhielt, siehe oben) |
| Freeze-Beweis | die drei Befehle aus `00-scope-and-safety.md` §5 (Ausdruck um die neuen Dateien erweitert) | nur die bekannten Ausnahmen außerhalb der S4-Pfade (S4-E1 bis S4-E6, A-13); Gameplay-Zeile: `game.project` und `game/core/rewind/audio.lua` (S4-E4), nichts Neues |

### 18.8 Risiken, Nicht-Gemessenes, Freigaben

* **Nicht gehört.** Jede Aussage über Klang ist Zahl. Der Pegel folgt einer Rechnung (Decke, Boden, Stärke aus Sprint 3), deren einzige Stellgröße ein Ohr braucht (`SWELL_STEP_DB`, 1 dB je Rang); ob die Strecken richtig weit auseinanderliegen (das Ziel im Mittel der Varianten: Iron Chorus −34,2, Razorline −34,6, Frostfire −35,5, Thunderforge −36,2, Kathedrale −36,7 LUFS), ob der Jubel am Start genug Wirkung hat (+0,3 bis +0,9 dB) und ob die Anhebung der Schleife in Razorline und Frostfire (+3,2 und +2,4 dB) zu viel ist, entscheidet das Hören des Hörsatzes (§18.6).
* **Die drei Kantenbedingungen sind kopiert, nicht geteilt.** Der Ton liest `go_serial`, `laps` und `finished` mit den Bedingungen von `cheer.lua`; ändert Sprint 3 eine davon, fällt `tests/audio_crowd.lua` §3 (Bild-für-Bild-Vergleich mit den echten Modulen) auf. Ein lesender Haken in `cheer.lua` (H-1) würde die Kopie ersparen; er liegt in Sprint-3-Besitz und ist nicht nötig, darum nicht angefragt als Bedingung.
* **Die Kopplung an die Zugänglichkeits-Optionen** ist ungleich: die Anhebung der Schleife folgt dem Schwall und damit REDUCED STAGE FLASHES und REDUCED MOTION (auf 40 %), der Jubel-Einzelklang nicht. Ob ein Ton-Reiz an eine **visuelle** Option gebunden sein soll, ist deine Entscheidung (S4-35: eigene Audio-Option); nichts daran geändert (`sprint3-audio-handoff.md` §6 H-3).
* **Der Jubel gehört nicht ins Rennen, solange die Bank pausiert** (Ergebnisseite): siehe §18.5 letzter Punkt.
* **Die Herkunftskette der drei Aufnahmen** (L36, REVIEW) ist unverändert: sie sind seit S4-09 mit deiner Zustimmung im Spiel; dieses Paket macht sie hörbar, es fügt keine Quelle hinzu.
* **Überholen, Donner, Flammentürme, Meisterschaft:** nicht abgebildet (§18.3 F-5, `sprint3-audio-handoff.md` §5 und §6): ein Einzelklang für das Überholen oder den Donner braucht ein Ereignis oder eine Zeitmarke aus Sprint 3 (H-1, H-2), der Pyro-Schlag wartet auf dein Hören (§12).
* **Co-op:** der Abstand zum Hörer (Kart 1) und die Zusammenlegung der Jubel (20 s) sind nur in der Lua-Suite belegt; die zweite Kamera hört denselben Mix.
* **Freigaben:** keine nötig. `game.project`, App-Manifeste, Sprint-1/2/3-Dateien und Gameplay-Code sind unberührt (Freeze-Beweis: nur die bekannten Ausnahmen S4-E1 bis S4-E6 und A-13 außerhalb der Audio-Pfade; kein neuer Eintrag). Es entsteht kein Klang und keine Komponente.

### 18.9 Befehle und Rollback

```bash
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py crowd            # die Rechnung der Pegel
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py check <welt>     # R1 bis R16
.cache/ui-qa/bin/python tools/validation/run_lua.py tests/audio_crowd.lua
.cache/ui-qa/bin/python -m unittest tests.test_audio_crowd tests.test_world_mix
./tools/defold build
for t in iron_chorus razorline_riot cathedral_of_ash machine_reign frostfire_run; do
  .cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py capture --track $t --mode race --out build/s427/after_${t}_race
  .cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py capture --track $t --mode race --set racing.audio_crowd=0 --out build/s427/before_${t}_race
done
.cache/ui-qa/bin/python tools/audio_pipeline/crowd_evidence.py fixture --track iron_chorus=build/s427/after_iron_chorus_race:build/s427/before_iron_chorus_race ... --out tests/fixtures/crowd_engine_1_14_1.json
.cache/ui-qa/bin/python tools/audio_pipeline/crowd_listen.py --track iron_chorus=<nachher>:<vorher> ... --out ~/dev/github/game-audio-forge/output/riff-racers-s4/listening/crowd-1
```

Die Aufnahmen brauchen einen **entsperrten** Bildschirm (`capture` verweigert sonst mit `BLOCKED`; der Bildschirm sperrte sich in dieser Sitzung etwa alle zehn bis zwölf Minuten, die Läufe warteten jeweils auf die Entsperrung). **Rollback:** den Commit zurücknehmen. Nur die Daten: `git checkout <Basis> -- game/content/audio/worlds/ docs/engineering/audio-sprint-4/world-mix/cathedral_of_ash.planned.json` (ohne `crowd_events` baut `crowd.new` kein Modul, ohne `crowd_reaction` hebt `ambience.lua` nichts: der Code greift nur mit den Schlüsseln); den Code: `git checkout <Basis> -- game/core/audio/session.lua game/core/audio/ambience.lua` und `game/core/audio/crowd.lua` löschen (dann muss `tests/test_asset_gate.py` auf den Stand vor S4-27 zurück). Der Hörsatz in `listening/crowd-1/` liegt außerhalb des Repositorys und kann gelöscht werden.
