# Sprint 4 (Audio) — Zugänglichkeit des Tons (`11-accessibility.md`)

Stand: 2026-11-27, Branch `feat/sprint4-audio-forge`. Dieses Dokument sammelt, was der Ton für Spielerinnen und Spieler tut, die ihn leiser, gar nicht oder nicht allein nutzen; **S4-35** (Audiooptionen, Persistenz, Sprint-2-Übergabe) erweitert es um die Optionen. Hier stehen der Beitrag von **S4-32** (Menüklänge, §2–§3) und von **S4-35** (§5–§8). Kennzeichnung wie in den anderen Dokumenten: **VERIFIED** = Code oder Messung genannt; `NOT TESTED` / `NOT MEASURED` / `NOT IMPLEMENTED` nach den gemeinsamen Regeln. **Gehört ist nichts.**

## 1. Zweck und Grenzen

Kein Menüklang ist ein **Pflichtsignal**: jeder hat eine sichtbare Entsprechung (§3), und das Spiel ist ohne Ton bedienbar. Dieses Dokument behauptet **nichts** über Gehörlose, Hörgeräte, Mono oder reduzierte Dynamik: das ist S4-35 (`NOT IMPLEMENTED` hier).

## 2. S4-32: was der Ton der Menüs für die Zugänglichkeit tut (VERIFIED)

| Eigenschaft | Wie | Beleg |
|---|---|---|
| **Kein dauernder Klickspam** | ein Governor (`game/core/audio/ui_cue.lua`): ein Tippen klingt, eine Wiederholung (gehaltene Richtung) höchstens alle 0,25 s und 4 dB leiser, nach 2,4 s alle 0,4 s und 6 dB leiser; eine Verweigerung höchstens alle 0,8 s; der Bildschirmwechsel höchstens alle 0,3 s | `tests/ui_cue.lua`; Engine: Halten 4,5 → 3,0 Klicks je Sekunde, Mittel −3,7 dB (`ui-audio-handoff.md` §7) |
| **Stummschaltung wirkt vollständig** | UI-Lautstärke 0, Master 0 oder ein Fenster ohne Fokus: `play_ui` startet **keine Stimme** (vorher startete es Stimmen ohne Gehör, die die Kategorie belegten) | `tests/ui_cue.lua` §8; Engine: 8 → 0 gestartete Stimmen bei UI-Lautstärke 0 |
| **Die Lautstärkevorschau stimmt** | der Klick der Vorschau (Master, UI, Umgebung) ist vom Governor ausgenommen (`exact`): er ist so laut wie die Einstellung; bei 0 ist er stumm | `tests/ui_cue.lua` §5b; Engine: Pegel 0,0 dB |
| **Ein Schritt, ein Klang** | die Fahrerwahl spielte zwei Klänge je Schritt; zwei Anforderungen innerhalb 40 ms sind ein Ereignis | `tests/ui_cue.lua` §9; Engine: `same event` |
| **Die Klänge sind kurz und leise** | `navigate` 0,16 s, die anderen 0,4 s, Spitze −12 dBFS, −26 bis −29,5 LUFS; unverändert | `ui-audio-handoff.md` §2 (Messung der Dateien, K-gewichtet) |
| **Der Rand klingt nicht** | stößt der Fokus an einen Rand, gibt es keinen Aufruf (kein Fehlerklang für „nichts passiert“) | Code: `view.move`, `focus.step` |

## 3. Jeder Menüklang hat eine sichtbare Entsprechung (VERIFIED, Code; das Spiel ist ohne Ton bedienbar)

| Klang | sichtbar | Stelle |
|---|---|---|
| `navigate` (Fokus) | der Fokus selbst: Markierung `>` am Knopf, Hervorhebung und Balken (`view.focus`, `button_style`) | `ui/common/view.lua`, `ui/common/button_style.lua` |
| `confirm` | der Antwortimpuls des Knopfes (`feedback.mark`, 120 ms) und der Wechsel des Bildschirms | `ui/common/feedback.lua` |
| `back` | der Wechsel zurück; im Dialog das Schließen | die Bildschirme |
| `disabled` (Verweigerung) | **Schütteln** des Eintrags (Streckenwahl `c.shake_at`), die Antwort `disabled` des Knopfes (`feedback.mark(..., "disabled")`), die Meldung im Eintrag (`SHELL_LOCKED`) | `ui/track_select/screen.lua`, `ui/common/feedback.lua` |
| `screen_transition` | der Bildschirm selbst | `app/flow.lua` |
| Ergebnis-Chimes und Stinger | die Anzeige des Ergebnisses, der Pokal, das Konfetti | S4-31 |

