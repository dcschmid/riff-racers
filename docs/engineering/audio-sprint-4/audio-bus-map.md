# Sprint 4 (Audio) — S4-33: Soundgruppen, Routing und Pegelhierarchie (`audio-bus-map.md`)

Stand: 2026-11-27, Branch `feat/sprint4-audio-forge`, Basis `HEAD` `f81716b1` (S4-32 samt UI-Dateien). Paket S4-33 (Teilbereich G, Mix und Barrierefreiheit). Berührt: die Registry (`sounds.json`: ein Feld `bus` je Klang), der Generator
(`content.py`: die Gruppe folgt dem Bus), `service.lua` (fünf Stellen, §5), `session.lua` (ein Entwicklerschalter), eine Entwickler-Probe der Gruppen in der echten Engine (`game/main/group_probe.lua`), Werkzeuge, Tests, Doku;
**keine** Datei der Oberfläche (Sprint 2), **kein** Rennen-, Rewind- oder Meisterschaftscode, **kein** `game.project`.

Kennzeichnung: **VERIFIED** = gemessen oder an Dateien/Code belegt (Test oder Lauf genannt); `NOT TESTED` / `NOT MEASURED` nach den gemeinsamen Regeln. **Gehört ist nichts**; jede Zahl unten ist eine Zahl, kein Hörurteil.

## 1. Kurzfassung

**Status: PASS.**

1. **Befund:** das Spiel mischt in **fünf** nativen Gruppen (`master`, `music`, `sfx`, `ambience`, `ui`); die Engine kennt genau diese fünf (`sound.get_groups()` im Lauf: `ambience`, `master`, `music`, `sfx`, `ui`). Die neun Kategorien des Auftrags (Master, Music, Engines, Tires, Collision, Crowd, Environment, Pit, UI)
   gab es **nirgends als Daten**: jeder der 98 Klänge der Registry hatte nur `category` (`sfx`, `ambience`, `ui`, `music`), und das ist zugleich das Stimmenbudget **und** die Mischgruppe. Ob ein Klang zu den Motoren, den Reifen oder dem Publikum gehört, stand nur in seinem Namen.
2. **Entscheidung:** **keine neue native Gruppe** (§3: Defold-Gruppen sind flach, kein Verbraucher braucht einen eigenen Pegel, jede weitere Gruppe wäre ein zweiter Zustand, der neben den fünf Reglern stimmen muss). Stattdessen bekommt jeder Klang einen **Bus**
   in der Registry (`bus`, zehn Busse und `master`), und der Bus bestimmt die Gruppe; eine Tabelle (`tools/audio_pipeline/buses.py`) ist die einzige Quelle. Die **Busse sind Namen für Familien im Mix**, keine Regler und keine Laufzeit-Zustände.
3. **Gefunden und behoben** (§5): **R-01** die vier Jubel-Einzelklänge (`crowd_start_swell`, `crowd_last_lap_swell`, `crowd_finish_swell`, `crowd_podium_cheer`) klangen in der Gruppe `sfx`, obwohl der Regler AMBIENCE „Crowd and environment“ verspricht: mit Ambience 0
   war das Publikum nicht still. Sie klingen jetzt in `ambience` (ihr Stimmenbudget bleibt `sfx`); **R-02** meine S4-32-Stummregel stummte den Jubel am Podium nach dem **UI**-Regler, obwohl er in `ambience` klingt; **R-03** `apply_group("master")` hätte bei fehlendem Fensterfokus die Hauptgruppe entstummt;
   **R-04** `set_category_volume` ließ NaN durch die Begrenzung (LuaJIT: `math.min(1, NaN)` ist NaN) und reichte es der Engine; der Regler schickt nie eins (`schema.clean`), ein verirrter Aufruf hätte es getan.
4. **Gemessen** (§7, echte Engine 1.14.1, OpenAL-`wave`-Aufnahme): in **allen vier** Gruppen ist eine halbe Gruppe **−6,02 dB**, eine Viertelgruppe **−12,04 dB**, eine Gruppe auf 0 **still**, der Master multipliziert (−6,02 dB, mit der halben Gruppe −12,04 dB), 400 Reglerwechsel in einem Bild enden
   genau auf dem Pegel der Referenz (Abweichung höchstens 0,00 dB), das Zurücksetzen bringt den ersten Pegel zurück, ein Fenster ohne Fokus ist still und stellt sich wieder her, und die Jubel-Einzelklänge folgen **dem Ambience-Regler** (nicht SFX, nicht UI). Der Stresstest des echten Dienstes gegen ein unabhängiges Modell: **3 117 188 Prüfungen** in 200 000 zufälligen Schritten.
5. **Pegelhierarchie** (§6): im Rennen gemessen (§6.3); der Soundtrack liegt bei −23,2 LUFS, der lauteste Effekt-Bus bei −32,5 LUFS.
6. **Offen:** nichts gehört; die Pegel sind unverändert (dieses Paket stellt keinen Pegel um, §6.4); die Hörprobe des Inhabers (vor allem: Publikums-Jubel am Ambience-Regler); die Pegel von Boxenstopp und Menü im Rennen (nicht im Lauf).

## 2. Ausgangslage (VERIFIED, Dateien und Engine)

| Gruppe | `.sound`-Komponenten (gezählt, alle `*.sound` des Projekts) | wer setzt den Pegel | Regler |
|---|---:|---|---|
| `master` | – (native Hauptgruppe) | `service.set_category_volume("master")`; 0 bei fehlendem Fensterfokus, wenn `audio.mute_unfocused` (`service.focus_gain`, `preferences/runtime.lua`) | MASTER |
| `music` | 35 | `set_category_volume("music")`, **sofort** an die Engine | MUSIC |
| `sfx` | 117 | `set_category_volume("sfx")`, an die Engine **erst wenn eine angehängte Bank die Gruppe trägt**; eine Bank bringt den gespeicherten Wert beim Anhängen mit | SFX |
| `ambience` | 51 | wie `sfx` | AMBIENCE |
| `ui` | 8 | `set_category_volume("ui")`, sofort | UI |

