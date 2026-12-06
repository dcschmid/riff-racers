# Sprint 5 — Telemetrie, Datenmodell und reproduzierbare Testläufe (`07-telemetry.md`)

Stand: 2026-12-01. Paket **S5-03** (Fundament). Startpunkt `f7eb03d1` auf `0.2.0-alpha.1`. **Dieses Paket ändert keine Spieldatei, kein `game.project`, keine KI und keine Engine.** Neu sind ein Export-Werkzeug (`tools/validation/telemetry_export.py`), sein Test (`tests/test_telemetry_export.py`) und die Dokumente in diesem Ordner. Jede Zahl stammt aus einem Lauf dieses Pakets (Abschnitt 9) oder trägt ihre Herkunft. Statuswörter: `MEASURED` (das Spiel schreibt den Wert), `DERIVED` (aus gemessenen Werten abgeleitet), `DECLARED` (vom Ausführenden angegeben, das Spiel kennt ihn nicht), `NOT MEASURED`, `NOT TESTED`.

## 1. Ergebnis in Kürze

- Das Spiel hat **schon vier Ausgaben**, die zusammen fast alles liefern, was das Paket verlangt (Abschnitt 2). Eine neue Telemetrie wäre ein Verstoß gegen „kein zweites System“; es wurde keine gebaut.
- Was fehlte, war **Lesbarkeit und Identität**: Die Zeilen sind Zahlenlisten ohne Spaltennamen und Einheiten, ohne Test-ID, und die Bedingungen (Wetter, Eingabeart, Reifen) stehen nirgends. Das schließt der Export aus Abschnitt 5, ohne das Spiel zu verändern.
- Zwei Läufe mit gleichem Seed sind in der **Engine bei den Ergebnissen deckungsgleich** (12 Fahrer, Seed 731: alle Zielzeiten auf 0,01 s, gleiche Platzierung, gleiche 189 Ereignisse mit gleichen Zeitstempeln) und **bei der Bahn auf Zentimeter bis Dezimeter gleich** (Abschnitt 7). Im analytischen Lua-Prüfstand sind sie **byte-gleich**. Perfekte Gleichheit der Zeitreihe wird nicht behauptet.
- **Nicht gemessen** sind: Lenkwert, Wetter je Probe, Boxenereignisse und Einzelkollisionen im 10-Hz-Strom, Treffer-Details der Reifen (Abschnitt 6). Kein Wert wurde erfunden.

## 2. Vorhandene Ausgaben (alle nur in Entwicklungs-Engines, alle aus)

Alle vier laufen nur im `dev`-Kanal mit Debug-Engine: `build_info.dev_config(key,default)` gibt in jeder anderen Engine den Standardwert zurück (`game/core/build_info.lua:9-17`). VERIFIED.

| Schalter (`--config=…`) | Modul | Ausgabe | Inhalt | Zeit |
|---|---|---|---|---|
| immer an (Start der App) | `core/build_info.lua:36` | `RIFF_BUILD version=… channel=… platform=… architecture=… build=… dirty=… commit=…` | Version, Build-ID, **Commit (12 Zeichen)**, Arbeitsbaum sauber/schmutzig | einmal |
| `racing.cap_log=1` | `main/devcap.lua` | `CAPINFO {json}`, `CAPGRID [..]`, `CAP {json}` (Zeitreihe), `CAPEV {json}` (Ereignisse) | Strecke, Schwierigkeit, Runden, Seed (wenn die Sitzung einen hat), Fahrer und Karts, je Kart ~18 Werte | `t` = Rennsekunden (0,01 s), `w` = Wanduhr |
| `racing.ai_telemetry=1` (oder `racing.foundation_probe=1`) | `core/race/telemetry.lua` | `RIFF_TELEMETRY …`, `RIFF_LAPS`, `RIFF_INCIDENT …`, `RIFF_RIVALRY …` am Rennende | Zähler je Fahrer (Kontakte, Abkürzungen, Sprünge, Boosts, Zeit an der Spitze …) | Rennende |
| `racing.record_pace=1` | `main/human_benchmark.lua` | `RIFF_HUMAN {json}` beim Zieleinlauf eines Menschen | Rundenzeiten, Segmente, Driftstufen, Pads | beim Ziel |
| `racing.devtools=1` | `app/devtools_events.lua` | `RR_EV {json}`, `RR_CTX {json}` | 18 Bus-Ereignisse (auch Boxen, Wetter), Kontext (Seed, Wetter, Reifen) | Marker |

Weitere Quellen mit eigenem Zweck: `RIFF_PIT …` (Zustandsmaschine der Box, `core/pit/manager.lua`), `LAP_PROBE_*` (Fixtures), `tools/dev_lib/common.py` `host_facts()` (Betriebssystem, Kernel, Engine-Version, Grafik aus dem Log; der Export nutzt sie).

`racing.cap_log=1` ist die **Zeitreihe**: ungefähr alle 0,1 s Rennzeit ein `CAP`-Satz mit allen Karts (`devcap.lua:316-320`, `M.step`, Zeile 355-358). Die Zeilen tragen kein Schema; die Spalten stehen nur im Quelltext.

## 3. Datenmodell (Pflichtfelder und ihre Herkunft)

Das Modell ist die Vereinigung der vorhandenen Ausgaben plus die vier Angaben, die nur der Ausführende kennt. Pflichtfelder (`REQUIRED` im Export): `test_id`, `commit`, `engine_version`, `platform`, `track`, `difficulty`, `laps`, `seed`, `active_drivers`, `input_method`, `weather`, `resolution`.

| Feld | Quelle | Status |
|---|---|---|
| `test_id` | Argument `--test-id` des Exports (Vorschlag: `S5-03-<art>-<strecke>-<stufe>-<seed>-r<n>`) | DECLARED |
| `commit`, `version`, `build_id`, `dirty`, `platform`, `architecture` | `RIFF_BUILD` | MEASURED |
| `engine_version`, `graphics_backend`, `gpu`, `os`, `kernel` | Engine-Log (`Defold Engine 1.14.1 (…)`) und `host_facts()`; `gpu` steht nur im Log, wenn das Backend sie meldet (im OpenGL-Lauf: **NOT MEASURED**) | MEASURED / NOT MEASURED |
| `track`, `difficulty`, `laps`, `track_length_m`, `active_drivers` | `CAPINFO` | MEASURED |
| `seed` | `CAPINFO.seed`, nur wenn die Sitzung einen hat (Rennstart über die Shell/`foundation`-Probe: ja; `lap-probe`-Fixture: **nein**) | MEASURED, sonst DECLARED durch `--seed`, sonst leer (Exit 2) |
| Fahrer und Kart | `CAPGRID` | MEASURED |
| `resolution` | `CAP.width/height` (Fenstergröße der Probe) | MEASURED |
| `input_method` | Argument `--input` (Bot, Autoplay, Tastatur, Pad …) | DECLARED |
| `weather` | Argument `--weather`; eine Probe ist trocken, solange sie kein Wetter anfordert (`app/race_options.lua:80-86`); das Wetter steht nicht in der Zeitreihe | DECLARED |
| Reifen | je Probe `tyre_compound`, `tyre_condition` in `CAP` | MEASURED (Vorsicht: ohne Reifensatz meldet `CAP` fest „dry“ und 1,0, `devcap.lua:320`) |

## 4. Fahrwerte, Ereignisse, Ergebnis: was geliefert wird

Spalten der Zeitreihe (`COLUMNS` im Export, Reihenfolge wie `devcap.lua:319-320`; Längen in Metern, Zeiten in Sekunden, `speed` ist die Kartgeschwindigkeit `kart.speed` in m/s):

`driver_id`, `position`, `laps_completed`, `track_distance_m`, `track_lateral_m`, `speed_m_s`, `airborne` (0/1), `drifting` (0/1), `boost_active` (0/1), `finished` (0/1), `x_m`, `z_m`, `y_m`, `finish_time_s`, `pit_state`, `pit_service_progress` (0..1), `tyre_condition` (0..1), `tyre_compound`.

| Paketwunsch | Status | Quelle im Spiel |
|---|---|---|
| Geschwindigkeit | MEASURED | `speed_m_s`, 10 Hz |
| Lenkwert | **NOT MEASURED** | das Kart speichert den Lenkeingang nicht (`core/kart/controller.lua:31-32` merkt nur Gas und Bremse); `x_m`, `z_m` und die Querablage `track_lateral_m` sind die einzigen indirekten Spuren |
| Driftphase | MEASURED (Ja/Nein) | `drifting`; die Aufladestufe steht nur in `CAPEV` (`drift_start`, `drift_boost{tier}`), `drift_charge` ist nicht in der Liste `LOGGED` |
| Bodenkontakt | MEASURED | `airborne` |
| Reifenzustand | MEASURED | `tyre_condition`, `tyre_compound` (Schaden nicht im Strom; `tyre_damage` nicht in `LOGGED`) |
| Wetter | DECLARED | siehe Abschnitt 3 |
| Pit-Ereignisse | DERIVED | Wechsel von `pit_state` zwischen zwei Sätzen; die Bus-Ereignisse `pit_release`, `pit_stop_done`, `tyres_fitted` stehen **nicht** in `LOGGED` |
| Abkürzungen | MEASURED | `CAPEV special_route_enter/complete/failed` |
| Sprünge | MEASURED | `CAPEV jump`, `land`, `jump_landing` |
| Kollisionen | PARTIAL | `CAPEV race_incident` (zusammengefasste Vorfälle); Einzelkontakte als Zähler in `RIFF_TELEMETRY` (`contacts`, `kart_contacts`, `wall_contacts`) |
| Boxenstopps (Ereignis) | NOT TESTED im Strom | siehe Pit-Ereignisse; Stopp-Protokoll `entry` nur im Bus-Ereignis `pit_stop_done` (nicht im Strom) |
| Ergebniszeit | MEASURED | `finish_time_s` (exakter Zieleinlauf, auf 0,01 s) |

## 5. Der Export (`tools/validation/telemetry_export.py`)

Liest **ein Engine-Log**, startet nichts, ändert nichts am Spiel.

```sh
# 1. Lauf aufnehmen (Beispiel: echtes 12-Fahrer-Rennen der Foundation-Probe, KI fährt alle Karts, Seed 731, ein Rundenlauf)
RIFF_EXTRA_CONFIG=racing.cap_log=1 ./tools/defold foundation-smoke --difficulties headliner --laps 1
cp build/evidence/foundation/headliner.log build/evidence/telemetry/run-r1.log      # die Probe überschreibt ihr Log beim nächsten Lauf
# 2. Exportieren
python3 tools/validation/telemetry_export.py build/evidence/telemetry/run-r1.log --test-id S5-03-field-iron_chorus-headliner-731-r1 \
    --input "AI autoplay (racing.autoplay=1), no human input" --weather dry
# 3. Zwei Läufe vergleichen (ohne Wanduhr, Zeitstempel und Test-ID; die Sample-Tabelle wird mit verglichen)
python3 tools/validation/telemetry_export.py --compare A.json B.json
```

Ausgabe unter `build/evidence/telemetry/` (nicht versioniert, `build/` ist ignoriert): `<test-id>.json` (Bedingungen, Build, Rechner, Fahrer, Spalten mit Einheiten, Ereignisse, abgeleitete Boxenwechsel, Ergebnisse, `ai_telemetry`, `field_status`, `missing_required`) und `<test-id>_samples.csv` (eine Zeile je Kart und Satz, `t_race_s` und `wall_s` vorn, Spaltenköpfe mit Einheit).

- **Exit 0:** alle Pflichtfelder gefüllt. **Exit 2:** ein Pflichtfeld ist leer; es steht auf stderr und in `missing_required`, die Dateien entstehen trotzdem. `--seed N` füllt einen fehlenden Seed als `DECLARED`.
- Das Werkzeug erfindet nichts: ein fehlender Seed bleibt fehlend (T-28).
- Test: `tests/test_telemetry_export.py` (6 Tests: Pflichtfelder, Einheiten und CSV, Boxenwechsel, fehlender Seed, `NOT MEASURED`-Felder, Vergleich inklusive Sample-Tabelle). Der Vergleichsmodus hatte beim ersten Lauf des Tests einen Fehler (Sample-Tabelle nicht verglichen); behoben, der Test beweist es jetzt.
- Es gehört nicht zum Spiel: kein Eintrag in `game/`, kein `game.project`, nicht in `bundle`.

## 6. Lücken (nicht gefüllt, ohne Freigabe auch nicht zu füllen)

| ID | Lücke | Wie sie zu schließen wäre | Entscheidung |
|---|---|---|---|
| G-01 | **Gas und Bremse jetzt im 10-Hz-Strom (S5-05, zwei angehängte Spalten `throttle`, `brake`); der Lenkeingang fehlt weiterhin** | `CAP`-Satz um Spalten erweitern (`game/main/devcap.lua:319`) | `OPEN` (siehe Abschnitt 12) |
| G-02 | Boxen- und Reifenereignisse (`pit_release`, `pit_stop_done`, `tyres_fitted`, `tyre_damage`), `weather_change`, `drift_charge` nicht in `CAPEV` | sechs Namen in die Liste `LOGGED` (`devcap.lua:46-47`); alle selten, kein Flutrisiko | `OPEN` |
| G-03 | Einzelkollisionen im Strom: `significant_collision` und `wall_contact` sind zu häufig (jeder Kontaktpunkt jedes Ticks, `core/audio/contact.lua:5`) und bräuchten eine Entprellung; stattdessen `race_incident` und `RIFF_TELEMETRY` | nicht empfohlen | `OPEN` |
| G-04 | Der Seed fehlt im `lap-probe`-Fixture (kein Sitzungs-Seed); `racing.race_seed` wirkt dort nicht | Fixture ist Entwicklerwerkzeug; Seed per `--seed` erklären oder Foundation-Probe nutzen | dokumentiert |
| G-05 | Wetter und Reifenwahl des Starts fehlen in `CAPINFO` | `CAPINFO` um `weather` erweitern | `OPEN` |
| G-06 | Der Reifenwert ohne Reifensatz ist von „frisch, trocken“ nicht zu unterscheiden (`devcap.lua:320`) | eine Spalte `has_tyres` | `OPEN` |
| G-07 | `gpu` fehlt im OpenGL-Log; unter Xvfb ist die Grafik Software-Rasterung (siehe Meldung „QA DIAGNOSTIC“ der Werkzeuge) | Engine-Log des Vulkan-Laufs verwenden | `NOT MEASURED` |

G-01, G-02, G-05 und G-06 sind kleine, rein additive Änderungen an `devcap.lua` (nur mit `racing.cap_log=1` aktiv). Sie wurden **nicht** ausgeführt: Die Datei liegt im Build jeder Engine, und ein Eingriff verlangt eine Freigabe (Abschnitt 12).

## 7. Determinismus: gemessen

| Lauf | Setup | Ergebnis |
|---|---|---|
| T-24 | Analytischer Prüfstand (`tests/race_pace_report.lua solo`), Iron Chorus, Headliner, Seed 7, ein Fahrer, 1 Runde, zweimal | **byte-gleiche** Ausgabe (71,44 s, 2 Fehler, Abkürzungen 2/2); Seed 8: 71,61 s, 0 Fehler (anders, wie erwartet) |
| T-25 | Prüfstand `tests/ai_race.lua`, 12 Fahrer, Seed 3, 1 Runde, Telemetrie `report`, zweimal | **byte-gleich** (94 Zeilen, 12 `RIFF_TELEMETRY`); Seed 4 weicht ab |
| T-26 | Engine, `lap-probe pit:010`, 5 Karts (Fixture), Iron Chorus, 3 Runden, zweimal | Rundenzeiten `[79,20; 83,88; 80,55]` s **gleich**; 22 Ereignisse **gleich** (Namen, Reihenfolge, `t`); Zeitreihe: 2089 gegen 2082 Sätze; Position (x, z) Median 0,04 m, p99 0,20 m, Maximum 0,29 m; Streckenabstand Median 0,075 m, Maximum 0,51 m (ohne Rundenüberlauf) |
| T-27 | Engine, `foundation-smoke`, 12 Fahrer, Iron Chorus, Headliner, **Seed 731**, 1 Runde, Autoplay, 320×180, zweimal | **alle 11 Zielzeiten gleich auf 0,01 s**, gleiche 12 Plätze, **189 gleiche Ereignisse** (Namen, fahrer, Reihenfolge, Zeitstempel Abweichung 0,00 s); Zeitreihe 518 gegen 510 Sätze; Position über 6216 Vergleichspunkte: Median 0,09 m, p90 0,18 m, p99 0,25 m; Maximum 23,8 m ist **ein Rücksetz-Sprung** (`recovery` von Fahrer 11 bei 21,35 s zwischen zwei Sätzen) und kein Abweichen; Geschwindigkeit Median 0,00 m/s, p99 1,08 m/s |

Fahrer 4 hat in beiden T-27-Läufen die erste Runde nicht beendet (Platz 12, `laps_completed=0`, keine Zielzeit). Das ist ein Beobachtungsbefund, **nicht untersucht**.

**Grenzen (wo die Gleichheit endet):**

1. **Der Abtastzeitpunkt hängt von den Bildern ab.** Der Abstand zwischen zwei `CAP`-Sätzen liegt bei 0,10 bis 0,29 s (Median 0,15 s, T-27), weil devcap erst beim nächsten Bild nach 0,1 s abtastet (`devcap.lua:355-358`). Zeitreihen zweier Läufe haben darum nie dieselben Zeitstempel; sie müssen interpoliert werden (der Export vergleicht die Tabellen Zeile für Zeile und meldet bei solchen Läufen `DIFFERENT`, auch wenn das Rennen gleich war; T-27 `--compare`: `DIFFERENT`).
2. **Die Engine rechnet mit Bildzeit.** Die Proben setzen `physics.max_fixed_timesteps=8` und `engine.max_time_step=0.2`; die Physik (Bullet) und der Rennschritt hängen am Bildabstand. Die Ereignisse und Zielzeiten waren trotzdem gleich; bei einem langsameren Rechner, einem anderen Anzeigemodus oder einer anderen Bildrate ist das **NOT TESTED**.
3. **Software-Rendering.** Alle Engine-Läufe liefen unter Xvfb mit CPU-Rasterung. Eine GPU-Messung ist es nicht, und die Gleichheit wurde auf der echten Anzeige nicht geprüft.
4. **Automatische Bildqualität** (`RIFF_AUTO_QUALITY`) reagiert auf Bildzeiten und senkte im T-26 die Auflösung (Skalierung 0,95 → 0,85). Die Rennergebnisse waren gleich; ob die Stufe die Simulation je berührt, wurde nicht geprüft.
5. **Menschliche Eingaben** sind nicht wiederholbar; beide Engine-Läufe waren Bots (`AI autoplay`, `lap_probe`-Fahrer). Für Läufe mit Mensch gilt nur die Wiederholung der Bedingungen, nicht der Fahrt.
6. **Zufall:** KI-Fehler und Persönlichkeit sind je Fahrer-Identität und Seed ausgelost (`tests/ai_random.lua`, SplitMix64, S5-01 T-07); das Wetter hat einen eigenen Seed (`racing.weather_seed`, `race_seed`). Beide sind aus dem Seed ableitbar, nicht aus der Wanduhr.
7. **Wanduhr** (`w` in `CAP`/`CAPEV`) und `created_utc` differieren immer und sind aus dem Vergleich ausgenommen.
8. Der Prüfstand rechnet auf **analytischem Untergrund**, die Engine auf Bullet-Untergrund; ihre Zeiten sind nicht austauschbar (z. B. Solo-Runde 71,44 s im Prüfstand gegen 73,53 s des Spitzenfahrers im Engine-Rennen, T-24 gegen T-27, nicht dasselbe Feld).

## 8. Reihenfolge der Ereignisse (Stichprobe)

Scratch-Proben (liegen nicht im Repository, nur lesende `events.on`-Hörer), jeweils auch zweimal gelaufen:

- **Drift** (Prüfstand, Iron Chorus, Seed 5, Solo): `drift_start` → `drift_charge tier=1` → `tier=2` → `tier=3` → `drift_boost tier=3`, in Abständen von 0,6 bis 1,1 s; mehrfach wiederholt (8,233 s bis 12,933 s und 13,617 s bis 17,750 s). Entspricht `02-driving-feel.md` Abschnitt 4.3.
- **Sprung** (Prüfstand, Seed 5, und Engine-`CAPEV`, T-26): `jump ramp=speaker_normal` (65,050 s) → `land` und `jump_landing` im **selben Zeitstempel** (66,217 s), `land` zuerst. Im Engine-Strom gleiche Reihenfolge (3 Sprünge, 3 Landungen, 3 `jump_landing`). Entspricht Abschnitt 4.2.
- **Boxenstopp** (synthetische Lane aus `tests/pitstop.lua`, Seed 7, zweimal **gleich**): `PIT_REQUESTED` (0,000) → `PIT_ENTRY` (0,500) → `PIT_SPEED_LIMITED` (1,017) → `PIT_APPROACH` → `PIT_STOPPED` (2,167) → `PIT_SERVICING` (2,183) → **`tyres_fitted`** (4,650) → **`pit_release`** (6,017, im selben Schritt wie `PIT_RELEASE`) → `PIT_EXIT` (7,550) → `PIT_MERGE` (12,150) → **`pit_stop_done`** (12,183) → `RACING` (12,200). Entspricht Abschnitt 4.4.
- Ein Boxenstopp **mit Service in der echten Engine** wurde in diesem Paket nicht gefahren: das `lap-probe`-Profil `pit:010` nutzt die Lane als Fahrlinie (`LAP_PROBE_PIT used=1`), aber ohne Zustandsmaschine (alle Sätze `RACING`); `pit-probe` prüft die Lane-Geometrie. Boxenstopp in der Engine: **NOT TESTED** (gehört zu S5-14 bis S5-19).