Das ist eine **Lesung des Codes**, keine Prüfung durch einen Menschen mit abgeschaltetem Ton. Die Proben der Oberfläche laufen mit dem Null-Gerät (`sound.device=null`): keine ihrer Zusicherungen hängt am Ton, die Menüs sind in der Engine ohne Gehör vollständig bedient worden (Bestehen einer Probe heißt: jeder Schritt war am Bild zu erkennen, das die Probe liest).

## 4. Was S4-32 offen ließ und S4-35 erledigt

Die Optionen für reduzierte Dynamik, schmaleres Stereo, Mono-Verträglichkeit und den Pegel der Motoren, ihr Speichern und Laden und die Übergabe an Sprint 2 stehen in §5 bis §8 und in `sprint2-audio-settings-handoff.md`. **Ein Regler „Klicks“** (aus / leise / normal) für die Menüs gehört **nicht** dazu (er ist in der Übergabe als offene Entscheidung genannt): seine Nahtstelle ist `ui_cue.lua` (die Zahlen `REPEAT_DB`, `LONG_DB`, `REFUSE_GAP`, `decide(..., muted)`), der Regler gehört in die Einstellungen von Sprint 2.

## 5. S4-35: die Audiooptionen des Spielers (VERIFIED)

Stand 2026-11-27, Basis `HEAD` `65c757f8`. Berührt: `game/core/audio/access.lua` (neu), `service.lua` (der Faktor einer Stimme, die Breite jedes Schwenks, die Auffrischung lebender Stimmen), `mix_plan.lua` und `music.lua` (die Tiefe der Ducks), Entwicklungswerkzeuge (Probe, Aufnahmemodus, Auswertung), Tests, die Übergabe `sprint2-audio-settings-handoff.md`. **Mit Freigabe des Inhabers (2026-11-27, A-04 / S4-E7) drei Zeilen in `game/core/preferences/schema.lua`**, das Entwickler-Fixture `game/app/settings_probe.lua` und die Probe `tools/validation/settings_save_probe.py`; sonst keine Datei von Sprint 2 (`game/ui/**`, übrige `game/app/**`, übrige `game/core/preferences/**`), kein `game.project`. Nichts gehört.

### 5.1 Was es gibt

| Option | Schlüssel (im Schema, Übergabe §4) | Standard | Was sie tut | Was sie **nicht** tut |
|---|---|---|---|---|
| **REDUCED DYNAMICS** (OFF / MODERATE / STRONG) | `audio.reduced_dynamics` | OFF | (1) ein Einmalklang mit einer statischen Spitze über −18 dBFS wird um den Überschuss mal 0,5 / 1 gesenkt: die **lautesten Akzente** (Aufprall an Wänden, Pit-Werkzeug, Jubel, Boost, Aufschläge): bis 10,6 dB; (2) die Ducks der Musik, der Duell-Mix und der Energieschub werden flacher (halb so tief bei STRONG); der Pit-Duck behält seine Tiefe | Rennsignale (Zählung, Los, Runde, Ziel), Klänge der Menüs, Schleifen, Motoren, die Musik selbst; den **Dynamikumfang der Musikdateien** (kein Kompressor in Defold 1.14.1) |
| **STEREO WIDTH** (FULL / NARROW / CENTRE) | `audio.stereo_width` | FULL | der Schwenk jedes Effekts mal 1 / 0,5 / 0: alle 98 Registry-Klänge (122 Dateien, gemessen) sind Mono-Dateien, CENTRE legt sie in die Mitte beider Ohren | den **Soundtrack** (alle 28 Musikdateien sind Stereo; die Engine hat keine Mid/Side-Funktion und keine Faltung) |
| **ENGINE LEVEL** (100 % bis 20 %) | `audio.engine_level` | 100 % | der Bus `engines` (die zwei Schichten des Spielers und die Rivalen) mal der Zahl | alles andere; SFX skaliert die Motoren weiter mit; **Environment** bekommt keine eigene Option: es **ist** AMBIENCE (`audio-bus-map.md`) |
| `service.set_bus_trim(bus, wert)` | – (Schnittstelle) | 1 | ein Pegel für **jeden** Bus, überblendet | keine Oberfläche |