* **Kette:** Defold mischt `Master × Gruppe × Stimme` linear (`sound.use_linear_gain = 1`, `game.project`, gesperrt); die Stimme ist `Registry-Gain × Streuung × Aufrufpegel` (`service.play`), danach die Dynamik der Module (Motor: Gas und Tempo, Reifen: Rauch, Ambience: Zonenüberblendung, Musik: `music_player.lua`).
* **Gruppen sind flach:** `sound.get_groups()` liefert in der Engine `ambience`, `master`, `music`, `sfx`, `ui`; Untergruppen gibt es nicht, und die Gruppe einer Komponente steht in ihrer `.sound`-Datei (`group:`), erzeugt aus der Registry (`content.py`).
* **Die Beschreibung der Regler** (`game/core/preferences/schema.lua`, Sprint 2, nur gelesen): SFX „Adjusts engines, drift, collisions and race cues“, AMBIENCE „Adjusts track atmosphere and crowd sounds“, UI „menu navigation, confirmation and interface cues“, MUSIC „the soundtrack“, MASTER „Everything“. Das ist der Vertrag, an dem das Routing gemessen wird.

## 3. Die Kategorien des Auftrags gegen die Gruppen, und die Bedarfsprüfung

| Kategorie des Auftrags | Bus | native Gruppe | Regler der Einstellungen | eigene native Gruppe |
|---|---|---|---|---|
| Master | `master` | `master` | MASTER | ja, die Hauptgruppe |
| Music | `music` | `music` | MUSIC | ja |
| Engines | `engines` | `sfx` | SFX | nein |
| Tires | `tires` | `sfx` | SFX | nein |
| Collision | `collision` | `sfx` | SFX | nein |
| Crowd | `crowd` | `ambience` | AMBIENCE | nein |
| Environment | `environment` | `ambience` | AMBIENCE | nein |
| Pit | `pit` | `sfx` | SFX | nein |
| UI | `ui` | `ui` | UI | ja |
| (Bestand, nicht im Auftrag) Kart-Effekte | `kart` | `sfx` | SFX | nein |
| (Bestand, nicht im Auftrag) Rennsignale | `cues` | `sfx` | SFX | nein |

**Bedarfsprüfung** (Schritt 2 des Auftrags: „nur tatsächlich nötige Gruppen“). Ergebnis: **keine neue native Gruppe ist nötig.**

| Frage | Befund |
|---|---|
| Hat die Kategorie einen eigenen Regler? | Nein, nur Master, Music, SFX, Ambience, UI (`schema.lua`); neue Regler sind Sprint 2 / S4-35. |
| Braucht ein Modul einen eigenen Gruppenpegel? | Nein. Absenkungen laufen über Stimmen (`music_player.lua`: Duck, Duell-Mix, Energie; `engine.lua`: Gas, Abstand), nicht über Gruppen; S4-30 und S4-34 nutzen `handle.gain`. Gruppen sind der Ort der **Nutzereinstellung**, Stimmen der Ort der **Dynamik**. |
| Was kostet eine sechste Gruppe? | Defold kennt keine Hierarchie: ein Bus `engines` als eigene Gruppe wäre **parallel** zu `sfx`; der Lua-Code müsste ihren Pegel bei jedem Reglerwechsel, jedem Anhängen einer Bank und jedem Fokuswechsel auf `sfx × Trimm` halten, und die Vorschau des SFX-Reglers (`#cue`) hörte ihn nicht. Jeder weitere Zustand ist ein Zustand mehr im Stresstest (§7.2) und eine Stelle, an der zwei Werte auseinanderlaufen können. Dazu änderten sich die `.sound`-Dateien der betroffenen Klänge (bis zu 117 für `sfx`). |
| Gibt es eine harte Grenze? | **NOT MEASURED:** die Engine hat in diesem Lauf fünf Gruppen; eine Höchstzahl habe ich nicht erzeugt und nicht gelesen. Die Entscheidung hängt nicht daran. |
| Was bleibt, wenn S4-35 pro Bus einen Regler will? | Das ist **eine Zeile in der Tabelle** `buses.py` (`BUSES[bus][0]`) und ein Lauf von `./tools/audio generate`: der Bus der Registry ist schon da, die Gruppe folgt. Ob ein solcher Regler sinnvoll ist, entscheidet S4-35 mit dem Inhaber; die Mischer-Seite ist vorbereitet, nicht ausgeführt. |

## 4. Das Routing: jeder Klang hat einen Bus, der Bus eine Gruppe (`audio-bus-map.csv`, 134 Zeilen)

`audio-bus-map.csv` (erzeugt von `tools/audio_pipeline/bus_map.py write`, geprüft von `bus_map.py check` und `tests/test_audio_buses.py`) hat **eine Zeile je Laufzeit-Klang**: die 98 Klänge der Registry, die 33 Musik-Cues, die 3 Komponenten außerhalb der Banken (`pulse.sound`, `cue.sound`, `music.sound`).
Jede Zeile nennt Bus, Gruppe, Regler, Bank, Schleife, Priorität, Stimmen, Registry-Gain, die Datei, ihren Effektivwert (RMS) und ihre Spitze (aus `assets/audio/processed/manifest.json`, immer aktuell), den **statischen Pegel** (RMS + 20 log10(Gain)) und die Zahl und Gruppen ihrer Komponenten.
Geprüft wird: jeder Klang hat einen bekannten Bus; die `.sound`-Komponenten **aller** Varianten nennen die Gruppe des Busses; `sounds.lua` trägt Bus und Gruppe; **jede `.sound`-Komponente des Projekts (211) gehört zu einer Zeile**, und **jede Ogg-Datei unter `assets/audio/processed` (137) wird von einer Komponente gespielt** oder ist eine der acht benannten Waisen (§5 R-06).