Diese Reihenfolge ist durch die Quellen (`controller.lua`, `landings.lua`, `pit/manager.lua`) bestimmt und hier an Läufen belegt.

## 9. Diagnose aus: zusätzliche Arbeit

Quelltext (VERIFIED): `telemetry.step` kehrt als Erstes zurück, wenn `t.enabled` falsch ist (`core/race/telemetry.lua:123`), `bootstrap.script:170` ruft `human_benchmark.check` nur bei gesetztem `self.benchmark`, `cameras.lua`→`devcap.step` kehrt bei fehlendem Zustand zurück (`devcap.lua:353`) und tastet nur bei `st.log` ab, und `devtools_events` existiert nur mit `racing.devtools=1` im Dev-Kanal. Außerhalb des Dev-Kanals liefert `dev_config` den Standard, die Werkzeuge sind aus.

Messung (T-31, Lua 5.4 des Prüfstands, 12-Kart-Sitzung, 200 000 Aufrufe, dreimal): `telemetry.step` **aus: 0,047 bis 0,051 µs je Aufruf**; **an: 4,4 bis 4,7 µs**. Das ist nur die Kosten des Aufrufs im Prüfstand; die Engine nutzt LuaJIT, eine Messung dort und eine Bildzeit-Messung mit und ohne `racing.cap_log=1` wurden **nicht gemacht (NOT MEASURED)**. Für Bildzeiten gibt es bereits `./tools/dev perf` (Sprint-6-Werkzeuge) und `racing.devtools_perf=1`.

## 10. Beispiel aus einem echten Lauf

Quelle: T-27, Lauf r1. Dateien im Repository: [`telemetry/S5-03-field-iron_chorus-headliner-731-r1.json`](telemetry/S5-03-field-iron_chorus-headliner-731-r1.json) (Manifest, 45 KB) und ein Ausschnitt der Zeitreihe [`telemetry/S5-03-field-iron_chorus-headliner-731-r1_samples_excerpt.csv`](telemetry/S5-03-field-iron_chorus-headliner-731-r1_samples_excerpt.csv) (30 Sätze von Fahrer 1).

```text
conditions: track=iron_chorus difficulty=headliner laps=7 (Rennlänge; die Probe stoppt nach 1 Runde) seed=731 (MEASURED) active_drivers=12
            input_method="AI autoplay (racing.autoplay=1), no human input" weather=dry (DECLARED) resolution=320x180
build:      commit=f7eb03d13545 version=0.1.0-alpha.1 channel=dev platform=Linux arch=x86_64 dirty=true (neue Dateien dieses Pakets) engine=1.14.1 backend=opengl gpu=NOT MEASURED
samples:    518 Sätze x 12 Karts; events: 189 (boost_pad 56, drift_start 40, drift_boost 23, special_route_enter/complete 13/13, jump/land/jump_landing 12/12/12, race_incident 6, recovery 1, rivalry_change 1)
results:    Fahrer 1: Platz 1, 73,53 s; Fahrer 8: Platz 2, 76,84 s; ...; Fahrer 4: Platz 12, Runde nicht beendet
CSV-Zeile:  16.62, driver 1, position 1, laps 0, track_distance 392.4 m, lateral 0 m, speed 25 m/s, airborne 0, drifting 0, boost 0, x -150.3, z 159.3, y 0.3, pit RACING, tyre_condition 0.984, compound dry
```

## 11. Läufe dieses Pakets

| ID | Befehl / Gegenstand | Ergebnis |
|---|---|---|
| T-24 | `run_lua.py tests/race_pace_report.lua solo iron_chorus headliner 7 1 1` zweimal, Seed 8 einmal | **PASS** (byte-gleich, Seed 8 anders) |
| T-25 | `run_lua.py tests/ai_race.lua iron_chorus headliner 3 1 report` zweimal, Seed 4 einmal | **PASS** (byte-gleich, 94 Zeilen; Seed 4 anders), 50 und 54 s |
| T-26 | `RIFF_EXTRA_CONFIG=racing.cap_log=1,racing.ai_telemetry=1,racing.race_seed=11 ./tools/defold lap-probe --profiles pit:010 --laps 3` zweimal, 293 und 279 s | **PASS** mit Befund: Rundenzeiten und Ereignisse gleich, kein `seed` in `CAPINFO` (G-04), `ai_telemetry` liefert in diesem Fixture keine `RIFF_TELEMETRY`-Zeilen, Pit-Zustandsmaschine nicht benutzt |
| T-27 | `RIFF_EXTRA_CONFIG=racing.cap_log=1 ./tools/defold foundation-smoke --difficulties headliner --laps 1` zweimal, 133 und 134 s | **PASS** (Ergebnisse, Ereignisse gleich, Bahn Dezimeter, Abschnitt 7) |
| T-28 | Export von T-27 r1 und r2 (Exit 0 und 0), Export von T-26 (Exit 2: `seed` fehlt), `--compare` T-27 r1 gegen r2 | **PASS** für die Exits; `--compare`: `DIFFERENT` (die Sample-Tabellen unterscheiden sich im Abtastzeitpunkt, Abschnitt 7 Grenze 1) |
| T-29 | `python3 -m unittest tests.test_telemetry_export` | **PASS** (6 Tests; beim ersten Lauf 1 Fehler im Vergleichsmodus, behoben) |
| T-30 | Scratch-Proben Drift, Sprung, Boxenstopp (Abschnitt 8), Boxenstopp zweimal | **PASS** (Reihenfolge wie dokumentiert, Boxenstopp byte-gleich) |
| T-31 | Mikro-Messung `telemetry.step` aus/an (Abschnitt 9) | **PASS** (Messung, kein Grenzwert) |
| T-32 | `./tools/validate --quick` (mit dem neuen Test) | **PASS**, 270 s: 516 Lua-Dateien, 122 Lua-Module in 234 s, **1409 Python-Tests in 114 Dateien** (vorher 1403 in 113; die 6 neuen sind meine), kein Release-Gate |
| T-33 | `sha256sum -c protected-paths.sha256`, `game.project`, `git status` | **PASS**: 0 Abweichungen, `game.project` `e2e0641a…` unverändert, nur neue Dateien (Export, Test, Dokumente) |

Nicht gelaufen: voller `./tools/validate`, `./tools/defold smoke`, `input-smoke`, jeder Lauf mit Menschen, Wetter, Pad, 1280×800 und 1280×720 (die Proben laufen in 320×180 beziehungsweise 640×360), jede Bildzeit- oder Leistungsmessung (`NOT MEASURED`), ein zweiter Seed in der Engine, ein Boxenstopp mit Service in der Engine.

## 12. Empfehlung und Freigabe

Für die Prüfpakete S5-04 bis S5-37 genügt der Bestand plus Export, sofern die Lücken G-01 und G-02 keine Rolle spielen. Wenn der Inhaber sie schließen will, ist der kleinste Weg ein einziger, rein additiver Eingriff in `game/main/devcap.lua` (nur mit `racing.cap_log=1` aktiv): `LOGGED` um `pit_release`, `pit_stop_done`, `tyres_fitted`, `tyre_damage`, `weather_change`, `drift_charge` erweitern, `CAPINFO` um Wetter, `CAP` um `steer` (Lenkeingang), Gas, Bremse und `has_tyres`. Das ist **keine KI-, Gameplay- und `game.project`-Änderung**, bleibt aber eine Änderung am Spielcode; sie wird erst nach Ihrem Wort ausgeführt (Entscheidung O-08 in `11-open-issues.md`).

## 13. S5-04: verwendete Test-IDs (Baseline-Läufe)

Alle bei Commit `cccd5911` (außer T-35, die Wiederholung aus S5-03 steht in 09). Rohdaten in `baseline/`. Seeds: Engine-Rennen 731, Wetter 483927, Prüfstand-Boxenlane 7.

| ID | Szene | Gegenstand | Ergebnis |
|---|---|---|---|
| T-34 | S-01 bis S-06 | `tools/validation/gameplay_baseline.lua`, alle zwölf Karts, zweimal | **PASS**: byte-gleich, 114 `GB`-Zeilen; alle Karts identische Werte |
| T-35 | S-01, S-02 | Gegenprobe gegen `tests/weather_handling_report.lua` (trocken) | **PASS**: Beschleunigung und Bremsweg gleich, Kurvenradius unter 2 % Abweichung |
| T-36 | S-06 | `tests/weather_handling_report.lua report`, zweimal | **PASS**: byte-gleich |
| T-37 | S-07 | Engine, `foundation-smoke`, Seed 731, 12 Fahrer, mit `cap_log`, Export `S5-04-S07-iron_chorus-headliner-731-r1` | **PASS**, Exit 0 (alle Pflichtfelder), Ergebnisse und 189 Ereignisse wie S5-03 T-27 |
| T-38 | Leistung | `perf_baseline.py … --rain`: Rennen 3 × 2 Auflösungen, Regen 1 × 2 | **PASS** (8 gültige Läufe), alle `disturbed` (Swap voll) |
| T-39 | Leistung | erster Versuch mit `nice -n 5`, 49,2 fps | **verworfen** (Selbststörung), als Hinweis abgelegt |
| T-40 | Strategie | `run_luajit.py tests/strategy_races.lua all` (sieben Szenarien) | **PASS** (alle Regeln gehalten), einmal gelaufen; Wiederholung NOT TESTED |
| T-41 | Gesamtgate | `./tools/validate --quick` | **PASS**, 265 s (516 Lua-Dateien, 1409 Python-Tests in 114 Dateien), kein Release-Gate |
| T-42 | Schutz | `sha256sum -c protected-paths.sha256`, `game.project`, `git diff 4a6bfc69 HEAD -- game game.project assets` | **PASS**: 0 Abweichungen, `game.project` `e2e0641a…` unverändert, Spielverzeichnisse ohne Änderung |

## 14. S5-05: verwendete Test-IDs (Beschleunigung und Bremsen)

Alle bei Commit `12ac83b6`, Spielverzeichnisse unverändert. Rohdaten in `baseline/S5-05-*`. Seed des Engine-Rennens 731; Reglerszenen ohne Zufall.

| ID | Szene | Gegenstand | Ergebnis |
|---|---|---|---|
| T-43 | L-01 bis L-07 | `python3 tools/validation/run_lua.py tools/validation/longitudinal_probe.lua`, zweimal | **PASS**: byte-gleich, 71 `LP`-Zeilen |
| T-44 | alle Karts | dasselbe Skript mit jedem der zwölf Karts | **PASS**: gleiche Zahlen (Hash gleich) |
| T-45 | Schutz Regler | `tests/gameplay.lua`, `tests/weather_gameplay.lua`, `tests/weather_hydro.lua`, `tests/zones.lua` | **PASS** (34 / 1568 / 24 / 24 Assertions) |
| T-46 | Eingabe | `tests/input_devices.lua`, `tests/controls_model.lua` | **PASS** (33 / 100 Assertions; analoge Gaswerte unverändert) |
| T-47 | 12-Fahrer-Rennen | `RIFF_EXTRA_CONFIG="racing.cap_log=1 racing.ai_telemetry=1" ./tools/defold foundation-smoke --difficulties headliner --laps 1`, Seed 731, Ist-Stand | **PASS**, 94 s, Zielzeiten 73,53 bis 81,35 s, Mika wie in S5-03/S5-04 |
| T-48 | A/B B-1 | dasselbe Rennen mit vorübergehender Ein-Zeilen-Variante, danach zurückgesetzt | **Ergebnis anders** (bis ±2,7 s, Plätze verschoben, Verteidigungen 3 → 0); Variante **nicht übernommen** |
| T-49 | Schutz | `sha256sum -c protected-paths.sha256`, `game.project`, `git diff 12ac83b6 -- game game.project assets` | **PASS**: 0 Abweichungen, `game.project` `e2e0641a…` unverändert, Spielverzeichnisse ohne Änderung |
| T-50 | Gesamtgate | `./tools/validate --quick` | **PASS**, 265 s (516 Lua-Dateien, 1409 Python-Tests in 114 Dateien), kein Release-Gate |

Nicht gefahren (`NOT TESTED`): Szenen mit dem Spieler in der Engine (Gamepad-Vollgas, Bremsen im Rennen), Bremsen und Landung in der Engine, Regenrennen in der Engine; Gas und Bremse sind in der Telemetrie nicht enthalten (`NOT MEASURED`, Lücke G-01).

### 14.1 Nachtrag S5-05: Änderungen am Spiel und ihre Prüfungen (nach Wunsch des Inhabers)

Endstand des Arbeitsbaums über `12ac83b6`. Rohdaten `baseline/S5-05-*`.

| ID | Gegenstand | Ergebnis |
|---|---|---|
| T-51 | `devcap.lua`: zwei Spalten `throttle`, `brake` am Ende jeder CAP-Zeile; Exporter und `tests/test_telemetry_export.py` (8 Tests, davon einer, der die Quelle von `devcap.lua` festnagelt) | **PASS**; Rennen Seed 731 exportiert 514 Samples mit 20 Spalten; ältere Logs (18 Spalten) ergeben leere Zellen und `throttle_brake` = `NOT MEASURED`; die anderen Leser indizieren von vorn und sind unberührt |
| T-52 | Pedale im Rennen (12 KI, Seed 731, 6168 Samples, vor den Controller-Änderungen) | Gas > 0 in 81,3 %, Bremse > 0 in 9,2 %, **beide zugleich: 0**; über 25,05 m/s (Boost) 869 Samples, davon 33 % mit Bremse |
| T-53 | `tests/longitudinal_feel.lua` (neu, 184 Assertions, Lua 5.4 und LuaJIT), in `lua_modules.py` CORE (137. Modul; `tests/test_validate_suite.py` angepasst) | **PASS** |
| T-54 | 13 Schutztests der KI auf dem Endstand, Vergleich mit einer Kopie von `12ac83b6` | **alle PASS**, Ausgaben mit Prüfzeilen gleich |
| T-55 | 12 analytische 3-Runden-Rennen, 2 Strecken × 6 Seeds, alt gegen Endstand | Rundenzeit +0,5 % (+0,35 ± 0,20 s), übrige Kennzahlen innerhalb ein bis zwei Standardfehlern (`S5-05-ab-multiseed-3laps.txt`) |
| T-56 | `strategy_races.lua all` (LuaJIT, sieben Szenarien, ein Seed je Szenario), `12ac83b6` gegen Endstand | **Regeln gehalten (Exit 0, keine Verletzung)**; Boxenbesuche je Szenario 0/0/5/11/18/12/4 → 0/0/0/12/16/11/1 (gesamt 50 → 40), Schadensereignisse gesamt 117 → 116 gleich; ob die Verschiebung der Besuche Zufall ist, ist nicht getrennt: Mehr-Seed-Prüfung `NOT TESTED` (O-26) |
| T-57 | `./tools/defold smoke`, `foundation-smoke` (Seed 731, 12 Fahrer) auf dem Endstand | **PASS** (fünf Fahrer, drei gültige Runden; 94,5 s) |
| T-58 | `./tools/validate --quick` auf dem Endstand | **PASS**, 266 s (nach der Anpassung der zwei Audio-Prüfungen; vorher FAIL in `test_audio_slide`, `test_audio_air`) |
| T-59 | `tests/audio_slide.lua`, `tests/audio_air.lua` (geändert) auf neuem **und** altem Stand | **PASS** auf beiden |
| T-60 | `sha256sum -c protected-paths.sha256`, `game.project` | **PASS**, 0 Abweichungen |

## 15. S5-06: verwendete Test-IDs (Lenkung und Controller-Latenz)

Start-Commit `6a98dbe7`, Arbeitsbaum; Rohdaten `baseline/S5-06-*`. Seed 731 (Engine-Smoke, fünf Fahrer, Iron Chorus), sonst Reglerszenen ohne Zufall (60 Hz).

| ID | Gegenstand | Ergebnis |
|---|---|---|
| T-61 | CAP-Spalte `steer` (21 Spalten; `devcap.lua`, `telemetry_export.py`, `tests/test_telemetry_export.py` 9 Tests): Engine-Smoke mit `racing.cap_log=1`, 10 270 Kart-Zeilen, alle mit 21 Spalten, Lenkwert −1,0 bis 0,96, Export 2054 Samples | **PASS**; `steering_value` jetzt MEASURED, Logs mit 18 oder 20 Spalten melden NOT MEASURED |
| T-62 | `tools/validation/steering_probe.lua` (ST-01..ST-06), Startkart und alle zwölf Karts | Ausgabe byte-gleich, alle zwölf Karts lenken gleich (`S5-06-steering-probe.txt`) |
| T-63 | `tests/steering_feel.lua` (neu, 175 Assertions, nach T-72: 186, Lua 5.4 und LuaJIT), in `lua_modules.py` CORE (138. Modul; `tests/test_validate_suite.py` angepasst); Gegenprobe: ein eingebautes Glättungsfilter im Controller lässt den Test rot werden | **PASS** |
| T-64 | `tools/validation/steering_demand.lua`: Lenkbedarf unter dem Totbereich je Strecke | 7,0 / 28,9 / 23,7 / 19,1 / 36,7 % der Länge (`S5-06-track-steer-demand.txt`), Schätzung aus dem Knotenzug |
| T-65 | `./tools/defold input-smoke` (Tastatur: Start, Beschleunigung, Drift/Boost, Pause/Resume, Recovery, Restart) | **PASS** |
| T-66 | `./tools/defold pit-gamepad-probe` (virtuelles uinput-Pad: Boxenbedienung, Boxengasse 15,65 s, Mindesttempo 12,3 m/s) | **PASS** |
| T-67 | `input_devices` (33), `controls_model` (100), `rewind_input`, `grid_tyre_input` (15), `pitstop` (174), `audio_engine_inputs` | **PASS** |
| T-68 | 13 geschützte KI-Tests (`ai_calibration`, `ai_perf`, `ai_race`, `ai_random`, `competitive_ai`, `pace_lab`, `race_pace_report`, `reactions_isolation`, `reactions`, `revenge`, `rivalry`, `weather_ai`, `weather_puddle_ai`) | alle Exit 0 (kein Spielcode geändert) |
| T-69 | `./tools/validate --quick` | **PASS**, 302 s (1412 Tests) |
| T-70 | `./tools/defold smoke` mit `racing.cap_log=1,racing.ai_telemetry=1` | **PASS** (fünf Fahrer, drei gültige Runden) |
| T-71 | `sha256sum -c protected-paths.sha256`, `game.project` (e2e0641a…) | **PASS**, 0 Abweichungen, unverändert |
| T-72 | Totbereich der Lenkung umgerechnet (`input_preferences.lua`, `02-driving-feel.md` 10.7): `tests/steering_feel.lua` 186 Assertions (Lua 5.4 und LuaJIT), `tests/input_devices.lua` (33) und `tests/settings_model.lua` (112) an die neue Rechnung angepasst, `audio_access_persistence`, `controls_model`, `grid_tyre_input`, `gameplay` | **PASS**; Probe `S5-06-steering-probe-before.txt` gegen `-after.txt`: nur die ST-04-Zeilen ändern sich |
| T-73 | Engine, virtuelles Pad, nach der Änderung: `pit-gamepad-probe` (Boxengasse 15,68 s, vorher 15,65 s), `settings-gamepad-smoke` (Achsen), `menu-gamepad-smoke`, `input-smoke` | alle **PASS** |
| T-74 | `./tools/validate --quick` nach der Änderung | **PASS**, 283 s (1412 Tests) |
| T-75 | `sha256sum -c protected-paths.sha256`, `game.project` nach der Änderung | **PASS**, 0 Abweichungen, unverändert |
| T-76 | O-26: `tests/strategy_races.lua` mit `STRATEGY_SEED` (zehn Seeds 731 und 101..109), sieben Szenarien, `12ac83b6` gegen Arbeitsbaum (LuaJIT, 140 Läufe), Auswertung `tools/validation/strategy_ab.py` | **PASS** (Regeln halten in allen Läufen); Boxenbesuche −1,4 ± 1,5 je Seed (nicht belegt), Szenarien gemischt, Rohdaten `baseline/S5-06-strategy-multiseed.txt` |
| T-77 | O-20: `tests/longitudinal_feel.lua` (189 Assertions, fünf neue für das Abklingen über der Obergrenze; Gegenprobe: die alte Zeile lässt „spent 11,62 < half 11,89 m“ rot werden), Lua 5.4 und LuaJIT; `longitudinal_probe` L-06 vergleicht jetzt neue gegen alte Form | **PASS** |
| T-78 | O-20: 20 gepaarte analytische KI-Rennen (Iron Chorus, Razorline Riot × Seeds 1..10, Headliner, 3 Runden), `f4d6a822` gegen Arbeitsbaum, `tools/validation/ai_ab.py` | Rundenzeit −0,2 % (|z| 0,6), Verteidigungen −3,9 %, Führungswechsel +1 %, alle < 2 Standardfehler (`O-20-ai-ab-20races.txt`) |
| T-79 | O-20: Strategie-Rennen, zehn Seeds × sieben Szenarien, Arbeitsbaum gegen `f4d6a822` (70 Läufe) | Regeln halten (alle Exit 0); Boxenbesuche +1,2 ± 1,9 je Seed (nicht belegt) (`O-20-strategy-multiseed.txt`) |
| T-80 | O-20: 13 geschützte KI-Tests auf dem Endstand | alle Exit 0 |
| T-81 | O-20: `./tools/validate --quick` | **PASS**, 266 s |
| T-82 | O-20: `./tools/defold smoke`, `foundation-smoke --difficulties headliner --laps 1` (Seed 731, 12 Fahrer, 93,1 s), `pit-gamepad-probe`; `sha256sum -c protected-paths.sha256`, `game.project` | **PASS**; 0 Abweichungen, unverändert |


## 16. S5-07: verwendete Test-IDs (Traktion, Reifen und Oberflächen)

