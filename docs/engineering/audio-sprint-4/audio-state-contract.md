# Sprint 4 (Audio) — S4-10: Vertrag der Fahrzustände für das Audio (`audio-state-contract.md`)

Stand: 2026-11-23, Branch `feat/sprint4-audio-forge`. Gilt für `game/core/audio/drive_state.lua` (der Adapter) und seine Anbindung in `game/core/audio/session.lua`. **Der Adapter liest, er schreibt nie:** keine Zeile in `game/core/kart`, `race` oder einer anderen Gameplay-Datei wurde geändert.

Kennzeichnung: **VERIFIED** = gemessen oder an Dateien/Code belegt (Test genannt); `NOT TESTED` / `NOT MEASURED` nach den gemeinsamen Regeln.

## 1. Was das Spiel an Fahrdaten wirklich hat (VERIFIED)

Der Zustand eines Karts ist **eine Lua-Tabelle** (`game/core/kart/controller.lua`, `M.new`, `M.step`), die ausschließlich die Fahrlogik schreibt. Die Audio-Module lesen sie heute **direkt und ungeschützt** (`engine.lua`: `kart.speed/maximum`, `kart.boost_time>0`; ein fehlendes Feld ist dort ein Lua-Fehler).

| Feld | Bedeutung | Schreiber | Bereich im echten Lauf | Anmerkung |
|---|---|---|---|---|
| `speed` | Betrag der Geschwindigkeit (m/s) | `controller.lua:109`: `sqrt(vx²+vz²)` | 0 bis 35,8 | **nie negativ:** Rückwärtsfahren steckt im Vorzeichen der Geschwindigkeit entlang der Blickrichtung, nicht in `speed` |
| `vx`, `vy`, `vz` | Geschwindigkeitsvektor (m/s) | Fahrlogik | — | `vy` ist die senkrechte Geschwindigkeit (Landung) |
| `x`, `y`, `z`, `yaw` | Lage | Fahrlogik, Mauern, Wiedereinsetzen | — | Blickrichtung `f = (sin yaw, cos yaw)` |
| `throttle`, `brake` | Eingabe 0 bis 1 | `M.step` (`k.throttle=input.throttle`) | 0 bis 1 | **fehlen vor dem ersten Schritt:** gemessen 181 Bilder lang (die 3 s Startzählung) |
| `grounded`, `airtime` | Boden/Luft, Flugzeit (s) | Fahrlogik | `airtime` 0 bis 1,1 | |
| `surface` | `"road"` oder `"offroad"` | `env.surface` | beide Werte | Wetter und Zonen ändern den Wert nicht |
| `drifting`, `drift_tier`, `charge` | Drift, Stufe 0 bis 3, Ladung | Fahrlogik | `charge` bis 6,8 | |
| `boost_time`, `boost_strength` | Boost (s), Stärke | `controller.boost` | bis 1,6 s / 10,5 | |
| `groove` | Groove-Anzeige | `groove/rewards.lua` | 0 bis **100** | Das Maximum ist Weltdaten (`world.groove.maximum`) |
| `pit`, `tyres`, `road_gameplay` | Boxen, Reifen, Gameplay-Zonen | andere Systeme | — | **nicht** Teil des Adapters (Tabellen mit eigener Logik) |

**Nicht vorhanden:** **RPM** (das Spiel hat kein Getriebe und keine Drehzahl; der Motorklang bildet seine Tonhöhe aus `speed` und `throttle`, siehe `04-engine-audio.md`) und **Beschleunigung** (nicht gespeichert, nur im Controller-Schritt berechnet). Der Adapter **erfindet keine RPM**; er liefert aus den vorhandenen Werten abgeleitete Größen (§3).

## 2. Die Schnittstelle (read-only)

```lua
local drive = require "game.core.audio.drive_state"
local a = drive.new{log = function(message) end}      -- log ist optional; ohne log schweigt der Adapter und zählt nur
local snapshot = drive.update(a, kart, ctx, dt)       -- liefert die EIGENE Tabelle a.s (jedes Update überschrieben)
drive.context(ctx_table, session, maximum, replay)    -- baut ctx aus der Sitzung, liest nur
```

`ctx`: `paused` (Rennpause), `phase` (`"ready"`, `"countdown"`, `"racing"`, `"finished"`), `replay` (Wiedergabe eines aufgezeichneten Clips), `maximum` (Höchstgeschwindigkeit für `speed_norm`; `engine.lua` nimmt `tuning.maximum_speed × handling.speed_multiplier`).

### Der Schnappschuss `a.s`