**Wie sie wirken:** jede Änderung läuft mit der Zeitkonstante **0,25 s** auf ihr Ziel (kein Sprung); lebende Stimmen bekommen Faktor und Schwenk während der Rampe laufend neu, ein ruhender Zustand kostet keinen Aufruf. **Ohne die Optionen** (das Schema von heute hat keine) ist jeder Faktor **genau 1** und der Klang wie vor S4-35 (`tests/audio_access.lua` §4: der Faktor jedes der 98 Registry-Klänge). Die Optionen werden **gelesen**, sobald das Schema sie kennt (Muster des Sprint-3-Adapters `comfort.lua`); bis Sprint 2 die drei Zeilen der Übergabe übernimmt, setzen sie `access.set{...}` und die Entwicklerschalter `racing.audio_reduced_dynamics`, `racing.audio_stereo_width`, `racing.audio_engine_level` (nur Debug).

### 5.2 Gemessen in der echten Engine (Protokoll `access_probe.lua`, `access_protocol.py`)

Messbedingungen: Defold 1.14.1 (Debug-Engine), Iron Chorus, 1280 × 720, Bildschirm entsperrt, OpenAL-`wave`-Aufnahme, `racing.audio_solo=none` (jede Stimme des Spiels mit Gain 0: die Aufnahme enthält **nur**, was die Probe über den **echten Dienst** spielt). Die Probe stellt die Optionen mit `access.set` (dieselbe Zustandsmaschine, die die Einstellungen füttern) in 14 Phasen zu 9,5 s: eine Motorschleife (`engine_low`, Schwenk −0,8) wird eine volle Periode ihrer Datei (1,72 s) gemessen, danach je drei Plays der Akzente `wall_ice_hit` (die lauteste Spitze, −9,4 dBFS) und `collision_heavy`, am Ende der Marker `go` (ein Rennsignal, das keine Option berührt).

| Messung | Ergebnis | Soll |
|---|---|---|
| **Breite**: Pegelunterschied links − rechts der Schleife bei FULL / NARROW / CENTRE / wieder FULL | **16,0 / 5,85 / 0,01 / 16,0 dB** | CENTRE 0 (≤ 0,3), NARROW dazwischen |
| **Motorpegel** 60 % / 20 % / zurück auf 100 % / Trimm der Schnittstelle 0,5 / ohne Trimm | **−4,42 / −13,96 / +0,01 / −6,01 / +0,02 dB** | −4,44 / −13,98 / 0 / −6,02 / 0 |
| **Alles zusammen** (CENTRE, STRONG, 60 %) | Schleife −4,42 dB, Balance 0,01 dB | −4,44 dB, 0 dB |
| **Zurück**: alle Optionen weg | Schleife −0,01 dB, Balance −0,02 dB | 0 |
| **Akzente**: je Play gegen **seine** Variante (die drei Dateien von `wall_ice_hit` haben −9,4 / −13,4 / −16,4 dBFS und der Dienst nimmt sie nach Zufall) und den **gemeldeten** Faktor: Abweichung vom Median | `wall_ice_hit` 42 Plays, höchstens **1,43 dB**; `collision_heavy` 42 Plays, höchstens **0,9 dB** (Median beider −3,0 dB: der Mittenschwenk der Engine senkt beide Kanäle um 3 dB) | ≤ 2 dB |
| **Faktoren** (Dienst) | STRONG: `wall_ice_hit` **−8,58 dB**, `collision_heavy` −1,18 dB; MODERATE `wall_ice_hit` −4,29 dB | −8,58 / −1,18 / −4,29 |
| **STRONG gegen unberührt**, im Mittel über alle Plays derselben Varianten | **−8,32 dB** | −8,6 (die Varianten −13,4 und −16,4 liegen schon unter der Decke: dort weniger) |
| **Das Rennsignal** `go` (Marker am Ende jeder Phase) in allen 14 Phasen | Spanne **1,13 dB** (−21,0 bis −19,87 dBFS), auch bei STRONG | unberührt (Streuung der Datei und der Schleife) |
| **Überblendung** (Motor 60 % → 20 %, 50-ms-Fenster der Hüllkurve) | Halbwertszeit **0,20 s** (Modell 0,17 s), größter Schritt eines Fensters 0,24 der Strecke, kein Sprung | Zeitkonstante 0,25 s |