Start-Commit `e9b6cdb6`, Arbeitsbaum; Rohdaten `baseline/S5-07-grip-probe.txt`. Reglerszenen ohne Zufall (60 Hz); Rennprobe Machine Reign, Headliner, `wet_day` (Wetter-Seed 42), Rennseed 731, zwölf Fahrer, ein menschlicher Eintrag mit KI-Steuerwerten, 28 s.

| ID | Gegenstand | Ergebnis |
|---|---|---|
| T-83 | `tools/validation/grip_probe.lua` (GP-01..GP-06): Grip-Matrix, haltende Kurve (Straße × Satz, mittlerer und voller Einschlag), Stetigkeit, sofortige Umschaltungen, Abschnittsränder der fünf Strecken, fehlende Daten | Ausgabe byte-gleich bei Wiederholung; Werte in `02-driving-feel.md` §12 |
| T-84 | `tests/grip_surfaces.lua` (neu, 22 758 Assertions, Lua 5.4 und LuaJIT), in `lua_modules.py` CORE (139. Modul; `tests/test_validate_suite.py` angepasst); Gegenprobe: eine Stufe von 0,05 in der Nässehaftung lässt den Test rot werden | **PASS** |
| T-85 | Menschlicher Eintrag und KI im nassen Rennen: Haftungsmultiplikator gleich Straßenhaftung × Reifen (3561 Stichproben, 300 des Menschen, außerhalb von Pfützen) | **PASS**, 0 Abweichungen |
| T-86 | Straßenbänder der fünf Strecken nach 3 min Niederschlag und nach 3 min Abtrocknen: Schritt quer über den Rand der Rennlinie, Schritt längs | quer ≤ 0,0004; längs 0 (drei offene Strecken), 0,117 / 0,039 (Cathedral of Ash), 0,213 / 0,296 (Frostfire Run), Abschnittsränder, O-30 |
| T-87 | `weather_gameplay`, `weather_hydro`, `tyre_damage`, `zones`, `surface_lines`, `weather_isolation`, `weather_dry_identity`, `pitstop`, `tyre_choice`, `weather_puddle_ai`, `weather_model`, `track_material` | alle **PASS** |
| T-88 | `./tools/validate --quick` | **PASS**, 280 s |
| T-89 | `sha256sum -c protected-paths.sha256`, `game.project` | **PASS**, 0 Abweichungen, unverändert; die 13 geschützten KI-Tests wurden nicht neu gestartet, weil kein Spielcode geändert wurde (ihr Code und die Fahrphysik sind byte-gleich zu `e9b6cdb6`) |

## 17. S5-07 Nachtrag: verwendete Test-IDs (Sichtvergleich, Engine-Wetter, volles Gate)

| ID | Gegenstand | Ergebnis |
|---|---|---|
| T-90 | Volles `./tools/validate` auf `d411a560`, erster Lauf | **FAIL** `iron_chorus_pit` (Boxenlinien-Bot 0 Schritte), 551 s; auf `12ac83b6` bei Pace 0,97 / 0,98 / 1,01 ebenfalls 0 (Test fragil, nicht die Physik) |
| T-91 | Ursache: Abstand des Bots zum ersten Punkt der Boxenlinie beim Einsetzen 6,89 / 7,01 / 7,15 m, Abwurfgrenze 7,0 m (`special.lua` `distance>r.width/2+3`); Test gehärtet (Einsetzen erst innerhalb `width/2+1`) in `iron_chorus_pit`, `razorline_pit`, `cathedral_pit` | sechs Paces auf beiden Ständen 904 bis 954 Schritte; die drei Tests **PASS** |
| T-92 | HUD-Ansage `ICE` (`present.lua`) und `tests/grip_surfaces.lua` Abschnitt 11 (22 761 Assertions), `hud_ui`, `hud_detail`, `hud_map`, `hud_tactics`, `ui_text_fit` | alle **PASS** |
| T-93 | Engine, Frostfire Run, Starkschnee, `weather_shots.py` (Software-Rasterisierung), Runde 2, 110 bis 128 s | Straßenzeile „SNOW ON ROAD“ bis 122 s, „ICE“ ab 125 s (`baseline/S5-07-ice-hud-sheet.jpg`) |
| T-94 | Engine-Wetterrennen (`weather_probe.py`, zwölf KI, 2 Runden, Seed 731): Machine Reign (Wetter-Seeds 1001, 1002), Frostfire Run (Starkschnee), Cathedral of Ash (Seeds 1001..1003) | 8 Rennen, **0 Rücksetzungen, 0 Fehler**; Zeiten +1,2 / +4,6 / +9,1 % gegen trocken (02 §12.6) |
| T-95 | `./tools/validate` nach den Änderungen | **PASS**, 584 s (Lua exit 0, 1463 Python-Tests OK) |
| T-96 | `./tools/defold smoke`; `sha256sum -c protected-paths.sha256`; `game.project` | **PASS**; 0 Abweichungen; unverändert |

## 18. S5-08: verwendete Test-IDs (Drift)

Start-Commit `9d392d0b`, Arbeitsbaum; Rohdaten `baseline/S5-08-*`. Reglerszenen ohne Zufall (60 Hz, ebener Boden, Startkart); Feldprobe: zwölf KI, Headliner, Rennseed 731, eine Runde Iron Chorus und Razorline Riot (analytisches Ersatzrennen); Engine: Smoke Iron Chorus, fünf Fahrer, drei Runden, Seed 731.

| ID | Gegenstand | Ergebnis |
|---|---|---|
| T-97 | `tools/validation/drift_probe.lua` (DP-01..DP-07): Einleitung, Halten, Ausleitung, Abbruch, Wetter und Verschleiß (35 Straßen-Satz-Paare), Flanken, Stetigkeit; Ausgabe byte-gleich | Werte in `02-driving-feel.md` §13 |
| T-98 | `tests/drift_feel.lua` (neu, 511 Assertions, Lua 5.4 und LuaJIT, 85 s), in `lua_modules.py` CORE (140. Modul; `tests/test_validate_suite.py` angepasst); Gegenprobe: ein `drift_start` in jedem Schritt statt je Flanke lässt den Test rot werden | **PASS** |
| T-99 | Ereignisstrom der zwölf KI-Karts (Iron Chorus, Razorline Riot): 48 Drifts, 52 Stufenereignisse, 28 Boosts | jedes Ereignis passt zum Kartzustand, 0 doppelt, jeder Drift endet |
| T-100 | Engine-Smoke mit `racing.cap_log=1`, `CAPEV`-Ereignisse | 84 `drift_start`, 84 `drift_boost`, 0 Duplikate |
| T-101 | `tools/validation/drift_ai_share.lua`: Anteil der KI-Driftschritte mit |Stick| unter 0,18 | 4,4 % (Iron Chorus), 28,4 % (Razorline Riot) |
| T-102 | `./tools/defold input-smoke` (Tastatur, geladener Drift und Boost beim Loslassen) | **PASS** |
| T-103 | `./tools/validate --quick` | **PASS**, 266 s |
| T-104 | `sha256sum -c protected-paths.sha256`, `game.project` | **PASS**, 0 Abweichungen, unverändert (kein Spielcode geändert) |

## 19. S5-09: verwendete Test-IDs (Kollisionen, Landungen, Recovery)

Start-Commit `f813bb62`, Arbeitsbaum; Rohdaten `baseline/S5-09-*`. Reglerszenen ohne Zufall (60 Hz, ebener Boden, Startkart, analytische Wandebene); Feldprobe zwölf KI, Headliner, Rennseed 731, 3 Runden; Engine: Defold 1.14.1 Debug, Xvfb mit Software-Rasterisierung (kein GPU-Test), Iron Chorus.

| ID | Gegenstand | Ergebnis |
|---|---|---|
| T-105 | `tools/validation/impact_probe.lua` (IP-01..IP-04): Wand (Streifwinkel 5° bis 90°, 5 bis 36 m/s, Lenken), Kartkontakte, Landungen, Stuck; Ausgabe byte-gleich | Werte in `02-driving-feel.md` §14 |
| T-106 | `tests/impact_feel.lua` (neu, 148 Assertions, Lua 5.4 und LuaJIT), in `lua_modules.py` CORE (141. Modul; `tests/test_validate_suite.py` angepasst); Gegenprobe: eine zu kleine Herausschiebung aus der Wand lässt den Test rot werden | **PASS** |
| T-107 | Recovery-Auslöser (`tests/impact_feel.lua` Abschnitt 4): Sturz aus der Welt, Stillstand (KI immer, Mensch mit AUTO RECOVERY, Mensch ohne Hilfe nicht, unter dem Limit nicht), Wächter (1 s jenseits der Barriere, 3 s im Gelände, in der Luft pausiert), Taste RECOVER | **PASS**; keine Gate-Gutschrift, kein Rundenverlust, Kart im Stand, fährt sofort wieder |
| T-108 | `tools/validation/contact_share.lua`: was Kartkontakte den KI-Karts nehmen (3 Runden, Seed 731) | Iron Chorus 18 Ereignisse, 1 sanfter Kontakt (6 %); Razorline Riot 28 Ereignisse, 0 |
| T-109 | `./tools/defold collision-probe` (Standardlauf, Bullet, echte Geometrie) | **PASS**, 391 Trials |
| T-110 | `collision_probe.py --abuse --boost` (476 Trials) und `COLLISION_KINDS=wallout` (67 Trials), je mehrfach, aktueller Stand gegen `12ac83b6` (eigener Bau) | 475 von 476 immer bestanden; `wallout_438` flackert: aktuell 4 von 6 FAIL, `12ac83b6` 3 von 6 FAIL (O-41, kein Befund von Sprint 5) |
| T-111 | `./tools/validate --quick` | **PASS**, 298 s |
| T-112 | `sha256sum -c protected-paths.sha256`, `game.project` | **PASS**, 0 Abweichungen, unverändert (kein Spielcode geändert) |

## 20. S5-10: verwendete Test-IDs (Federungsreaktion und Feedback)

Start-Commit `3797bcf6`, Arbeitsbaum; Rohdaten `baseline/S5-10-feedback-probe.txt`. Reglerszenen ohne Zufall (60 Hz); Rennsitzung Iron Chorus, Headliner, Seed 731, ein Mensch auf der Geraden, das Feld geparkt; Engine: Defold 1.14.1 Debug, Xvfb, Iron Chorus, fünf Fahrer.

| ID | Gegenstand | Ergebnis |
|---|---|---|
| T-113 | `tools/validation/feedback_probe.lua` (FB-01..FB-04): Gewichtsverlagerung, Seitenneigung und Landeneigung, Kamera (acht Szenen, drei SPEED-CAMERA-Modi), Ereignis-zu-Verbraucher (acht Szenen mit den echten Zuhörern) | 26 Zeilen, bis auf die CPU-Zeiten der Rennschritte byte-gleich |
| T-114 | `tests/feedback_sync.lua` (neu, 50 Assertions, Lua 5.4 und LuaJIT, 11 s), in `lua_modules.py` CORE (142. Modul; `tests/test_validate_suite.py` angepasst); Gegenprobe: ein doppelt gesendetes `land` lässt den Test rot werden | **PASS** |
| T-115 | Engine-Smoke mit `racing.cap_log=1,racing.ai_telemetry=1` (`CAPEV`, `CAPJUMP`, `CAPSPARK`) | 284 Ereignisse, 0 mit gleichem Ereignis/Fahrer/Zeit doppelt; 6 jump, 6 land, 6 jump_landing; je Landung höchstens ein Wölkchen; Wandstöße je ein `collision_wall` und ein `wall_scrape` |
| T-116 | `./tools/defold audio-smoke` (Engine, drei Runden, Null-Senke) | **PASS** |
| T-117 | `./tools/validate --quick` | **PASS**, 314 s |
| T-118 | `sha256sum -c protected-paths.sha256`, `game.project` | **PASS**, 0 Abweichungen, unverändert (kein Spielcode geändert; die 13 KI-Schutztests nicht neu gestartet) |
| T-119 | O-42/O-43 (auf Wunsch des Inhabers): `tests/feedback_sync.lua` Abschnitte 3b und 3c (616 Assertions, Lua 5.4 und LuaJIT): Landefederung (Versatz 0,28 bis 0,32 m, Einfedern unter 6 cm, eben nach unter 0,5 s, aus bei REDUCED MOTION, Höhen des Reglers bit-gleich, Bilder von 0,25 s und 1 s endlich), REDUCED MOTION lässt FULL wie LOW laufen (LOW und OFF unverändert, Kameraposition bit-gleich) | **PASS** |
| T-120 | Engine-Smoke nach den Änderungen; ein erster Lauf scheiterte mit `nan` in der Modellposition (Feder bei langer Bildzeit), nach Begrenzung der Schrittweite | **PASS**, 0 Fehlermeldungen |
| T-121 | `racers_view`, `ui_text_fit`, `settings_model`, `audio_access_persistence`, `ui_motion`; `./tools/validate --quick` | **PASS**, 320 s |
| T-122 | `sha256sum -c protected-paths.sha256`, `game.project` | **PASS**, 0 Abweichungen, unverändert |

## 21. S5-11: verwendete Test-IDs (Reifenverschleiß und Reifentypen)

Start-Commit `d9ca3ff9`, Arbeitsbaum; Rohdaten `baseline/S5-11-tyre-probe.txt` (Stand heute) und `baseline/S5-11-tyre-probe-12ac83b6-ironchorus.txt` (Stand vor Sprint 5, Iron Chorus). Reglerszenen ohne Zufall (60 Hz); Stints und Pace mit der solo fahrenden KI des Rundenprüfstands (Feld geparkt, KI-Stoppentscheidung aus), Wetter `wet_day` (Seed 42, Machine Reign) und `heavy_snow` (Seed 17, Frostfire Run), Rennseed 731; Linux/Fedora 44, Lua 5.4, kein Engine-Lauf.

| ID | Gegenstand | Ergebnis |
|---|---|---|
| T-123 | `tools/validation/tyre_probe.lua` TY-01: Mischungen, Daten, Verschleißquellen mit Rate je Sekunde und je Runde | `03-tire-and-pitstop-strategy.md` §1 und §2 |
| T-124 | TY-02 und TY-02b: Zustand am Ende jeder Runde eines Stints ohne Stopp (Iron Chorus 11 Runden, Razorline Riot 11, Machine Reign nass je Mischung 5, Frostfire Run Schnee je Mischung 5) | trocken 0,115 bis 0,148 je Runde, nass und Schnee bis 0,36; Satz leer nach 7 (Iron Chorus), 9 (Razorline Riot), 4 bis 5 (nass, Schnee) Runden |
| T-125 | TY-03: Rundenzeit mit festgehaltenem Zustand und Mischung (Iron Chorus, Razorline Riot) | +1,15 / +3,05 / +6,67 / +12,70 s (Iron Chorus 0,60 / 0,50 / 0,30 / 0,15), Plateau bei 12,8 s unter 0,15; falscher Satz +2,6 bis +3,5 s frisch |
| T-126 | TY-04: Stetigkeit und Vorzeichen über 3 Mischungen × 3 Straßen | größter Schritt je 0,005: Haftung 0,0040, Pace 0,0034; 0 Vorzeichenfehler |
| T-127 | TY-05: Bremsweg, Kreis und Drift je Zustand, passender und falscher Satz, trocken und nass 0,85 | 11,1 bis 13,5 m (trocken), 12,4 bis 14,6 m (nass); Drift 12,5° bis 24,4° (trocken), 15,4° bis 30,6° (nass); Kreis wird enger (Tempo sinkt) |
| T-128 | TY-06: Wechsel des Satzes (`tyres.reset`) | Zustand 1, Schaden, Reibung, Überlast weg, Satznummer plus eins, Mischung wie gewählt |
| T-129 | Vergleich mit `12ac83b6` (Iron Chorus: Stint und Pace) | Zustand je Runde gleich (0,852 / 0,719 ... gegen 0,852 / 0,720 ...), Pace höchstens +0,9 s; Sprint 5 hat den Verschleiß nicht verändert |
| T-130 | `tests/tyre_model.lua` (neu, 1473 Assertions, Lua 5.4 und LuaJIT), in `lua_modules.py` CORE (143. Modul; `tests/test_validate_suite.py` angepasst); Gegenprobe: ohne den Deckel `pace_loss_cap` wird der Test rot | **PASS** |
| T-131 | `./tools/validate --quick` | **PASS**, 309 s |
| T-132 | `sha256sum -c protected-paths.sha256`, `game.project` | **PASS**, 0 Abweichungen, unverändert (kein Spielcode und kein Reifenparameter geändert; die 13 KI-Schutztests nicht neu gestartet) |

## 22. S5-12: verwendete Test-IDs (Reifenschäden und Plattfüße)

Start-Commit `321423dc`, Arbeitsbaum; Rohdaten `baseline/S5-12-damage-probe.txt` (nach dem Eingriff, voller Lauf) und `baseline/S5-12-damage-probe-before.txt` (vor dem Eingriff). Reglerszenen ohne Zufall (60 Hz, kein Würfel im Modul); Referenzrunde mit der solo fahrenden KI des Rundenprüfstands (Feld geparkt, trocken, Iron Chorus und Razorline Riot, 3 Runden); Feldrennen mit 12 KI (Headliner, 3 Runden, Rennseed 731, Wetter stabil); Linux/Fedora, Lua 5.4 (kein LuaJIT, kein Engine-Lauf).

| ID | Gegenstand | Ergebnis |
|---|---|---|
| T-133 | `tools/validation/damage_probe.lua` DM-01: Auslöser und Formeln (Kollision, Landung, Hindernis, Abkürzung, Gras, ausgeleierter Satz) | `03-tire-and-pitstop-strategy.md` §8.1 |
| T-134 | DM-02: Feldrennen, jeder Schaden gegen das Ursprungsereignis des selben Ticks | Iron Chorus 4, Razorline Riot 8 Schäden, **0 Waisen**, 0 Wiederholungen in der Lücke; vorher und nachher gleich |
| T-135 | DM-03 A bis F: die ruhige Lücke (Treffer auf einem ausgeleierten Satz, nach Gras, nach einem Treffer, derselbe Kontakt 30 Ticks, zwei Karts) | A und C vorher **0,000**, nachher 0,500 (D-1); E, F, D unverändert (ein Kontakt ein Ereignis, jeder Kart einmal, Landen nach Wand zählt zum Vorfall) |
| T-136 | DM-03 G und H: Kart plus Wand im selben Tick, Wand auf einer Abkürzung (8 / 14 / 22 m/s), beide Reihenfolgen | vorher 0,100 / 0,100 / 0,100 und 0,100 / 0,227 / 0,500 je nach Reihenfolge, nachher in beiden Reihenfolgen 0,100 / 0,227 / 0,500 (D-2) |
| T-137 | DM-04: Folgen des Schadens (Haftung, Rutsch, Lenkung, Tempo, Traktion, Bremsweg, Drift, Gierrate, Verschleiß) bei 0 / 0,18 / 0,30 / 0,40 / 0,60 / 1,00 | §8.2: Bremsweg 11,1 bis 12,4 m, Drift 12,5° bis 17,7°, steuerbar bei 1,0 |
| T-138 | DM-05: Reparatur durch den Wechsel des Satzes, Fahrer in der Box, Fahrer im Ziel | Schaden 0,500 → 0,000, Ursache und Lückenzeit weg, Treffer 0,1 s danach voll 0,500; Box und Ziel 0,000 |
| T-139 | DM-06: Referenzrunde ohne Schaden (solo, 3 Runden, trocken) | 0 Ereignisse, Schaden 0,000, Gras 0,000, Überlast 0,000 (beide Strecken) |
| T-140 | `tests/tyre_damage.lua` (53 Assertions, davon 22 neu für D-1 und D-2; ohne den Eingriff rot) und `tests/tyre_model.lua` (Reset löscht `damage_incident`) | **PASS** (Lua 5.4) |
| T-141 | Nachbarn: `pitstop` (174), `tyre_choice` (2836), `weather_gameplay` (1568), `strategy_races` (Schadensszene: 3 Besuche, 3 Stopps, `damage_after_hit` 0,70, repariert), `tactics_highlights` (31), `hud_tactics` (162), `steering_feel` (186), `tyre_model` (1473) | **PASS** |
| T-142 | `./tools/validate --quick` (Lua 5.5 über `tools/validation/lua.py`, QA-Python 3.15.2 neu gebaut) | **PASS**, 271 s, Lua und Python exit 0 (erster Lauf mit Lua-5.4-Wrapper: 267 s, ebenfalls PASS) |
| T-143 | `sha256sum -c protected-paths.sha256`, `game.project` | **PASS**, 0 Abweichungen, `game.project` unverändert |
| T-144 | Engine: `COLLISION_KINDS=wall ./tools/defold collision-probe` (263 Wandtrials, `collision_probe.lua` loggt die Ereignisreihenfolge von Fahrer 1; Rohdaten `baseline/S5-12-engine-wall-order.txt`) | **PASS**, 263 Trials; `wall_contact` vor `significant_collision` in allen, 0 Umkehrungen; 17,2 m/s Wand = 0,335 WALL HIT (Formel 0,336); Gesamtschaden wächst über die Trials bis zur Grenze 1,0 (die Probe wechselt keinen Satz) |
| T-145 | LuaJIT: `tyre_damage` 53, `tyre_model` 1473, `pitstop` 174 | **PASS** |

## 23. S5-13: verwendete Test-IDs (Wetter und abtrocknende Ideallinie)

Start-Commit `53ccfd76`, Arbeitsbaum; Rohdaten `baseline/S5-13-wet-line-probe.txt` (nach dem Eingriff) und `baseline/S5-13-wet-line-probe-before.txt` (vor dem Eingriff; das Feldrennen dort ist das 5-Runden-Szenario `unstable` ohne Reifenwechsel, im Stand danach das 11-Runden-Szenario mit 17 Wechseln). Echter Manager, echte lokale Oberfläche und echte Grip-Tabelle einer echten Sitzung, 60 Hz, ein Pulk aus 12 Karts auf der Ideallinie (Abstand 1,5 s) für den Verkehr; Rennsaat 731, Schwierigkeit `headliner` (Sweeps) und `legendary_set` (Feldrennen), Wettersaaten 1 bis 6 (Sweep) und 5 / 11 (Einzelfälle); Linux/Fedora, Lua 5.5, kein Engine-Lauf. Felder: `weather_change {from,to}` (Zeitpunkt aus der Messung), `road_wetness`, Bänder `sec.wet[1/2]`, Grip-Tabelle `grip, brake, dry`.