| Feld | Einheit/Typ | Bedeutung und Ersatzwert |
|---|---|---|
| `valid` | bool | der Kart ist eine lesbare Tabelle (sonst neutraler Schnappschuss) |
| `fresh` | bool | `speed` und `grounded` waren dieses Bild wirklich vorhanden |
| `phase`, `driving` | string, bool | Rennphase; `driving` ist wahr bei `racing` und `finished` (ein ins Ziel gefahrener Kart rollt weiter) |
| `paused`, `replay` | bool | Kontext |
| `speed` | m/s, 0 bis 80 | Betrag; fehlt `speed`, dient `sqrt(vx²+vz²)`; sonst Ersatz |
| `speed_norm` | 0 bis 1,25 | `speed / maximum` |
| `forward_speed`, `reverse` | m/s (mit Vorzeichen), bool | Geschwindigkeit entlang der Blickrichtung; `reverse` bei unter −0,5 m/s |
| `throttle`, `brake`, `has_input` | 0 bis 1, bool | Eingabe; `has_input` falsch, solange der Kart keine hat (Startzählung) |
| `accel` | m/s², ±60 | **abgeleitet**, aus den Geschwindigkeitswerten, mit 80 ms Glättung; 0 ohne stetigen Verlauf |
| `yaw_rate` | rad/s, ±12 | **abgeleitet**, über ±π hinweg richtig |
| `slip` | m/s, 0 bis 40 | **abgeleitet**: Seitengeschwindigkeit `vx·cos yaw − vz·sin yaw` |
| `grounded`, `airtime` | bool, 0 bis 10 s | |
| `surface` | string | wohlgeformter Name bis 24 Zeichen, sonst der letzte gute oder `"road"` |
| `drifting`, `drift_tier`, `charge` | bool, 0 bis 3, 0 bis 10 | |
| `boost`, `boost_time`, `boost_strength` | bool, 0 bis 10 s, 0 bis 20 | `boost` ist `boost_time > 0` |
| `groove` | 0 bis 1000 | Rohwert; das Normieren (Welt-Maximum 100) bleibt beim Leser |
| `touchdown_speed` | m/s | senkrechte Geschwindigkeit des Bildes **vor** der Landung, nur im Landungsbild |
| `edge.*` | bool, **ein Bild lang** | `drift_start`, `drift_stop`, `liftoff`, `touchdown`, `boost_start`, `boost_stop`, `surface_change`, `discontinuity` |

Zähler (`a.health`): `updates`, `missing[feld]`, `clamped[feld]`, `discontinuities`, `bad_dt`, `not_a_kart`. Sie sind die einzige Auskunft, wie oft etwas fehlte oder abgeschnitten wurde.

## 3. Was abgeleitet ist (und was nicht)

`accel`, `yaw_rate`, `slip`, `forward_speed`, die Flanken und `touchdown_speed` sind **Rechnungen aus gelesenen Werten**; das Spiel kennt sie nicht, und der Adapter schreibt sie nirgends zurück. **Keine RPM:** ein Konsument, der eine Drehzahl braucht (S4-11/S4-12), baut sie aus `speed_norm`, `throttle` und `accel` selbst und entscheidet dort, ob das passt.

## 4. Plausibilitätsgrenzen (`drive.LIMITS`)

| Größe | Grenze | Grund |
|---|---|---|
| `speed` | 80 m/s | Der schnellste Kart (`maximum_boost_speed` 38 × Faktoren, gemessen 35,8) liegt weit darunter; mehr ist ein schlechter Wert, kein schneller Kart |
| `speed_norm` | 1,25 | `engine.lua` begrenzt auf 1,2, plus Rand |
| `accel` / `yaw_rate` / `slip` | ±60 / ±12 / 40 | gemessen beim normalen Fahren, **Lua-Physik und echte Engine übereinstimmend**: Beschleunigung −49 bis +39 m/s², Gierrate ±1,9 rad/s, Querschlupf bis 9,5 m/s; **in 262 s Engine-Fahren (5250 Bilder) berührt nur ein Wandaufprall die Grenze** (siehe unten) |
| `airtime`, `boost_time`, `boost_strength`, `charge` | 10, 10, 20, 10 | gemessen 1,1, 1,6, 10,5, 6,8 |
| `groove` | 1000 | Welt-Daten (Metal: 100); der Adapter weist nur das Absurde ab |
| Schrittweite `dt` | 0 bis 0,25 s | länger ist ein Stillstand (Fenster ziehen, Debugger): für dieses Bild wird nichts abgeleitet |
| Haltezeit fehlender Werte | 0,25 s | danach der neutrale Wert |
| Sprung (Teleport) | größer als `max(4 m, 4 × erklärte Strecke + 2 m)` | Wiedereinsetzen, Boxen, Clipwechsel |

Werte außerhalb werden **abgeschnitten und gezählt**, nicht verworfen.

