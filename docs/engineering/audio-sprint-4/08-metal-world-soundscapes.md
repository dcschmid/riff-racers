# Sprint 4 (Audio) — Metal World 1: Soundlandschaften (`08-metal-world-soundscapes.md`)

Stand: 2026-11-25, Branch `feat/sprint4-audio-forge`, Basis `HEAD` `202727e` (S4-21 samt Nachträgen, A-17/A-18). Dieses Dokument trägt **S4-23 (Razorline Riot)**. **S4-22 (Iron Chorus: Arena und Konzertpublikum) ist nicht begonnen**;
sein Abschnitt kommt hierher, wenn du es freigibst. Berührt werden das Welt-Profil `game/content/audio/worlds/razorline_riot.{json,lua}`, `game/core/audio/ambience.lua` (ein **gemeinsames** Modul: die Stimmen der Emitter, siehe §4.3),
`game/core/audio/session.lua` (nur Entwicklerzeilen und ein Entwicklerschalter), ein neues Werkzeug, Tests und Doku. **Keine** Gameplay-Datei, **kein** `game.project`, keine Strecken-, Kollisions-, Drift- oder Pit-Logik, kein neues Asset.

Kennzeichnung: **VERIFIED** = gemessen oder an Dateien/Code belegt; `NOT MEASURED` / `NOT TESTED` nach den gemeinsamen Regeln. **Gehört ist nichts** (auch nicht von mir): jedes „klingt“ unten ist eine Rechnung oder eine Zahl, kein Hörurteil.

## 1. Kurzfassung

1. **Befund:** Razorline Riot hatte keine eigene Soundfarbe, nur einen lauteren Iron Chorus. Sechs der neun Klänge des Profils sind **dieselben Dateien** wie die von Iron Chorus (Menge, Tunnel, Hum, Maschine, Klonk, ferne Menge); die eigene Bettschicht `ambient_scrapyard` lag 10 bis 14 dB unter der Menge, und weil sich die globale und die Zonen-Schicht **addieren** (Soll 1,42 in der Arena), war das Bett der Arena **2,6 dB** und das des Finales **2,0 dB lauter als das lauteste Bett von Iron Chorus** (Modell; in der Engine 3,3 und 1,7 dB). In Knife Alley war ein Zufallsakzent (`spark_zap`) derselbe Klang wie die **Ankündigung der Riot-Pyro** (ein falsches Warnsignal).
2. **Änderung** (nur Daten und eine Zuteilung): Menge je Zone statt global (Arena und Finale unter Iron Chorus), das eigene Bett hörbar (+3,5 dB), Wind auf der Brücke, **Feuer an den 30 Brennerpylonen** und **Kettenrasseln an den drei Ketten im Core Pit** (Emitter an vorhandenen Landmarken, keine neuen Objekte), der falsche Akzent in Knife Alley entfällt. Dazu behebt `ambience.lua` einen Fehler der Stimmenzuteilung der Emitter (69 und 68 abgewiesene Starts in 130 s auf 0 und 1; Iron Chorus 33 auf 0).
3. **Gemessen** (echte Engine 1.14.1, OpenAL-Soft-`wave`-Aufnahme, nur das Bett hörbar): das Modell trifft die Engine auf **−1,8 bis +1,0 dB** in allen Zonen, in denen die Runde länger als drei Sekunden bleibt (Iron Chorus: −0,6 bis +0,3 dB). Die Beete von Razorline liegen nachher in **jeder** Zone unter dem lautesten von Iron Chorus (Arena −36,1 gegen −35,5 LUFS; vorher −32,2).
4. **Spitzen und Spam:** kein Übersteuern in zehn Aufnahmen (Spitze der ganzen Mischung −5,9 dBFS in der Runde, −7,8 im Feld; das Bett allein −24,4); im dichten Feld (zwölf KI-Karts, 130 s) 1014 Kontakt-Ereignisse, **0 unmögliche**, davon nur 24 über der leichten Klasse, und die Audiolage macht daraus **einen** Schlag der Rivalen; Drift 11 Drifts, 8 Stimmenstarts.
5. **Offen / nicht belegt:** **nicht gehört** (Hörproben liegen bereit, §8); der Spieler berührte im Feld-Lauf nichts (seine Kontakte und Drifts sind in S4-17/S4-19 auf dieser Strecke bewiesen); die drei anderen Metal-Welten mit dem geänderten Emitter-Code `NOT MEASURED` in der Engine (die Lua-Suiten laufen); die Pyro-Schlag-Klang bleibt ein Dampfzischen (§3 F-7).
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
| F-7 | **Der Schlag der Riot-Pyro ist ein Dampfzischen** (`CUES.flame.strike` = `steam_vent`): im Bestand gibt es **keinen** Feuer-Einzelklang (`mw_fire_crackle` ist eine Schleife). Nicht geändert (kein neues Asset ohne Hörfreigabe, Erzeugung erst nach A-10). | `sounds.json` |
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
* **Der Schlag der Pyro bleibt ein Dampfzischen** (F-7). Ein Feuer-Einzelklang bräuchte ein neues Asset: erst freie Pakete, die Erzeugung erst nach A-10.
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