| Bus | Mischgruppe | Regler | Klänge | davon Schleifen | `.sound`-Komponenten | Pegel statisch (dB) | Priorität |
|---|---|---|---:|---:|---:|---|---|
| `master` | `master` (native Hauptgruppe) | MASTER | 0 | – | – | – | – |
| `music` | `music` | MUSIC | 35 | 15 | 35 | – | – |
| `engines` | `sfx` | SFX | 3 | 3 | 10 | −39,5 bis −24,8 | 30 bis 100 |
| `tires` | `sfx` | SFX | 16 | 9 | 34 | −51,9 bis −27,1 | 48 bis 70 |
| `collision` | `sfx` | SFX | 9 | 1 | 32 | −38,5 bis −30,8 | 45 bis 65 |
| `kart` | `sfx` | SFX | 6 | 2 | 11 | −42,8 bis −29,3 | 65 bis 80 |
| `pit` | `sfx` | SFX | 5 | 0 | 13 | −37,3 bis −27,6 | 70 |
| `cues` | `sfx` | SFX | 13 | 0 | 17 | −31,7 bis −27,0 | 65 bis 95 |
| `crowd` | `ambience` | AMBIENCE | 8 | 4 | 12 | −41,5 bis −27,8 | 10 bis 60 |
| `environment` | `ambience` | AMBIENCE | 31 | 20 | 39 | −50,4 bis −22,5 | 10 bis 70 |
| `ui` | `ui` | UI | 8 | 0 | 8 | −35,8 bis −29,3 | 90 |

*Statischer Pegel* = RMS der Datei (dBFS) + Registry-Gain, **vor** den dynamischen Gains der Module und vor allen Gruppen: er ordnet Klänge **innerhalb** einer Familie, nicht die Familien untereinander (ein Motor mit Gas 1 ist 6 bis 10 dB lauter als sein statischer Pegel, ein Ambience-Bett ist von der Zone abhängig). Die Familien untereinander misst §6.

Die Busse und ihre Klänge:

* `engines` (3): `engine_low`, `engine_high`, `engine_opponent`
* `tires` (16): `drift_start`, `drift_release`, `drift_charge_1`, `drift_charge_2`, `drift_charge_3`, `drift_loop`, `surface_road`, `surface_metal`, `surface_offroad`, `wx_tire_wet`, `wx_snow_swish`, `wx_splash`, `tyre_skid`, `disc_sizzle`, `tyre_lockup`, `surface_kerb`
* `collision` (9): `scrape`, `landing_light`, `collision_light`, `landing_medium`, `collision_medium`, `landing_heavy`, `collision_heavy`, `wall_stone_hit`, `wall_ice_hit`
* `kart` (6): `drift_boost`, `boost_start`, `boost_end`, `boost_loop`, `jump`, `airtime`
* `pit` (5): `pit_wrench`, `pit_mount`, `pit_wheel_off`, `pit_wheel_laydown`, `pit_wheel_fit`
* `cues` (12): `countdown`, `go`, `new_lap`, `final_lap`, `finish`, `groove_ready`, `groove_full`, `amplify_start`, `amplify_end`, `solo_entry`, `solo_success`, `shortcut_discovery`
* `crowd` (8): `crowd_distant`, `crowd_stage`, `mw_crowd_distant`, `mw_crowd_stage`, `crowd_start_swell`, `crowd_last_lap_swell`, `crowd_finish_swell`, `crowd_podium_cheer`
* `environment` (31): `furnace_steam`, `tunnel_rumble`, `machinery`, `steam_vent`, `metal_clank`, `mw_industrial_hum`, `mw_furnace_steam`, `mw_tunnel_rumble`, `mw_machinery`, `mw_steam_vent`, `mw_metal_clank`, `mw_wind_gust`, `mw_wind_high`, `mw_fire_crackle`, `mw_chain_rattle`, `mw_machinery_hard`, `mw_cavern_drone`, `mw_spark_zap`, `mw_press_thud`, `mw_structure_creak`, `mw_bell_toll`, `wx_rain_light`, `wx_rain_heavy`, `ambient_arena`, `ambient_scrapyard`, `ambient_cathedral`, `ambient_forge`, `ambient_frostfire`, `press_thud`, `structure_creak`, `spark_zap`
* `ui` (8): `navigate`, `confirm`, `back`, `disabled`, `screen_transition`, `challenge_complete`, `reward_unlock`, `personal_best`
* `music`: die 33 Musik-Cues (`music.json`, Gruppe `music`), `pulse.sound`, `music.sound`; `cues` trägt außerdem `cue.sound` (Vorschau des SFX-Reglers).

## 5. Befunde