| ID | Gegenstand | Ergebnis |
|---|---|---|
| T-146 | `tools/validation/wet_line_probe.lua` WL-01: Zustände, Leitern, Szenarien, Strecken, Zeiten | `03-tire-and-pitstop-strategy.md` §9.1 |
| T-147 | WL-02: Regenbeginn und Abtrocknen (4 Fälle × 2 Saaten, 5 Runden, 900 s Nachlauf) | §9.2: Linie 0 bis 64 s, Seite 11 bis 289 s bis unter 0,25 nach Regenende |
| T-148 | WL-03: Sweep über 138 Rennen (4 Strecken × 6 Szenarien × 6 Saaten) | 792 Ereignisse; 0 doppelte, 0 überholte Keyframes, höchstens 5 s Verspätung, kürzester Abstand 13 s; Gripschritt je Tick höchstens 0,0015, je Sekunde 0,0068; 0 Ticks nasser ohne Regen |
| T-149 | WL-03/WL-02 Anzeige: das HUD sagt „nass“ über einem trockenen Band | vorher bis 17 s je Rennen, nachher **0** (W-1) |
| T-150 | WL-04: dasselbe Kart auf und neben der Linie, SPEED/RAIN/FROST über der Nässe | §9.4: der RAIN-Satz schlägt den SPEED-Satz ab 0,5 Nässe; der SPEED-Satz passt auf der Linie früher |
| T-151 | WL-05: Neustart (gleiche Optionen, 297 Messpunkte, 0 Unterschiede), Boxengasse, Feldrennen Razorline Riot `rain_front` Saat 99, 11 Runden, 17 Reifenwechsel | Wetter-Tabellen dieselben Objekte, Fortschritt nie rückwärts, Teilnehmerarten gleich |
| T-152 | WL-06: Eingabe (Quelltextsuche ohne Kommentare, 400 s Wetter mit 8 Wechseln) | kein Treffer, Teilnehmerarten gleich |
| T-153 | `tests/wet_line.lua` (neu, 354 Assertions, 144. Modul in `lua_modules.py`; ohne W-1 rot) | **PASS** |
| T-154 | O-53/O-54 (Nachtrag): Gischt und Qualm-Prüfung lesen die Straße unter dem Kart, Spuren ab 0,25 | `tests/weather_gpu.lua` 729 Assertions (Gischt: Linie 0 gegen Seite wie Himmel; ohne den Eingriff rot), `tests/racers_tyres.lua` (Prüfung mit Kart), `tests/wet_line.lua` 354: PASS |

## 24. S5-14: verwendete Test-IDs (Rennlängen und Boxenregeln)

Start-Commit `7e524824`, Arbeitsbaum; Rohdaten `baseline/S5-14-race-length-probe.txt`. Echte Sitzung (`runtime.new`, echtes Profil ohne Rundenüberschreibung), echte Boxen- und Strategiemodule, 60 Hz, zwölf Fahrer (KI), ohne Telemetrie, Lua 5.5, kein Engine-Lauf. Rennsaaten 731, 732, 733, 734, 741, 742; Wettersaaten 3, 5, 8, 11, 12, 14, 21, 42, 99 (je Zeile in der Datei); Fahrer/Kart wie die Sitzung sie vergibt (alle zwölf KI-Fahrer der Strecke). Felder: `session.race.track.laps`, `race.drivers[i].laps / finish_time / lap_times / position`, `session.pit_log` (Runde, Grund, Zustand), `kart.tyres.condition`, Ereignisse `tyres_fitted` und `weather_change`.

| ID | Gegenstand | Ergebnis |
|---|---|---|
| T-155 | RL-01 Profilmatrix: Daten (`difficulties.json`) und 25 Sitzungen (5 Strecken × 5 Profile) | 3 / 5 / 7 / 9 / 11 Runden, 12 Fahrer, 0 Abweichungen; gemeinsame Streckendaten unverändert |
| T-156 | RL-02 Pflichtstopp-Suche in Daten und Code (ohne Kommentare) | kein Treffer; Rennmanager kennt keine Reifen/Stopps; `two_stop_laps` ungelesen (O-57) |
| T-157 | RL-02/03 Feldrennen Warm-Up (3 Strecken), Opening Act (5 Rennen), Headliner (3 Rennen) | 3/3, 4 von 5 und 2 von 3 Rennen ohne Stopp; die Rennen mit Stopps nur aus `DAMAGE` |
| T-158 | RL-04 Feldrennen Encore (4 Rennen), Legendary Set (3 Rennen) und 5 Gegenversuche ohne Strategie | Encore 0 bis 2 Stopps (11 bei Machine Reign), Legendary 9 bis 14 Besuche; Nutzen der Stopps bei 9 Runden 0 bis 7 s, bei 11 Runden rund 35 s; alle Rennen enden |
| T-159 | RL-03 Strategie an festgehaltenen Zuständen (Gate, 5 Profile) | frisch 0, Schlussrunde 0, Warm-Up 0; je länger das Rennen desto mehr fragen verschlissene Sätze |
| T-160 | RL-05 Sonderfälle: Handstopp Mitte, Anfang und Ende der letzten Runde, Rennende, Neustart | alle drei bedient, 3 Runden gezählt, Zeiten gleich Summe, Phase endet mit dem letzten Fahrer, Neustart IDENTISCH |
| T-161 | `tests/race_length.lua` (neu, 330 Assertions, 145. Modul in `lua_modules.py`; mit Pflichttrigger-Mutation und mit geänderter Rundenzahl rot) | **PASS** |

## 25. S5-15: verwendete Test-IDs (Boxeneinfahrt, Stellplatz und Ausfahrt)

Start-Commit `655e21c9`, Arbeitsbaum; Rohdaten `baseline/S5-15-pit-lane-probe.txt` (nach dem Fix) und `baseline/S5-15-pit-lane-probe-before.txt` (Störfälle vor dem Fix). Echte Sitzung, echte Gassen der fünf Strecken, zwölf KI-Fahrer, Lua 5.5, kein Engine-Lauf, kein Mensch. Rennsaaten 731 (und 977 auf Iron Chorus und Razorline), Wettersaat 11 `stable_clear`, Warm-Up, drei Runden.

| ID | Gegenstand | Ergebnis |
|---|---|---|
| T-162 | PL-01 die fünf Gassen: Länge, Bays, Zone, Merge, Gassentempo | 276 / 352 / 372 / 314 / 309 m; 10 / 6 / 6 / 12 / 12 Bays; Gassentempo überall 19,0 m/s |
| T-163 | PL-02 zwölf Fahrer wollen in Runde 1 zugleich (7 Rennen auf 5 Strecken) | 0 Verletzungen von V1..V6; ein Satz je bedientem Besuch; 0 doppelt gehaltene Bays; Rundenzählung und Zielzeit exakt; längste Zustände genau an den Grenzen der Daten (APPROACH 25,0, WAITING und REQUESTED 6,0) |
| T-164 | PL-02 Warteschlange (Razorline, Cathedral, 6 Bays) | 2 bis 4 Besuche je Rennen unbedient entlassen, niemand hängt; Anfahrt in den Spitzen 15 bis 25 s (O-65) |
| T-165 | PL-03/04 Verlust der Gasse in Anfahrt, Service, Ausfahrt (5 Strecken) | immer `RACING` nach 6,0 s, Bay frei; Eintrag vor dem Fix offen (3 von 3), nach dem Fix geschlossen (3 von 3, `lane_lost_at`, `aborted` genau ohne Satz) |
| T-166 | PL-04 201 Tastendrücke, Kontakt ohne Anfrage, sofort wieder bitten (5 Strecken) | Anfrage verfällt nach 6,0 s ohne Eintrag; Kontakt macht nichts (0 Besuche, keine Pace); zweiter Besuch hat eigenen Eintrag und genau einen Satz |
| T-167 | PL-02 Position und Zeit durch die Gasse (12 Läufe) | 0 Schritte rückwärts nach dem Merge; Plätze folgen den Zielzeiten; Tempo nach dem Merge 0,55 bis 0,63 des Feldes, nach 8 s 0,8 bis 1,0; KI folgt der Gassenroute noch 2,6 bis 9,0 s (O-61) |
| T-168 | PL-05 Einfahrt mit 33 und 22 m/s (Iron Chorus, Razorline) | 33 m/s: 23 m/s nach 10 m, 16,5 m/s nach 20 m; danach 0,8 des Limits; 22 m/s: 18,9 m/s nach 10 m |
| T-169 | `tests/pit_lane.lua` (neu, 69 Assertions, 146. Modul in `lua_modules.py`; ohne den Fix in Abschnitt 4 rot) | **PASS** |
| T-170 | Nachbarn `pitstop` 174, `pit_bay_route` 7763, `*_pit` je 77/78, `tactics_highlights` 31, `strategy` 33 | alle PASS |

## 26. S5-16: verwendete Test-IDs (Reifenwechsel, Servicezeit und Crew-Events)

Start-Commit `8666e824`, Arbeitsbaum; Rohdaten `baseline/S5-16-pit-service-probe.txt`. Echte Sitzung, echte Gassen der fünf Strecken, zwölf KI-Fahrer, 60 Hz, Lua 5.5; Rennsaaten 731 (und 977 auf Iron Chorus und Razorline), Wettersaat 11 `stable_clear`, Warm-Up, drei Runden; Engine nur `./tools/defold pit-shots`.

Eventfolge eines Besuchs (Zeit relativ zum Beginn des Service `0`, Dauer `D` 2,0 bis 4,0 s): `RIFF_PIT state=PIT_SERVICING` (0) → `tyres_fitted` (`0,74·D`, derselbe Tick, in dem `service_motion.sample(t).fitted` kippt) → Timer `D` → `pit_release` (`D + 0,5` bis `D + 3,5`, derselbe Tick wie `RIFF_PIT state=PIT_RELEASE`, Chef-Clip `chief_release`) → `PIT_EXIT` (+1,5 s) → `PIT_MERGE` → `pit_stop_done` (§11). Je Besuch genau ein `tyres_fitted` und ein `pit_release`.

| ID | Gegenstand | Ergebnis |
|---|---|---|
| T-171 | PS-01 Dauer und Zeitpunkt des Satzes (7 Rennen, 54 bediente Besuche) | Dauer 2,05 bis 3,94 s (Fenster 2 bis 4); Satz bei `0,74·D` auf 0,016 s (ein Tick) genau |
| T-172 | PS-02 Ereignisse und Crew | 54/54: ein `tyres_fitted`, ein `pit_release`, Chef-Release im Tick des Zustands, Steuerung in jedem Tick des Service gehalten, Kart steht; Markierung „Räder sitzen“ gleich Ereignis (0,000 s) |
| T-173 | PS-01 Freigabe | `D + 0,501` bis `D + 3,504` s (Haltegrenze 3,5 s); 20 von 54 Besuchen von einer vollen Gasse gehalten; Freigabe bis 5 m/s 1,50 bis 1,52 s (einzelne bis 4,07 s) |
| T-174 | PS-03/04 Rennzeit | Rundenzählung exakt, Zielzeit gleich Summe der Rundenzeiten (Fehler 0,000000 s), Fortschritt im Service unverändert, 0 Verletzungen S1..S5 |
| T-175 | PS-05 Rennende (Phase `finished`) mitten im Service (Iron Chorus, Razorline, Frostfire) | Zustand, Service und Satz stehen, 0 Ereignisse in 10 s Host-Schritten |
| T-176 | PS-06 neue Sitzung nach einem im Service verlassenen Rennen | sauber: alle `RACING`, Satz 1, kein Bay belegt, leeres Protokoll, eigene Bay-Tabelle |
| T-177 | `./tools/defold pit-shots` (Engine, Iron Chorus, Headliner, `heavy_rain`, Saat 731) | PASS: 9 von 9 Zuständen, Anfrage, Einfahrt, Freigabe beobachtet; Bild der Crew am Bay nicht belegt (O-67) |
| T-178 | `tests/pit_service.lua` (neu, 125 Assertions, 147. Modul; Mutationen `0,80` statt `0,74`, ohne Einmal-Wache `p.fitted`, ohne `release_check`: alle rot) | **PASS** |

## 27. S5-17: verwendete Test-IDs (Vorrenn-Reifenwahl und Pit-Empfehlungen)

Start-Commit `b3359ccf`, Arbeitsbaum; Rohdaten `baseline/S5-17-pit-advice-probe.txt`. Echte Sitzung, zwölf KI-Fahrer, der Mensch vom Autoplay gesteuert, 60 Hz, Lua 5.5; Rennsaat = Wettersaat = 1 bis 12 (Vorrennen) und 1 bis 4 (Rennen); Schwierigkeit `headliner`.

Folge bis zum angewandten Reifen: `tyre_choice.init` (Panel, Empfehlung = Vorauswahl) → `choice.select`/`input` (nur angebotene Sorten, bis GO) → erster Rennschritt `tyres.new(grid_tyres[id])`. Folge einer Meldung: `advisor.advise` (Rang 1 bis 6, `03` §13.2) → `advisor.assist` (Zwischenspeicher 0,4 s, Stempel) → `present.lua` (Zeile, Kicker, Hinweis) → bei einem Stopp `manager.next_set` (einmal je Besuch) → `tyres_fitted {driver_id, compound, from, damage}`.

| ID | Gegenstand | Ergebnis |
|---|---|---|
| T-179 | PA GRID (9 Läufe × 12 Saaten = 108 Rennen; Iron Chorus, Razorline, Machine Reign je `rain_front` und `storm`, Cathedral `rain_front`, Frostfire `snow_front` und `light_snow`) | Vorauswahl = Empfehlung (82 SPEED, 26 RAIN, nie FROST), gewählte andere Sorte steht beim Start am Kart, elf KI-Fahrer auf ihrem `grid_tyres`; 0 Verletzungen |
| T-180 | PA ADVICE PA1 (36 Rennen, 9360 s; Meldung über die Straße gegen den Aufruf der Gasse) | vorher 1555 s (16,6 %), 13 von 36 Rennen, bis 196 s; nachher Standard = Meldung, 0 Widersprüche (PA2) |
| T-181 | PA ADVICE PA3 und PA3b (Wechsel des Aufrufs / des Standards) | Aufruf 212 Wechsel, bis 17 je Rennen (25 Rennen); Standard nachher 127, in der Gasse einmal je Besuch gerechnet |
| T-182 | PA ADVICE PA4 (Wechsel der Meldungskennung) | 85 vorher und nachher (der Berater ist in seiner Regel unverändert); der verworfene Entwurf (Berater folgt dem Aufruf) in 10 Rennen: bis 18 statt 1 bis 6 |
| T-183 | Gate Abschnitt 5: gezeigter und montierter Satz | gleich (`tyres_fitted.compound` = NEXT SET); die Wahl des Menschen schlägt den Standard; eine neue Anfrage vergisst beide |
| T-184 | Gate Abschnitt 4: veraltete Meldung nach Zustandswechsel | ein Satz in diesem Tick: keine Meldung mehr; Schaden über die Schwelle in diesem Tick: die dringende Meldung sofort; Stopp-Anfrage, neue Runde, zurückgesetzte Uhr: keine alte Meldung; innerhalb 0,4 s bei gleichem Zustand dieselbe Antwort |
| T-185 | Gate Abschnitt 2/2b: Datenvertrag und Grenzen | 7 Meldungsarten mit Grund, Dringlichkeit und gültigem Reifen; Grenzen aus `pitstop.json`; Reihenfolge Schaden vor Straße vor Verschleiß; letzte Runde nie ein Stopp |
| T-186 | Gate Abschnitt 3: Streuung (960 Zustände: 5 Strecken-/Szenario-Paare × 6 Saaten × 4 Rennfortschritte × 4 Straßen × beide Sorten) | 324 Straßenmeldungen, davon 80 in Zuständen, in denen der Aufruf der Gasse eine andere Sorte nennt: der Standard ist immer die genannte Sorte; jede genannte Sorte ist angeboten |
| T-187 | `tests/pit_advice.lua` (neu, 2755 Assertions, 148. Modul; Mutationen: Standard jede Sekunde neu, Service ignoriert den gezeigten Standard, Standard ignoriert die Meldung, Zwischenspeicher ohne Stempel, Meldung ohne Sorte, Schwerer Schaden nicht vor allem: alle rot) | **PASS** |

## 28. S5-18: verwendete Test-IDs (Undercut, Overcut und Verkehr nach Pitout)

Alle Messungen: echte Sitzung der echten Laufzeit, zwölf Fahrer, Autoplay, analytischer Boden, ohne Engine; Wettersaat gleich Rennsaat; Rohzeilen in `baseline/S5-18-pit-tactics-probe.txt`. Die Fahrer der Verlustmessung sind 3, 7, 11 (Runden 2 bis 4), die KI-Strategie der Messung aus.

| ID | Messung | Ergebnis |
|---|---|---|
| T-188 | PT LOSS: Verlust der Gasse (Besuchszeit minus dieselbe Strecke mit Rennpace), 21 Stopps, 5 Strecken, Saaten 731 und 977 | 12,8 bis 16,0 s, Mittel 14,4 s; Iron Chorus 13,7 (4), Razorline 15,0 (6), Cathedral 15,2 (2), Machine Reign 13,9 (6), Frostfire 14,5 (3) |
| T-189 | PT LOSS: Wartezeit auf eine Bucht, Haltezeit der Crew | 0 s in allen 21 Einzelstopps (freie Gasse; Andrang NOT MEASURED, O-74) |
| T-190 | PT LOSS: Verlust in den Rundenzeiten (Boxenrunde gegen Median der Nicht-Stopper, abzüglich der Vorrunde) | Mittel 14,8 s (9,0 bis 21,3); mit der Folgerunde 12,6 s |
| T-191 | PT LOSS: geglaubter Verlust der Strategie minus gemessener Verlust, vorher | erster Stopp +12,8 s (+9,9 bis +14,7), zweiter +7,5 s, dritter +5,1 s |
| T-192 | PT RACE SUMMARY: 20 Rennen, 9 und 11 Runden, `stable_clear`, Saaten 731/741, alte (24–30 s) gegen neue (14–15 s) Werte: Stopps | 162 → 178 |
| T-193 | dasselbe: Fehler der Platzvorhersage (`expected_loss` minus Plätze 20 s nach dem Merge) | Mittel +0,18 → +0,07; Betrag 0,49 → 0,34; Fehler ≥ 3 Plätze 25 → 19 Stopps |
| T-194 | dasselbe: Median der Zielzeit je Rennen, neu minus alt | −0,8 s im Mittel (9 schneller, 5 langsamer, 6 gleich) |
| T-195 | dasselbe: Streuung der Stopprunden (Standardabweichung / verschiedene Runden je Rennen, 9 und 11 Runden) | 0,78 / 0,89 und 3,5 / 3,3 → 0,79 / 0,99 und 3,4 / 3,1 (unverändert) |
| T-196 | 5- und 7-Runden-Rennen (10 + 10), alt gegen neu: Stopps | 5 Runden 0 → 4 (3 Rennen); 7 Runden 20 → 28 (`TYRES` 8 → 18); Zielzeit −0,8 s im Mittel (5 schneller, 2 langsamer, 13 gleich) |
| T-197 | PT ROAD: Sortenwahl der Strategie auf der Rennstraße gegen die Kartstraße, 10 Läufe, alle 2 s jede KI | 44 von 34 018 Proben (0,13 %) unterschiedlich; Nässeunterschied bis 0,18 |
| T-198 | Gate Abschnitte 1 bis 3: Werte der Strecken innerhalb des gemessenen Bandes, Lernen, früh gegen spät stoppen, Verkehr am Ausgang | alle Strecken 12,5 bis 16,5 s; drei Stopps ziehen den Glauben auf 1 s an 14,1; Schwelle früh > spät; Kostenunterschied = Verkehr · `traffic_cost` |
| T-199 | Gate Abschnitte 4 bis 7: Undercut/Overcut, Wettersprung, Restschuld je Zustand, Protokoll | Rivale in der Bucht senkt den Vorteil; entfernter Rivale ändert nichts; nasse Straße: Bleiben teurer, Stopp wertvoller; Schuld nur fallend 1 → 0; Datensatz mit `plan_*` (KI), ohne (Mensch) |
| T-200 | `tests/pit_tactics.lua` (neu, 48 Assertions, 149. Modul; Mutationen: alte Gassenwerte, Verkehr nicht gezählt, Gasse schuldet im Warten nichts, Plan nicht im Protokoll: alle rot) | **PASS** |

## 29. S5-19: verwendete Test-IDs (situative KI-Boxenstrategien)

Alle Messungen: echte Sitzung der echten Laufzeit, zwölf Fahrer, Autoplay, analytischer Boden, ohne Engine; Profil = Schwierigkeit mit Rundenzahl (Encore 9, Legendary Set 11, Warm-Up 3); Rennsaat 731/741, Wettersaat je Szenario fest; Rohzeilen in `baseline/S5-19-pit-strategy-probe.txt`; kein Spielcode geändert.