**Echte Engine (Bullet, `./tools/defold audio-smoke`, Iron Chorus, 3 Runden, 262 s, AI-Fahrer; Aufnahme mit `racing.audio_state=1`):** 5250 Bilder bei 20 Hz, **0** fehlende Werte, **0** Sprünge, Flanken Drift 29, Abheben 3, Boost 38; Spitze 35,9 m/s, Abhebezeit 1,15 s, Boost 1,63 s, Boost-Stärke 10,5, Ladung 6,85, Drift-Stufe 3, Groove 100. **Eine** echte Wandberührung (Tempo 14,7 → 7,5 m/s in einem 50-ms-Bild, roh −143 m/s²) sättigt die geglättete Beschleunigung für **2 Bilder** an der Grenze −60; sie wird als `clamped.accel` gezählt und bleibt im Schnappschuss ±60. Das ist gewollt: die Grenze ist hier eine **Sättigung** („hart gebremst“), kein Fehler; die Aufprallstärke selbst liefert das Kontaktereignis, nicht `accel`. `speed_norm` erreicht im Boost die Grenze 1,25 (35,9 / 25 = 1,44), das ist Absicht (wie das 1,2 in `engine.lua`) und wird nicht gezählt.

## 5. Fehlende Werte, Rennstart, Pause, Wiedergabe (die Regeln)

* **Fehlender oder kaputter Wert** (`nil`, `NaN`, `±inf`, falscher Typ): für `L.hold` = 0,25 s der letzte gute Wert, danach der **neutrale Wert** (0, `false`, `"road"`; `grounded` wahr). `speed` greift zuerst auf `sqrt(vx²+vz²)` zurück. Es gibt **keinen Fehler und keine Meldung je Bild:** mit `log` höchstens **eine** Meldung je Feld und Adapter, danach nur Zähler (2000 leere Bilder → höchstens 16 Meldungen, Test).
* **Kein Kart** (`nil`, Zahl, Zeichenkette, `false`): neutraler Schnappschuss, `valid = false`, kein Fehler.
* **Rennstart:** in `ready` und `countdown` ist `driving` falsch; die Werte werden trotzdem gelesen. `throttle`/`brake` fehlen dort real (181 Bilder, §1) und fallen auf 0 zurück. Es wird **nichts angenommen oder simuliert** (ein Kart bei 0 m/s bleibt 0 m/s).
* **Pause:** `ctx.paused` friert den Schnappschuss ein (keine Ableitung, keine Flanken), und das **erste Bild nach der Pause** beginnt die Ableitungen neu: keine Beschleunigungsspitze und keine Flanke aus dem Zustand, der sich während der Pause geändert hat.
* **Wiedergabe** (Riff Rewind, `ctx.replay`): fehlende Felder sind normal und werden **nicht gemeldet**; Lagesprünge beim Clipwechsel sind `discontinuity`, nicht Beschleunigung.
* **Sprung:** `edge.discontinuity`, `accel = 0`, `yaw_rate = 0`, **keine** Flanke in diesem Bild; das nächste Bild ist wieder stetig.
* **Schlechte Schrittweite:** nichts wird abgeleitet, `a.health.bad_dt` zählt (negativ, zu groß, nicht numerisch; Null ist erlaubt und wird nicht gezählt).

## 6. Die Read-only-Garantie und ihr Beleg

1. **Laufzeit:** ein Kart, dessen **jede Zuweisung einen Fehler wirft** (`__newindex`), wird über 600 wechselnde Bilder gelesen; kein Fehler, kein neues Feld, das Kontext-Objekt unverändert (`tests/audio_drive_state.lua` §3).
2. **Statisch:** `tests/test_audio_drive_state.py` verbietet in der Quelle jede Zuweisung über `kart.`/`session.`/`race.`, jedes `require`, Engine-, Datei- und Metatabellen-Zugriffe.
3. **Spiel-Diff:** dieselbe echte Runde (Iron Chorus, Bot, 4792 Bilder) **mit** und **ohne** Adapter endet **identisch**: Rennuhr, Rundenzeit, Spitzengeschwindigkeit, Groove und **jedes Feld** des Karts.
4. **Kein Schreiben in Audio:** der Adapter ruft den Audio-Dienst nicht auf; die Anbindung ändert keinen Ton (kein Konsument liest den Schnappschuss heute).

## 7. Anbindung und Kosten

