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
| `accel` / `yaw_rate` / `slip` | ±60 / ±12 / 40 | gemessen im echten Lauf: Beschleunigung −49 bis +39 m/s² (20-Hz-Aufnahme), Gierrate ±1,9 rad/s; **im 60-Hz-Lauf wurde keine Grenze berührt** |
| `airtime`, `boost_time`, `boost_strength`, `charge` | 10, 10, 20, 10 | gemessen 1,1, 1,6, 10,5, 6,8 |
| `groove` | 1000 | Welt-Daten (Metal: 100); der Adapter weist nur das Absurde ab |
| Schrittweite `dt` | 0 bis 0,25 s | länger ist ein Stillstand (Fenster ziehen, Debugger): für dieses Bild wird nichts abgeleitet |
| Haltezeit fehlender Werte | 0,25 s | danach der neutrale Wert |
| Sprung (Teleport) | größer als `max(4 m, 4 × erklärte Strecke + 2 m)` | Wiedereinsetzen, Boxen, Clipwechsel |

Werte außerhalb werden **abgeschnitten und gezählt**, nicht verworfen.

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

`audio/session.lua` erzeugt je Menschen-Kart einen Adapter (`state.drive[1]`, im Koop `[2]`) und aktualisiert ihn **auch unter Pause** (der Rennzustand kommt aus `session.race`). Keine bestehende Audio-Datei liest ihn bisher; **S4-11 und S4-12** hängen sich an `state.drive[id].s`. Der Adapter legt je Bild **keine neue Tabelle** an (Schnappschuss, Flanken und Verlauf werden wiederverwendet); gemessener Mehraufwand im Engine-Lauf **rund 0,02 ms je Audio-Schritt im Mittel** (`04-engine-audio.md` §5). Die Gegner (`session.karts[2…]`) sind **nicht** angebunden (Aufgabe von S4-15).

## 8. Tests und Harness

```bash
.cache/ui-qa/bin/python -m unittest tests.test_audio_drive_state      # 4 Fälle, ca. 23 s; Lua-Lauf 1: Referenz (Lua 5.4) mit echter Runde, Lauf 2: LuaJIT (die Maschine der Engine) ohne die langsame Runde
# Neu aufzeichnen (nur wenn der Kart-Zustand sich absichtlich ändert):
#   RECORD_AUDIO_STATES="tests/fixtures/audio_drive_state_iron_chorus.csv" gesetzt vor tests/audio_drive_state.lua (siehe Kopf der Datei)
```

Der Harness hat drei Eingaben: **synthetische Folgen** (reine Verträge), **die echte Physik** (`tests/lap_harness.lua`: der echte Kart-Controller mit dem Bot, headless, 60 Hz) und **eine aufgezeichnete Folge** (`tests/fixtures/audio_drive_state_iron_chorus.csv`: 1597 Zeilen, 20 Hz, eine ganze Runde, **unverarbeitet**), dieselbe auch **beschädigt** (6 % Felder gelöscht, 2 % NaN/inf, deterministisch): der Adapter wirft nie, liefert keinen Wert außerhalb der Grenzen und meldet nur eine Handvoll Zeilen.

## 9. Grenzen dieses Pakets (ehrlich)

* **Nicht im Engine-Lauf der Wiedergabe** getestet (Riff Rewind spielt über `rewind/audio.lua` und baut seine eigene Szene; der Adapter ist dort nicht angebunden): nur durch `ctx.replay` im Test abgedeckt, **NOT TESTED** in der Engine.
* **Koop** (zwei Adapter) ist im Code, aber **nicht** durch eine Koop-Runde getestet (`NOT TESTED`).
* **Gegner** sind nicht angebunden (S4-15).
* **Unwägbarkeit:** die Aufnahme stammt vom Bot im Lauf-Harness (reine Lua-Physik ohne Bullet); die Wandkontakte der Engine (Bullet) können andere Spitzen liefern; die Grenzen lassen darauf Luft (Beschleunigung ±60 gegen gemessen −49 bis +39).