| ID | Messung | Ergebnis |
|---|---|---|
| T-201 | PS RACE: 72 Rennen (20 konstant, 36 Wetterwechsel, 10 Schaden an Fahrer 4, 6 Warm-Up) | 72 von 72 beendet, 704 Stopps; Warm-Up 0 Stopps in 6 von 6 |
| T-202 | Stopps nach Grund in 56 Rennen ohne Schadenseinspritzung (Encore/Legendary, konstant/Wechsel) | 625 Stopps: TYRES 236, UNDERCUT 135, WEATHER 121, COVER 56, DAMAGE 77; Fahrer mit Stopp im Mittel 7,2 / 9,3 / 10,3 / 10,9 |
| T-203 | Bündel (≥ 4 Stopps, ≤ 5 s Abstand): Zahl, Anteil, Zusammensetzung | 45 Bündel, 283 von 625 Stopps (45 %), größtes 11, alle 45 in einer Runde; Vorteil im Bündel 12,3 s, Margin 3,5 s, Satz 0,12 auseinander, 83 % verschiedene Temperamente |
| T-204 | Aufenthalt in der Gasse nach Bündelgröße (466 Stopps) | 1: 26,6 s; 2 bis 3: 28,1 s; 4 bis 6: 28,8 s; 7+: 27,0 s (Mittel), größter Wert 38,5 s |
| T-205 | Gegenversuch ohne Wahrnehmungsfehler (13 gepaarte Rennen) | Stopps 116 gegen 116; Standardabweichung der Stopprunden 0,83 gegen 0,87; verschiedene Stopprunden 3,4 gegen 3,0; größtes Bündel 4,7 gegen 5,2; 128 von 156 Fahrer-Rennen mit denselben Stopprunden |
| T-206 | Schaden an Fahrer 4 (10 Rennen, Satz 0,8 in Runde 2) | 10 von 10: Stopp mit `DAMAGE` in Runde 3; Stopps der anderen vor diesem Stopp in 5 von 10 gleich (Rennphysik, 15.4) |
| T-207 | Bedauern der Sorte (130 s nach dem Merge, 36 Wetterrennen, 443 Stopps) | montiert 0,016, Straße jetzt 0,018; rain_front 0,025 / 0,017, unstable 0,001 / 0,011, snow_front 0,005 / 0,025, clearing_snow 0,029 / 0,027 |
| T-208 | Stopps mit Bedauern ≥ 0,1 | 14 von 443 (3,2 %), alle `rain_front`, Regenreifen bei trockener Straße, fünf davon `DAMAGE` |
| T-209 | Gate Abschnitt 1 und 2: gelesene Felder, Wahrnehmungsband | nur `risk`, `patience`, `stubborn`, `composure`, Wetterfertigkeit; nichts geschrieben; Margin der gleichen Fahrer streut höchstens `margin_noise`; Vorteil höchstens der Wert eines 10-%-Fehlgefühls (+ 2 s) |
| T-210 | Gate Abschnitt 3 bis 7: Schaden isoliert, Nachbarn, Warm-Up, Wettervertrauen, Gründe | Schaden von Fahrer 4 ändert nur die Entscheidung von 3 und 5; Warm-Up ohne Stopp (außer Schaden); vorsichtiger Fahrer vertraut der Prognose höchstens so weit wie der kühne; jeder Grund benannt, `pit` = Vorteil über Margin |
| T-211 | `tests/pit_individual.lua` (neu, 141 Assertions, 150. Modul; Mutationen: zusätzliches Merkmal gelesen, großes Wahrnehmungsrauschen, Schreiben in den Fahrer, Schaden eines Fahrers wirkt auf alle: alle rot) | **PASS** |


## 30. S5-20: verwendete Test-IDs (Streckeninventar und Elementkatalog)

Alle Messungen: echte Strecken, echte Laufzeit, zwölf Fahrer, Autoplay; Start-Commit `f2eca270`; kein Spielcode geändert. Rennen: Lua 5.5, analytischer Boden, ohne Engine; Engine: Defold 1.14.1 Debug, Xvfb, Bullet. Rennsaat 731/741, Wettersaat 11 (klar), 21 (`rain_front`), 41 (`snow_front`). Rohzeilen in `baseline/S5-20-track-elements-{register,census,approach,engine}.txt`; Auswertung in `04-shortcuts-and-jumps.md`.

| ID | Messung | Ergebnis |
|---|---|---|
| T-212 | TE TRACK/SHORTCUT/RAMP: Register aus den fünf gebauten Strecken | 11 Abkürzungen (4 Brücken mit Sprung, 1 Brücke ohne Sprung `high_road`, 6 Korridore), 16 Rampen = 6 Paare + 4 Routensprünge; Plätze A/B: 9 von 10 Abkürzungen, 9 von 10 Sprüngen; fehlt: Razorline Riot B (Abkürzung), Iron Chorus B (Sprung) |
| T-213 | TE CENSUS RACE: 30 Rennen (Headliner 731/741 klar, Legendary Set 731/741, Warm-Up 731, Wetter Headliner 731 an fünf Strecken) | 30 von 30 beendet, zwölf Fahrer, Profil-Rundenzahl; 130 Wandkontakte, 18 Wiederherstellungen |
| T-214 | TE CENSUS ROUTE: Nutzungsquote je Route (Summe 6 Rennen, 552 Durchfahrten) | 63 bis 83 % bei zehn Routen (Warm-Up 14 bis 89 %); `maintenance_cut` **1 %** (7 von 552) |
| T-215 | Sektorzeit Straße gegen Route (Gate vor dem Einstieg bis Entry-Gate) | Unterschied +0,48 bis +3,68 s, `high_road` **−0,26 s**; Hellfire Leap Sturz-Sektor 19,68 s (+8,8 s gegen die Straße) |
| T-216 | Fehlschläge nach Wetter | Hellfire Leap 16 von 424 (Schnee 9 von 60, klar 7 von 364); Broken Gallery 8 von 61 im Regen, 0 klar; Backstage Cut 1 (Regen); High Road 1 (Schnee) |
| T-217 | TE CENSUS RAMP: Abflüge und Landungen | `*_normal` 98 bis 100 % sauber; `*_risk` perfekt: kicker 99 %, bell 98 %, valhalla 96 %, gap 89 %, hammer 78 %, speaker 74 % (Abflüge Risiko 26 bis 133 je Strecke) |
| T-218 | ENGINE: `track_elements_engine.py`, 11 Routen × 4 Läufe | alle elf Routen sauber abgeschlossen (Gewinn +0,91 bis +3,29 s); jede Sprungroute fällt bei 12 m/s und bei schrägem Anlauf; Korridore bleiben langsam befahrbar |
| T-219 | ENGINE: `cut_probe.py` auf den vier Sprungrouten | 4 von 4 PASS, 68 von 68 Szenarien; sauberer Sprung +2,16 / +1,78 / +1,77 / +3,29 s; absichtlicher Sturz bei 10 m/s kostet 4,54 / 4,84 / 5,82 / 11,35 s |
| T-220 | TE APPROACH: Fenster zwischen Gate und Mundloch (Legendary Set, 731, 4 Runden, 48 Fenster je Route) | 18 bis 39 m bei zehn Routen, **6 m bei `maintenance_cut`** (geplant 45 von 48, auf der Route 4 von 48) |
| T-221 | `tests/track_elements.lua` (neu, 285 Assertions, 151. Modul; Mutationen: Mundloch-Ausnahme entfernt, zusätzliche Abkürzung erwartet, dritte Sprungstelle erwartet, Routenlänge umgekehrt, Landetempo-Grenze verschärft: alle rot) | **PASS** |

## 31. S5-21: verwendete Test-IDs (Iron Chorus, Abkürzungen und Sprünge einzeln)

Start-Commit `77857f7a`; kein Spielcode geändert. Engine: Defold 1.14.1 Debug, Xvfb (CPU-Rasterizer), virtuelles Xbox-Gamepad (uinput), Fixture `game/main/cut_probe.lua`, Fahrer 1 des Prüfstands, andere Karts geparkt, Trockenreifen ohne Verschleiß, Wetter klar oder erzwungener Starkregen. Rennen: Lua 5.5, zwölf Fahrer, Autoplay, Rennsaat 751/761/771, Wettersaat 11 und 21 (`rain_front`). Rohzeilen in `baseline/S5-21-iron-chorus-{ramps,ramps-rain,risk-late,routes,routes-rain,census}.txt`; Auswertung in `04-shortcuts-and-jumps.md` §10.

| ID | Messung | Ergebnis |
|---|---|---|
| T-222 | ENGINE Pad: `amp_cut`, `backstage_cut` (22 m/s, 36 m vor dem Mundloch; sauber, mit Lenkwackeln, Straße als Referenz) | beide `complete`, 0 Wände, 0 Wiedereinstiege; Gewinn +1,95 s (A) und +3,00 s (B); Lenkwackeln ±0,03 s |
| T-223 | ENGINE Pad im Starkregen: dieselben Routen | `complete`, Gewinn +2,00 s (A) und +3,34 s (B) |
| T-224 | ENGINE Pad: `speaker_normal` bei 12/15/18/20/21/22/25 m/s und `a10`/`a20`/`late` | Landezone ab 20 m/s (18 m/s: 25,8 m, 0,2 m zu kurz); sauber, 0 Wände, 0 Wiedereinstiege; Zeit ±0,0 s gegen die Straße; Flugzeit 1,17 s, Aufprall 10,9 m/s |
| T-225 | ENGINE Pad: `speaker_risk`, dieselben Fälle | perfekt ab 21 m/s (20 m/s: 37,0 m, 1 m zu kurz); −0,2 s gegen die Straße; Flugzeit 1,57 s, Aufprall 14,6 m/s; `a20` und `late` je eine Wand, alle perfekt |
| T-226 | ENGINE Pad Starkregen: beide Rampen `s22 s25 a20 late` | normal 4 von 4 sauber ohne Wand; risk `s22 s25 a20` perfekt (`a20` eine Wand); **`late` 4 von 4 mit Wiedereinstieg `stationary`** (trocken 4 von 4 ohne) |
| T-227 | Gates/Runden: `credited` in allen Rampenläufen | `16-17` in allen Läufen; Routen `complete` bis zum Folge-Gate |
| T-228 | CENSUS: sechs Rennen Iron Chorus (Headliner 751/761/771 klar, 751/761 Regen, Encore 751) | 6 von 6 beendet, zwölf Fahrer; `amp_cut` 63 bis 77 %, 0 Fehler in 375 Einfahrten; `backstage_cut` 64 bis 77 %, 7 Wandfehler in 379 Einfahrten (alle im Regen); Gewinn +1,5 bis +2,2 s |
| T-229 | CENSUS Rampen: Abflüge | normale Rampe 100 % sauber; Risiko perfekt 76 % trocken (52 von 68), 70 % Regen (19 von 27) |
| T-230 | Bilder 1280 × 720 und 1280 × 800: Rampen und Einfahrten beider Abkürzungen (28 Bilder, lokal) | Wegmarken lesbar (08 §2); HUD-Doppelzeile O-83 |
| T-231 | `tests/track_elements.lua` mit Iron-Chorus-Pin (287 Assertions); Mutation Breite 9,0 | PASS; Mutation rot |

## 32. S5-22: verwendete Test-IDs (Razorline Riot, Abkürzung und Sprünge einzeln)

Start-Commit `230895f8`; kein Spielcode geändert. Engine: Defold 1.14.1 Debug, Xvfb (CPU-Rasterizer), virtuelles Xbox-Gamepad (uinput), Fixture `game/main/cut_probe.lua`, Fahrer 1 des Prüfstands, andere Karts geparkt, Trockenreifen ohne Verschleiß, Wetter klar oder erzwungener Starkregen. Rennen: Lua 5.5, zwölf Fahrer, Profil-Reifen mit Boxenstopps.

| ID | Messung | Ergebnis |
|---|---|---|
| T-232 | ENGINE Pad: `catwalk_cut` 22/25/18/14/10 m/s, Lenkwackeln, Straße als Referenz | complete bei 22/25/18 (Gewinn +1,75 / +1,57 / +2,05 s), `failed:recovery` bei 14 (−0,85 s) und 10 m/s (±0,0 s); Wände 0 / 0 / 0 / 1 / 1 |
| T-233 | ENGINE Pad: seitlicher Versatz 1,5 bis 9 m, Schrägeinfahrt Versatz 2 bis 12 m auf 14 m | 5 von 5 und 4 von 5 complete (Versatz 9 m mit 1 Wand), 12 m Wiedereinstieg mit 3 Wänden |
| T-234 | ENGINE Pad Starkregen: Catwalk Cut 22/18/14 m/s, Referenz, seitlich 3 m | complete, complete, `failed:recovery`; Referenz bei 22 m/s mit 2 Wandkontakten |
| T-235 | ENGINE Pad: `kicker_normal` und `kicker_risk` bei 12/15/18/20/21/22/25 m/s, `a10`, `a20`, `late` | normal sauber ab 15 m/s (14 nicht), risk perfekt ab 19 m/s (18 nicht); 0 Wiedereinstiege; risk −0,2 s (22) / −0,1 s (25); Flugzeit 1,00 / 1,38 s |
| T-236 | ENGINE Pad Starkregen: beide Rampen `s20 s22 a20 late`, risk `late` 4 Wiederholungen | alle sauber beziehungsweise perfekt, 0 Wiedereinstiege |
| T-237 | Gates/Runden: `credited` in allen Rampenläufen | `2-3` in allen Läufen; Routen `complete` bis zum Folge-Gate |
| T-238 | CENSUS: sechs Rennen Razorline Riot (Headliner 751/761/771 klar, 751/761 Regen, Encore 751) | 6 von 6 beendet; `catwalk_cut` 69 bis 74 % trocken, 70 bis 71 % Regen, 0 Fehler in 371 Einfahrten; Gewinn +1,0 bis +1,4 s trocken, +1,7 bis +1,8 s Regen |
| T-239 | CENSUS Rampen: Abflüge | normale Rampe 413 von 419 sauber; Risiko 92 von 96 perfekt; Absprünge des Routensprungs 371 von 371 Einfahrten |
| T-240 | Bilder 1280 × 720 und 1280 × 800, ein Bild je Lauf (22 Bilder, lokal) | Wegmarken lesbar (08 §3); HUD-Hinweis überdeckt den Helm bei 1280 × 800 (O-86) |
| T-241 | `tests/track_elements.lua` mit Razorline-Pin (289 Assertions); Mutation Breite 4,5 | PASS; Mutation rot |
| T-242 | ENGINE Pad: Catwalk Cut 15/16/17 m/s und Sturz auf der Basis von S5-20 (Start 14/10 m/s, danach 22 m/s) | 17 complete (Absprung 17,0 m/s), 16 `failed:deck`, 15 `failed:recovery`; Sturz 12,55 / 14,47 s gegen Straße 8,85 s = −3,70 / −5,62 s |
| T-243 | ENGINE Pad: Kicker-Feinläufe `kicker_normal` 13/14, `kicker_risk` 19 m/s | normal 13 und 14 ohne Landezone, risk 19 perfekt |
| T-244 | Bilder S5-21 neu: Iron Chorus, beide Größen, ein Bild je Lauf (26 Bilder, lokal) | Wegmarken aus 08 §2 bestätigt; HUD-Hinweis über dem Helm (O-86) |
| T-245 | HUD-Prüfungen nach der Verschiebung (`hud_model`, `hud_ui`, `hud_shapes`, `hud_map`, `hud_detail`, `hud_tactics`) | PASS (hud_ui prüft BC/TC frei bei 1280 × 720) |

## 33. S5-23: verwendete Test-IDs (Cathedral Circuit, Abkürzungen und Sprünge einzeln)

Start-Commit `bcbd07a9`; kein Spielcode geändert. Engine: Defold 1.14.1 Debug, Xvfb (CPU-Rasterizer), virtuelles Xbox-Gamepad (uinput), Fixture `game/main/cut_probe.lua`, Fahrer 1 des Prüfstands, andere Karts geparkt, Trockenreifen ohne Verschleiß, Wetter klar oder erzwungener Starkregen. Rennen: Lua 5.5, zwölf Fahrer, Profil-Reifen mit Boxenstopps.

| ID | Messung | Ergebnis |
|---|---|---|
| T-246 | ENGINE Pad: `cloister_cut` 22/25/18/14/10 m/s, Lenkwackeln, Versatz 1,5 bis 9 m, Schrägeinfahrt Versatz 2 bis 12 m, Straße als Referenz, Sturzbasis S5-20 | 23 von 23 complete, 0 Wände, 0 Wiedereinstiege; Gewinn +1,69 s (22 m/s) |
| T-247 | ENGINE Pad Starkregen: `cloister_cut` 22/18/14 m/s, seitlich 3 m | complete, 0 Wände; Gewinn +1,65 / +1,92 s |
| T-248 | ENGINE Pad: `broken_gallery` 22/25/18/17/16/15/14/10 m/s, Lenkwackeln, Versatz 1,5 bis 9 m, Schrägeinfahrt 2 bis 12 m, Sturzbasis S5-20 | complete ab 16 m/s (Absprung 16,4), `failed:deck` bei 15 und darunter; Gewinn +3,00 s; Sturz −2,00 / −4,45 s; Schrägeinfahrt 12 m: Route nicht gutgeschrieben, 1 Wand |
| T-249 | ENGINE Pad Starkregen: `broken_gallery` 22/18/17/16/15/14 m/s, seitlich 3 m | complete ab 16 m/s, `failed:deck` bei 15 und 14; Gewinn +2,98 / +3,55 s |
| T-250 | ENGINE Pad: `gap_normal`, `gap_risk`, `bell_normal`, `bell_risk` bei 12/14/15/16/17/18/19/20/21/22/23/25 m/s, `a10`, `a20`, `late`, Referenz Straße 22/25 m/s | Fenster Gap 16 / 20, Bell 18 / 20 m/s; normal ±0,0 s, Risiko Gap ±0,0 s und Bell −0,3 s; Flugzeit 1,13 / 1,57 und 1,15 / 1,63 s |
| T-251 | ENGINE Pad Starkregen: beide Paare `s20 s22 a20 late` | normal 8 von 8 sauber, Risiko 8 von 8 perfekt, 0 Wiedereinstiege |
| T-252 | ENGINE Pad: Anfahrt durch das Pendel (`RAMP_BEFORE=125`) zum Bell, normal und Risiko, Referenz | 10,7 / 10,3 / 10,6 s; keine Wand; Pendelwirkung nicht erhoben (nachgemessen in §34, T-257..T-261) |
| T-253 | ENGINE Regression: `track_elements_engine.py` und `./tools/defold cut-probe --track cathedral_of_ash` | PASS; Zahlen identisch zu S5-20 (+0,91 / +1,78 s, Sturz 4,84 / 3,37 s) |
| T-254 | CENSUS: sechs Rennen Cathedral Circuit (Headliner 751/761/771 klar, 751/761 Regen, Encore 751) | 6 von 6 beendet; 0 Fehler in 395 Einfahrten am Kreuzgang; Broken Gallery 16 Stürze in den zwei Regenrennen (alle vor dem Absprung); Gap normal 418 von 418, Gap Risiko 95 von 108, Bell normal 396 von 396, Bell Risiko 93 von 96 |
| T-255 | Bilder 1280 × 720 und 1280 × 800, ein Bild je Lauf (28 Bilder, lokal) | Wegmarken lesbar (08 §4); O-94 |
| T-256 | `tests/track_elements.lua` mit Cathedral-Rampen-Pin (293 Assertions); Mutation Breite 8,5 | PASS; Mutation rot |

## 34. S5-23 Nachtrag (O-93, O-94): Pendel, Gargoyles, Hinweiszeile

Auf Auftrag des Inhabers am 2026-12-03, nach dem Commit `38fcd7cd`. Gleiche Umgebung wie §33.

| ID | Messung | Ergebnis |
|---|---|---|
| T-257 | ENGINE Pad: `ramp_probe.py hazard bell_pendulum <Spur> 60..124` (9 Phasen je Spur, Spuren +4,2 / +5,0 / −1,0 / 0,0) | Treffer 5 / 4 / 0 / 0 von 9; Tempo nach dem Treffer meist unter 2 m/s |
| T-258 | ENGINE Pad: `ramp_probe.py hazard gargoyle_1 <Spur> 60..124` (Spuren 0,0 / +6,0 / −6,0) | 0 Treffer auf 0,0; −6,0: 4 Treffer von `gargoyle_2`; +6,0: 2 Treffer, 7 Läufe ungültig (Pad bleibt bei 60,6 / 315,2 stehen) |
| T-259 | ENGINE Pad: Anfahrt zu `bell_normal` mit gehaltener Spur +5,0 (`RAMP_HOLD_LANE=1`, `RAMP_BEFORE` 125..189) gegen die Straße | 4 von 9 Treffer, +0,1 / +0,3 / +0,8 / +0,8 s, alle Landungen `clean`, Gates 19-20-21 |
| T-260 | ENGINE Pad: Anfahrt mit der bisherigen Spur, `bell_normal` und `bell_risk` (`RAMP_BEFORE` 125..189) | 0 Treffer in 11 Läufen |
| T-261 | CENSUS: vier Rennen Cathedral Circuit mit Zähler `hazard_hit` (Headliner 751/761/771, Encore 751, klar) | `bell_pendulum` 1 Treffer bei 276 Absprüngen; `gargoyle_2` 1; `ruin_fall_2` 3 |
| T-262 | HUD: Hinweiszeile mit Unterlegung, Bilder 1280 × 720 und 1280 × 800 (Kreuzgang), `tests/hud_ui.lua` 1579, `hud_detail` 23, `hud_tactics` 162, `hud_shapes` 53, `hud_model` 192 | Zeile über dem Helm, Unterlegung sichtbar, Farbe heller; alle PASS |
| T-263 | ENGINE Pad: `ramp_probe.py hazard gargoyle_1 5.0 60..124` (9 Phasen) und Spur 5,6 (Start 108 / 116) zur Klärung von O-96 | Spur +5,0: 3 Treffer von `gargoyle_1` (Tempo danach 14,7 bis 0,27 m/s), 9 von 9 am Ziel, keine Rückholung; Spur +5,6: 1 bzw. 19 Rückholungen am Schutthaufen `debris_2` |
| T-264 | Rechnung aus `track.json`: Kollisionsboxen aller Landmarken gegen die Fahrbahnbreite (Knoten, Ecken in der Straßenachse) | drei Boxen ragen in die Fahrbahn: `debris_2` 1,4 m, `debris_3` 1,1 m, `debris_4` 1,6 m; alle anderen nicht |
| T-265 | Rechnung aus `track.json` nach der Verschiebung: Kollisionsboxen der vier `debris_*` gegen die Fahrbahnbreite | `debris_1` 0,25 m, `debris_2` 0,6 m, `debris_4` 0,27 m außerhalb des Asphalts; `debris_3` (Säule) 1,13 m darin (gewollt) |
| T-266 | ENGINE Pad: `ramp_probe.py hazard gargoyle_1 6.0 60..124` nach der Verschiebung | 9 von 9 am Ziel (vorher 2 von 9 und 7 mal 19 bis 20 Rückholungen); je 1 Rückholung hinter dem Ziel-Knoten; Zeilen in `baseline/S5-23-cathedral-gargoyle-lane6-after-move.txt` |
| T-267 | ENGINE Regression nach Neuaufbau: `./tools/defold cut-probe --track cathedral_of_ash` und Pad auf `cloister_cut` | CUT PROBE PASS: 17 Szenarien; `cloister_cut` `complete` (gate_t 5,37 s) und Straße `open` (7,00 s) |
| T-268 | `./tools/validate --quick` (nach `./tools/assets build --track cathedral_of_ash`), `./tools/defold build`, `./tools/defold smoke`, Manifest `protected-paths.sha256` | validate rc 0 (270 s, 1412 Python-Tests); smoke PASS (fünf Fahrer, drei Runden); 0 Abweichungen. Davor, mit dem alten Neubau: Fehler „GLB geometry stale“ (erwartet) |
| T-269 | HUD: Info-Zeile (Abschnitt `CLOISTER`) mit Unterlegung, 20 px, hellere Farbe, Bild 1280 × 720 | gut lesbar; `hud_ui`, `hud_detail`, `hud_tactics` PASS |