| Nr. | Befund | Belege | Was geändert wurde |
|---|---|---|---|
| R-01 | **Die Jubel-Einzelklänge klangen in `sfx`, nicht in `ambience`.** Die vier Klänge (S4-09 registriert, S4-27 und S4-31 lösen sie aus) lagen in der Kategorie `sfx` (ihr Budget, `content.py` prüft das für die Profil-Ereignisse); der Regler AMBIENCE verspricht „crowd sounds“. Mit Ambience 0 und SFX 1 war das Publikum bei Start, letzter Runde, Ziel und Podium **nicht still**, mit SFX 0 fehlte nur der Jubel, das Bett blieb | `sounds.json` (vorher), `schema.lua` | `bus: crowd` für alle acht Publikums-Klänge; die Gruppe folgt dem Bus: die vier Einzelklänge sind in `ambience` gemischt, ihr **Stimmenbudget bleibt `sfx`** (20, Spitze im Rennen 14: S4-15; ein Einzelklang braucht dort einen Platz, nicht in den elf der Ambience). Acht `.sound`-Komponenten ändern die Gruppe, sonst nichts |
| R-02 | **Meine Stummregel aus S4-32 stummte `crowd_podium_cheer` nach dem UI-Regler.** `play_ui` fragte `volumes.ui`; der Jubel am Podium geht durch `play_ui`, klingt aber (seit R-01) in `ambience` | `service.lua` (S4-32) | die Stummregel fragt die **Gruppe des Klangs** (`def.group or def.category`); Test: UI 0 stummt den Klick, nicht den Jubel; Ambience 0 stummt den Jubel, nicht den Klick |
| R-03 | **`apply_group("master")` ignorierte das Fokus-Tor** und hätte die Hauptgruppe eines Fensters ohne Fokus entstummt. Im Spiel ruft niemand es für `master` auf (die Vorschau für Master ist der Klick), der Stresstest fand die Lücke | `service.lua` | eine Zeile: `category=="master" and not M.focused and 0 or M.volumes[category]` |
| R-04 | **NaN passierte die Begrenzung** (LuaJIT: `math.max(0, math.min(1, 0/0))` ist `nan`) und wäre als Gruppenpegel zur Engine gegangen. `schema.clean` (Sprint 2) fängt es vor dem Dienst, ein anderer Aufrufer nicht | `service.lua`, Stresstest | `if value~=value then return end`: der gespeicherte Pegel bleibt |
| R-05 | Die Vorschau der Regler MASTER, AMBIENCE und UI ist der **Navigationsklick** (`pause_flow.lua`, Sprint 2): er geht durch die Gruppe `ui`. Mit UI 0 hört man die Vorschau von MASTER und AMBIENCE nicht. Seit R-01 gibt es für AMBIENCE einen echten Klang (die Jubel-Einzelklänge): ein kurzer Jubel wäre die ehrliche Vorschau | `pause_flow.lua` | **nichts** (Sprint-2-Datei): Vorschlag für S4-35 und den Inhaber |
| R-06 | **Acht Ogg-Dateien unter `assets/audio/processed` spielt keine Komponente**: die sieben `music/metal/<welt>/continuous.ogg` des ersten Prototyps (S4-02-Befund „orphan“, 31 MB) und `worlds/metal_world_1/factory_hum.ogg` (`mw_factory_hum` wurde in S4-25 aus der Registry genommen, eine maskierte Schicht, die Datei blieb). Sie haben **kein Routing**, weil nichts sie spielt | `bus_map.py` (`ORPHANS`) | nichts gelöscht; im Werkzeug mit Grund benannt, jede **weitere** verwaiste Datei oder Komponente lässt die Prüfung scheitern |
| R-07 | `cue.sound` (Vorschau des SFX-Reglers) liegt **bewusst** in `sfx`, `pulse.sound` (Menüpuls) in `music`: beide führen den Regler vor, dessen Gruppe sie tragen. Bus `cues` / `music`, in der Karte mit dieser Begründung | `pause_flow.lua`, `bus_map.py` (`DIRECT`) | nichts |
| R-08 | **Ein Regler auf 0 hält keine Stimme an.** Die Stimmen starten und laufen mit Gain 0 weiter (Stimmenbudget, CPU, ihre Enden); bei einem Jubel von 3 bis 4 s hört man den **Rest**, wenn der Regler mitten darin wieder aufgedreht wird (im Protokoll gemessen, §7.3). Nur `play_ui` stummt vor dem Start (S4-32) | Engine-Protokoll | dokumentiert; keine Änderung: ein Regler soll Zustände (Schleifen, Takte) nicht verlieren |

## 6. Pegelhierarchie

### 6.1 Was die Hierarchie ist (VERIFIED, Code)

`Master × Gruppe × (Registry-Gain × Streuung 0,96 bis 1 × Aufrufpegel × Dynamik)`. **Gruppen** sind die Stellen, an denen der **Spieler** mischt; **Stimmen** die Stellen, an denen das **Spiel** mischt (S4-15 Rivalen, S4-30 Duell-Mix, S4-34 Prioritäten). Standard aller Regler ist 1: im Auslieferungszustand wirkt nur die Stimmen-Ebene.

### 6.2 Die Soundtrack-Seite (VERIFIED, `music_player.lua`, `10-mixing.md` §11)

`handle.gain = cue.gain × weight × mix × energy × min(duck, chase) × sting_duck`: Rennen Cue-Gain 1 (bis SOUND-01 0,8), Menü 0,65, Ergebnisse 0,65; die Dateien liegen bei −17,9 bis −18,0 LUFS (`audio-inventory.csv`), also **rund −19,9 LUFS im Rennen** (statisch, vor Energie, Duck und Duell-Mix: −2,5 dB im Duell, −3 dB im Duck). Die Musik hat **keinen** Eintrag in der Registry-Hierarchie und wird von diesem Paket nicht berührt.

### 6.3 Die Effekt-Seite, gemessen im Rennen (VERIFIED, echte Engine)

Messbedingungen: Defold 1.14.1 (Debug-Engine), Vulkan auf der Radeon 890M, 1280 × 720, Bildschirm entsperrt, Iron Chorus, zwölf KI-Fahrer aus dem Stand (der `field`-Lauf des Baseline-Werkzeugs, Seed 731, 130 s), OpenAL-`wave`-Aufnahme (die genaue Geräte-Mischung, nichts erreicht die Lautsprecher),
je ein Lauf mit allem und je einer pro Bus mit `racing.audio_solo=<Bus>` (jede andere Stimme läuft mit Gain 0, `service.lua`). Fenster: die letzten 125 s minus 3 s der Aufnahme (die Läufe enden am selben Renn-Moment). K-Gewichtung nach BS.1770, **ungegatet**.