`audio/session.lua` erzeugt je Menschen-Kart einen Adapter (`state.drive[1]`, im Koop `[2]`) und aktualisiert ihn **auch unter Pause** (der Rennzustand kommt aus `session.race`). **`engine.lua` liest ihn seit der Härtung** (`engine.step(state, session, dt, snapshot)`: Tempo, Gas, Boost, Boden kommen aus dem Schnappschuss, bei ungültigem oder fehlendem Schnappschuss liest es das Kart selbst mit Ersatzwerten; mit vollständigen Daten ist der Klang **bit-gleich** zu vorher, §8). Sonst liest ihn noch keine Audio-Datei; **S4-11 und S4-12** hängen sich an `state.drive[id].s`. Der Adapter legt je Bild **keine neue Tabelle** an (Schnappschuss, Flanken und Verlauf werden wiederverwendet); gemessener Mehraufwand im Engine-Lauf **rund 0,02 ms je Audio-Schritt im Mittel** (`04-engine-audio.md` §5). Die Gegner (`session.karts[2…]`) sind **nicht** angebunden (Aufgabe von S4-15).

## 8. Tests und Harness

```bash
.cache/ui-qa/bin/python -m unittest tests.test_audio_drive_state      # 7 Fälle, ca. 35 s; Lua-Lauf 1: Referenz (Lua 5.4) mit echter Runde, Lauf 2: LuaJIT (die Maschine der Engine) ohne die langsame Runde
# Die Motor-Eingaben (engine.lua) sind in tests/audio_engine_inputs.lua und laufen im selben Modul.
# Echte Engine neu aufzeichnen (dauert ca. 6 Minuten, Radeon, Null-Senke):
#   RIFF_AUDIO_STATE=1 RIFF_AUDIO_EVIDENCE=$PWD/build/audio-evidence-s410-state ./tools/defold audio-smoke
#   die AUDIO_STATE-Zeilen des Logs ergeben die Fixtures (Spalten wie die der Lua-Fixture)
# Lua-Physik neu aufzeichnen (nur wenn der Kart-Zustand sich absichtlich ändert):
#   RECORD_AUDIO_STATES="tests/fixtures/audio_drive_state_iron_chorus.csv" gesetzt vor tests/audio_drive_state.lua (siehe Kopf der Datei)
```

Der Harness hat drei Eingaben: **synthetische Folgen** (reine Verträge), **die echte Physik** (`tests/lap_harness.lua`: der echte Kart-Controller mit dem Bot, headless, 60 Hz) und **eine aufgezeichnete Folge** (`tests/fixtures/audio_drive_state_iron_chorus.csv`: 1597 Zeilen, 20 Hz, eine ganze Runde, **unverarbeitet**), dieselbe auch **beschädigt** (6 % Felder gelöscht, 2 % NaN/inf, deterministisch): der Adapter wirft nie, liefert keinen Wert außerhalb der Grenzen und meldet nur eine Handvoll Zeilen. Dazu **zwei Aufnahmen der echten Engine** (`tests/fixtures/audio_drive_state_engine_iron_chorus.csv`: 1800 Zeilen, die ersten 90 s mit Startzählung; `…_engine_wallhit.csv`: 201 Zeilen um den echten Wandaufprall): Flanken gleich den Zeilen der Datei, keine Sprünge, nichts außerhalb der Grenzen, beim normalen Fahren nichts abgeschnitten und nichts fehlend, beim Aufprall genau die gezählte Sättigung (`tests/audio_drive_state.lua` §9).

**Motor-Eingaben** (`tests/audio_engine_inputs.lua`): auf **jedem der 4792 Bilder** der echten Lua-Runde und auf **allen 1800 Zeilen** der Engine-Aufnahme sind Tonhöhe und beide Schichtpegel mit und ohne Schnappschuss **bit-gleich**; 637 beschädigte Eingaben (fehlend, NaN, inf, falscher Typ, kaputte Höchstgeschwindigkeit/Schrittweite) und acht beschädigte Sitzungsteile erzeugen keinen Fehler; das alte, ungeschützte `engine.lua` fällt an diesem Test durch (Gegenprobe).

## 9. Grenzen dieses Pakets (ehrlich)

* **Nicht im Engine-Lauf der Wiedergabe** getestet (Riff Rewind spielt über `rewind/audio.lua` und baut seine eigene Szene; der Adapter ist dort nicht angebunden): nur durch `ctx.replay` im Test abgedeckt, **NOT TESTED** in der Engine.
* **Koop** (zwei Adapter) ist im Code, aber **nicht** durch eine Koop-Runde getestet (`NOT TESTED`).
* **Gegner** sind nicht angebunden (S4-15).
* **Echte Engine:** aufgezeichnet und geprüft (AI-Fahrer, ein Rennen, eine Wandberührung); **nicht** aufgezeichnet sind Fahrten mit mehreren Wandkontakten, Wasser/Gras-Flächen, Boxengasse mit Spielerhalt (`NOT MEASURED`: der Bot hält nicht an). Die Aufprall-Beschleunigung wird bewusst gesättigt, nicht gemessen.