## 35. S5-24: verwendete Test-IDs (Thunderforge, Abkürzungen und Sprünge einzeln, Korrektur O-78)

Start-Commit `b44cdf43`. **Ein** Spieleingriff: `game/core/ai/special.lua` (`entry_ready`, O-78, vom Inhaber freigegeben). Engine: Defold 1.14.1 Debug, Xvfb (CPU-Rasterizer), virtuelles Xbox-Gamepad (uinput), Fixture `game/main/cut_probe.lua` (neu: `hazards=` im Routenergebnis), Fahrer 1 des Prüfstands, andere Karts geparkt, Trockenreifen ohne Verschleiß, Wetter der Probe: Thunderforge zeigt in allen Bildern leichten Regen (sein Standardwetter), die Läufe `dry` sind die Läufe ohne erzwungenen Starkregen, `heavy_rain` mit `RIFF_EXTRA_CONFIG=racing.weather_state=heavy_rain`. Rennen: Lua 5.5, zwölf Fahrer, Profil-Reifen mit Boxenstopps. Rohzeilen: `baseline/S5-24-thunderforge-*.txt`.

| ID | Messung | Ergebnis |
|---|---|---|
| T-270 | CENSUS Vorher: 20 Rennen (fünf Strecken × Saat 731/741 × Headliner/Legendary Set, Wettersaat 11 klar) mit neuer Zeile `DIGEST` (Platz, Zielzeit mit 17 Stellen, Wände, Wiedereinstiege, Runden, beste Runde je Fahrer, Tickzahl) | 20 von 20 beendet; Tunnel auf Thunderforge 0 / 3 / 1 / 3 Einfahrten (0 bis 2 %); Zeiten stimmen mit S5-20 überein (Headliner 731: 696,8 s) |
| T-271 | UNIT `tests/thunderforge_cuts.lua` mit und ohne `entry_ready` (Mutation: `git stash` der Korrektur) | mit: PASS (83 Prüfungen, davor 70); ohne: rot bei `maintenance_cut: the gate before the entry gate makes the AI ready exactly when that gate is at the mouth` |
| T-272 | CENSUS Nachher: dieselben 20 Rennen mit der Korrektur | 20 von 20 beendet; **16 von 16 Rennen der vier anderen Strecken `DIGEST` identisch** (Bit für Bit), 4 von 4 auf Thunderforge verschieden; Tunnel 77 / 86 / 84 / 89 % (0 Fehler) |
| T-273 | ENGINE Pad: `broken_bridge` 22/25/18/17/16/15/14/10 m/s, Lenkwackeln, Versatz 1,5 bis 9 m, Schrägeinfahrt 2 bis 12 m, Sturzbasis S5-20, Straßenreferenzen | complete ab 16 m/s (Absprung 16,1), `failed:deck` bei 15 und darunter; Gewinn +3,02 s; Sturz −2,13 / −4,38 s; Schrägeinfahrt 12 m: Route nicht gutgeschrieben, 1 Wand |
| T-274 | ENGINE Pad Starkregen: `broken_bridge` 22/18/17/16/15/14 m/s, seitlich 3 m | complete ab 17 m/s, `failed:deck` bei 16 und darunter; Gewinn +3,14 / +3,68 s |
| T-275 | ENGINE Pad: `furnace_cut` 22/25/18/14/10 m/s, Lenkwackeln, Versatz, Schräge, Straßenreferenzen; Starkregen 22/18, seitlich 3 m, Schräge 6 m | alle Pad-Läufe complete außer 10 m/s (`failed:timeout`) und Schräge 12 m (`open`, 1 Wand); Gewinn +1,76 s; Schräge 12 m: `open` mit 1 Wand; Düsen: 0 Treffer in 28 Läufen |
| T-276 | ENGINE Pad: `maintenance_cut` wie T-275; Starkregen | alle Pad-Läufe complete außer Schräge 12 m (**`recovery`**, 1 Wand, −4,91 s); Gewinn +1,40 s |
| T-277 | ENGINE Pad: `hammer_normal`, `hammer_risk` bei 12 bis 25 m/s (15 Stufen), `a10`, `a20`, `late`, Referenz Straße 22/25 m/s auf Spur +1,2 | Fenster 15 / 21 m/s; beide Rampen ±0,0 s; Flug 1,18 / 1,70 s; `late` Risiko 10,2 s (1 Wand) |
| T-278 | ENGINE Pad Starkregen: `hammer_normal` (`s20 s22 a20 late` + Straße), `hammer_risk` (`s20 s22 a20 late`) | normal 4 von 4 sauber; Risiko 3 von 4 perfekt (`s20` ohne Wertung); 0 Wiedereinstiege |
| T-279 | ENGINE Pad: `ramp_probe.py hazard steam_vent_1 0` (11 Phasen) und `-7` (7 Läufe) | Spur 0: 0 Treffer; Spur −7: Treffer in 7 von 7, danach Rückholschleife des Piloten (23 Wiedereinstiege je Lauf, Lauf bis Zeitlimit), als Fahrverhalten ungültig; Batch abgebrochen, Rest mit `--timeout 45` |
| T-280 | ENGINE Pad: `ramp_probe.py hazard hammer_1 6.0 / 1.2`, `hammer_2 -5.5 / 1.2` (6 Phasen, `--timeout 45`) | `hammer_1` Spur +6,0: 2 von 6; `hammer_2` Spur −5,5: 2 von 6; freie Gasse +1,2: 0 von 12; Spur −5,5: je 1 Wiedereinstieg `offtrack` (Messpilot, Linie endet in der Kurve) |
| T-281 | ENGINE Pad: Anfahrt mit gehaltener Rampenspur (`RAMP_HOLD_LANE=1`, `RAMP_BEFORE` 185/201/217/233/249/265), `hammer_normal` und `hammer_risk` bei 22 m/s | normal 1 von 6, Risiko 2 von 6 Treffer; Landung sauber / perfekt, 0 Wiedereinstiege |
| T-282 | CENSUS: sechs Rennen Thunderforge nach der Korrektur (Headliner 751/761/771 klar, 751/761 Regen, Encore 751) | 6 von 6 beendet; Tunnel 82 bis 86 %; Furnace Cut 76 bis 82 %; Broken Bridge 54 bis 69 % (1 Regen-Sturz); Hammer normal 415 von 415 sauber, Risiko 98 von 109 perfekt; Pressen 2 Treffer (`rockfall_1`, `rockfall_2`) |
| T-283 | Bilder 1280 × 720 und 1280 × 800, ein Bild je Lauf (Pad, `route <id> pad` bei 0,6 / 1,6 / 3,0 s, `hammer_normal/risk s22` bei 1,2 / 2,7 s) | Wegmarken lesbar (08 §5) |
| T-284 | `tests/track_elements.lua` mit Hammer-Pin (295 Assertions); Mutation Breite 9,5 | PASS; Mutation rot |
| T-285 | Nachbar-Gates: `thunderforge_circuit` 920, `thunderforge_exploit` 29, `thunderforge_pit` 77, `competitive_ai` 160, `ai_random` 24107, `rivalry` 162 | PASS |
| T-286 | `./tools/validate --quick`, `./tools/defold build`, `./tools/defold smoke`, Manifest `protected-paths.sha256`, `game.project` | validate rc 0 (266 s, 137 Lua-Module, 1412 Python-Tests, kein Release-Gate); build rc 0; smoke PASS (fünf Fahrer, drei Runden); 0 Abweichungen; `game.project` Hash `e2e0641a…` unverändert |
| T-287 | ENGINE Pad: `maintenance_cut` mit Kameraprotokoll (`CUT_PAD ... cam=x,y,z ky=`, neu in `cut_probe.lua`), Bilder bei 2,8 / 3,0 / 3,2 s; GLB-Analyse `tf-tunnel-portal.glb` (6500 Ecken, 4096 Dreiecke) und `tf-tunnel-segment.glb` | Kamera auf der ganzen Fahrt 5,2 m über der Straße (y 17,18 bei Straße 12,0); Portal enthält Block 30 × 16 × 5 m ohne Öffnung, Portalsturz 8,65 m, Segmentdach 6,4 m; Bild bei 3,2 s ganz schwarz, bei 2,8 s das Kart vor der dunklen Wand, bei 3,4 s normal (O-101) |
| T-288 | HUD O-102: Spalte der Routenzeile 340 → 400 (`w_guidance.lua`, `layout.lua`); `hud_ui` (1579: 7 Fenstergrößen × HUD-Maßstab 90 / 100 / 120 %), `hud_model` 192, `hud_detail` 23, `hud_tactics` 162; Bild 1280 × 720 bei 3,4 s | alle PASS; 460 war rot (`BC` und `GR` überlappen bei 120 %); die Zeile steht ganz |
| T-289 | O-101 Modell: Blender 5.3.0 live (MCP), Import `tf-tunnel-portal.glb`, Öffnung, Export `export_vertex_color=ACTIVE` (mit `MATERIAL` ging der Alpha-Kanal verloren); Dreiecksvergleich Original / neu (`build/scratch/o101/cmp.py`); `./tools/assets build --track machine_reign` (16 min), `./tools/assets data`, `./tools/defold build`; Engine-Bilder 2,6 / 2,8 / 3,0 / 3,2 s | 4080 gemeinsame Dreiecke, Farb- und Alpha-Unterschied 0, 16 ersetzt, 18 neu; nur `metal-circuit-c13_tunnel.glb` geändert (+2 Dreiecke); Bild bei 3,2 s: Kart und Tunnel sichtbar (vorher schwarz); Pad-Läufe `complete` |
| T-290 | nach O-101/O-102: `./tools/validate --quick`, `tests.test_collision_audit` und `tests.test_blender_art_pipeline` (51 Tests, die Quick-Läufe überspringen), `./tools/defold build`, `./tools/defold smoke`, Manifest, `game.project` | validate rc 0 (300 s, kein Release-Gate), 51 Tests OK, build rc 0, smoke PASS; 0 Abweichungen; `game.project` Hash `e2e0641a…` unverändert |

## 36. S5-25: verwendete Test-IDs (Frostfire Run, Abkürzungen und Sprünge einzeln)

Start-Commit `cca32796`. **Kein Spieleingriff.** Engine: Defold 1.14.1 Debug, Xvfb (CPU-Rasterizer), virtuelles Xbox-Gamepad (uinput), Fixture `game/main/cut_probe.lua`; Lua 5.5 für die Rennen. Rohdaten `baseline/S5-25-frostfire-*.txt`.

| ID | Messung | Ergebnis |
|---|---|---|
| T-291 | ENGINE Pad trocken: `high_road` 22/25/18/14/10 m/s, Lenkwackeln, Versatz 1,5 bis 9 m, Winkeleintritt 2 bis 12 m, Straßenreferenzen | alle abgeschlossen; Gewinn +2,60 / +2,34 / +3,08 / +3,96 / +5,16 s |
| T-292 | ENGINE Pad trocken: `hellfire_leap` 25/24/23/22/21/20/19/18/14/10 m/s, Sturzbasis 10/14, Versatz, Winkel, Straßenreferenzen (neue Szenarien `pad19/20/21/23/24`) | complete ab 21 m/s (Absprung 21,8), `failed:deck` ab 20 m/s, `failed:recovery` bei 10 m/s; Gewinn +4,18 s |
| T-293 | ENGINE Pad trocken: `glacier_cut` wie T-291 | alle abgeschlossen außer `pad_noisy` (`failed:wall`, wie S5-20); Gewinn +2,05 s |
| T-294 | ENGINE Rampen trocken: `valhalla_normal` und `valhalla_risk` 12 bis 25 m/s, Versatz 2,2 / 4,4 m, später Eintritt, Straßenreferenzen | normal sauber ab 14 m/s (−0,6 s gegen Straße), risk perfekt ab 16 m/s (+0,1 s); 0 Fehlversuche |
| T-295 | ENGINE Schnee (`heavy_snow`): T-291/T-292/T-293 in Auswahl (22/18, `lat30`, `dog60`, `fall14`), Rampen 20/22 m/s, Versatz, später Eintritt | gleiche Grenze der Hellfire Leap (21 m/s); alle Rampen sauber/perfekt; Gewinn High Road +2,58 s, Glacier Cut +2,38 s |
| T-296 | ENGINE Fallen: sechs Fallen, Spur 0 und ±6,0, Start 60 bis 140 m (je 6 Läufe, `--timeout 45`) | Mittelspur 0 Treffer in 36 Läufen; Randspur Treffer, Messpilot-Wiedereinstiege an den Düsen und an `lava_vent_2` |
| T-297 | ENGINE Bilder: 29 Bilder 1280 × 720 / 1280 × 800 (Routen, Rampen) | lesbar (08 §6) |
| T-298 | CENSUS trocken: Headliner 731/741/751/761, Legendary Set 731/741, Wettersaat 11 und 41 | 6 von 6 beendet; Hellfire Leap 10 Stürze in 465 Einfahrten; Wettersaat 11 und 41 bitgleich (`DIGEST` `2e835ab1`) |
| T-299 | CENSUS Schnee (`snow_front`, Wettersaat 41): dieselben sechs Rennen | 6 von 6 beendet; Hellfire Leap 32 Stürze in 423 Einfahrten (7,6 %); High Road 1 Sturz |
| T-300 | UNIT `tests/track_elements.lua` mit Pin der freien Gasse für Valhalla; Mutation Risiko-Breite 5,5 | 297 Assertions PASS; Mutation rot (`found -1.0 to 3.25`), zurückgesetzt |
| T-301 | Nachbar-Gates: `frostfire_cuts` 73, `frostfire_world`, `frostfire_exploit` | PASS (vor und nach den Änderungen, nichts am Spiel geändert) |
| T-302 | `./tools/validate --quick` (kein Release-Gate), `frostfire_circuit` 217, `sha256sum -c protected-paths.sha256`, `game.project`-Hash | rc 0 (269 s, 137 Lua-Module, 1412 Python-Tests); `frostfire_circuit` PASS; alle geschützten Hashes OK; `game.project` e2e0641a6fb0 unverändert. `./tools/defold build` und `smoke` nicht gelaufen (am Spiel nichts geändert) |

## 37. S5-26: verwendete Test-IDs (Fairnessvergleich und KI-Routenregression)

Start-Commit `a5b54f53`, Branch `0.2.0-alpha.1`. **Kein Spieleingriff.** Lua 5.5 (`tools/validation/run_lua.py`), analytischer Boden des Lap-Harness, Profil Headliner (7 Runden), zwölf Fahrer mit echter KI, Wettersaat 11 klar / 21 `rain_front` / 41 `snow_front`, Rennsaat 731/741/751/761. Rohdaten `baseline/S5-26-*.txt`; Auswertung `python3 tools/validation/fairness_compare.py census … --engine …`.

| ID | Messung | Ergebnis |
|---|---|---|
| T-303 | CENSUS trocken: fünf Strecken × vier Rennsaaten (20 Rennen), Zwölferfeld | 20 von 20 beendet; Rennintegrität 0 Verletzungen; alle Routen und Rampen belegt |
| T-304 | CENSUS nass: Regen (vier Strecken) und Schnee (Frostfire Run), vier Rennsaaten (20 Rennen) | 20 von 20 beendet; Stürze nur Broken Gallery 29 / 235, Hellfire Leap 21 / 227, Backstage Cut 9 / 245 (Wand), Broken Bridge 1 / 196, High Road 1 / 287 |
| T-305 | CENSUS verschlissen: Reifenzustand an den Risikostellen auf 0,15 gehalten, trocken (10 Rennen, Saat 731/741) und nass (5 Rennen, Saat 731) | 15 von 15 beendet; Hellfire Leap Quote 1,9 % (trocken) und 7,1 % (nass); alle anderen Routen 98 bis 100 % |
| T-306 | CENSUS Verschleißstaffel: Frostfire Run trocken, Zustand 0,50 / 0,40 / 0,30 / 0,20, Saat 731/741 (8 Rennen) | Leap 100 % / 100 % / 99,0 % / 2,8 %: die Brücke kippt zwischen 0,30 und 0,20 |
| T-307 | CENSUS ENTRY: Reifenzustand und Tempo beim Einfahren, Frostfire Run trocken und Schnee, Cathedral Circuit und Iron Chorus Regen, vier Saaten (16 Rennen) | gescheiterte Einfahrten im Mittel mit Zustand 0,006 bis 0,20, abgeschlossene 0,56 bis 0,75; `DIGEST` gleich dem Hauptlauf |
| T-308 | CENSUS Integrität (jeder Tick): Gate-Reihenfolge, Plätze alle 0,5 s, Rang gegen Fortschritt, Zielreihenfolge, Routenereignisse | 63 Rennen, 119 868 Gate-Überquerungen, 84 824 Platz-Stichproben, 8 909 Einfahrten: **0 Verletzungen** |
| T-309 | CENSUS Flugbahn: jeder fliegende Kart über zwei Ticks, Abweichung von `Geschwindigkeit × dt` (Höhe und Ebene), Ursachenzuordnung (Kartkontakt / Wand / ungeklärt) | 631 697 Tick-Paare, 16 Rampen, `dy` = 0; 35 Abweichungen über 2 cm erklärt (26 Kartkontakt, 9 Wand), 0 ungeklärt; Mutation (0,3 m alle sieben Ticks) gefunden |
| T-310 | CENSUS Fortschrittswert: Sprung in Metern je Tick an Routeneinfahrt, -ausfahrt und auf der Straße | +5,7 bis +67,9 m an der Einfahrt, Leap +38,0 m an der Ausfahrt; zwei feste Kurven (Cathedral Knoten 366, Razorline Knoten 343 bis 346) mit Sprüngen ohne Route (O-107) |
| T-311 | UNIT `tests/test_fairness_compare.py` (Parser, Gewinn, Verlust, Wilson-Intervall, Break-even, Integritätsmeldung); `tests/vfx_jumps.lua`, `tests/track_elements.lua` und die Nachbar-Gates `frostfire_cuts`, `frostfire_world`, `frostfire_exploit`, `thunderforge_cuts`, `cathedral_cuts`, `razorline_cut` | 5 Tests OK; `vfx_jumps` 276, `track_elements` 297, `frostfire_cuts` 73, `frostfire_world` 659, `frostfire_exploit` 29, `thunderforge_cuts` 83, `cathedral_cuts` 72, `razorline_cut` 71 Prüfungen PASS |
| T-312 | `./tools/validate --quick`, `sha256sum -c protected-paths.sha256`, `game.project`-Hash, 38 Zusatzläufe gegen den Hauptlauf (`DIGEST`) | rc 0 (265 s, 1417 Python-Tests); 52 von 52 geschützte Hashes OK; `game.project` e2e0641a… unverändert; 38 von 38 `DIGEST` gleich. `./tools/defold build` und `smoke` nicht gelaufen (am Spiel nichts geändert) |

Für jede Zeile: Start-Commit, Strecke, Fahrerfeld (zwölf Headliner-Fahrer der Laufzeit, Fahrer und Kart je Platz wie im Rennen), Schwierigkeit mit Rundenzahl (Headliner, 7 Runden), Reifen (die Wahl der Fahrer; in T-305 bis T-307 der gehaltene Zustand), Wetter, Saaten und Aufruf stehen im Kopf der Rohdatei und in 10 §10.

| T-313 | Nachtrag O-107/O-108 (Freigabe des Inhabers): UNIT `tests/route_progress.lua` (neu, 72 Assertions), Mutationen `ai/special.lua` und `track/routes.lua` auf den alten Stand | PASS; beide Mutationen rot; `tests/competitive_ai.lua` 160 PASS (zwei Zeilen angepasst) |
| T-314 | CENSUS nach der Änderung: acht Rennen (Frostfire Run 731 klar, 741 klar, 731 mit Reifen 0,30 und 0,20; Cathedral Circuit 731 klar und Regen; Iron Chorus 731; Razorline Riot 751 Regen), `baseline/S5-26-census-after-o107-o108.txt` | Rennintegrität 0 Verletzungen; Sprünge über 1 m an Routenübergängen 1 252 → 11; Stürze 51 → 4; Leap mit Reifen 0,20: 0 Einfahrten statt 38, 0 Stürze statt 37; Reifen 0,30: 43 Einfahrten, 0 Stürze |
| T-315 | `./tools/validate` (voll, mit den 17 langsamen Simulationsmodulen), `./tools/defold build`, `./tools/defold smoke`, `sha256sum -c protected-paths.sha256`, `game.project`-Hash | voll rc 0 (626 s, 1 468 Python-Tests); build rc 0; smoke PASS; 52 von 52 Hashes OK (zwei vermerkte neue); `game.project` e2e0641a… unverändert |