| Bus | Gruppe | mittlere Lautheit (LUFS) | lauteste 3 s (LUFS) | lauteste 0,4 s (LUFS) | Spitze (dBFS) | Anteil an der Energie der Summe | gegen den Soundtrack (dB) |
|---|---|---:|---:|---:|---:|---:|---:|
| `music` | `music` | −23,2 | −21,8 | −20,4 | −8,2 | 78,8 % | 0 |
| `engines` | `sfx` | −32,5 | −30,7 | −29,1 | −21,5 | 9,3 % | −9,3 |
| `tires` | `sfx` | −34,9 | −27,5 | −26,0 | −18,0 | 5,3 % | −11,7 |
| `collision` | `sfx` | −63,4 | −47,2 | −38,6 | −21,6 | 0,0 % | −40,2 |
| `kart` | `sfx` | −35,8 | −30,0 | −26,0 | −15,7 | 4,3 % | −12,6 |
| `cues` | `sfx` | −45,7 | −36,2 | −27,6 | −18,9 | 0,4 % | −22,5 |
| `crowd` | `ambience` | −42,2 | −36,1 | −33,7 | −26,7 | 1,0 % | −19,0 |
| `environment` | `ambience` | −43,0 | −37,7 | −36,1 | −25,3 | 0,8 % | −19,8 |
| **alles zusammen** (ein Lauf) | | **−22,1** | −20,7 | −19,2 | −7,3 | | |

Gelesen (Zahlen aus **einem** Rennen, kein Hörurteil):

* Der **Soundtrack** liegt bei −23,2 LUFS und trägt 78,8 % der Energie der Summe; alle Effekt-Busse zusammen tragen 21,2 %. Der lauteste Effekt-Bus ist `engines` mit −32,5 LUFS (−9,3 dB gegen die Musik), der leiseste `collision` mit −63,4 LUFS (−40,2 dB).
* Reihenfolge nach **mittlerer** Lautheit: `music` (−23,2) > `engines` (−32,5) > `tires` (−34,9) > `kart` (−35,8) > `crowd` (−42,2) > `environment` (−43,0) > `cues` (−45,7) > `collision` (−63,4).
* Reihenfolge nach der **lautesten 0,4 s**: `music` (−20,4) > `kart` (−26,0) > `tires` (−26,0) > `cues` (−27,6) > `engines` (−29,1) > `crowd` (−33,7) > `environment` (−36,1) > `collision` (−38,6). Ereignis-Busse (`cues`, `collision`, `kart`, `tires`) sind im Mittel leise und in ihren Spitzen deutlich lauter: ihr Mittel sagt wenig über ihre Wirkung.
* **Reifen gegen Motor:** im Mittel liegen die Reifen 11,7 dB unter der Musik, der Motor 9,3 dB; in der lautesten 3 s liegen die Reifen bei −27,5 LUFS, der Motor bei −30,7 LUFS (**Reifen 3,2 dB lauter als der Motor**). Das ist der offene Punkt aus `06-tires-and-physics-sfx.md` §17.6 („das Quietschen bleibt auf seinem Sprint-3-Pegel“) in Zahlen; ob es so klingen soll, ist Hörsache.
* **Kollision:** in diesen 125 s ist der Bus im Mittel praktisch still (−63,4 LUFS), seine lauteste 0,4 s liegt bei −38,6 LUFS, **18,2 dB unter der lautesten 0,4 s der Musik** und 9,5 dB unter der des Motors; der Rennstart des KI-Feldes hat wenig Kontakt. Aussagen über die Wirkung eines Aufpralls braucht ein Lauf mit Kontakt (S4-19 hat die Pegel der Klassen gegeneinander abgestimmt, `contact`-Probe).
* Die **Summe** der Solo-Läufe (−22,2 LUFS) und der Lauf mit allem (−22,1 LUFS) liegen 0,1 dB auseinander: die Busse addieren sich als Energie (unkorreliert); ein Lauf mit nur einem Bus gibt anderen Stimmen keine Plätze, Rennverlauf und Stimmenvergabe sind nicht Bild für Bild gleich.
* **Wiederholungen:** bei `music` und `crowd` schloss der erste Versuch nach 601 s nicht ab (das Spielfenster erreichte das Ende des Benchmarks nicht; Ursache nicht untersucht; derselbe Hänger traf den ersten Versuch von AB-07, §7.3); beide wurden einmal wiederholt und liefen durch. Die Zahlen sind aus den abgeschlossenen Läufen.

Nicht in den Läufen (kein Ereignis im 130-s-Rennen, deshalb nur **statisch** aus §4): `pit` (−37,3 bis −27,6 dB, im Rennen ohne Boxenstopp), `ui` (−35,8 bis −29,3 dB, im Rennen kein Menü); ihre Pegel gegen die anderen Busse sind `NOT MEASURED` in diesem Paket.

### 6.4 Was dieses Paket **nicht** tut

Es **stellt keinen Pegel um.** Die Hierarchie ist gemessen und dokumentiert; ob die Reifen (S4-17: „das Quietschen bleibt auf seinem Sprint-3-Pegel“, `06-tires-and-physics-sfx.md` §17.6), der Motor, das Publikum oder die Musik anders stehen sollen, ist eine **Hörentscheidung des Inhabers** und Sache von S4-34 (dynamische Prioritäten und Peak-Schutz), das auf diesen Zahlen aufsetzt.