### 5.3 Mono-Prüfung (Szene `stress`: zwölf Fahrer, Rivalen um den Spieler geschwenkt, 50 s)

| Aufnahme | Verlust der Faltung (L+R)/2 | mittlere Korrelation der Kanäle | kleinste | Fenster mit negativer Korrelation |
|---|---:|---:|---:|---:|
| nur Motoren, FULL | −0,04 LU | 0,975 | 0,86 | 0 % |
| nur Motoren, **CENTRE** | **0,0 LU** | **1,000** | **1,00** | 0 % |
| ganzer Mix, FULL | −0,49 LU | 0,787 | 0,50 | 0 % |
| ganzer Mix, CENTRE | −0,48 LU | 0,793 | 0,54 | 0 % |

**Gelesen:** (a) die Effekte sind **mono-verträglich**, auch ohne die Option: in einem Feld von zwölf Fahrern löscht sich nichts aus (Verlust ≈ 0 LU, die Korrelation der Motoren 0,975); (b) **CENTRE macht die Effekte vollständig mono** (beide Kanäle identisch: Korrelation 1,000, Verlust 0 LU): für einen Spieler mit einem Ohr ist jeder Effekt auf beiden Seiten gleich laut; (c) der **ganze Mix** ändert sich kaum (0,787 → 0,793), weil der Soundtrack (79 % der Energie) stereo bleibt und selbst mono-verträglich ist (Verlust −0,49 LU, keine negative Korrelation in keiner Aufnahme von S4-34 und S4-35); (d) ein **Mono-Mix der Musik** ist im Spiel nicht möglich (§5.1), die Mono-Einstellung des Betriebssystems ist verlustfrei benutzbar.

### 5.4 Prüfung der reduzierten Dynamik

**Die Akzente** (`tests/audio_access.lua`, Tabelle mit `ACCESS_TABLE=true`; statische Spitze = Dateispitze + Registry-Gain, Decke −18 dBFS):

| Klang | Bus | statische Spitze (dBFS) | MODERATE (dB) | STRONG (dB) |
|---|---|---:|---:|---:|
| `pit_wheel_fit` | pit | -7,4 | -5,3 | -10,6 |
| `pit_wheel_off` | pit | -7,5 | -5,2 | -10,5 |
| `wall_ice_hit` | collision | -9,4 | -4,3 | -8,6 |
| `pit_wheel_laydown` | pit | -9,9 | -4,0 | -8,1 |
| `wall_stone_hit` | collision | -13,7 | -2,1 | -4,3 |
| `crowd_podium_cheer` | crowd | -13,9 | -2,0 | -4,1 |
| `pit_wrench` | pit | -14,9 | -1,5 | -3,1 |
| `mw_bell_toll` | environment | -15,0 | -1,5 | -3,0 |
| `wx_splash` | tires | -15,2 | -1,4 | -2,8 |
| `crowd_last_lap_swell` / `crowd_start_swell` / `crowd_finish_swell` | crowd | -16,4 | -0,8 | -1,6 |
| `boost_start` / `boost_end` | kart | -16,5 | -0,7 | -1,5 |
| `collision_light` / `medium` / `heavy` | collision | -16,8 | -0,6 | -1,2 |
| `landing_light` / `medium` / `heavy` | collision | -17,0 | -0,5 | -1,0 |

20 Einmalklänge insgesamt (von 98); alle anderen liegen unter der Decke von −18 dBFS oder sind ausgenommen (Rennsignale, Menüs, Motoren, Schleifen, Musik). `tests/audio_access.lua` prüft die Zahlen gegen die echte Registry.