## 38. S5-27: verwendete Test-IDs (Schwierigkeits-Testmatrix und Renndaten)

Start-Commit `1d24da1f`, Branch `0.2.0-alpha.1`. **Kein Spieleingriff.** Lua 5.5 (`tools/validation/run_lua.py`), analytischer Boden des Lap-Harness (`tests/weather_field.lua`), echte Laufzeit und KI, zwölf Fahrer, Eingabe: Autopilot (auch im Menschen-Slot 1). Rohdaten `baseline/S5-27-matrix-raw.txt` (175 Blöcke, nur `DM`-Zeilen), Auswertung `baseline/S5-27-matrix-report.txt`, Beschreibung der Matrix in `05-difficulty-balance.md`. Jede Zeile der Matrix nennt Test-ID, Start-Commit, Strecke, Fahrer/Kart (zwölf Fahrer, Slot 1 `mika_blaze` oder gedreht), Anzahl aktiver Fahrer (12), Schwierigkeit mit Rundenzahl, Reifen (Wahl der Fahrer; Startsatz je Fahrer im Rohblock), Wetter, Saat, Eingabe/Repro (Befehl in `05` §1) und tatsächliches/erwartetes Ergebnis (Erwartung: 12 von 12 im Ziel, Rundenzahl des Profils, Rundenzeiten = Zielzeit).

| ID | Messung | Ergebnis |
|---|---|---|
| DM-01 … DM-25 | Matrix 5 Strecken × 5 Profile (Warm-Up 3, Opening Act 5, Headliner 7, Encore 9, Legendary Set 11 Runden), je drei Rennsaaten 731/741/751, Wettersaat 11 klar, Slot 1 `mika_blaze` (75 Rennen); Reihenfolge der Zeilen: Iron Chorus, Razorline Riot, Cathedral Circuit, Machine Reign, Frostfire Run, je Warm-Up bis Legendary Set | 75 von 75 Rennen mit 12 von 12 im Ziel; Rundenzahl jeweils die des Profils; Siegerzeit Median 230,6 s (Iron Chorus Warm-Up) bis 1 072,3 s (Frostfire Run Legendary Set) |
| T-316 | Integrität in jedem der 130 Rennen: zwölf im Ziel, Rundenzahl, Summe der Rundenzeiten = Zielzeit (±0,05 s), Plätze Permutation, Platzfolge = Zielzeitfolge | 0 Verletzungen |
| T-317 | Rotation des Menschen-Slots (`rhythm_kaur`, `imani_reed`): Headliner fünf Strecken (10 Rennen), Encore und Legendary Set fünf Strecken (20 Rennen), Saat 731 | 30 von 30 beendet; Feldmedian −12,8 bis +7,9 s gegen den Standard-Slot (Median −0,4 s); Slot Platz 8 bis 12 in Encore/Legendary Set, kein Fahrer doppelt |
| T-318 | Wetter: Regen (Wettersaat 21) Headliner auf Iron Chorus, Razorline Riot, Cathedral Circuit, Machine Reign; Schnee (41) Headliner auf Frostfire Run, Saat 731 | 5 von 5 beendet; Feldmedian +15,9 bis +24,4 s (Regen), +45,6 s (Schnee); Routenstürze Regen 3 (Iron Chorus) und 4 (Cathedral Circuit), Schnee 1 |
| T-319 | O-02 als Messung: Pack-Pace-Stärke 0 im Prozessspeicher (`pack0`), Headliner und Legendary Set, fünf Strecken, Saaten 731/741 (20 Rennen) | 20 von 20 beendet; Abstand 1.–12. Median 19,2 → 28,0 s (Headliner), 59,4 → 66,0 s (Legendary Set); Siegerzeit Median −0,9 s (−13,5 bis +6,9 s); Sieger wechselt in 15 von 20 Paaren |
| T-320 | Boxenstopps der Matrixrennen je Profil; Slot 1 getrennt | Fahrer-Rennen mit Stopp: 0 / 3 / 37 / 120 / 158 von je 180; Slot 1: 0 Stopps in 130 von 130 Rennen |
| T-321 | Reproduzierbarkeit: Rennen `warm_up iron_chorus 731 11 -` ein zweites Mal gefahren | `DIGEST dcee26dd` gleich dem der Rohdaten |
| T-324 | O-115 als Messung: Slot 1 mit KI-Entscheidungen (`slotai`), Headliner, Encore, Legendary Set × fünf Strecken × Saaten 731/741/751 (45 Rennen) | 45 von 45 beendet, 0 Integritätsverletzungen; Slot 1 stoppt in 28 von 45 (Headliner 3, Encore 10, Legendary Set 15 von je 15); Slot-Platz Median 4 / 8 / 6; Abstand 1.–12. 16,4 / 23,4 / 34,7 s gegen 18,5 / 34,9 / 60,2 s mit Autopilot-Slot |
| T-322 | UNIT `tests/test_difficulty_matrix_report.py` (Zellenzahlen, NOT TESTED für nicht gelaufene Zellen, Varianten außerhalb der Matrix, getrennte Blöcke gleichen Namens, Slot-Vergleichstabelle, Integritätsmeldung) | 6 Tests OK |
| T-323 | Gates nach der Änderung (nur Werkzeug, `tests/weather_field.lua`): `./tools/validate --quick`, `weather_dry_identity`, `weather_ai`, `drift_feel`, `sha256sum -c protected-paths.sha256`, `game.project`-Hash | quick rc 0 (310 s, 1 422 Python-Tests); 204 / 229 / 511 Assertions PASS; Hashes ohne Abweichung; `game.project` e2e0641a… unverändert |

## 39. S5-28: verwendete Test-IDs (Balance für 3 / 5 / 7 Runden)

Start-Commit `4791f92a`, Branch `0.2.0-alpha.1`. **Kein Spieleingriff.** Lua 5.5, analytischer Boden des Lap-Harness, echte Laufzeit und KI, zwölf Fahrer, Eingabe Autopilot, Reifen: Wahl der Fahrer, keine Engine. Rohdaten `baseline/S5-28-rounds-raw.txt` (95 Blöcke), Auswertung `baseline/S5-28-rounds-report.txt` (`difficulty_matrix_report.py --rounds`), Ursache H-5 `baseline/S5-28-h5-plan-reasons.txt`. Matrix-IDs wie in S5-27: DM-01..03, 06..08, 11..13, 16..18, 21..23 (Warm-Up, Opening Act, Headliner je Strecke).

| ID | Messung | Ergebnis |
|---|---|---|
| T-325 | Wiederholung der 15 Matrixzellen × Saaten 731/741/751 (45 Rennen) mit den drei neuen lesenden Feldern (`tyre_end`, `set_end`, `vmax`) | 45 von 45 mit **gleichem `DIGEST` wie in S5-27**, 12 von 12 im Ziel, Integrität 0 Verletzungen |
| T-326 | H-5 / O-116: Routeneinfahrten je Runde (`ROUTE`-Zeilen) Razorline Riot Warm-Up, 3 Saaten, ausgeliefert und `pack0` (6 Rennen, gleiche Fingerabdrücke wie im ersten Lauf) | ausgeliefert 3 / 5 / 21 Einfahrten in Runde 1 / 2 / 3 (0,81 je Fahrer-Rennen), ohne Pack-Pace 0 / 0 / 0; Rundenleiter 86,7 / 81,9 / 76,5 s gegen 87,6 / 83,5 / 81,5 s |
| T-327 | H-5 Ursache: Planwechsel der Catwalk-Cut-Entscheidung (Hülle um `special.think`, nur Messung, Saat 731) | Abbruch „lost required jump speed“ bei 17,2 bis 18,2 m/s (Mindesttempo 18,2): ohne Pack-Pace 20 (Runde 3: 10), ausgeliefert 12 (Runde 3: 1) |
| T-328 | Reifenzustand am Ziel, Fahrer ohne Stopp, 3 Profile × 5 Strecken × 3 Saaten (540 Fahrer-Rennen) | Warm-Up Median 0,685 (schlechtester 0,444, keiner unter 0,30), Opening Act 0,437 (0,156; 16 unter 0,30), Headliner 0,218 (0,000; 108 von 143 unter 0,30) |
| T-329 | Stoppaufwand gegen Bleiben (Stopprunde gegen die vorige, Verlust ohne Stopp gegen eigene beste Runde) | Stopps 0 / 3 / 37 von 180; Verlust ohne Stopp 1,5–5,2 / 7,0–16,0 / 21,2–41,5 s (Warm-Up / Opening Act / Headliner); Stopprunde +13,6 (Opening Act Cathedral) und +14,8 / +16,2 / +10,1 s (Headliner) |
| T-330 | Zieleinläufe und Rang Platz gegen beste Runde (Spearman), ausgeliefert und `pack0` | Abstand 1.–2. 0,59 / 1,06 / 1,79 s; Spearman 0,07 / 0,37 / 0,23; ohne Pack-Pace 2,60 / 2,36 s und 0,76 / 0,75 (Warm-Up / Opening Act; Headliner NOT TESTED) |
| T-331 | Höchsttempo KI gegen Menschen-Slot (`vmax`), 45 Rennen | KI und Slot 1 beide bis 35,93 m/s in allen Profilen; Median der KI-Spitze 35,77 / 35,80 / 35,80, des Slots 35,43 / 35,61 / 35,67 m/s |
| T-332 | Wetter in den kurzen Profilen (Regen 21 / Schnee 41): Warm-Up und Opening Act Saat 731 (10 Rennen), Headliner Saaten 741/751 (10 Rennen) | 20 von 20 beendet; Feld gegen trocken Warm-Up +5,3 bis +12,2 s, Opening Act +14,5 bis +26,9 s, Headliner +18,0 bis +31,0 s; Stopps im Wetter 0 / 0 / 2–16 von 24 |
| T-333 | UNIT `tests/test_difficulty_matrix_report.py` (nun 10 Tests: Rundenleiter, Reifenzustand, Stoppaufwand, Zieleinläufe und Spearman, Höchsttempo, `pack0`-Vergleich, `--rounds` läuft, `ROUTE`-Zeilen je Runde) | 10 Tests OK |
| T-334 | Gates (nur Werkzeug geändert): `./tools/validate --quick`; `race_length` 330, `pit_individual` 141, `tyre_model` 1473, `competitive_ai` 160, `ai_calibration` 391, `rivalry` 162; `sha256sum -c protected-paths.sha256`; `game.project`-Hash | quick rc 0 (284 s, 1 427 Python-Tests, kein Release-Gate); alle Lua-Gates PASS; Hashes ohne Abweichung; `game.project` `e2e0641a…` unverändert |

## 40. S5-29: verwendete Test-IDs (Balance für 9 / 11 Runden)

Start-Commit `7d3fffc0`, Branch `0.2.0-alpha.1`. **Kein Spieleingriff.** Lua 5.5, analytischer Boden des Lap-Harness, echte Laufzeit und KI, zwölf Fahrer, Slot 1 mit den Stopp- und Reifenentscheidungen der KI (`slotai`) bzw. im Gegenversuch ein bestellter Stopp (`stoplap=k`), keine Engine, kein Mensch. Rohdaten `baseline/S5-29-long-raw.txt` (130 Blöcke), Auswertung `baseline/S5-29-long-report.txt` (`difficulty_matrix_report.py --long`). Neue Ausgabezeilen der Probe: `DM COND`, `DM STOP`, `DM TICK`, Feld `dmg=` in `DM D`.

| ID | Messung | Ergebnis |
|---|---|---|
| T-335 | Wiederholung der 30 trockenen Rennen (Encore, Legendary Set × 5 Strecken × Saaten 731/741/751) mit den neuen lesenden Ausgaben | 30 von 30 mit **gleichem `DIGEST` wie die `slotai`-Rennen aus S5-27**, 12 von 12 im Ziel, Integrität 0 Verletzungen |
| T-336 | Stoppzeitpunkte, Stoppzahl je Fahrer, Stoppgründe, Satz beim Stopp (30 trockene Rennen, 360 Fahrer-Rennen) | Encore ohne/ein/zwei+ Stopps 49/123/8, stärkste Runde 4 (45 %); Legendary Set 7/159/14, Runde 5 (59 %); Gründe TYRES/DAMAGE/UNDERCUT/COVER 76/29/29/5 und 127/20/29/11; kein Stopp in den letzten zwei Runden (0 von 326) |
| T-337 | Stint- und Zeitkosten je Strecke (Stopprunde gegen die Runde davor, Verlust ohne Stopp gegen eigene beste Runde) | Stopprunde +15,1 bis +18,4 s (Encore), +16,4 bis +20,6 s (Legendary Set); Verlust ohne Stopp 43,2 bis 69,1 s (Encore, drei Strecken mit Nichtstoppern) und 67,1 bis 75,0 s (Legendary Set, zwei Strecken) |
| T-338 | Gegenversuch: ein bestellter Stopp ab Runde k, Iron Chorus und Cathedral Circuit, Saaten 731/741 (44 Rennen) gegen die Autopilot-Rennen derselben Saat | Stopp in 44 von 44 Rennen in der bestellten Runde; Gewinn gegen „kein Stopp“ 13 bis 63 s; bester Termin Runde 2 bis 5 (Encore Iron Chorus, flach innerhalb 2,6 s), 5 (Encore Cathedral Circuit), 5 (Legendary Set, beide); eine Runde daneben 0,3 bis 11,4 s, zwei Runden bis 21,5 s |
| T-339 | Boxengasse: Anfrage bis Rückkehr (`merged_at − time`) und Anfrage bis fertiger Wechsel (`fitted_at − time`), alle Stopps der 30 trockenen Rennen | Rückkehr 20,8 bis 38,9 s, Mediane je Strecke 23,2 bis 32,7 s, Streuung je Strecke 4,8 bis 10,3 s; Wechsel 10,8 bis 29,3 s |
| T-340 | Verschleiß je Runde und Endphase (Zustand am Rundenende gegen Zeitverlust; Zustand am Ziel; Folgen unter 0,15) | Verlust +2,3 / 5,4 / 9,5 / 15,8 s (Encore) und +2,4 / 5,5 / 9,3 / 13,3 s (Legendary Set) für Satz ab 0,5 / 0,3–0,5 / 0,15–0,3 / unter 0,15; Satz am Ziel 0,254 / 0,242; längste Folge unter 0,15: 3 / 4 Rundenenden |
| T-341 | Schäden und Spiralen (Schadensereignisse je Fahrer, Platz mit und ohne Schaden, Wiederholungs-Letzte) | 123 / 109 von 180 mit Schaden; Platz 8,0 / 7,0 mit, 5,0 / 5,0 ohne; Ursachen COLLISION 126, TRACK HAZARD 43, ROUGH GROUND 3, FAILED SHORTCUT 3, WORN OUT 0; kein Fahrer 3-mal Letzter einer Strecke; 0 Fahrer nicht im Ziel |
| T-342 | Wetter: `wet_day`, `heavy_snow`, `rain_front`, `snow_front`, `clearing_rain` in Encore und Legendary Set (48 Rennen, Wettersaat 21 Regen / 41 Schnee) | 48 von 48 mit 12 von 12 im Ziel; Feld +14,7 bis +78,7 s gegen trocken; Encore `heavy_snow` 23 von 24 mit verbrauchtem Satz am Ziel (letzte Runde +21,3 s) |
| T-343 | Wandzeit je Harness-Schritt (alle Rennen mit `TICK`, Läufe parallel 14-fach, **kein Engine-Wert**) | Median 10,82 / 11,24 ms, p99 15,8 / 16,9 ms, größter Schritt 53,7 / 56,8 ms (5,0-faches des Medians) in Encore / Legendary Set |
| T-344 | UNIT `tests/test_difficulty_matrix_report.py` (nun 14 Tests: Stoppzeitpunkte, Endphase mit Folge unter 0,15, Gründe ohne abgebrochene Besuche, Schrittzeit, Gegenversuch, `--long` läuft) | 14 Tests OK |
| T-345 | Gates (nur Werkzeug geändert): `./tools/validate --quick`; `race_length` 330, `pit_individual` 141, `tyre_model` 1473, `tyre_damage` 53, `pit_tactics` 48, `competitive_ai` 160, `ai_calibration` 391, `rivalry` 162; `sha256sum -c protected-paths.sha256`; `game.project`-Hash | quick rc 0 (270 s, 1 431 Python-Tests, kein Release-Gate); alle Lua-Gates PASS; 52 von 52 geschützte Pfade ohne Abweichung; `game.project` e2e0641a6fb0; `./tools/defold build/smoke` nicht gelaufen (am Spiel nichts geändert) |

## 41. S5-30: Fairnessaudit (T-346..T-358)

Rohdaten `baseline/S5-30-fairness-raw.txt` (83 Rennen, 854 KB), Auswertung `baseline/S5-30-fairness-report.txt`; Zeilenarten `FA RACE/TIME/LAP/PACE/SPEED/RECOVERY/JUMP/SWAP/ORDER/DIGEST` (Kopf der Probe `tools/validation/fairness_probe.lua`). **Keine Engine, kein Mensch, kein Pad.**

| ID | Messung | Ergebnis |
|---|---|---|
| T-346 | Zielzeit gegen Gate-Uhr, 83 Rennen × 12 Fahrer | Rundensumme = Zielzeit, letzter Gate = Zielzeit, Zielzeit im Schritt des Zieleinlaufs, Platz = Reihenfolge der Zielzeiten: je 996 von 996; 83 von 83 mit zwölf im Ziel; Zeitschritt immer 1/60 s |
| T-347 | Sprünge (Bewegung über die Fahrmöglichkeit hinaus ohne Respawn im selben Schritt) | 0 unerklärte in 83 Rennen; 8 Zeilen, alle von einem Respawn im selben Schritt erklärt |
| T-348 | Höchsttempo gegen die eigene Obergrenze | 0,946 (66 Rennen), 0,996 der skalierten Grenze von Slot 1 (17 Rennen mit `slow1`/`fast1`); 0 Ticks darüber |
| T-349 | Respawns in den Läufen (8) | Gate-Zustand 0, Rundenuhr 0, Rangzahl-Gewinn über 0: 0; Median −42,4 (KI offtrack), −17,1 (Mensch offtrack), −182,8 m (Mensch fell) |
| T-350 | Pack-Pace Umfang und Wirkung | Verfolgung 58,5 / 252,0 / 444,9 s (Median, Warm-Up / Headliner / Legendary Set), Heben 0,1 / 0,4 / 1,7 s; Verfolgungsrunden −0,47 %, Heben des Führenden +1,14 % gegen die eigene Median-Runde |
| T-351 | Spieler weit hinten (`slow1=0.85`, 5 Strecken) | Platz 12 in 5 von 5, Rückstand 38,9 bis 127,4 s; Feld Rennzeit −3,6 bis +1,9 s gegen Grundrennen (kein System) |
| T-352 | Spieler weit vorn (`fast1=1.08`, 9 Rennen) | Slot 1 Platz 1 in 7 von 9; Feld Median −4,2 s (Spanne −17,5 bis +3,6) |
| T-353 | Gegenprobe ohne Pack-Pace (3 Rennen `pack0` gegen `pack0+fast1`) | mit −17,5 / −15,4 / −10,5 s, ohne −12,3 / −2,5 / +3,7 s (Median −15,4 gegen −2,5 s); nicht beweisend (Seed-Streuung 2,8 bis 9,8 s) |
| T-354 | Spitze und letzte Runde (35 trockene Rennen) | Sieger Führender zu Beginn der letzten Runde 5 / 7 / 4 von 15 / 15 / 5; unter den ersten drei 13 / 14 / 5; Wechsel an der Spitze im ganzen Rennen 141 / 222 / 112, in der letzten Runde 51 / 22 / 1; 190 von 191 Wechseln mit Karts über 8 m auseinander haben Rangzahl-Abstand ≤ 2 m |
| T-355 | Typ des Teilnehmers (Slot 1 „human“ gegen „ai“, 19 trockene Rennen) | 16 von 19 gleicher Fingerabdruck und gleiche zwölf Zielzeiten; 3 Abweichungen auf Cathedral Circuit (F-07) |
| T-356 | Wetter (`wet_day`, 4 Strecken, `slotai` und Autopilot; `heavy_snow` Frostfire Run) | Feld +11,5 bis +57,5 s gegen trocken; Slot 1 (`slotai`) in 3 von 4 innerhalb der Spanne der KI, einmal 3,6 s darüber; Autopilot-Slot ohne Reifenwahl +17 bis +20 s gegen das Feld |
| T-357 | Messung der Tabellenersetzung `ai.plan` (Headliner 731, drei Strecken, KI-Karts) | 659 bis 884 Ersetzungen je Rennen, 108 bis 206 mit verlorenen Routenentscheidungen, später gleich neu entschieden 29 bis 50, anders 1 bis 2 |
| T-358 | Gates (vor dem Fix): `tests/fairness_audit.lua` PASS (203), `tests.test_fairness_report` 10 OK, `tests.test_validate_suite` OK (153 Module), `./tools/validate --quick` PASS (138 Module in 243 s, 1441 Python-Tests), `sha256sum -c protected-paths.sha256` ohne Abweichung, `git diff 3b24cae9 -- game game.project` leer | PASS |
| T-359 | Nachmessung nach O-125 (45 Rennen, `baseline/S5-30-fairness-postfix-raw.txt`): Vergleich der 30 vor und nach dem Fix gefahrenen Rennen | 28 von 30 gleicher Fingerabdruck; die zwei Abweichenden (Warm-Up Cathedral 731, 751, Slot 1 als KI) sind jetzt gleich dem Mensch-Slot-Rennen |
| T-360 | Typ des Teilnehmers nach dem Fix (19 trockene Rennen) | 18 von 19 gleich; Rest Headliner Cathedral 731: Boxenstopp des KI-Slots in Runde 2 (114,1 s), bewusst (F-04) |
| T-361 | Spieler weit vorn, zehn gekoppelte Paare (`fast1=1.08`, mit und ohne Pack-Pace, fünf Strecken) | Feld Median −2,6 s mit, −2,5 s ohne Pack-Pace; kein Pack-Pace-Effekt (O-126 geschlossen) |
| T-362 | Gates nach dem Fix: `./tools/validate` voll PASS (590 s), `fairness_audit` 204 Prüfungen, `race_length` und `pit_tactics` mit dem neuen Feld PASS, `protected-paths.sha256` ohne Abweichung | PASS |