## 7. Nachweise

### 7.1 Tests

| Datei | Prüft | Ergebnis |
|---|---|---|
| `tests/audio_group_stress.lua` (neu, beide Interpreter) | der **echte Dienst** mit der **echten Registry** gegen ein unabhängiges Modell der Gruppentabelle der Engine (aus dem Vertrag in §8 geschrieben, nicht aus dem Code): Standardwerte, Begrenzung, NaN, Grenzwerte, Master-Fokus-Tor, was eine Bank mitbringt, Vorschau, Stummschaltung durch `play_ui` je Gruppe, Solo-Schalter; danach **200 000 zufällige Schritte** (Regler auch mit Unsinn, Fokus, Banken anhängen und lösen, Vorschau, Zurücksetzen, Teil-Einstellungen), nach **jedem** Schritt stimmen Engine-Tabelle, gespeicherte Regler und Modell | **PASS, 3 117 188 Prüfungen**; **17 Mutanten** von `service.lua` (Gruppe der Bank, Stummregel, Master-Tor, NaN, Begrenzung, Schieben der Gruppen, Vorschau, Solo) **alle gefangen** (die erste Fassung ließ den Solo-Schalter überleben: Abschnitt ergänzt) |
| `tests/test_audio_buses.py` (neu) | beide Lua-Spuren; jeder Klang hat Bus und Gruppe; `.sound`-Komponenten, `sounds.lua` und Tabelle stimmen überein; nur die vier Jubel-Einzelklänge sind weg vom Budget gemischt; die Prüfung weist falsche Busse, falsche Gruppen, ein Jubel-**Schleife** in `sfx`, fehlende Zeilen ab; die Karte ist die erzeugte; die Zahlen je Bus; Schalter nur für Entwickler; **nur Audio-Pfade berührt**; die Engine-Fixtures (Gruppenprotokoll und Pegel je Bus); die Dokumente | siehe unten |
| `tests/ui_cue.lua`, `tests/test_ui_cue.py` (S4-32) | die Stummregel jetzt nach Gruppe (Test angepasst: eine Zeichenfolge); der Bereich der Prüfung des Umfangs endet bei den eigenen Commits | **unverändert grün** |

### 7.2 Der Stresstest der Gruppenregler in der echten Engine (VERIFIED, `game/main/group_probe.lua`, `tools/audio_pipeline/group_protocol.py`)

Messbedingungen: Defold 1.14.1 (Debug-Engine), Iron Chorus, 1280 × 720, Bildschirm entsperrt, `racing.audio_probe=fixture` mit `racing.group_probe=1` und `racing.audio_solo=none` (jede Stimme des Spiels mit Gain 0: die Aufnahme enthält **nur**, was die Probe spielt), Aufnahme des `wave`-Backends von OpenAL Soft. **39 Phasen zu 1,6 s**: die Probe stellt die fünf Regler mit
den Funktionen der Einstellungen (`service.set_category_volume`, `focus_gain`) und spielt **eine Referenz je Gruppe auf der echten Komponente** (die `.sound`-Datei bestimmt die Gruppe); Fenster der Auswertung 1,2 s ab 0,2 s nach der Marke (die Engine setzt eine Gruppenänderung nach rund 70 ms um); Spitze beider Kanäle. Nicht beteiligte Regler stehen auf 0,3 (ein Durchschlagen zwischen den Gruppen würde auffallen).

| Gruppe | Referenzklang (echte Komponente) | Pegel bei Gruppe 1 (dBFS, Spitze) | 0,5 | 0,25 | 0 | Master 0,5 | Master 0,5 · Gruppe 0,5 | Sturm (400 Reglerwechsel) endet auf 0,5 | Rücksetzen auf 1 |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|
| `sfx` | `engine_low` (Schleife, Bank `race`) | −15,9 | −6,02 | −12,04 | still (< −80) | −6,02 | −12,04 | 0,00 dB gegen 0,5 | 0,00 dB gegen 1 |
| `ambience` | `crowd_distant` (Schleife, Bank `iron_chorus`) | −23,2 | −6,03 | −12,05 | still (< −80) | −6,03 | −12,05 | 0,00 dB gegen 0,5 | −0,01 dB gegen 1 |
| `ui` | `challenge_complete` (Einmalklang, Bank `ui`) | −15,0 | −6,02 | −12,04 | still (< −80) | −6,02 | −12,04 | 0,00 dB gegen 0,5 | 0,00 dB gegen 1 |
| `music` | `#pulse` (Einmalklang, Shell) | −19,9 | −6,03 | −12,04 | still (< −80) | −6,03 | −12,04 | 0,00 dB gegen 0,5 | 0,00 dB gegen 1 |