* **Pit-Werkzeug in der Engine** (Boxenstopp-Fixture, nur der Bus `pit` mit `racing.audio_solo=pit`, STRONG gegen OFF, `build/s435/dyn_pit_{off,strong}`): die Abtastspitze der **ganzen** Pit-Aufnahme fällt von **−12,8 auf −23,0 dBFS (−10,2 dB**; der lauteste Klang `pit_wheel_fit` hat laut Tabelle −10,6 dB), der **letzte `pit_wrench`** (ein eigenes Fenster ohne Nachbarn) von **−20,0 auf −23,0 dBFS (−3,0 dB; Tabelle −3,1)**. Die anderen Aktionen liegen 0,07 bis 0,7 s auseinander; ihre Fenster sind aus dem Protokoll nicht trennbar (die Zeitpunkte des Protokolls und der Einsatz im Ton weichen ab), deshalb **keine Einzelwerte** dafür. Das ist der Preis: der Pit ist nach S4-34 verständlicher gemacht worden (`10-mixing.md` §13), die Option senkt seine Spitzen wieder; der Pit-Duck der Musik bleibt dabei bei −6 dB.
* **Die Ducks der Musik** (Szene `show`, tiefster Wert des Schreibers `MUSIC_MIX`, alle 0,5 s): OFF **−2,64**, MODERATE **−1,61**, STRONG **−1,05 dB** (die Ziele der Einheitstests sind −3 / −2,25 / −1,5 dB und werden dort exakt erreicht; in der Szene erreicht die geglättete Absenkung ihr Ziel nicht immer, die Reihenfolge und die Richtung sind die erwartete: je stärker die Option, desto flacher der Duck).
* **Im ganzen Mix der Szene** (Ereignis-Show, 39 s) ist der Unterschied **klein und nicht belastbar**: Abtastspitze der **Effekte allein** −15,1 / −15,83 / −15,5 dBFS (OFF / MODERATE / STRONG), des **ganzen Mixes** −7,3 / −6,84 / −7,99 dBFS, Crestfaktor des ganzen Mixes 15,2 / 15,7 / 14,5 dB, größter Anstieg der Kurzzeitlautheit der Effekte 15,7 / 15,8 / 15,5 LU (also **keine** flachere Hüllkurve in dieser Szene). Der Grund: die Spitze des Mixes ist die der **Musik** (−8 dBFS), die Akzente liegen darunter, und die Szene enthält fast keinen der Klänge, die die Option am stärksten senkt (keine Wand, kein Pit, kein Jubel). **Die Option verkleinert, wie weit ein einzelner lauter Akzent aus dem Mix tritt, nicht den Dynamikumfang des Soundtracks.**

### 5.5 Speichern, Laden, Standard, Live (Übergabe §5)

Die drei Zeilen des Schemas sind **mit Freigabe des Inhabers übernommen** (§4 der Übergabe). Gezeigt ist, dass sie funktionieren: (1) `tests/audio_access_persistence.lua` prüft sie gegen das echte Schema und lässt darauf laufen: die Maske (elf Zeilen, Durchschalten, Wort, „APPLIES NOW“), das echte Speichern und Laden (`profile.sanitize`, eine Kopie als Neustart), alte und beschädigte Speicherstände, das Zurücksetzen der Kategorie, das Lesen im nächsten Bild (`schema.set` im Profil der Laufzeit) und Sprint 2s **eigene** Tests (`settings_persistence` 2111 Prüfungen, `settings_model`, `ui_text_fit`) **unverändert**; (2) **in der echten Engine** (`tools/audio_pipeline/access_ui_probe.py`): echte Tasten im Menü AUDIO (REDUCED DYNAMICS → MODERATE, STEREO WIDTH → NARROW, ENGINE LEVEL → 80 %, jeder Schritt druckt sofort die neue Zeile `SHELL_PREFERENCES`), zurück ins Hauptmenü, Engine beenden, neu starten: **alle drei Wörter kommen aus der Datei zurück**, das Profil ist unverändert; (3) `settings-save-smoke`, `settings-smoke` und `settings-gamepad-smoke` sind **PASS** (Spielstände `hostile`, `old`, `partial` mit den neuen Schlüsseln; Seite „2-8 / 11“).