## 42. S5-31: natürliche Rennvariation (T-363..T-372)

Rohdaten `baseline/S5-31-variation-raw.txt` (79 Rennen, `DM`-Zeilen), `baseline/S5-31-variation-events-raw.txt` (35 Rennen, `VE`-Zeilen), `baseline/S5-31-variation-repeat-raw.txt` (4 Wiederholungen), Auswertung `baseline/S5-31-variation-report.txt`. Werkzeug: `tools/validation/variation_events_probe.lua` (`VE RACE/OVT/EVT/RIV/LAPPOS`) und `variation_report.py`. **Keine Engine, kein Mensch, kein Pad.**

| ID | Messung | Ergebnis |
|---|---|---|
| T-363 | gleiche Saat: 87 Rennen in mehreren Rohdateien, 4 neue Wiederholungen | 0 abweichende Fingerabdrücke |
| T-364 | verschiedene Saaten: 295 Paare auf derselben Strecke (172 Rennen, alle zwölf gleich gefahren) | 0 gleiche Zielreihenfolgen, 0 gleiche Siegerzeiten (1 ms), 0 gleiche Fingerabdrücke |
| T-365 | Streuung je Profil und Strecke | Warm-Up 4 bis 6 Sieger in 6 Saaten, Headliner trocken 6 bis 7 in 8, Legendary Set 3 in 3; Rangkorrelation −0,37 bis +0,41 |
| T-366 | Dominanz (Fahrer, Startplatz, Strecke, Zwischenfälle, Stopps als Anteil der Platzvarianz mit Zufallsniveau) | Fahrer 0,6 bis 23,6 % (Zufall 2,3 bis 11,6 %; 23,6 % Legendary Set `wet_day`, 8 Rennen), Startplatz 2,9 bis 24,2 %, Strecke 0 %, Zwischenfälle 0 bis 2 %, Stopps 0 bis 3 % |
| T-367 | Überholungen nach Ursache (35 Rennen, 5 380 Überholungen) | kein Ereignis in der Nähe 41 %, Abkürzung/Sprung 29 %, Start 14 %, Kontakt 9 %, Box 5 %, Hindernis/Schaden 2 %, Neustart 0 % |
| T-368 | Ereignisse in der Nähe der Überholungen gegen Zufall | Kontakt 9 bis 12 % gegen 10 bis 18 %, Abkürzung/Sprung 32 bis 50 % gegen 36 bis 49 %, Hindernis/Schaden 2 bis 5 % gegen 2 bis 4 %: kaum über Zufall |
| T-369 | Stopps mit Protokoll (1 243), Gründe | 0 ohne Grund, alle mit Plan-Vorteil über dem Spielraum; Wechsel auf Nass/Schnee nur bei Wetterwechsel |
| T-370 | Wetter: Siegerzeit gegen trocken (Headliner) und Wettersaat allein | +15,1 bis +30,0 s; Wettersaaten 21/22/23 bei Rennsaat 801: Cathedral 3 Sieger, Iron Chorus 1 Sieger |
| T-371 | Rivalitäten und zwölf Fahrer | 31 von 35 Rennen mit Rivalitätsereignissen (88 aufwärts, 0 abwärts, 1 gelöst im Median), 396 von 396 Rennen mit zwölf im Ziel, jeder Fahrer mit Podien in jedem trockenen Profil |
| T-373 | O-129 nachgemessen: 90 zusätzliche Rennen (262 gleich gefahrene), Test je Fahrer (Bonferroni 0,05 / 12) | 0 von 48 auffällig; Startplatz gegen Platz +0,05 bis +0,18 (Zufallsstreuung ±0,03 bis ±0,05), vordere vier Plätze gegen hintere vier 0,4 bis 1,6 Plätze im Mittel |
| T-372 | Gates: `fairness_audit` 205 Prüfungen PASS (neu: kein `math.random`/Uhrzeit in Rennmodulen), `tests.test_variation_report` 9 OK, `./tools/validate --quick` PASS (268 s, die langsamen Module wie `fairness_audit` einzeln gefahren), `protected-paths.sha256` ohne Abweichung, `git diff ce33d12a -- game game.project` leer | PASS |

## 43. S5-32: Foto-Finish und Ergebnisintegrität (T-374..T-383)

Rohdaten `baseline/S5-32-finish-raw.txt` (85 Rennen, `FI`-Zeilen), Auswertung `baseline/S5-32-finish-report.txt`; Werkzeug `tools/validation/finish_integrity_probe.lua` und `finish_integrity_report.py`. **Keine Engine, kein Mensch, kein Pad.** Details und Befunde: `06-race-variation.md` §15, §16.

| ID | Messung | Ergebnis |
|---|---|---|
| T-374 | Zeitauflösung der Zielzeiten (1 020 Fahrer-Zeiten) | 0 auf dem 1/60-s-Raster, Sub-Tick-Interpolation; kleinster Abstand zweier Nachbarn 0,0012 s |
| T-375 | Platz gegen Zielzeit, `finish_order`, Ergebniszeilen (85 Rennen) | 0 Widersprüche, 0 Gleichstände |
| T-376 | Detektor gegen die aus den Zeiten neu berechnete Einordnung (alle Paare, strikte Grenzen) | jedes Paar unter 0,4 s hat einen Aufruf der richtigen Art; 0 Aufrufe für Paare darüber (313 Aufrufe, 311 Paare) |
| T-377 | Ergebnisseite gegen die Zeiten | 36 von 36 Aufrufen richtig (Art, Platz, Lücke); 0 Aufrufe ohne Podiumskampf unter 0,4 s |
| T-378 | Doppelter Aufruf desselben Paares | vor der Korrektur 2 von 311 Paaren (beide im selben Tick, ein Clip); nach der Korrektur 0 von 311 (O-131 behoben) |
| T-379 | Verbleib im Rewind-Pool: Foto-Finish Podium 2 / übriges Feld 12; knapp Podium 41 / übriges Feld 256 | vorher: eigener Clip 0 / 9 / 22 / 36; aufgegangen 1 / 2 / 16 / 175; nicht aufgenommen 1 / 1 / 3 / 45. Nachher (Korrektur O-132): 2 / 9 / 22 / 35; 0 / 2 / 16 / 179; 0 / 1 / 3 / 42 |
| T-380 | Kontakt oder Neustart zwischen erstem und letztem Einlauf | 11 Rennen, in allen 11 Platz, Zeit, Detektor, Ergebnisseite widerspruchsfrei |
| T-381 | Wiederholung der 85 Rennen; danach vor/nach der Korrektur | 85 von 85 gleiche Fingerabdrücke; nach der Korrektur `FIN`- und `ROW`-Zeilen (Zielzeiten, Plätze, Ergebniszeilen) in 85 von 85 Rennen **bitgleich**, Fingerabdrücke von 3 Rennen ändern sich (Clips) |
| T-382 | Häufigkeit natürlicher Foto-Finishes | 13 von 85 Rennen irgendwo (<0,05 s), 2 im Podiumskampf; in 486 älteren Rennen 61 / 94 (Zeit auf 1 ms) |
| T-383 | Gates: `finish_integrity` 62 Prüfungen, `rewind` 191 Prüfungen, `tests.test_finish_integrity_report` 7 OK, `tests.test_validate_suite` (154 Module), `protected-paths.sha256`, `git diff bac7c332 -- game` nur `game/core/rewind/detect.lua`, `game.project` leer | siehe `packages/S5-32.md` |

## 44. S5-33: Riff-Rewind-Event-Payloads (T-384..T-393)

Rohdaten `baseline/S5-33-rewind-raw.txt.gz` (50 Rennen, `RW`-Zeilen), Auswertung `baseline/S5-33-rewind-report.txt`; Werkzeug `tools/validation/rewind_events_probe.lua` und `rewind_events_report.py`. **Keine Engine, kein Mensch, kein Pad.** Matrix und Befunde: `06-race-variation.md` §17.

### 44.1 Bus-Ereignisse, die ein Highlight auslösen (Felder, die gelesen werden)

| Ereignis | Sender | Payload |
|---|---|---|
| `significant_collision` | `core/race/contact.lua` | `{driver_id, other_id, kind="kart", contact_id, impact_speed, severity}` (je Seite einmal) |
| `land` | `core/kart/controller.lua` (mit Rampe ergänzt) | `{driver_id, airtime, impact_speed, ramp_id}` |
| `jump_landing` | `core/track/landings.lua` | `{driver_id, ramp_id, zone_id, quality}` |
| `special_route_complete` | `core/track/routes.lua` | `{driver_id, route_id, reward}` |
| `special_route_failed` | `core/track/routes.lua`, `main/runtime.lua` | `{driver_id, route_id, reason, x, z, y}` (`reason="recovery"` aus der Wiederherstellung, zählt nicht) |
| `pit_release` | `core/pit/manager.lua` | `{driver_id, bay}` |
| `pit_stop_done` | `core/pit/manager.lua` | `{driver_id, entry}`, `entry` = Eintrag aus `session.pit_log`: `{id, lap, time, place, place_merge, merged_at, compound_from, compound_to, condition, damage, damage_cause, damage_repaired, expected_loss, reason, plan_*}` |
| `tyre_damage` | `core/pit/damage.lua` | `{driver_id, amount, total, cause, serious, lap, position}` |
| `rivalry_resolved` | `core/ai/rivalry.lua` | `{holder, target}` |
| `recovery` | `main/runtime.lua` | `{driver_id, reason}` (leert Drift und Regelungsverlust des Fahrers) |

### 44.2 Der Aufruf und der Clip

* `detect.emit(s, kind, id, other, bonus, moment) -> accepted`: Wert = `config.scores[kind] + bonus − 20` (KI; der Mensch oder ein Mensch als Gegner keinen Abzug), höchstens 100. `moment` ist die Zeit des Clips (sonst die Rennzeit des Aufrufs). Rückgabe wahr, wenn der Recorder aufgenommen oder in einen überlappenden Clip zusammengelegt hat; `nil`, wenn der Recorder geschlossen ist oder der Cooldown (8 s je `art:fahrer`) läuft.
* Clip (`session.rewind.clips[i]`): `{kind, score, driver, other, time, lap, start, stop, frames[], provisional, strategy, reaction}`; `start = time − 3`, `stop = time + 4`; `frames[j] = {t, k[1..#karts], clock, weather, puddles, section}`; je Kart `{x, y, z, yaw, pitch, roll, speed, visual_steer, vx, vz, brake, boost_time, grounded, drifting, compound, pit, ...}`.

| ID | Messung | Ergebnis |
|---|---|---|
| T-384 | Aufrufe gegen Quelle (alle Arten, 50 Rennen, 23 517 Aufrufe) | 0 ohne Quelle; Aufrufe je Art siehe 06 §17.2 |
| T-385 | Quell-Ereignisse ohne Aufruf (Kontakt ≥ 7, perfekte Landung, Shortcut, Pit-Freigabe) | 0 von 6 044 |
| T-386 | Clips: Fahrer, Gegner, Runde, Fenster, Bilder, nächstes Bild, Kartposition im Bild gegen die Position beim Ereignis | 247 Clips, 0 Abweichungen |
| T-387 | Doppelte Ereignisse | Cooldown und Fenster: 2 139 angenommene Aufrufe zu 247 Clips; keine Art über 2 Clips |
| T-388 | Pool: Clips, Sekunden, Bytes, Art je Rennen | 5 (größte Zahl), 35,0 s, 5 767 168 Bytes, 2 je Art; Grenzen 6, 36 s, 16 777 216, 2 |
| T-389 | Recorder nach dem Ziel | 50 von 50 geschlossen, Ring leer, späterer Aufruf abgewiesen |
| T-390 | Wiederholung | 4 von 4 gleiche Fingerabdrücke |
| T-391 | Wiederholte Aufrufe `drift` und `rivalry` | 5 874 und 4 624 Aufrufe, 99 % abgewiesen (O-134) |
| T-392 | Deterministischer Test `tests/rewind_events.lua`: Shortcut nur mit Ereignis, Position und Zeit von Sprung, Luftzeit und Pit, doppelte Ereignisse, Ziel, Abbruch, Neustart, Speichern nur auf Wunsch, Art-Matrix | 94 Prüfungen PASS |
| T-393 | Gates: `tests.test_rewind_events_report` 5 OK, `tests.test_validate_suite` (155 Module), `tests/rewind.lua` 191 Prüfungen, `protected-paths.sha256`, `git diff eaecf627 -- game game.project` leer | siehe `packages/S5-33.md` |


## 45. S5-34: Controller im Boxenstopp (T-394..T-403)

| ID | Messung | Ergebnis |
|---|---|---|
| T-394 | Zustandsfolge des menschlichen Stopps über das Pad (`stop`, `pick`, `drift`, `double`, fünf Strecken) | REQUESTED, ENTRY, SPEED_LIMITED, APPROACH, STOPPED, SERVICING, RELEASE, EXIT, MERGE, RACING je einmal |
| T-395 | Satz vor und nach dem Stopp, Zustand des Gummis | Satz +1, Zustand 0,96 bis 0,99 nach dem Service |
| T-396 | Anforderung im Drift (`dr=1`), zwei schnelle Drücke, Drücke in der Gasse und im Service | je Stopp genau eine Anforderung; ein Druck in der Gasse gleich ein NEXT-SET-Wechsel; Druck im Service ohne Wirkung |
| T-397 | Zugang ohne Bremse (`nobrake`): kleinster Abstand zur Box und Tempo dort | 0,86 bis 1,19 m bei 1,7 bis 2,4 m/s, kein Service, kein Satz (O-139) |
| T-398 | Remix, Recover, Stopp auf der Straße (`actions`) | Remix-Zeit über 0 und Groove verbraucht, genau ein Respawn, Anforderung angenommen |
| T-399 | Zieleinlauf nach einem Stopp (`finish`) | Satz erneuert vor dem Ziel, Ziel in RACING (5 von 5 Strecken) |
| T-400 | Bilder des HUD im Stopp und der Berater (`pit-pad-shots-gp`) | 16 Bilder bei 1280 × 720 und 1280 × 800 |
| T-401 | Bilder der Rampen bei Starkregen, Starkschnee, dichtem Nebel | 24 Bilder, fünf Strecken, beide Größen |
| T-402 | Reduzierte Kamera: Sichtfeld über einen Boost mit REDUCED MOTION, Landefederung | 2,76° (FULL 5,52°), 0,000 m; `feedback_probe` unverändert |
| T-403 | Gates: `tests/pit_input.lua` 39 Prüfungen, `tests.test_validate_suite` (156 Module) | siehe `packages/S5-34.md` |
| T-404 | O-139: Hinweis `BRAKE TO STOP` in den letzten 45 m zur Box (HUD-Modell, `bay_distance` im Readout) | `tests/hud_tactics.lua` 167 Prüfungen, `tests/pitstop.lua` 176 Prüfungen PASS; Bilder 1280 × 720 und 1280 × 800 aus der Engine |
| T-405 | Farbsimulation der 42 Bilder (Deuteranopie, Protanopie, Tritanopie, Graustufen) | 42 Blätter, HUD-Texte in allen Fassungen lesbar, Rampen erkennbar (schwächster Fall O-142) |
| T-406 | REDUCED MOTION im Rennen (`racing.menu_reduced=1`, Iron Chorus, `CAPCOMFORT`) | Partikelanteil 1,0 gegen 0,5; Quellen 18 bis 20 gegen 8 bis 9; 2 Rennbilder der Rampe |


## 46. S5-35: Leistung auf der Radeon 890M, Nachher gegen Vorher (T-407..T-419)

Belege und Zahlen: `09-performance.md` §9, Rohdaten `baseline/perf-s535/`. Messwerte stammen aus echten Engine-Läufen (Debug-Engine Defold 1.14.1, Radeon 890M); keine Zeile gilt für eine andere GPU.

| ID | Messung | Ergebnis |
|---|---|---|
| T-407 | Iron Chorus, 12 Fahrer, trocken, drei Läufe je Auflösung, wie S5-04 (`perf_baseline.py`) | 800: 76,7 fps (74,2 bis 78,1), Median 13,0 ms, P95 20,8, P99 26,3; 720: 73,0 fps (69,2 bis 75,9), Median 13,6 ms, P95 22,0, P99 28,6; innerhalb 10 % der Baseline |
| T-408 | Iron Chorus Starkregen (Wetter-Seed 483927), vier Läufe je Auflösung | 800: 57,9 fps (54,5 bis 60,8); 720: 59,9 fps (58,6 bis 61,6); die drei ungestörten Läufe 60,8 bis 61,6 fps; S5-04 Reihe 5: 59,4 / 61,9 |
| T-409 | Verschränkter A/B `cccd5911` gegen `148ca0a5`, Seed 731, `headliner`: VFX-01 (7 Paare), VFX-06 (3), VFX-10 (3) | Median der Bildzeit +9,7 % (−7,7 bis +13,6 %, 4 von 7 langsamer) / +0,1 % / −3,2 %; P99 +5,9 / −0,9 / +1,6 % |
| T-410 | Engine-Profiler bei Rennsekunde 41, 85, 160, vier Läufe je Arm | Step 12,01 → 10,83 ms, Skripte 5,85 → 4,62 ms; kein gewachsenes Skript außer `bootstrap.script update` (+0,06 ms) |
| T-411 | Langes Rennen: Legendary Set, 11 Runden, 12 Fahrer, Fenster Rennsekunde 32 bis 853, drei Läufe | 800 Seed 731: 76,5 fps, P99 28,7 ms; 720 Seed 731: 74,6 fps, P99 29,3 ms; 800 zufälliger Seed bei 14,4 % Fremdlast: 67,6 fps |
| T-412 | Speicher im langen Rennen (fünf Abschnitte) | RSS 452 → 471 MiB (+19 MiB in 14 min, die Hälfte in den ersten zwei Minuten), HWM 474 bis 476; VRAM 179 / 173 MiB und GTT 251 bis 254 MiB flach |
| T-413 | Pitstop-Welle, zehn Profilerbilder je Lauf, zwei Läufe je Arm (`pit_wave_profile.py`) | Bilder mit Boxenaktivität nicht teurer (Nachher 11,4 gegen 13,7 ms Step, Vorher 13,5 gegen 14,4); Nachher beginnt die Welle um Sekunde 300 statt vor 170; Höchstwert je Sekunde in der ersten Welle +5 bis 10 % gegen ruhige Abschnitte |
| T-414 | Debug-Telemetrie an/aus: Nachher-Baum mit `racing.ai_telemetry=1 racing.cap_log=1` gegen ohne, Iron Chorus 800 trocken, Seed 731, zehn Paare (`vfx_baseline.py arms`, Arm `telemetry_on`) | Median +3,4 % (−1,5 bis +8,1 %, 7 von 10 langsamer), P99 −1,5 % (−3,7 bis +3,9 %); kein belegbarer Einfluss (unter 10 %) |
| T-415 | Vorher/Nachher, zehn weitere Paare VFX-01 und gepoolt mit den 7 früheren (Nachtrag 2026-12-06) | 10 Paare: Median +1,8 % (−4,3 bis +6,1 %), P99 +1,5 %; 17 Paare: +2,9 % (−4,3 bis +9,7 %), P99 +2,0 %; keine Regression belegt |
| T-416 | Vier volle Rennen (Legendary Set, 11 Runden, Seed 731, 800, Fenster 32 bis 852 s; Nachher, Vorher, Vorher, Nachher) | Vorher 85,6 und 86,5 fps (Median 11,54 / 11,40 ms, P99 25,0 / 24,7), Nachher 85,9 fps (11,47 ms, P99 24,7) bei 1,1 bis 1,2 % Fremdlast; Nachher 1: 80,9 fps bei 5,2 % |
| T-417 | Sekunden-Reihe der vier Rennen, Fenster der Boxenwelle gegen ruhige Fenster | Nachher 1: Welle 280 bis 420 s 1,5 bis 2 ms über 60 bis 160 s; Nachher 2: ≈ 1 ms, gleich hoch wie 420 bis 600 s; Vorher: keine Erhöhung; keine Last an der Welle belegt |
| T-418 | Ereignisse `tyre_damage` (RR_EV) bis Rennsekunde 170 und Gegenproben (`damage.lua`, `controller.lua` und `tuning.lua`, `special.lua` und `routes.lua` aus dem Vorher-Stand) | Vorher: Zusammenstoß bei 130,9 s mit 0,300 Schaden (Schwelle 0,30) → Schadensstopp in Runde 1; Nachher: 0,298 bei 135,1 s → kein Stopp; die drei Gegenproben bringen die frühe Welle nicht zurück |
| T-419 | O-146: Sekunden-Zeile im Engine-Log eines vollen Rennens | Einzelzeile bei 3892 Zeichen abgeschnitten; 14 Teile `RENDER_BENCHMARK_SECONDS_PART` ergeben 821 Sekunden ohne Lücke |