* **Erwartung aus dem Vertrag, nicht angepasst:** halbe Gruppe −6,02 dB, Viertel −12,04 dB, 0 stumm, Master × Gruppe, Toleranz 0,3 dB. Alle 4 × 8 Prüfungen liegen darin (die größte Abweichung: 0,01 dB).
* **Der Sturm:** 400 Aufrufe von `set_category_volume` in **einem** Bild mit zufälligen Werten über alle fünf Regler, danach der Zielzustand: Pegel gleich dem der Referenz (≤ 0,3 dB). Kosten je Aufruf: 1,2 bis 2,5 µs.
* **Fokus:** `focus_gain(false)` → still (< −80 dBFS), `focus_gain(true)` → derselbe Pegel wie vorher (0,00 dB).
* **Jubel-Einzelklänge in der echten Engine:** `crowd_start_swell` mit SFX 0 und Ambience 1: **hörbar** (−15,2 dBFS); mit SFX 1 und Ambience 0: **still**; `crowd_podium_cheer` mit UI 0: **hörbar** (−16,1 dBFS), mit Ambience 0: **still**. Das ist R-01 und R-02 in der echten Engine.
* **Der Gruppenmesser der Engine** (`sound.get_rms`, `get_peak`, in 1.14.1 vorhanden; die frühere Notiz „`get_group_rms` ist nil“ meinte den falschen Namen): er misst die Gruppe **nach** ihrem Gain und **vor** dem Master (Schleifen: halbe Gruppe = Faktor 0,5000 / 0,4996, Master 0,5 ändert ihn nicht); die anderen Gruppen zeigen 0. Für Einmalklänge (UI, Musikpuls) ist der Klang beim Lesen vorbei: dort gilt die Aufnahme.
* **Engine-Tabelle gegen Regler:** nach jeder der 39 Phasen steht `sound.get_group_gain` der fünf Gruppen auf dem gespeicherten Regler (Master 0 im Fenster ohne Fokus): **0 Abweichungen**.
* **Ein stummer Klang läuft weiter** (R-08): der Jubel der vorletzten Phase (bei Ambience 0 gestartet) ist nach dem Aufdrehen im letzten Fenster zu hören (−14,8 dBFS).

### 7.3 Regression bestehender Menüs und Musik

| Lauf | Ergebnis |
|---|---|
| AB-08, Menüs und Musik (`music-menu`: Streckenwahl, Vorschau, Übergang ins Rennen, Neustart der Musik, Pause und Fortsetzen; `game/app/music_menu_probe.lua`) | **ACCEPTED** vom Baseline-Werkzeug (alle Tore: Ende mit dem Marker, Exit 0, keine Skriptfehler, Ton nicht still, Streams geroutet, Bildschirm entsperrt, GPU-Nachweis, ruhige CPU), 110 s |
| AB-07, hörbares Fixture (36 s eingespielte Drift-, Lande-, Kollisions-, Remix-, Routen- und UI-Ereignisse, Pause und Fortsetzen; `game/main/audio_probe.lua`) | **funktional bestanden** im zweiten und dritten Versuch: `AUDIO_FIXTURE_PAUSE_PASS`, `AUDIO_FIXTURE_PASS peak=16 update_ms=9,5`, Exit 0, keine Skriptfehler, Ton nicht still, Streams geroutet; das Baseline-Werkzeug hat beide nur wegen **seines GPU-Nachweises** (`gpu_proof`, ein Nachweis des Werkzeugs, nicht des Tons) abgelehnt, der erste Versuch endete nicht (Exit `None` nach 349 s, derselbe Hänger wie bei den ersten Versuchen der Solo-Läufe). Nicht als Baseline-Lauf angenommen |
| AB-09, Musik durch das Rennen bis zur letzten Runde (`music`: ein Kart, zwei Runden) | **funktional bestanden** in allen drei Versuchen (Marker da, keine Skriptfehler, Ton nicht still); abgelehnt nur wegen **fremder CPU-Last** (`other_cpu_low`, Lastmittel 6,1 ohne ein Zutun dieses Pakets) und weil der Prozess am Ende nicht von selbst endet (bekannt, `12-performance.md` F-02). Nicht als Baseline-Lauf angenommen |
| Python-Suite der ganzen Validierung (`./tools/validate`, enthält alle Musik-, Menü-, UI- und Audio-Tests) | **1219 Tests, alle OK**, `VALIDATION PASS` (510 Lua-Dateien, Lua-Suite 141 Module), 552 s. Ein früherer Lauf scheiterte an zwei Stellen, die dieses Paket verursacht hatte (das Asset-Gate schrieb `bus` nicht zurück, die Liste der direkten Aufrufer kannte die neue Probe nicht); beide behoben, der Lauf danach grün |

## 8. Der Vertrag der Gruppensteuerung (für den späteren UI-Handoff, S4-35 und Sprint 2)

| Punkt | Vertrag | Beleg |
|---|---|---|
| **Gruppen und Regler** | `master`, `music`, `sfx`, `ambience`, `ui`: je ein Regler 0 bis 1 in Schritten von 0,05 (`schema.lua`, `audio.<gruppe>`) | Schema |
| **Standardwerte** | alle fünf Regler **1,0**; `audio.menu_music` an, `audio.dynamic_music` an, `audio.mute_unfocused` aus (nur Desktop). Im Auslieferungszustand mischt allein das Spiel | Schema, Stresstest (Standardwerte aus dem Schema gelesen) |
| **Anwenden** | `game/app/preferences.lua` `apply` ruft `service.set_category_volume(gruppe, wert)` für alle fünf (fehlender Wert: 1); danach `runtime.apply` (Fokus) | `preferences.lua` |
| **Begrenzung** | Werte außerhalb 0 bis 1 werden begrenzt; **NaN wird ignoriert** (der gespeicherte Pegel bleibt); eine unbekannte Gruppe (auch ein Bus) ist ein Fehler | Stresstest |
| **An die Engine** | `master`, `music`, `ui` sofort; `sfx` und `ambience` sofort, **wenn eine angehängte Bank die Gruppe trägt**, sonst beim Anhängen der nächsten Bank (die UI-Bank trägt `ui` und, seit R-01, `ambience`; die Renn-Bank `sfx` und `ambience`; eine Welt-Bank `ambience`); `apply_group(gruppe)` schiebt den gespeicherten Wert für Vorschauen, `false` bei Unbekanntem | Stresstest, §7.2 |
| **Stumm** | Regler 0 ⇒ Gruppe 0 ⇒ **still, aber die Stimmen laufen weiter** (R-08); `play_ui` startet bei stummer Gruppe, Master 0 oder fehlendem Fokus **keine** Stimme (S4-32, jetzt nach der Gruppe des Klangs) | Stresstest, Engine |
| **Fokus** | `focus_gain(false)`: Master 0, unabhängig vom Regler und von `apply_group("master")`; `focus_gain(true)`: Master = Regler. Ein Reglerwechsel ohne Fokus entstummt nicht | Stresstest, Engine |
| **Zurücksetzen** | die Schaltflächen RESET AUDIO / RESET ALL der Einstellungen (`schema.reset`) setzen die fünf Regler auf 1 und rufen `apply`; Ergebnis in der Engine: jede Gruppe auf 1, derselbe Pegel wie zuvor | `schema.lua`, Engine („Rücksetzen“) |
| **Vorschau** | SFX: `#cue` (Gruppe `sfx`, nur bei SFX > 0); Music: `#pulse` (im Pausenmenü) oder die laufende Menümusik; MASTER, AMBIENCE, UI: der Navigationsklick (`play_ui`, `exact`, Gruppe `ui`) | `pause_flow.lua` (Sprint 2), R-05 |
| **Busse** | **kein** Regler, kein Schalter, kein Zustand zur Laufzeit; ein Name im Mix (Registry `bus`, §4). Eine Änderung eines Busses ist eine Zeile in `buses.py` und `./tools/audio generate` | §3 |
| **Entwicklerschalter** (nur Debug, nur mit `racing.audio_state=1`) | `racing.audio_solo=<bus>[,<bus>]` lässt nur diese Busse klingen (die anderen laufen mit Gain 0); `racing.group_probe=1` das Gruppenprotokoll; ohne Schalter geschieht nichts | `session.lua`, `audio_probe.lua` |