## 6. Das Spiel ist ohne Ton spielbar: die sichtbaren Pflichtsignale (VERIFIED, Code; `tests/test_audio_access.py` prüft jede Stelle)

**Der Ton ist nie eine Quelle** (Regel des Sprints: Audio ist Konsument vorhandener Ereignisse). Jedes Signal, das ein Spieler zum Fahren braucht, ist **auch sichtbar**; die Tabelle nennt, wo (Datei und Bezeichner; ein Test öffnet jede Datei und sucht den Bezeichner, damit die Tabelle nicht veraltet).

| Klang(e) | Bedeutung | sichtbar als | Stelle |
|---|---|---|---|
| `countdown`, `go` | der Start | Zählziffer, drei Startlichter, „GO!“ | `game/ui/hud/w_start.lua`: `w.digit` |
| `new_lap`, `final_lap` | neue Runde, letzte Runde | die Meldung „LAP n / N“ und „FINAL LAP“ | `game/ui/hud/triggers.lua`: `final_lap` |
| `finish` | Ziel | die Zielanzeige, danach die Ergebnisseite | `game/ui/hud/w_finish.lua`: `FINISH` |
| `pit_wrench`, `pit_wheel_*`, `pit_mount` und die Anforderung | der Boxenstopp läuft | die Worte „PIT STOP ASKED“, „PIT IN“, „SLOW DOWN“, „SERVICE n %“, „MERGE“ | `game/ui/hud/present.lua`: `PIT_WORDS` |
| `collision_*`, `wall_*`, `scrape`, `landing_*` | Aufprall, Berührung | die Meldung zum Reifenschaden mit ihrer Ursache („HIT“), die Bewegung des Karts | `game/ui/hud/triggers.lua`: `tyre_damage` |
| `boost_*`, `amplify_*`, `groove_*`, `solo_*`, `shortcut_discovery` | Boost, Remix, Groove | Groove-Anzeige, „AMPLIFY READY“, die Boost-Anzeige | `game/ui/hud/triggers.lua`: `amplify_ready` |
| `drift_*` | die Stufen des Drifts | die Drift-Punkte der Groove-Anzeige | `game/ui/hud/w_groove.lua`: `drift pips` |
| `tyre_skid`, `tyre_lockup`, `disc_sizzle`, `wx_tire_wet` | Reifen, Bremsscheiben | die Reifenanzeige und der Rauch | `game/ui/hud/w_tyres.lua`: `tyre` |
| die Warnung vor einer Gefahr (`structure_creak`, `spark_zap`, `steam_vent`) | eine Gefahr kommt | die Gefahr **selbst**: Lampe und Kriechen vor dem Schlag | `game/core/track/gimmicks.lua`: `telegraph` |
| `wx_rain_*`, `wx_splash`, `wx_snow_swish` | Wetter | die Wetteranzeige und der Regen | `game/ui/hud/weather.lua`: `weather` |
| Jubel des Publikums | Stimmung | der Schwall der Arena, die Banner | `game/core/environment/cheer.lua`: `swell` |
| `engine_*` | Tempo | die Tachoziffern | `game/ui/hud/w_speed.lua`: `speed` |
| die Klänge der Menüs, Ergebnis-Chimes | Bedienung, Ergebnis | siehe §3 | §3 |
| die Musik | Stimmung, **keine Information** | – | – |

* **Eine Lesung des Codes, keine Prüfung durch einen Menschen mit abgeschaltetem Ton.** Was belegt ist: das Rennen läuft **ohne Tonausgabe**: alle QA-Läufe benutzen das Null-Gerät (`ALSOFT_DRIVERS=null`), und `./tools/defold smoke` (fünf Fahrer, drei gewertete Runden, Ziel) ist grün (§7). Die Optionen **berühren keinen Spielzustand**: `access.lua` ruft weder `go.` noch `msg.` noch ein Spielmodul, nur `sound`-Dienste (`tests/test_audio_access.py` prüft das).
* **Gehörlos**: nichts in diesem Paket behauptet mehr, als die Tabelle sagt. Die Wetter-, Gefahren- und Boxenstopp-Information ist sichtbar; **dass jede Pflichtinformation sichtbar ist, ist hier aus dem Code gelesen, nicht von Betroffenen geprüft**.