**Für S4-35 (stabile API):** angeboten werden kann, ohne eine Zeile in Sprint-2-Dateien zu ändern, `service.set_category_volume(gruppe, wert)`, `service.apply_group`, `service.focus_gain`, `service.volumes` (lesen). Ein **Bus-Regler** (Engines, Environment) wäre eine Erweiterung von `buses.py` und der Einstellungen; ob und wie, ist die Entscheidung dort.

## 9. Was nicht behauptet wird / Risiken / Freigaben

* **Nichts gehört.** R-01 verschiebt vier Klänge in einen anderen **Regler**: bei Standardwerten (alle 1) ändert sich **nichts** am Klang (gleiche Dateien, gleiche Gains, gleiche Gruppenpegel); wer SFX oder Ambience verstellt hat, hört den Jubel jetzt beim Ambience-Regler. Das ist die Absicht des Textes der Regler; ob der Inhaber es so will, ist seine Entscheidung (Rollback unten).
* **Das Stimmenbudget ist unverändert** (`sfx` 20, `ambience` 11, `ui` 3, `music` 3, 33): der Jubel zählt weiter in `sfx`. Eine Messung des Ambience-Budgets mit den Jubel-Klängen war nicht nötig, weil sie dort nicht zählen.
* **Die Pegel je Bus** sind in **einem** Rennen auf **einer** Strecke gemessen (Iron Chorus, 130 s, ohne Boxenstopp, ohne Menü); andere Strecken, das Ziel, die letzte Runde und Regen liegen darin nicht (`NOT MEASURED`). Debug-Engine, eine Maschine.
* **Solo-Läufe sind Läufe:** Rennverlauf und Stimmenvergabe sind nicht Bild für Bild gleich, die Summe der Busse ist kein Beweis für den Lauf mit allem (§6.3).
* **Freigaben:** `game.project` unverändert (kein Bedarf). **Keine Datei der Oberfläche** berührt. Zu bestätigen ist R-01 (die vier Jubel-Klänge am Ambience-Regler): sie ist mit einer Zeile je Klang in `sounds.json` einzeln zurückzunehmen (§10); die Registry-Erweiterung (`bus`) und der Generator sind unabhängig davon.
* **Unterbau:** die Grenze der Gruppenzahl der Engine ist `NOT MEASURED`.

## 10. Befehle und Rollback

```bash
.cache/ui-qa/bin/python tools/audio_pipeline/bus_map.py check                  # die Karte und das Routing (exit 1 bei einem Fehler); `write` erzeugt die CSV neu
.cache/ui-qa/bin/python tools/audio generate                                   # Registry -> .sound-Komponenten, sounds.lua (die Gruppe folgt dem Bus)
python3 tools/validation/run_lua.py tests/audio_group_stress.lua               # der Stresstest des Dienstes (GROUP_STRESS_STEPS=n setzt die Länge)
.cache/ui-qa/bin/python -m unittest tests.test_audio_buses                     # Karte, Verdrahtung, Fixtures, Dokumente
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py capture --track iron_chorus --mode group --out build/s433/group   # das Gruppenprotokoll in der echten Engine (entsperrter Bildschirm)
.cache/ui-qa/bin/python tools/audio_pipeline/group_protocol.py analyze build/s433/group --out tests/fixtures/audio_groups_engine_1_14_1.json
.cache/ui-qa/bin/python tools/audio_pipeline/bus_levels.py run --out build/s433     # Voll- und Solo-Läufe, wartet auf einen entsperrten, ruhigen Rechner
.cache/ui-qa/bin/python tools/audio_pipeline/bus_levels.py analyze --out build/s433 --fixture tests/fixtures/audio_bus_levels_engine_1_14_1.json
```

**Rollback:** `git revert` der S4-33-Commits. Die Jubel-Zuordnung (R-01) allein: in `sounds.json` den `bus` der vier Einzelklänge auf einen Bus der Gruppe `sfx` (z. B. `cues`) setzen und `./tools/audio generate` ausführen (acht `.sound`-Dateien kehren zu `sfx` zurück). Kein Spielstand, keine Asset-Datei, kein `game.project`, keine Datei der Oberfläche ist berührt.