## 7. Nachweise des Pakets und was offen bleibt

| Nachweis | Ergebnis |
|---|---|
| `tests/audio_access.lua` | 7102 Prüfungen (Modell, Faktor jedes Registry-Klangs, echter Dienst, echter Koordinator, Schema ohne die Schlüssel), beide Interpreter |
| `tests/audio_access_persistence.lua` | 118 Prüfungen und Sprint 2s `settings_persistence`, `settings_model`, `ui_text_fit` mit den drei Zeilen |
| Engine, Optionen toggeln | §5.2: 14 Phasen, `all_ok` |
| Engine, Mono | §5.3 |
| Engine, Reduzierte Dynamik | §5.4 |
| Engine, Speichern, Neustart, Menü der Optionen | **PASS:** `access_ui_probe.py` (die drei Optionen im echten Menü, gespeichert, nach dem Neustart da), `settings-save-smoke` (hostile / old / partial), `settings-smoke`, `settings-gamepad-smoke`. `settings-save-smoke` scheiterte zuvor an einem **Wettlauf im Werkzeug** (`first_prefs` las die Zeile, bevor die Engine sie ganz geschrieben hatte; `JSONDecodeError` bei 83 Zeichen); mit Freigabe behoben (Übergabe §9). Screenshots: `build/evidence/settings/1280x720/access-ui-*.png` |
| Engine, ohne Ton spielbar | `./tools/defold smoke` (Null-Gerät, fünf Fahrer, drei gewertete Runden): **PASS** (`RUNTIME PASS`, Protokoll `build/s435/smoke.log`) |

**Offen / nicht belegt:** **nichts gehört**; die Wirkung von REDUCED DYNAMICS auf einen ganzen Soundtrack ist klein (§5.4); ein Mono-Mix der Musik fehlt; die Pegel der Akzente sind statisch (Datei und Registry), nicht gemessen im Rennen (außer dem Pit, §5.4); `prefs()` in `settings_probe.py` hat dieselbe Lesart wie der behobene Wettlauf (nicht gescheitert, nicht angepasst); **kein** Beleg, dass ein Spieler die Optionen im Rennen so *hört*, wie die Messung sie beschreibt.

## 8. Befehle und Rollback

```bash
python3 tools/validation/run_lua.py tests/audio_access.lua                      # das Modell, der Dienst, der Koordinator (ACCESS_TABLE=true druckt die Tabelle der Akzente)
python3 tools/validation/run_lua.py tests/audio_access_persistence.lua          # die drei Zeilen der Übergabe gegen das echte Schema und Sprint 2s Tests
.cache/ui-qa/bin/python -m unittest tests.test_audio_access                    # beide Interpreter, Verdrahtung, Fixtures, die Sichtbarkeitstabelle, die Dokumente
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py capture --track iron_chorus --mode access --out build/s435/access   # das Protokoll der Optionen in der Engine
.cache/ui-qa/bin/python tools/audio_pipeline/access_protocol.py analyze build/s435/access --out tests/fixtures/audio_access_engine_1_14_1.json
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py capture --track iron_chorus --mode stress --set racing.audio_solo=engines --set racing.audio_stereo_width=centre --out DIR   # die Mono-Prüfung
.cache/ui-qa/bin/python tools/audio_pipeline/world_mix.py capture --track iron_chorus --mode show --set racing.audio_reduced_dynamics=strong --out DIR                          # die Prüfung der Dynamik
```

**Rollback:** `git revert` der S4-35-Commits: der Dienst hat wieder keine Faktoren, kein Breitenmaß und kein `set_bus_trim`; `sounds.lua` verliert das Feld `peak`. Die Sprint-2-Dateien sind nie berührt worden, es gibt nichts zurückzunehmen. Nur die Wirkung abstellen: `access.lua` liest ohne die Zeilen im Schema nichts, jeder Faktor ist 1.
