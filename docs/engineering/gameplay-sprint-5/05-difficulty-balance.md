# 05 — Schwierigkeits-Testmatrix und Renndaten (S5-27)

Stand: 2026-12-04, Start-Commit `1d24da1f`, Branch `0.2.0-alpha.1`. Dieses Dokument ist die Matrix der 25 Grundkombinationen (5 Strecken × 5 Profile) mit Rohdatenverweis. Es bewertet **Daten**, ändert kein Spielverhalten und keine Datendatei. Die Rundenzahl je Profil (3 / 5 / 7 / 9 / 11) hat S5-14 bewiesen (`tests/race_length.lua`, `03-tire-and-pitstop-strategy.md` §10); hier wird gemessen, **was in diesen Rennen geschieht**.

Paketstatus und Pflichtbericht: [`packages/S5-27.md`](packages/S5-27.md). Rohdaten: [`baseline/S5-27-matrix-raw.txt`](baseline/S5-27-matrix-raw.txt) (175 Blöcke `### <Profil>-<Strecke>-<Rennsaat>-w<Wettersaat>-<Szenario>-<Mensch>[-pack0]`), Auswertung: [`baseline/S5-27-matrix-report.txt`](baseline/S5-27-matrix-report.txt) (entsteht aus den Rohdaten mit `python3 tools/validation/difficulty_matrix_report.py baseline/S5-27-matrix-raw.txt`; jede Zahl unten steht dort).

## 1. Was gemessen wurde und womit

- **Werkzeug:** `tools/validation/difficulty_matrix_probe.lua` (ein ganzes Rennen je Aufruf, nur lesend) auf dem analytischen Boden des Lap-Harness (`tests/weather_field.lua` → `tests/lap_harness.lua`): echte Laufzeit (`game/main/runtime.lua`), echte KI, echte Boxenstrecke, **zwölf aktive Fahrer** je Rennen, Schwierigkeit aus `game/content/foundation/difficulties.json`. **Keine Engine** (siehe §9, NOT TESTED).
- **Auswertung:** `tools/validation/difficulty_matrix_report.py` (Test `tests/test_difficulty_matrix_report.py`, 5 Fälle).
- **Einzige Änderung an bestehendem Code:** `tests/weather_field.lua` reicht die Option `humans` an `runtime.new` weiter (eine Zeile, rückwärtsverträglich; ohne die Option unverändert).
- **Läufe:** 130 Rennen: 75 Matrixrennen (5 Strecken × 5 Profile × Saaten 731/741/751, Wettersaat 11 = klar), 10 gedrehte Menschen-Slots Headliner und 20 Encore/Legendary Set (Menschen-Slot `rhythm_kaur`, `imani_reed`, Saat 731), 5 Wetterläufe Headliner (Regen Wettersaat 21 auf vier Strecken, Schnee 41 auf Frostfire Run), 20 Messläufe ohne Pack-Pace-Kopplung (O-02, §7; Headliner und Legendary Set, Saaten 731/741) und 45 Messläufe mit Slot 1 als KI (O-115, §7a; Headliner, Encore, Legendary Set × 5 Strecken × 3 Saaten). Zusammen 175 Rennen, **175 von 175 mit 12 von 12 im Ziel** (Rundenzahl, Rundenzeiten = Zielzeit, Platzfolge = Zielzeitfolge: 0 Verletzungen).
- **Reifen:** die Wahl der Fahrer (Startsatz je Fahrer im Rohblock, `tyre=`: 1 548 Mal `dry`, 8 `snow`, 4 `wet` bei 1 560 Fahrer-Rennen); Stopps wählt die vorhandene Boxenlogik. **Wetter:** klar (Wettersaat 11) in der Matrix, sonst wie angegeben.
- **Menschen-Slot:** Slot 1 (Standard `mika_blaze`) wird im Lauf vom selben Autopiloten gefahren (`runtime.step(…, autoplay)`); „Rotation“ tauscht nur Fahrer und Kart (§5). Ein echter Mensch oder ein echtes Gamepad ist **NOT TESTED**.
- **Zählweise:** eine Strecke × ein Profil × eine Saat = ein Rennen; die Zelle (Zeile der Matrix) fasst drei Saaten zusammen. „Abstand 1.–letzte KI“ lässt Slot 1 weg (§4, H-1).

Befehl je Rennen:

```text
python3 tools/validation/run_lua.py tools/validation/difficulty_matrix_probe.lua race <Profil> <Strecke> <Rennsaat> <Wettersaat> <Szenario|-> [Mensch|-] [pack0]
```

Je Rennen schreibt der Lauf `DM RACE` (Profil, Strecke, Saaten, Szenario, Pack, Mensch, Runden, Fahrer, im Ziel, Zeit, Ticks), je Fahrer `DM D` (Fahrer, Kart, Startplatz, Platz, Zielzeit, beste Runde, Runden, Startsatz, Stopps und Stopp-Runden, Wandkontakte, Drehungen, Wiedereinstiege, Fehler, schwere Fehler, Kontakte, Routen aufgenommen/abgeschlossen/gescheitert, Sprünge, Landungen, perfekte Landungen), `DM LAPS` (alle Rundenzeiten) und `DM DIGEST` (Fingerabdruck: gleiche Eingabe = gleicher Lauf).

## 2. Die Matrix (25 Zeilen, Test-IDs DM-01 bis DM-25)

Zelle = drei Saaten (731, 741, 751), Wettersaat 11, Standard-Menschen-Slot `mika_blaze`, zwölf Fahrer. Alle 25 Zeilen gelaufen; **keine Zelle NOT TESTED**. Test-ID → Rennen: `DM-nn` = Zeile `nn` der Reihenfolge Iron Chorus, Razorline Riot, Cathedral Circuit, Machine Reign, Frostfire Run, je Warm-Up bis Legendary Set (Blöcke `### <Profil>-<Strecke>-<Saat>-w11----` im Rohfile).

| Test-ID | Strecke | Profil | Runden (Soll / gezählt) | Saaten | beendet (je Rennen) | Sieger Median (s) | Spanne der Sieger (s) | Feld Median (s) | Runde Median (s) | Abstand 1.–2. Median (s) | Abstand 1.–12. Median (s) | Abstand 1.–letzte KI Median (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| DM-01 | `iron_chorus` | warm_up | 3 / 3 | 731,741,751 | 12/12 12/12 12/12 | 230.6 | 227.1..231.0 | 232.8 | 74.72 | 0.27 | 6.8 | 6.6 |
| DM-02 | `iron_chorus` | opening_act | 5 / 5 | 731,741,751 | 12/12 12/12 12/12 | 368.4 | 367.8..371.5 | 373.9 | 73.38 | 1.00 | 10.9 | 10.9 |
| DM-03 | `iron_chorus` | headliner | 7 / 7 | 731,741,751 | 12/12 12/12 12/12 | 519.5 | 519.3..523.5 | 526.2 | 74.76 | 1.98 | 15.0 | 14.9 |
| DM-04 | `iron_chorus` | encore | 9 / 9 | 731,741,751 | 12/12 12/12 12/12 | 672.4 | 672.0..678.9 | 683.7 | 74.34 | 0.95 | 22.5 | 21.2 |
| DM-05 | `iron_chorus` | legendary_set | 11 / 11 | 731,741,751 | 12/12 12/12 12/12 | 805.3 | 803.4..809.1 | 816.8 | 72.30 | 3.38 | 32.4 | 22.3 |
| DM-06 | `razorline_riot` | warm_up | 3 / 3 | 731,741,751 | 12/12 12/12 12/12 | 241.0 | 238.8..242.1 | 245.6 | 80.16 | 0.60 | 9.0 | 9.0 |
| DM-07 | `razorline_riot` | opening_act | 5 / 5 | 731,741,751 | 12/12 12/12 12/12 | 380.2 | 376.9..380.2 | 385.7 | 75.22 | 1.38 | 10.1 | 10.1 |
| DM-08 | `razorline_riot` | headliner | 7 / 7 | 731,741,751 | 12/12 12/12 12/12 | 526.2 | 525.5..527.1 | 534.9 | 75.25 | 1.27 | 19.7 | 18.4 |
| DM-09 | `razorline_riot` | encore | 9 / 9 | 731,741,751 | 12/12 12/12 12/12 | 687.7 | 686.6..692.0 | 697.4 | 75.59 | 2.23 | 21.8 | 21.8 |
| DM-10 | `razorline_riot` | legendary_set | 11 / 11 | 731,741,751 | 12/12 12/12 12/12 | 823.2 | 822.9..831.2 | 846.3 | 74.35 | 0.99 | 57.5 | 38.4 |
| DM-11 | `cathedral_of_ash` | warm_up | 3 / 3 | 731,741,751 | 12/12 12/12 12/12 | 296.0 | 291.0..296.7 | 298.9 | 96.66 | 0.43 | 8.2 | 8.2 |
| DM-12 | `cathedral_of_ash` | opening_act | 5 / 5 | 731,741,751 | 12/12 12/12 12/12 | 481.7 | 479.2..482.6 | 486.8 | 95.74 | 0.68 | 15.3 | 15.3 |
| DM-13 | `cathedral_of_ash` | headliner | 7 / 7 | 731,741,751 | 12/12 12/12 12/12 | 684.2 | 683.0..693.0 | 696.2 | 97.18 | 0.88 | 18.9 | 18.9 |
| DM-14 | `cathedral_of_ash` | encore | 9 / 9 | 731,741,751 | 12/12 12/12 12/12 | 872.1 | 865.0..873.8 | 888.3 | 95.57 | 2.14 | 40.0 | 38.1 |
| DM-15 | `cathedral_of_ash` | legendary_set | 11 / 11 | 731,741,751 | 12/12 12/12 12/12 | 1061.5 | 1061.0..1062.0 | 1082.9 | 95.10 | 4.29 | 77.5 | 32.0 |
| DM-16 | `machine_reign` | warm_up | 3 / 3 | 731,741,751 | 12/12 12/12 12/12 | 293.0 | 292.8..293.6 | 297.1 | 96.51 | 1.08 | 8.0 | 8.0 |
| DM-17 | `machine_reign` | opening_act | 5 / 5 | 731,741,751 | 12/12 12/12 12/12 | 475.7 | 474.2..475.7 | 482.9 | 94.44 | 1.92 | 13.6 | 13.6 |
| DM-18 | `machine_reign` | headliner | 7 / 7 | 731,741,751 | 12/12 12/12 12/12 | 663.7 | 658.7..666.8 | 673.9 | 93.61 | 1.25 | 16.4 | 16.4 |
| DM-19 | `machine_reign` | encore | 9 / 9 | 731,741,751 | 12/12 12/12 12/12 | 838.9 | 835.6..842.6 | 851.1 | 91.97 | 4.44 | 42.3 | 17.4 |
| DM-20 | `machine_reign` | legendary_set | 11 / 11 | 731,741,751 | 12/12 12/12 12/12 | 1034.9 | 1029.1..1036.5 | 1046.1 | 92.61 | 1.33 | 56.5 | 19.7 |
| DM-21 | `frostfire_run` | warm_up | 3 / 3 | 731,741,751 | 12/12 12/12 12/12 | 293.2 | 290.8..293.4 | 295.7 | 96.44 | 0.36 | 8.9 | 8.9 |
| DM-22 | `frostfire_run` | opening_act | 5 / 5 | 731,741,751 | 12/12 12/12 12/12 | 485.8 | 484.3..488.3 | 491.8 | 97.48 | 0.42 | 15.0 | 15.0 |
| DM-23 | `frostfire_run` | headliner | 7 / 7 | 731,741,751 | 12/12 12/12 12/12 | 686.7 | 684.4..692.2 | 696.5 | 97.67 | 2.98 | 18.5 | 18.5 |
| DM-24 | `frostfire_run` | encore | 9 / 9 | 731,741,751 | 12/12 12/12 12/12 | 885.1 | 883.8..890.3 | 891.7 | 97.54 | 0.34 | 51.4 | 27.7 |
| DM-25 | `frostfire_run` | legendary_set | 11 / 11 | 731,741,751 | 12/12 12/12 12/12 | 1072.3 | 1066.7..1080.6 | 1089.1 | 97.23 | 4.40 | 90.4 | 26.6 |

Lesehilfe: „Runde Median“ ist der Median **aller** Runden aller zwölf Fahrer ohne die Startrunde (enthält Boxenrunden und verschlissene Sätze); „Abstand 1.–12.“ enthält Slot 1.

## 3. Ereignisse je Zelle (Summe der drei Saaten, 36 Fahrer-Rennen je Zelle)

| Strecke | Profil | Fahrer-Rennen | Boxenbesuche (Rennen) | Fahrer mit Stopp | Routeneinfahrten | abgeschlossen | gescheitert | Wandkontakte | Wiedereinstiege | Fehler (mistakes) | Drehungen |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `iron_chorus` | warm_up | 36 | 0/0/0 | 0/0/0 | 130 | 130 | 0 | 2 | 0 | 172 | 5 |
| `iron_chorus` | opening_act | 36 | 0/0/0 | 0/0/0 | 257 | 257 | 0 | 10 | 1 | 206 | 8 |
| `iron_chorus` | headliner | 36 | 1/0/0 | 1/0/0 | 345 | 345 | 0 | 14 | 1 | 206 | 8 |
| `iron_chorus` | encore | 36 | 7/2/2 | 7/2/2 | 466 | 466 | 0 | 29 | 0 | 159 | 5 |
| `iron_chorus` | legendary_set | 36 | 11/11/11 | 11/11/11 | 624 | 624 | 0 | 35 | 0 | 114 | 7 |
| `razorline_riot` | warm_up | 36 | 0/0/0 | 0/0/0 | 29 | 29 | 0 | 5 | 0 | 193 | 1 |
| `razorline_riot` | opening_act | 36 | 0/0/0 | 0/0/0 | 117 | 117 | 0 | 4 | 0 | 192 | 2 |
| `razorline_riot` | headliner | 36 | 0/1/0 | 0/1/0 | 166 | 166 | 0 | 1 | 0 | 178 | 3 |
| `razorline_riot` | encore | 36 | 5/4/4 | 5/4/4 | 224 | 224 | 0 | 3 | 0 | 137 | 13 |
| `razorline_riot` | legendary_set | 36 | 8/13/9 | 8/10/8 | 309 | 309 | 0 | 1 | 0 | 105 | 13 |
| `cathedral_of_ash` | warm_up | 36 | 0/0/0 | 0/0/0 | 101 | 101 | 0 | 0 | 1 | 240 | 0 |
| `cathedral_of_ash` | opening_act | 36 | 0/2/0 | 0/2/0 | 246 | 246 | 0 | 2 | 0 | 261 | 5 |
| `cathedral_of_ash` | headliner | 36 | 7/3/5 | 7/3/5 | 353 | 353 | 0 | 2 | 0 | 237 | 16 |
| `cathedral_of_ash` | encore | 36 | 12/11/11 | 11/11/10 | 470 | 470 | 0 | 10 | 0 | 174 | 23 |
| `cathedral_of_ash` | legendary_set | 36 | 11/12/12 | 11/11/11 | 634 | 634 | 0 | 0 | 0 | 127 | 18 |
| `machine_reign` | warm_up | 36 | 0/0/0 | 0/0/0 | 142 | 142 | 0 | 0 | 0 | 224 | 7 |
| `machine_reign` | opening_act | 36 | 0/0/0 | 0/0/0 | 309 | 309 | 0 | 0 | 0 | 283 | 14 |
| `machine_reign` | headliner | 36 | 3/1/5 | 3/1/5 | 553 | 553 | 0 | 3 | 1 | 213 | 9 |
| `machine_reign` | encore | 36 | 11/14/11 | 11/11/11 | 756 | 756 | 0 | 18 | 0 | 167 | 17 |
| `machine_reign` | legendary_set | 36 | 13/12/11 | 11/11/11 | 945 | 945 | 0 | 1 | 0 | 121 | 14 |
| `frostfire_run` | warm_up | 36 | 0/0/0 | 0/0/0 | 263 | 263 | 0 | 0 | 0 | 194 | 6 |
| `frostfire_run` | opening_act | 36 | 0/1/0 | 0/1/0 | 429 | 429 | 0 | 0 | 0 | 239 | 12 |
| `frostfire_run` | headliner | 36 | 2/7/2 | 2/7/2 | 588 | 588 | 0 | 0 | 0 | 218 | 24 |
| `frostfire_run` | encore | 36 | 10/11/11 | 10/11/10 | 770 | 768 | 2 | 0 | 0 | 180 | 19 |
| `frostfire_run` | legendary_set | 36 | 13/11/11 | 11/11/11 | 960 | 959 | 1 | 0 | 0 | 118 | 21 |

Gescheiterte Routen: **3 von 10 186** Einfahrten in Matrixrennen (Frostfire Run Encore 2, Legendary Set 1; alle trocken), keine anderswo. Ausfälle (DNF): **0** — alle 175 Rennen enden mit 12 von 12 (der Befund O-10 „Fahrer 4 beendet die erste Runde nicht“ aus dem Engine-Lauf S5-04 trat in den analytischen Läufen nicht auf; er ist damit weder bestätigt noch widerlegt, siehe §9).

## 4. Auswertung und vorläufige Befunde (nur Hypothesen)

**Rundentempo (Median aller Runden, s):**

| Strecke | warm_up | opening_act | headliner | encore | legendary_set | nicht langsamer mit der Schwierigkeit |
|---|---|---|---|---|---|---|
| `iron_chorus` | 74.72 | 73.38 | 74.76 | 74.34 | 72.30 | NEIN |
| `razorline_riot` | 80.16 | 75.22 | 75.25 | 75.59 | 74.35 | NEIN |
| `cathedral_of_ash` | 96.66 | 95.74 | 97.18 | 95.57 | 95.10 | NEIN |
| `machine_reign` | 96.51 | 94.44 | 93.61 | 91.97 | 92.61 | NEIN |
| `frostfire_run` | 96.44 | 97.48 | 97.67 | 97.54 | 97.23 | NEIN |

**Beste Runde (Median der besten Runden der elf KI-Fahrer, s):**

| Strecke | warm_up | opening_act | headliner | encore | legendary_set | nicht langsamer mit der Schwierigkeit |
|---|---|---|---|---|---|---|
| `iron_chorus` | 73.35 | 71.45 | 69.77 | 69.77 | 68.81 | NEIN |
| `razorline_riot` | 76.49 | 73.40 | 71.88 | 71.62 | 70.19 | ja |
| `cathedral_of_ash` | 95.69 | 92.03 | 90.08 | 90.04 | 89.80 | ja |
| `machine_reign` | 95.32 | 91.16 | 88.33 | 87.14 | 86.57 | ja |
| `frostfire_run` | 95.96 | 95.02 | 93.55 | 92.58 | 92.29 | ja |

**Boxenstopps je Profil (alle Matrixrennen, Runde = Runde, in der der Stopp beginnt):**

| Profil | Rennen | Fahrer-Rennen | Fahrer mit Stopp | Stopps gesamt | Stopp-Runden (Median) | frühester / spätester Stopp (Runde) | Stopps je Runde der Strecke |
|---|---|---|---|---|---|---|---|
| warm_up | 15 | 180 | 0 | 0 | - | - / - | - |
| opening_act | 15 | 180 | 3 | 3 | 1.0 | 1 / 3 | 1:2 3:1 |
| headliner | 15 | 180 | 37 | 37 | 2.0 | 1 / 5 | 1:5 2:19 3:6 4:6 5:1 |
| encore | 15 | 180 | 120 | 126 | 4.0 | 1 / 7 | 1:9 2:7 3:33 4:59 5:15 6:2 7:1 |
| legendary_set | 15 | 180 | 158 | 169 | 5.0 | 1 / 8 | 1:1 2:1 3:3 4:33 5:106 6:17 8:8 |

**Fahrer: Median Platz je Profil (Matrixrennen, 15 je Profil):**

| Fahrer | warm_up | opening_act | headliner | encore | legendary_set | Siege |
|---|---|---|---|---|---|---|
| nia_solara | 5.0 | 7.0 | 7.0 | 5.0 | 4.0 | 4 |
| kira_pulse | 5.0 | 8.0 | 4.0 | 6.0 | 6.0 | 6 |
| imani_reed | 5.0 | 6.0 | 7.0 | 7.0 | 6.0 | 9 |
| luca_moretti | 7.0 | 6.0 | 8.0 | 6.0 | 4.0 | 11 |
| jax_monroe | 9.0 | 6.0 | 5.0 | 4.0 | 7.0 | 8 |
| rhythm_kaur | 5.0 | 6.0 | 6.0 | 5.0 | 7.0 | 3 |
| leo_cruz | 6.0 | 4.0 | 6.0 | 6.0 | 5.0 | 5 |
| zoe_volt | 7.0 | 5.0 | 5.0 | 7.0 | 4.0 | 12 |
| valen_koa | 7.0 | 7.0 | 8.0 | 9.0 | 8.0 | 4 |
| sage_chen | 8.0 | 7.0 | 6.0 | 5.0 | 7.0 | 6 |
| tex_rivers | 6.0 | 9.0 | 7.0 | 7.0 | 8.0 | 4 |
| mika_blaze | 7.0 | 6.0 | 7.0 | 12.0 | 12.0 | 3 |

Was die Daten zeigen und was nicht:

1. **H-1 Menschen-Slot ist kein Maßstab (Hypothese, Messartefakt).** Slot 1 hat in **allen 130 Rennen der Autopilot-Messung null Boxenstopps**, die KI-Fahrer ab Encore fast alle einen (Encore 120 von 180, Legendary Set 158 von 180 Fahrer-Rennen). Der Slot fährt in Encore und Legendary Set mit abgenutzten Sätzen und landet fast immer auf Platz 12 (Median 12, +4,4 s und +8,0 s je Runde gegen das Feld), unabhängig vom Fahrer (`rhythm_kaur`, `imani_reed`, `mika_blaze`: §5). Ursache laut Code: Boxenanforderungen des Menschen-Slots kommen nur aus `controls.pit` (`game/main/runtime.lua`); der Autopilot des Slots bestellt keinen Stopp. Folge: die Spalte „Abstand 1.–12.“ ist ab Encore vom Slot aufgebläht; „Abstand 1.–letzte KI“ ist die belastbare Spanne. **Gegenmessung (§7a, 45 Rennen):** fährt Slot 1 mit den Boxen- und Reifenentscheidungen der KI, stoppt er in 28 von 45 Rennen (Encore 10 von 15, Legendary Set 15 von 15), landet im Median auf Platz 8 (Encore) und 6 (Legendary Set) und der Abstand 1.–12. sinkt von 34,9 auf 23,4 s (Encore) und von 60,2 auf 34,7 s (Legendary Set). Damit ist H-1 belegt: Das Feld ist ohne den stoppfreien Slot deutlich enger als die Matrixspalte „Abstand 1.–12.“ zeigt. Wie ein **echter Mensch** im Feld abschneidet, ist **NOT TESTED** (Schlusspunkt in §9).
2. **H-2 Die Spanne des KI-Feldes wächst mit dem Profil, aber nicht je Runde.** Median Abstand Sieger – letzte KI: 8,2 / 13,6 / 18,4 / 21,8 / 26,6 s (Warm-Up bis Legendary Set). Je Runde: 2,7 / 2,7 / 2,6 / 2,4 / 2,4 s. Die Schwierigkeit verengt das Feld je Runde nur leicht; die Spanne wächst vor allem mit der Rennlänge (Hypothese: bei einem Feld, das enger zusammen sein soll, wäre das ein Thema für S5-28/S5-29, **nicht** von S5-27 gelöst).
3. **H-3 Die schnellste Runde fällt mit dem Profil, der Rundenmedian nicht.** Beste Runde der KI sinkt auf vier von fünf Strecken streng (Razorline Riot 76,5 → 70,2 s, Cathedral 95,7 → 89,8 s, Machine Reign 95,3 → 86,6 s, Frostfire 96,0 → 92,3 s; Iron Chorus 73,4 → 68,8 s; Headliner und Encore sind gerundet gleich 69,77 s, der Bericht meldet dort NEIN, weil Encore um Hundertstel langsamer ist). Der Median aller Runden fällt nicht monoton: er enthält Boxenrunden, verschlissene Sätze und Fehler. Beispiel Frostfire Run: Median 96,4 / 97,5 / 97,7 / 97,5 / 97,2 s, aber beste Runde 96,0 → 92,3 s. Das ist kein Defekt, sondern der Unterschied zwischen Spitze und Feld.
4. **H-4 Boxenstopps wachsen stark mit der Rennlänge (gemäß S5-14/S5-19).** Warm-Up 0 von 180 Fahrer-Rennen, Opening Act 3 (1,7 %), Headliner 37 (21 %), Encore 120 (67 %), Legendary Set 158 (88 %), dort 11 Fahrer-Rennen mit zwei Stopps (169 Stopps). Median Stopp-Runde 1,0 / 2,0 / 4,0 / 5,0. **Headliner streut stark nach Strecke:** Iron Chorus 1/0/0 Rennen mit Stopp je Saat, Cathedral Circuit 7/3/5, Frostfire Run 2/7/2: das ist der Bereich, in dem ein Stopp „gewählt“ statt „nötig“ ist. Ob das gewollt ist, ist offen (Hypothese; Zuständigkeit S5-28 bis S5-29 und Sprint-5-Boxenpakete, nicht S5-27).
5. **H-5 Razorline Riot Warm-Up fällt mit dem Rundenmedian heraus.** 80,2 s gegen 75,2 s bei Opening Act (+4,9 s; die anderen vier Strecken −2,1 bis +1,0 s). Im Rohblock (Saat 731) sind die Runden 2 der vorderen KI rund 5 s langsamer als Runde 3 (z. B. 80,3 s → 74,4 s). **Ursache nicht untersucht** (nur Messung); Hypothese: der Warm-Up-Fahrer lässt sich auf dieser Strecke in Runde 2 einbremsen und holt in Runde 3 auf. Kandidat für S5-28 (Balance bei 3 Runden).
6. **H-6 Fehler und Wandkontakte.** Fehler (`mistakes`, Summe je Zelle) sinken von Opening Act (192–283) bis Legendary Set (105–127) auf jeder Strecke (z. B. Cathedral Circuit 240 / 261 / 237 / 174 / 127; Warm-Up 172–240); das ist eine Messung, kein Vergleich gegen einen Sollwert. Wandkontakte sind auf **Iron Chorus** konzentriert (2 / 10 / 14 / 29 / 35 je 36 Fahrer-Rennen), auf den anderen Strecken 0 bis 18, meist 0–3. Hypothese: die Enge von Iron Chorus bei dichtem Feld; nicht untersucht.
7. **H-7 Routen.** Aufgenommene Routen steigen mit der Rennlänge je Strecke erwartungsgemäß (Frostfire Run 263 → 960); die Abschlussrate liegt bei 99,8 % (3 Stürze in 10 186 Einfahrten), nach O-107/O-108 (S5-26). Details je Abkürzung: `04-shortcuts-and-jumps.md` §15/§16.
8. **H-8 Wetter.** Regen kostet Headliner (7 Runden) im Feldmedian +15,9 bis +24,4 s (+2,3 % bis +4,6 %), Schnee auf Frostfire Run +45,6 s (+6,5 %); Routenstürze bei Regen: Iron Chorus 3, Cathedral Circuit 4 (siehe O-113), Machine Reign und Razorline Riot 0, Schnee 1. Alle Rennen enden 12 von 12 (Tabelle §6).
9. **H-9 Kein Fahrer dominiert.** Siege je Fahrer über 75 Matrixrennen: `zoe_volt` 12, `luca_moretti` 11, `imani_reed` 9, `jax_monroe` 8, `kira_pulse` 6, `sage_chen` 6, `leo_cruz` 5, `nia_solara` 4, `valen_koa` 4, `tex_rivers` 4, `mika_blaze` 3, `rhythm_kaur` 3 (Slot 1 mit `mika_blaze` ist dabei wegen H-1 benachteiligt). Kein Fahrer gewinnt mehr als 16 % der Rennen. Mit drei Saaten je Zelle ist das **keine** Aussage über die Reihenfolge, nur über „kein Ausreißer“.

## 5. Menschen-Slot: Rotation der Fahrer und Karts

Standard ist Slot 1 = `mika_blaze` / `hard_rock_kart`. In 30 Zusatzrennen wechselt der Slot auf `rhythm_kaur` (`dance_fusion_kart`) und `imani_reed` (`neo_soul_kart`): Headliner alle fünf Strecken (10 Rennen) und Encore/Legendary Set alle fünf Strecken (20 Rennen), Saat 731. Alle zwölf Fahrer bleiben im Feld (kein Fahrer doppelt, 0 Verstöße in allen 130 Blöcken); `mika_blaze` fährt dann als KI, die Reihenfolge der Rennliste ändert sich (Rohblock `DM D #<Platz>`).

| Profil | Rennen | Platz des Menschen-Slots (je Rennen) | Median Platz | Runde Slot gegen Feld (s) |
|---|---|---|---|---|
| warm_up | 15 | 4,7,11,6,9,6,2,9,12,2,8,12,3,12,7 | 7.0 | +0.64 |
| opening_act | 15 | 4,6,11,7,1,6,4,9,6,2,8,10,6,11,11 | 6.0 | +0.02 |
| headliner | 15 | 11,4,2,7,12,12,1,7,11,4,11,10,1,2,10 | 7.0 | +0.65 |
| encore | 15 | 11,12,10,12,12,12,10,9,12,12,12,12,7,8,10 | 12.0 | +4.37 |
| legendary_set | 15 | 12,12,12,12,12,12,12,12,12,12,12,12,12,12,12 | 12.0 | +8.02 |

Rotation (Feld Median gegen die Standard-Menschen-Rennen derselben Saat und Strecke, Headliner bis Legendary Set; vollständige Tabelle in §6): die Feldmedianzeit ändert sich in den 30 Rennen zwischen −12,8 und +7,9 s (Median −0,4 s); der Slot selbst bleibt unabhängig von Fahrer und Kart in Encore und Legendary Set auf Platz 12 (Ausnahmen: Razorline Riot Encore Platz 8 bis 9, Cathedral Circuit Encore Platz 10). Der Kart des Slots entscheidet also nicht über den Slot-Platz (H-1: der fehlende Stopp tut es).

## 6. Varianten: Regen, Schnee und gedrehte Menschen-Slots (Einzelläufe, Saat 731)

| Strecke | Profil | Variante | Saat | Sieger (s) | Feld Median (s) | gegen trocken Standard (Feld Median, s) | Platz Slot 1 (Standard trocken) | beendet | Boxenbesuche | Stürze (Routen) | Wandkontakte |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `iron_chorus` | headliner | Mensch imani_reed | 731 | 519.7 | 527.7 | -4.2 | imani_reed 1. (mika_blaze 1.) | 12/12 | 2 | 0 | 5 |
| `iron_chorus` | headliner | Mensch rhythm_kaur | 731 | 515.5 | 526.8 | -5.1 | rhythm_kaur 6. (mika_blaze 1.) | 12/12 | 0 | 0 | 5 |
| `iron_chorus` | headliner | rain_front | 731 | 545.2 | 549.9 | +18.0 | mika_blaze 7. (mika_blaze 1.) | 12/12 | 3 | 3 | 32 |
| `iron_chorus` | encore | Mensch imani_reed | 731 | 676.3 | 681.8 | -1.9 | imani_reed 12. (mika_blaze 10.) | 12/12 | 5 | 0 | 11 |
| `iron_chorus` | encore | Mensch rhythm_kaur | 731 | 675.6 | 683.1 | -0.6 | rhythm_kaur 12. (mika_blaze 10.) | 12/12 | 5 | 0 | 16 |
| `iron_chorus` | legendary_set | Mensch imani_reed | 731 | 799.8 | 819.9 | -0.7 | imani_reed 12. (mika_blaze 12.) | 12/12 | 12 | 0 | 11 |
| `iron_chorus` | legendary_set | Mensch rhythm_kaur | 731 | 816.3 | 825.3 | +4.6 | rhythm_kaur 12. (mika_blaze 12.) | 12/12 | 10 | 0 | 15 |
| `razorline_riot` | headliner | Mensch imani_reed | 731 | 529.5 | 541.5 | +7.9 | imani_reed 2. (mika_blaze 1.) | 12/12 | 2 | 0 | 0 |
| `razorline_riot` | headliner | Mensch rhythm_kaur | 731 | 521.7 | 533.2 | -0.3 | rhythm_kaur 12. (mika_blaze 1.) | 12/12 | 0 | 0 | 1 |
| `razorline_riot` | headliner | rain_front | 731 | 546.3 | 557.9 | +24.4 | mika_blaze 1. (mika_blaze 1.) | 12/12 | 0 | 0 | 3 |
| `razorline_riot` | encore | Mensch imani_reed | 731 | 688.1 | 695.9 | +1.1 | imani_reed 9. (mika_blaze 7.) | 12/12 | 3 | 0 | 0 |
| `razorline_riot` | encore | Mensch rhythm_kaur | 731 | 685.3 | 692.6 | -2.1 | rhythm_kaur 8. (mika_blaze 7.) | 12/12 | 3 | 0 | 0 |
| `razorline_riot` | legendary_set | Mensch imani_reed | 731 | 827.0 | 846.7 | +2.5 | imani_reed 12. (mika_blaze 12.) | 12/12 | 10 | 0 | 3 |
| `razorline_riot` | legendary_set | Mensch rhythm_kaur | 731 | 815.6 | 844.1 | -0.1 | rhythm_kaur 12. (mika_blaze 12.) | 12/12 | 9 | 0 | 0 |
| `cathedral_of_ash` | headliner | Mensch imani_reed | 731 | 687.8 | 693.4 | -6.6 | imani_reed 7. (mika_blaze 11.) | 12/12 | 3 | 0 | 1 |
| `cathedral_of_ash` | headliner | Mensch rhythm_kaur | 731 | 687.0 | 696.0 | -4.1 | rhythm_kaur 3. (mika_blaze 11.) | 12/12 | 4 | 0 | 1 |
| `cathedral_of_ash` | headliner | rain_front | 731 | 697.7 | 715.9 | +15.9 | mika_blaze 9. (mika_blaze 11.) | 12/12 | 8 | 4 | 3 |
| `cathedral_of_ash` | encore | Mensch imani_reed | 731 | 871.2 | 886.8 | +7.9 | imani_reed 12. (mika_blaze 11.) | 12/12 | 11 | 0 | 4 |
| `cathedral_of_ash` | encore | Mensch rhythm_kaur | 731 | 868.6 | 881.4 | +2.5 | rhythm_kaur 10. (mika_blaze 11.) | 12/12 | 9 | 0 | 1 |
| `cathedral_of_ash` | legendary_set | Mensch imani_reed | 731 | 1069.1 | 1086.3 | +2.6 | imani_reed 12. (mika_blaze 12.) | 12/12 | 12 | 0 | 0 |
| `cathedral_of_ash` | legendary_set | Mensch rhythm_kaur | 731 | 1064.0 | 1083.9 | +0.2 | rhythm_kaur 12. (mika_blaze 12.) | 12/12 | 13 | 0 | 1 |
| `machine_reign` | headliner | Mensch imani_reed | 731 | 659.0 | 671.8 | -2.1 | imani_reed 3. (mika_blaze 4.) | 12/12 | 6 | 0 | 1 |
| `machine_reign` | headliner | Mensch rhythm_kaur | 731 | 666.7 | 670.9 | -3.0 | rhythm_kaur 8. (mika_blaze 4.) | 12/12 | 4 | 0 | 1 |
| `machine_reign` | headliner | rain_front | 731 | 673.2 | 691.3 | +17.4 | mika_blaze 8. (mika_blaze 4.) | 12/12 | 8 | 0 | 16 |
| `machine_reign` | encore | Mensch imani_reed | 731 | 841.2 | 849.8 | +0.5 | imani_reed 12. (mika_blaze 12.) | 12/12 | 11 | 0 | 4 |
| `machine_reign` | encore | Mensch rhythm_kaur | 731 | 838.9 | 849.1 | -0.3 | rhythm_kaur 12. (mika_blaze 12.) | 12/12 | 12 | 0 | 3 |
| `machine_reign` | legendary_set | Mensch imani_reed | 731 | 1025.4 | 1033.3 | -12.8 | imani_reed 12. (mika_blaze 12.) | 12/12 | 12 | 0 | 0 |
| `machine_reign` | legendary_set | Mensch rhythm_kaur | 731 | 1023.0 | 1039.3 | -6.9 | rhythm_kaur 12. (mika_blaze 12.) | 12/12 | 12 | 0 | 1 |
| `frostfire_run` | headliner | Mensch imani_reed | 731 | 692.0 | 698.6 | +2.1 | imani_reed 12. (mika_blaze 7.) | 12/12 | 5 | 0 | 0 |
| `frostfire_run` | headliner | Mensch rhythm_kaur | 731 | 690.0 | 701.0 | +4.4 | rhythm_kaur 10. (mika_blaze 7.) | 12/12 | 4 | 0 | 0 |
| `frostfire_run` | headliner | snow_front | 731 | 729.7 | 742.2 | +45.6 | mika_blaze 8. (mika_blaze 7.) | 12/12 | 4 | 1 | 1 |
| `frostfire_run` | encore | Mensch imani_reed | 731 | 881.4 | 890.2 | -0.4 | imani_reed 12. (mika_blaze 12.) | 12/12 | 10 | 0 | 0 |
| `frostfire_run` | encore | Mensch rhythm_kaur | 731 | 877.2 | 889.5 | -1.1 | rhythm_kaur 12. (mika_blaze 12.) | 12/12 | 11 | 0 | 0 |
| `frostfire_run` | legendary_set | Mensch imani_reed | 731 | 1085.4 | 1095.2 | +2.9 | imani_reed 12. (mika_blaze 12.) | 12/12 | 16 | 0 | 0 |
| `frostfire_run` | legendary_set | Mensch rhythm_kaur | 731 | 1066.2 | 1088.5 | -3.8 | rhythm_kaur 12. (mika_blaze 12.) | 12/12 | 11 | 0 | 0 |

## 7. O-02 Pack-Pace-Kopplung: Messung ohne Kopplung (nur Messung)

Messauftrag aus `11-open-issues.md` §1a: je Strecke und Stufe mehrere Seeds mit der Kopplung wie ausgeliefert, **ergänzend ein Vergleichslauf mit Stärke 0 nur als Messung**. Umsetzung: das Argument `pack0` setzt `rubber_band` des Profils im **Speicher des einen Prozesses** auf 0 (`require("game.core.race.difficulty").get(profile).rubber_band = 0`); keine Datendatei wird gelesen oder geschrieben, `ai/pace.lua` bleibt unverändert. 20 Rennen: Headliner und Legendary Set, fünf Strecken, Saaten 731 und 741, jeweils gegen das ausgelieferte Rennen derselben Saat.

| Strecke | Profil | Saat | Sieger ausgeliefert / ohne (s) | Feld Median ausgeliefert / ohne (s) | Abstand 1.-12. ausgeliefert / ohne (s) | Abstand 1.-2. ausgeliefert / ohne (s) | Stopps ausgeliefert / ohne | Sieger ausgeliefert / ohne |
|---|---|---|---|---|---|---|---|---|
| `iron_chorus` | headliner | 731 | 523.5 / 520.5 | 531.9 / 537.9 | 18.7 / 22.6 | 3.90 / 1.35 | 1 / 0 | mika_blaze / sage_chen |
| `iron_chorus` | headliner | 741 | 519.5 / 513.0 | 526.0 / 538.9 | 15.0 / 35.3 | 1.79 / 2.57 | 0 / 3 | imani_reed / imani_reed |
| `iron_chorus` | legendary_set | 731 | 805.3 / 806.3 | 820.6 / 829.6 | 32.4 / 42.8 | 3.38 / 6.71 | 11 / 11 | sage_chen / rhythm_kaur |
| `iron_chorus` | legendary_set | 741 | 803.4 / 807.3 | 816.8 / 833.7 | 60.2 / 47.9 | 4.19 / 8.12 | 11 / 10 | zoe_volt / zoe_volt |
| `razorline_riot` | headliner | 731 | 525.5 / 521.1 | 533.6 / 543.5 | 19.7 / 30.1 | 1.27 / 4.41 | 0 / 0 | mika_blaze / mika_blaze |
| `razorline_riot` | headliner | 741 | 527.1 / 520.2 | 534.9 / 538.7 | 23.3 / 32.0 | 2.39 / 5.12 | 1 / 0 | kira_pulse / kira_pulse |
| `razorline_riot` | legendary_set | 731 | 823.2 / 830.1 | 844.2 / 842.6 | 58.7 / 41.3 | 0.99 / 5.95 | 8 / 8 | zoe_volt / jax_monroe |
| `razorline_riot` | legendary_set | 741 | 831.2 / 823.7 | 847.1 / 841.4 | 27.7 / 40.6 | 0.92 / 6.84 | 13 / 10 | nia_solara / nia_solara |
| `cathedral_of_ash` | headliner | 731 | 684.2 / 688.7 | 700.0 / 700.3 | 36.1 / 32.8 | 2.76 / 2.37 | 7 / 6 | valen_koa / nia_solara |
| `cathedral_of_ash` | headliner | 741 | 693.0 / 683.4 | 696.2 / 699.5 | 8.7 / 28.4 | 0.48 / 2.38 | 3 / 4 | luca_moretti / zoe_volt |
| `cathedral_of_ash` | legendary_set | 731 | 1062.0 / 1067.8 | 1083.7 / 1095.1 | 77.5 / 87.0 | 6.49 / 3.45 | 11 / 13 | imani_reed / luca_moretti |
| `cathedral_of_ash` | legendary_set | 741 | 1061.0 / 1059.1 | 1074.6 / 1082.4 | 84.0 / 83.4 | 1.05 / 9.77 | 12 / 12 | kira_pulse / luca_moretti |
| `machine_reign` | headliner | 731 | 666.8 / 673.0 | 673.9 / 679.5 | 12.9 / 14.8 | 1.25 / 0.43 | 3 / 6 | rhythm_kaur / leo_cruz |
| `machine_reign` | headliner | 741 | 663.7 / 664.9 | 675.2 / 673.0 | 22.0 / 22.9 | 0.46 / 2.03 | 1 / 7 | luca_moretti / imani_reed |
| `machine_reign` | legendary_set | 731 | 1036.5 / 1025.3 | 1046.1 / 1049.6 | 56.5 / 65.3 | 0.14 / 5.99 | 13 / 11 | zoe_volt / kira_pulse |
| `machine_reign` | legendary_set | 741 | 1034.9 / 1029.6 | 1047.3 / 1037.0 | 49.9 / 66.6 | 2.87 / 2.69 | 12 / 11 | luca_moretti / sage_chen |
| `frostfire_run` | headliner | 731 | 684.4 / 689.5 | 696.5 / 701.1 | 18.5 / 18.1 | 2.98 / 2.75 | 2 / 2 | kira_pulse / valen_koa |
| `frostfire_run` | headliner | 741 | 692.2 / 695.0 | 703.3 / 716.1 | 29.6 / 27.6 | 3.23 / 9.67 | 7 / 6 | tex_rivers / leo_cruz |
| `frostfire_run` | legendary_set | 731 | 1080.6 / 1067.1 | 1092.3 / 1097.7 | 90.4 / 82.0 | 4.40 / 6.16 | 13 / 15 | leo_cruz / rhythm_kaur |
| `frostfire_run` | legendary_set | 741 | 1066.7 / 1066.8 | 1087.6 / 1094.7 | 103.0 / 116.7 | 2.18 / 9.55 | 11 / 11 | zoe_volt / luca_moretti |
| **Median headliner** | | 10 Rennen | | | 19.2 / 28.0 | | | |
| **Median legendary_set** | | 10 Rennen | | | 59.4 / 66.0 | | | |

Lesart: ohne Kopplung wird das Feld **breiter**: Abstand 1.–12. im Median 19,2 s → 28,0 s (Headliner) und 59,4 s → 66,0 s (Legendary Set); die Siegerzeit ändert sich im Median um −0,9 s (−13,5 bis +6,9 s), die Feldmedianzeit um +5,5 s (−10,3 bis +16,9 s). Die Kopplung verkleinert damit die Streuung des Feldes (vorhandene Pack-Pace-Kopplung, offen benannt wie in O-02 festgelegt), macht aber **keinen Sieger künstlich**: der Sieger (Fahrer) wechselt in 15 von 20 Paaren; die Siegerzeit streut zwischen −13,5 und +6,9 s, also ohne Richtung. Es ist kein Defekt im Sinn von O-02 gemessen (der Führende wird nicht spürbar künstlich eingeholt). Wetterläufe mit Pack0 und Encore/Opening Act ohne Kopplung: **NOT TESTED**.

## 7a. O-115 als Messung: Slot 1 mit den Entscheidungen der KI

Der Menschen-Slot bestellt im Autopiloten nie einen Boxenstopp (H-1). Messung: dieselben Rennen (Strecke, Profil, Saat) noch einmal mit `slotai` (Probe-Argument; `tests/weather_field.lua` setzt die Option `slot_ai`, der Teilnehmertyp von Slot 1 ist im Speicher dieses Prozesses `ai`, damit Boxen- und Reifenentscheidung wie bei den elf anderen laufen). Keine Datei und kein Spielcode ändert sich; ohne das Wort ist alles wie in §2. 45 Rennen: Headliner, Encore, Legendary Set × fünf Strecken × Saaten 731/741/751. Warm-Up und Opening Act haben praktisch keine Stopps (0 und 3 von 180) und wurden nicht wiederholt (**NOT TESTED**).

| Profil | Rennen | Platz Slot 1 Autopilot (Median) | Platz Slot 1 als KI (Median) | Stopps Slot 1 Autopilot / als KI (Rennen mit Stopp) | Abstand 1.-12. Autopilot / als KI (Median, s) | Abstand 1.-letzte KI Autopilot / als KI (Median, s) | Sieger gleich |
|---|---|---|---|---|---|---|---|
| warm_up | 0 | NOT TESTED | | | | | |
| opening_act | 0 | NOT TESTED | | | | | |
| headliner | 15 | 7.0 | 4.0 | 0 / 3 | 18.5 / 16.4 | 16.8 / 15.4 | 12 von 15 |
| encore | 15 | 12.0 | 8.0 | 0 / 10 | 34.9 / 23.4 | 22.2 / 23.4 | 7 von 15 |
| legendary_set | 15 | 12.0 | 6.0 | 0 / 15 | 60.2 / 34.7 | 25.9 / 32.0 | 7 von 15 |

Lesart: mit KI-Entscheidungen verteilt sich Slot 1 wie jeder andere Fahrer über das Feld (Plätze Encore 2 bis 12, Legendary Set 1 bis 10, Headliner 1 bis 12); der Abstand 1.–12. fällt auf 16,4 / 23,4 / 34,7 s (Headliner / Encore / Legendary Set) gegenüber 18,5 / 34,9 / 60,2 s mit Autopilot-Slot. Der Abstand 1.–letzte KI (elf Fahrer) ist in beiden Fassungen ähnlich (22,2 → 23,4 s Encore, 25,9 → 32,0 s Legendary Set); er schwankt mit dem veränderten Verkehr, weil derselbe Seed nach dem Stopp des Slots anders verläuft (der Sieger ist nur in 26 von 45 Paaren derselbe). **Die belastbare Feldspanne mit zwölf aktiven Fahrern ist also die Spalte „als KI“** (Median 1.–12.: Headliner 16,4 s, Encore 23,4 s, Legendary Set 34,7 s); die Matrix in §2 behält den Autopiloten, weil sie die Läufe von §2 unverändert belegt.

## 8. Rennintegrität

175 Rennen: alle zwölf Fahrer im Ziel; Rundenzahl je Fahrer gleich der des Profils; Summe der Rundenzeiten = Zielzeit (±0,05 s); Plätze eine Permutation 1..12; Platzfolge = Zielzeitfolge. **Verletzungen: 0** (Bericht, Abschnitt Integrität).

## 9. NOT TESTED / nicht gemessen

- **Echter Mensch, echtes Gamepad, manuelle Controller-Fahrten** (Schritt 6 der Aufgabe: „ausgewählte manuelle Controllerfahrten“): nicht gefahren (kein Eingabegerät in diesem Lauf; Eingabe wäre über das virtuelle Gamepad der Engine-Läufe aus S5-21..S5-25 möglich, aber ein Mensch fehlt). Die Matrixrennen sind **alle automatisch** (Autopilot im Slot 1).
- **Menschliche Reifen- und Boxenentscheidungen** (H-1), **Engine-Läufe** (Defold 1.14.1) für die 25 Zellen, **Bildrate**, andere Wetterlagen als Regen/Schnee Headliner, andere Wettersaaten, mehr als drei Saaten je Zelle (auffällige Zellen: H-5 Razorline Warm-Up, Legendary Set Frostfire Run mit Spanne 1 066,7 bis 1 080,6 s; nicht weiter vertieft).
- **Grudges/Rivalitäten und Zweikämpfe:** nur beobachtet (Kontaktzahlen), nicht ausgewertet; Schutzbereich unberührt.

## 10. Folgerungen für die nächsten Pakete (nur Vorschläge, nichts geändert)

- S5-28 (3/5/7 Runden): H-5 (Razorline Riot Warm-Up Runde 2), H-4 (Headliner-Stopps streuen nach Strecke). **Erledigt als Messung, siehe §11** (H-5 erklärt: Mindesttempo der Catwalk Cut plus Pack-Pace in der letzten Runde; H-4 erklärt: O-45; Freigabeantrag O-119).
- S5-29 (9/11 Runden): H-1 ist als Messung erledigt (§7a, `slotai`); für Spannen und Plätze ab Encore die Spalte „als KI“ benutzen, H-2.
- S5-30 (Fairnessaudit): O-02 Pack-Pace (Tabelle §7) als Eingangsdaten.

## 11. S5-28: Balance für 3 / 5 / 7 Runden (Warm-Up, Opening Act, Headliner)

Stand: 2026-12-04, Start-Commit `4791f92a`, Branch `0.2.0-alpha.1`. **Ergebnis: bereits erfüllt, keine Spieländerung** (`git diff 4791f92a -- game game.project` leer). Paketstatus und Pflichtbericht: [`packages/S5-28.md`](packages/S5-28.md). Rohdaten: [`baseline/S5-28-rounds-raw.txt`](baseline/S5-28-rounds-raw.txt) (95 Rennen, nur `DM`-Zeilen), Auswertung: [`baseline/S5-28-rounds-report.txt`](baseline/S5-28-rounds-report.txt) (`python3 tools/validation/difficulty_matrix_report.py --rounds baseline/S5-28-rounds-raw.txt`), Ursache H-5: [`baseline/S5-28-h5-plan-reasons.txt`](baseline/S5-28-h5-plan-reasons.txt). Jede Zahl unten steht in einer dieser Dateien.

### 11.1 Was gemessen wurde

Dieselbe Probe wie in S5-27 (`tools/validation/difficulty_matrix_probe.lua`, analytischer Boden des Lap-Harness, echte Laufzeit und KI, zwölf Fahrer, Slot 1 = Autopilot, **keine Engine**), um drei lesende Felder je Fahrer erweitert (`tyre_end` = Zustand des Satzes bis zur Zielflagge, `set_end`, `vmax` = Höchsttempo) und um eine `ROUTE`-Zeile je Routeneinfahrt mit der Runde. Die Felder lesen nur; sie ändern kein Rennen.

| Block | Rennen | Inhalt |
|---|---|---|
| Wiederholung der Matrix | 45 | Warm-Up, Opening Act, Headliner × 5 Strecken × Saaten 731/741/751, Wettersaat 11 klar (Test-IDs DM-01..03, 06..08, 11..13, 16..18, 21..23 aus S5-27) |
| ohne Pack-Pace (nur Messung) | 30 | `pack0`, Warm-Up und Opening Act × 5 Strecken × 3 Saaten (`rubber_band` 0 im Speicher des Prozesses; `pace.lua` und `difficulties.json` unverändert) |
| Wetter | 20 | Regen (Wettersaat 21; Iron Chorus, Razorline Riot, Cathedral Circuit, Thunderforge) und Schnee (41, Frostfire Run): Warm-Up und Opening Act Saat 731 (10), Headliner Saaten 741/751 (10) |

**Wiederholbarkeit:** alle 45 trockenen Rennen haben **denselben Fingerabdruck `DIGEST` wie in S5-27** (45 von 45 gleich, 0 abweichend; auch die sechs Rennen, die mit den `ROUTE`-Zeilen ein zweites Mal liefen). Das Werkzeug ändert also nichts am Rennen, und die Ausgangslage ist dieselbe wie in S5-27. 95 von 95 Rennen mit 12 von 12 im Ziel, Integrität 0 Verletzungen.

### 11.2 Die drei Profile sind unterscheidbar (Abnahme 1)

| | Warm-Up (3) | Opening Act (5) | Headliner (7) | Quelle |
|---|---|---|---|---|
| Fahrer-Rennen mit Stopp | 0 von 180 | 3 von 180 | 37 von 180 | Bericht „Reifenzustand“ |
| Satz am Ziel, Median (ohne Stopp) | 0,685 | 0,437 | 0,218 | dort |
| schlechtester Satz am Ziel | 0,444 | 0,156 | 0,000 | dort |
| unter 0,30 am Ziel | 0 | 16 von 177 | 108 von 143 | dort |
| Verlust ohne Stopp gegen die eigene beste Runde, Summe Runden 2..N (Median je Strecke) | 1,5 bis 5,2 s | 7,0 bis 16,0 s | 21,2 bis 41,5 s | „Stoppaufwand gegen Bleiben“ |
| Abstand 1.–2. (Median) / 1.–12. (Median), 15 Rennen | 0,59 / 8,2 s | 1,06 / 13,6 s | 1,79 / 18,5 s | „Zieleinläufe“ |
| Höchsttempo der KI, größtes (Slot 1 größtes) | 35,93 (35,93) m/s | 35,93 (35,93) | 35,93 (35,93) | „Höchsttempo“ |

Jede Zeile steigt von Warm-Up bis Headliner, nichts springt. Die Rundenleiter (Bericht, erste Tabelle) zeigt, wie der Verschleiß die Rennen trennt: Warm-Up bleibt ab Runde 2 flach (Iron Chorus 74,9 / 74,7 s), Opening Act wird auf der letzten Runde 1,1 bis 4,0 s langsamer, Headliner 1,0 bis 5,3 s (Runde 6/7: Iron Chorus 78,2 / 79,1 s gegen 71,3 s in Runde 3; Cathedral Circuit 103,0 / 108,3 s gegen 92,7 s).

### 11.3 Warm-Up (3 Runden): kontrollierbarer Einstieg, kein Pflichtstopp

* **Kein Stopp nötig und keiner verlangt:** 180 von 180 Fahrer-Rennen beenden ohne Stopp, der schlechteste Satz am Ziel hat 0,444 (nach der Verlustkurve in `03` §3 etwa 0,13 Haftungsverlust, kein Satz unter 0,30). Der Verlust ohne Stopp ist 1,5 bis 5,2 s über das ganze Rennen. Im Code gibt es keine Stoppflicht (`03` §10.2, Gate `tests/race_length.lua` 330 Assertions PASS).
* **Mensch:** der Spieler bekommt dieselben Werte (Satz, Haftung, Tempo, `03` §6); das Tempo des Menschen-Slots (Autopilot) liegt im Warm-Up 0,64 s je Runde hinter dem Feld (S5-27 §5), nicht davor.
* **H-5 / O-116 (Razorline Riot, Runde 2 etwa 5 s langsamer als Runde 3): erklärt, kein Defekt.** Es ist keine Verlangsamung in Runde 2, sondern eine Beschleunigung in Runde 3, und sie hängt an der Catwalk Cut. Belege:
  * Rundenleiter Razorline Riot Warm-Up (Median, Fahrer ohne Stopp): ausgeliefert 86,7 / 81,9 / **76,5 s**, ohne Pack-Pace 87,6 / 83,5 / **81,5 s**; die anderen vier Strecken ±1,7 s von Runde 2 auf 3.
  * Routeneinfahrten der Catwalk Cut (36 Fahrer-Rennen, 3 Saaten): ausgeliefert Runde 1: 3, Runde 2: 5, **Runde 3: 21**; ohne Pack-Pace **0 / 0 / 0**. Opening Act nimmt dieselbe Route 3,25 Mal je Fahrer-Rennen (0,65 je Runde), ohne Pack-Pace 3,08.
  * Grund: der Plan wird gefasst (Wahrscheinlichkeit rund 1, `ai/special.lua`), fällt dann aber am **Mindesttempo 18,2 m/s** der Catwalk Cut (`jump_speed` = `min_speed` 18,2): „lost required jump speed“ bei 17,2 bis 18,2 m/s (Median 17,7). Ohne Kopplung 20 solche Abbrüche in drei Runden (Runde 3: 10), ausgeliefert 12 (Runde 3: 1). In der letzten Runde hebt die Pack-Pace (`pace_final_scale`, `ai/pace.lua`) die Ausführungswerte der Fahrer hinter dem Führenden Richtung „fehlerfrei“; damit nehmen sie die Route häufiger (21 der 29 Einfahrten in Runde 3). Die Route ist geplant mit 3,58 s Gewinn (`ai_info.gain`); gemessen ist ihr Torzeitvorteil nach `04` §11.5 +1,0 bis +1,4 s trocken. Wie viel des Unterschieds in Runde 3 an der Route und wie viel an der besseren Ausführung der verfolgenden Fahrer liegt, ist **NOT MEASURED**.
  * Einordnung: die Warm-Up-KI ist per Daten nachsichtig (`throttle_execution` 0,78, `shortcut_competence` 0,55) und verfehlt das Tempo knapp; das ist die Folge der Nachsicht, nicht ein Fehler der Runde 2. Der Sprung in der letzten Runde ist die vorhandene Pack-Pace-Kopplung (O-02 entschieden: unverändert, offen ausgewiesen). Weder `ai/pace.lua` noch `shortcut_competence` noch `rubber_band` wurden geändert; die Wahl zwischen den Optionen (**O-119**) hat der Inhaber am 2026-12-04 getroffen: belassen.

### 11.4 Opening Act (5 Runden): faire Zielabstände, verständliche Reifen- und Wettereffekte

* **Ohne Stopp ist der Normalfall:** 177 von 180 beenden ohne Stopp (Satz am Ziel 0,437, 16 darunter 0,30). Der Verlust ohne Stopp ist 7,0 bis 16,0 s (Median je Strecke). Der Stoppaufwand ist nur auf Cathedral Circuit messbar (zwei Stopps, Stopprunde +13,6 s gegen die Runde davor); dort ist es knapp: 22 von 34 Fahrern ohne Stopp verlieren mehr als diese +13,6 s, und genau dort stoppen zwei. Auf den anderen Strecken gab es keinen (Frostfire Run: einen, nicht auswertbar). Ein Stopp ist hier eine Wahl am Rand, kein Muss.
* **Zielabstände:** Abstand 1.–2. Median 1,06 s, 3 von 15 Rennen unter 0,5 s, 6 unter 1 s, keines ab 3 s; 1.–12. Median 13,6 s. Die Rennen enden weder in Kolonne noch auseinandergerissen.
* **Wetter (Wettersaat 21 Regen / 41 Schnee, Saat 731):** das Feld braucht im Median **+14,5 bis +24,7 s** (Regen) und +26,9 s (Schnee) gegen trocken (Warm-Up +5,3 bis +12,2 s, +11,8 s Schnee), alle Rennen mit 12 von 12 im Ziel. Beim Start fahren 0 von 12 auf RAIN, im Schnee 3 von 12 auf FROST; gestoppt hat in den fünf Opening-Act-Läufen niemand. Warum, ist nicht ausgewertet; plausibel (nicht gemessen) ist, dass ein Wechsel in fünf Runden nicht zurückbringt, was die Boxengasse kostet (`03` §4: RAIN gegen SPEED auf Machine Reign 1,6 / 6,1 / 7,7 / 4,8 s in den Runden 1 bis 4).
* **Pack-Pace in dieser Länge:** Opening Act nimmt die Catwalk Cut mit und ohne Kopplung fast gleich (3,25 gegen 3,08 Einfahrten); die Kopplung verschiebt hier Runde 2 um 0,3 bis 3,5 s und die letzte Runde um 0,5 bis 2,3 s, nicht die Form der Leiter.

### 11.5 Headliner (7 Runden): nachvollziehbare Taktik

* **Die Taktik hat einen messbaren Preis:** Verlust ohne Stopp 21,2 bis 41,5 s je Fahrer-Rennen (Median je Strecke); Stopprunde gegen die Runde davor +14,8 s (Cathedral Circuit, 15 Stopps), +16,2 s (Thunderforge, 9), +10,1 s (Frostfire Run, 11); Iron Chorus und Razorline Riot haben je nur einen Stopp (+12,9 und +22,4 s, kein Median). Der Verschleiß bildet die Taktik: 108 von 143 Fahrern ohne Stopp kommen mit einem Satz unter 0,30 ins Ziel, und die letzte Runde ist auf Cathedral Circuit, Thunderforge und Frostfire Run 4,0 bis 5,3 s langsamer als die vorletzte.
* **O-117 (Stoppzahl streut nach Strecke und Saat): erklärt, nicht verändert.** Stoppfahrer je Strecke (36 Fahrer-Rennen): Iron Chorus 1, Razorline Riot 1, Cathedral Circuit 15, Thunderforge 9, Frostfire Run 11. Auf Iron Chorus kostet das Bleiben 28,7 s (Median, 35 Fahrer ohne Stopp) und nach `03` §4 +44,8 s gegen eine Boxengasse von 24 s, die KI stoppt trotzdem nur einmal in 36 Rennen. Ursache ist die in O-45 benannte ältere Reifenkurve im Strategiemodell der KI (`pace_quadratic` 0,92, unterschätzt den Verlust bei Zustand 0,30 um 1,8-fach). Der Inhaber hat am 2026-12-02 entschieden, sie bis Sprint 8 zu belassen; S5-28 ändert sie nicht. Folge für das Profil: die Stoppzahl im Headliner ist heute vor allem von der Strecke bestimmt (1, 1, 15, 9, 11 von 36); die Streuung über die Saaten innerhalb einer Strecke (Frostfire Run 2 / 7 / 2) ist im Einzelnen nicht aufgeschlüsselt (**NOT MEASURED**).
* **Wetter (Regen/Schnee, Saaten 741/751):** Feld +18,0 bis +31,0 s gegen trocken, Stopps 2 bis 16 von 24 Fahrer-Rennen (Thunderforge 14, Frostfire Run 16; im Schnee starten 11 von 24 auf FROST); alle 10 Rennen mit 12 von 12 im Ziel. Die Routenstürze im Regen (Iron Chorus 8, Cathedral Circuit 15 in je zwei Rennen) sind der bekannte Trackrisiko-Befund aus S5-26 (S26-2: Regen-Stürze mit abgefahrenen Reifen; Cathedral Circuit: O-113), kein neuer; hier nicht weiter aufgeschlüsselt.

### 11.6 Zieleinläufe: spiegeln sie die Leistung? (Szenario 4, Abnahme: fair)

| Profil | Abstand 1.–2. Median | unter 0,5 s | 3 s und mehr | Rang Platz gegen beste Runde (Spearman) | ohne Pack-Pace: Abstand 1.–2. / Spearman |
|---|---|---|---|---|---|
| Warm-Up | 0,59 s | 7 von 15 | 0 | **0,07** | 2,60 s / **0,76** |
| Opening Act | 1,06 s | 3 von 15 | 0 | 0,37 | 2,36 s / 0,75 |
| Headliner | 1,79 s | 3 von 15 | 3 | 0,23 | NOT TESTED |

Lesart (nur Messung): ohne die Pack-Pace-Kopplung ordnet die beste Runde die Plätze deutlich (0,75 bis 0,76), mit ihr kaum (0,07 im Warm-Up). Knappe Ziele in Warm-Up und Opening Act entstehen also zu einem großen Teil aus der Kopplung, nicht aus gleicher Rundenleistung. Vorbehalt: die „beste Runde“ ist ein Näherungswert für das Tempo (sie enthält Routen, Fehler und die Verfolgungsrunde). Das verletzt keine der drei Abnahmepunkte und keine Schutzregel (kein Kart wird über sein Limit gehoben, `ai/pace.lua` Kopfkommentar, O-02), ist aber der Eingang für **S5-30**; **O-119** (Kopplung belassen) ist vom Inhaber am 2026-12-04 so entschieden.

### 11.7 Ursachen getrennt (Handling, Trackrisiko, Wear, Strategie)

| Befund | Ursache | Zuständig | Aktion in S5-28 |
|---|---|---|---|
| H-5 Razorline Warm-Up letzte Runde −5 s | KI-Kompetenz (Tempo an der Catwalk Cut) + Pack-Pace in der letzten Runde | geschützte KI (O-02, O-119) | keine, dokumentiert |
| O-117 Headliner-Stopps streuen | Strategiemodell (O-45) × Verschleiß je Strecke | Sprint 8 | keine, dokumentiert |
| Regen-Stürze Iron Chorus, Cathedral Circuit | Trackrisiko (O-113, S26-2) | Track Engineering | keine, bestätigt |
| Rundenverlust der letzten Headliner-Runden | Reifenverschleiß (`03` §3/§4, gemessen, gewollt) | Reifenmodell | keine |
| Handling | kein Befund in den kurzen Profilen (Wandkontakte 0 bis 29 je Zelle, Iron Chorus Spitze, S5-27 H-6) | — | keine |

### 11.8 Abnahme

* Profile unterscheidbar und fair: **erfüllt** (11.2, 11.6; Vorbehalt O-119 für die Wirkung der Pack-Pace auf knappe Ziele).
* Keine neu eingeführten Pflichtregeln: **erfüllt** (kein Code geändert; keine Stoppflicht, `03` §10.2).
* Änderungen aus realer Statistik begründet: **erfüllt** (es gibt keine Änderung; der einzige Eingriff vorgeschlagen ist O-119, mit Zahlen).
* Szenarien: 1 (3 Runden ohne Stopp) 180 von 180 und Gate; 2 (5 Runden mit und ohne Stopp) ohne Stopp 177 von 180, mit Stopp nur 3 Fahrer-Rennen (Stoppgründe nicht ausgewertet), ein Mensch-Stopp **NOT TESTED**; 3 (7 Runden, Wetter/Reifen) KI gemessen, Mensch **NOT TESTED**; 4 (Zieleinläufe) gemessen, Vorbehalt 11.6; 5 (kein künstlicher Tempovorteil der KI): Höchsttempo KI 35,93 m/s = Slot 1 35,93 m/s in allen drei Profilen, Tempo des Menschen-Slots im Feld +0,02 bis +0,65 s je Runde langsamer (S5-27 §5); die KI-Pace ist die vorhandene Pack-Pace (offen ausgewiesen).
* **NOT TESTED:** echter Mensch/Gamepad, Engine, Bildrate, Headliner ohne Pack-Pace, Wetter außer Regen/Schnee, mehr als drei Saaten je Zelle.

## 12. S5-29: Balance für 9 / 11 Runden (Encore, Legendary Set) — Langrennenprotokolle

Stand: 2026-12-04, Start-Commit `7d3fffc0`, Branch `0.2.0-alpha.1`. **Ergebnis: bereits erfüllt, keine Spieländerung** (`git diff 7d3fffc0 -- game game.project` leer; nur Messwerkzeug und Dokumente). Paketstatus und Pflichtbericht: [`packages/S5-29.md`](packages/S5-29.md). Rohdaten: [`baseline/S5-29-long-raw.txt`](baseline/S5-29-long-raw.txt) (130 Rennen, nur `DM`-Zeilen), Auswertung: [`baseline/S5-29-long-report.txt`](baseline/S5-29-long-report.txt) (`python3 tools/validation/difficulty_matrix_report.py --long baseline/S5-29-long-raw.txt`). Strategiefolgen: `03` §17; Test-IDs: `07` §40; Offenes: `11` §4ab (O-121..O-124).

### 12.1 Was gemessen wurde

Dieselbe Probe wie in S5-27/S5-28 (`tools/validation/difficulty_matrix_probe.lua`, analytischer Boden des Lap-Harness, echte Laufzeit und KI, zwölf Fahrer, **keine Engine**), um vier lesende Ausgaben erweitert: `COND` (Satzzustand am Ende jeder Runde), `STOP` (alle Felder jedes Boxenprotokolls `session.pit_log`: Grund, Runde, Satzzustand, Schaden, Plan-Zahlen, Anfrage-, Wechsel- und Rückkehrzeit), `TICK` (Wandzeit je Harness-Schritt) und `dmg` (Schadensereignisse je Fahrer). In **allen** langen Läufen fährt Slot 1 mit den Stopp- und Reifenentscheidungen der KI (`slotai`, Begründung O-115: der Autopilot-Slot bestellt nie einen Stopp); der Mensch/das Gamepad ist **NOT TESTED**.

| Block | Rennen | Inhalt |
|---|---|---|
| trocken | 30 | Encore und Legendary Set × 5 Strecken × Saaten 731/741/751, Wettersaat 11 klar |
| gleichbleibendes Wetter | 20 | `wet_day` (vier Strecken ohne Schnee, Wettersaat 21) und `heavy_snow` (Frostfire Run, Wettersaat 41), Saaten 731/741 |
| wechselndes Wetter | 20 | `rain_front` (vier Strecken) und `snow_front` (Frostfire Run), Saaten 731/741 |
| aufklarend | 8 | `clearing_rain`, vier Strecken ohne Schnee, Saat 731 |
| späte Stoppwahl (Gegenversuch) | 44 | Iron Chorus und Cathedral Circuit, Saaten 731/741: Slot 1 bestellt **genau einen** Stopp ab Runde k (Legendary Set k = 3..8, Encore k = 2..6), seine eigene Strategie ist im Prozess abgeschaltet (`stoplap=k`, nur Messung); die übrigen elf Fahrer fahren ihre normale Strategie |
| Vergleich ohne Stopp | 8 | die Autopilot-Rennen derselben Strecke und Saat aus `baseline/S5-27-matrix-raw.txt` (Slot 1 stoppt nie), unverändert hineinkopiert |

**Wiederholbarkeit:** alle 30 trockenen Rennen haben **denselben Fingerabdruck `DIGEST` wie die `slotai`-Rennen aus S5-27** (30 von 30 gleich, 0 abweichend). Das Werkzeug ändert also nichts am Rennen. 130 von 130 Rennen mit 12 von 12 im Ziel, Integrität 0 Verletzungen (Rundenzahl 9 bzw. 11, Rundenzeiten = Zielzeit, Plätze Permutation).

### 12.2 Wann gestoppt wird (Schritt 2 und 3, trocken)

| | Encore (9) | Legendary Set (11) |
|---|---|---|
| Fahrer-Rennen ohne / mit einem / mit zwei und mehr Stopps | 49 / 123 / 8 | 7 / 159 / 14 |
| Stopps je Runde (Runde:Anzahl) | 1:10 2:7 3:37 **4:63** 5:16 6:1 7:5 | 1:1 2:1 3:5 4:34 **5:111** 6:24 7:4 8:6 9:1 |
| Anteil der stärksten Runde an allen Stopps | 45 % (Runde 4) | 59 % (Runde 5) |
| erster Stopp, Median je Strecke | Runde 3 (Iron Chorus, Razorline Riot) / 4 (Cathedral Circuit, Thunderforge, Frostfire Run) | Runde 5 auf allen fünf Strecken |
| Stopprunde gegen die Runde davor (Median je Strecke) | +15,1 bis +18,4 s | +16,4 bis +20,6 s |
| Stopps in den letzten zwei Runden | **0 von 139** | **0 von 187** |
| Gründe | TYRES 76, DAMAGE 29, UNDERCUT 29, COVER 5 | TYRES 127, UNDERCUT 29, DAMAGE 20, COVER 11 |
| Satz beim Stopp (Median / kleinster) | 0,536 / 0,253 | 0,420 / 0,014 |
| Stopps mit Schaden am Satz | 83 von 139 | 92 von 187 |
| Stopprunde je Grund (Median) | DAMAGE Runde **1**, TYRES/UNDERCUT/COVER Runde 3 | DAMAGE Runde 5, übrige Runde 4 |

* **Stoppzahl streut nach Strecke (wie O-117, jetzt in den langen Profilen):** Encore Iron Chorus und Razorline Riot stoppen nur 13 von 36 Fahrer-Rennen, Cathedral Circuit, Thunderforge 36 von 36, Frostfire Run 33 von 36; Legendary Set 32 bis 36 von 36 auf jeder Strecke. Wer auf Iron Chorus / Razorline Riot Encore nicht stoppt, verliert im Median 46,6 / 43,2 s gegen die eigene beste Runde (Summe der Runden 2..N), die Stopprunde kostet +17,1 / +15,1 s. Das ist dieselbe Ursache wie O-117 (Reifenzustandskurve `pace_quadratic` 0,92 der Strategie, O-45, Inhaber: unverändert bis Sprint 8); als O-122 geführt.
* **Die Bündelung in Runde 4 (Encore) und 5 (Legendary Set) ist kein fester Stopptermin im Code.** Es gibt keine Stoppregel nach Runde; die Gründe sind Reifenzustand, Schaden, Unterschneiden und Absichern (`03` §10.2). Der Gegenversuch (12.3) zeigt, dass diese Runde dort liegt, wo der Verschleiß des Satzes ihn am meisten kostet (Satz 0,2 bis 0,5), und dass eine Runde daneben 0,3 bis 11,4 s und zwei Runden daneben bis 21,5 s kosten (Cathedral Circuit Legendary Set).
* **Der Stopp-Rundenanteil allein sagt nichts über den Platz:** die Rangkorrelation „erster Stopp gegen Platz“ ist −0,54 (Encore) und −0,17 (Legendary Set; negativ: wer später stoppt, wird eher besser), aber die früh Stoppenden sind überwiegend Schadensstopps in Runde 1 (die 29 DAMAGE-Stopps in Encore liegen im Median in Runde 1), also vermengt. Deshalb der kontrollierte Gegenversuch statt dieser Zahl.

### 12.3 Gegenversuch: dominiert ein fester Stopptermin? (Schritt 3)

Slot 1 bestellt genau einen Stopp ab Runde k; verglichen wird mit demselben Rennen (Strecke, Saat), in dem Slot 1 nie stoppt. Zeit = Zielzeit des Slots minus Zielzeit ohne Stopp (Median über die zwei Saaten, negativ = schneller). Ein Stopp wurde in jedem der 44 Rennen in der bestellten Runde ausgeführt.

| Profil, Strecke | k | Satz beim Stopp | Zeit gegen ohne Stopp (s) | Platz (ohne Stopp) |
|---|---|---|---|---|
| Encore, Iron Chorus | 2 / 3 / 4 / 5 / 6 | 0,81 / 0,69 / 0,58 / 0,47 / 0,37 | −14,8 / −15,6 / −15,2 / −13,0 / −7,6 | 2,5 / 3,5 / 2,5 / 4,5 / 6,5 (9,5) |
| Encore, Cathedral Circuit | 2 / 3 / 4 / 5 / 6 | 0,75 / 0,58 / 0,42 / 0,26 / 0,08 | −23,4 / −21,8 / −37,8 / **−41,2** / −34,5 | 11,0 / 11,0 / 5,5 / 4,5 / 6,0 (11,5) |
| Legendary Set, Iron Chorus | 3 / 4 / 5 / 6 / 7 / 8 | 0,75 / 0,61 / 0,48 / 0,35 / 0,22 / 0,10 | −24,9 / −33,1 / **−36,8** / −36,5 / −32,0 / −23,8 | 11,0 / 6,0 / 3,0 / 5,5 / 7,0 / 9,0 (12,0) |
| Legendary Set, Cathedral Circuit | 3 / 4 / 5 / 6 / 7 / 8 | 0,60 / 0,41 / 0,21 / 0,07 / 0,00 / 0,00 | −41,7 / −51,8 / **−63,2** / −56,3 / −50,6 / −33,1 | 11,5 / 10,0 / 7,5 / 10,0 / 11,0 / 12,0 (12,0) |

* **Die Wahl des Stopptermins hat einen spürbaren Wert, ist aber nicht erzwungen.** Gegenüber „kein Stopp“ gewinnt ein Stopp 13 bis 15 s (Encore Iron Chorus) und bis 63 s (Legendary Set Cathedral Circuit); eine Runde neben dem besten Termin kostet 0,3 bis 11,4 s, zwei Runden bis 21,5 s. Das ist kleiner als der Abstand 1.–12. (Median 23,4 / 34,7 s), aber ein Platz oder mehr: Legendary Set Iron Chorus Platz 3,0 im besten Fall gegen 11,0 beim zu frühen Stopp in Runde 3.
* **Es gibt kein „ein Termin gewinnt immer“:** der beste Termin verschiebt sich mit Strecke und Profil (Encore Iron Chorus: Runden 2 bis 5 innerhalb 2,6 s gleich; Encore Cathedral Circuit Runde 5; Legendary Set Runde 5 auf beiden Strecken, Runde 6 auf Iron Chorus fast gleich), und er hängt am Satzzustand (0,2 bis 0,5 beim Stopp). Ein zu später Stopp (Satz unter 0,1, Legendary Set Runde 7 bis 8 auf Cathedral Circuit) kostet mehr als ein zu früher.
* **Die Boxengasse ist keine feste, alles dominierende Zeit.** Von der Anfrage bis zur Rückkehr in die Strecke (`merged_at − time`) 20,8 bis 38,9 s: Mediane je Strecke und Profil 23,2 bis 32,7 s (Iron Chorus 24,2 / 23,2, Frostfire Run 25,5 / 24,6, Machine Reign 25,7 / 25,5, Razorline Riot 29,1 / 30,0, Cathedral Circuit 31,6 / 32,7), Streuung innerhalb einer Strecke 4,8 bis 10,3 s (Verkehr/Warteschlange, O-59). Anfrage bis fertiger Wechsel 10,8 bis 29,3 s. Die Kosten sind für Spieler und KI gleich und hängen an der Strecke (Länge der Gasse), nicht an einer Reifenregel.
* **Grenze:** zwei Strecken × zwei Saaten je Zelle (jeweils 2 Rennen); Razorline Riot, Thunderforge und Frostfire Run, Stopps später als Runde 8 (Legendary Set) bzw. 6 (Encore) und zwei Stopps in einem Rennen sind **NOT TESTED**; der Mensch auch.

### 12.4 Hoher Verschleiß und späte Schäden gegen die fahrbare Restdistanz (Schritt 4)

* **Verschleiß je Runde (Zeitverlust gegen die eigene beste Runde, Median, Runden 2..N−1 ohne Stopprunde und die Runde danach; Zustand am Rundenende):** Satz ab 0,5: +2,3 s (Encore) / +2,4 s (Legendary Set); 0,3 bis 0,5: +5,4 / +5,5 s; 0,15 bis 0,3: +9,5 / +9,3 s; unter 0,15: +15,8 / +13,3 s (nur 19 / 17 Runden, die Stufe wird selten erreicht). Die Kurve ist stetig, kein Absturz; der Satz bleibt auch auf dem Plateau fahrbar (letzte Runde gegen beste eigene Runde +11,2 / +10,3 s).
* **Zustand am Ziel (trocken):** Median 0,254 (Encore) / 0,242 (Legendary Set); 114 / 111 von 180 unter 0,30, 60 / 55 unter 0,15. Längste Folge von Rundenenden unter 0,15: 3 (1 von 15 Rennen) / 4 (3 von 15). Also kommt ein Fahrer in der Endphase auf einen verbrauchten Satz, bleibt aber höchstens drei bis vier Runden darauf; ein Spiralmuster („immer schlechter ohne Ausweg“) tritt nicht auf, weil der Satz auf dem Plateau (0,15, `03` §3) aufhört, weiter zu kosten.
* **Schäden:** 123 von 180 (Encore) und 109 von 180 (Legendary Set) Fahrer-Rennen haben mindestens ein Schadensereignis (Verteilung 0/1/2/3/4/5 Ereignisse: Encore 57/68/33/19/2/1, Legendary Set 71/65/29/12/2/1). Ursache laut Boxenprotokoll (`damage_cause`, 175 Stopps mit Schaden): COLLISION 126, TRACK HAZARD 43, ROUGH GROUND 3, FAILED SHORTCUT 3, **WORN OUT 0**: WORN OUT kommt in diesen Rennen als protokollierte Ursache nicht vor.
* **Späte Schäden:** der Zeitpunkt der Schadensereignisse wird nicht je Runde protokolliert (nur die Anzahl `dmg`), **NOT MEASURED** (O-124). Beobachtet ist das Ergebnis: Fahrer mit Schaden, die stoppen (98 / 102), landen im Median auf Platz 7,0 (ohne Schaden 5,0); Fahrer mit Schaden, die nicht stoppen (25 / 7), auf Platz 10 / 11; kein Stopp beginnt in den letzten zwei Runden (harte Sperre `left < 1,25` in der letzten Runde und Gate `tests/race_length.lua`). Ob die 25 / 7 zu spät beschädigt wurden oder unter der KI-Schwelle 0,30 blieben, ist mit den vorliegenden Daten nicht zu trennen.

### 12.5 Verteilungen und Zwangsspiralen (Schritt 5)

| trocken (15 Rennen je Profil) | Encore | Legendary Set |
|---|---|---|
| Abstand 1.–2. (Median) / unter 0,5 s | 2,42 s / 1 | 2,68 s / 0 |
| Abstand 1.–12. (Median / kleinster / größter) | 23,4 / 16,6 / 41,1 s | 34,7 / 16,9 / 45,8 s |
| verschiedene Sieger (von 12 Fahrern) | 8 | 10 |
| Platz mit / ohne Schadensereignis (Median) | 8,0 / 5,0 | 7,0 / 5,0 |
| ein Fahrer in einer Strecke dreimal oder öfter Letzter | keiner | keiner |
| Fahrer-Rennen nicht im Ziel | 0 von 180 | 0 von 180 |

Die langen Rennen sind kein Selbstläufer für einen Fahrer (8 und 10 verschiedene Sieger) und kein Gefängnis für den Letzten (kein Fahrer wiederholt Letzter). Der Abstand 1.–12. wächst mit der Länge (16,4 → 23,4 → 34,7 s von Headliner bis Legendary Set, S5-27 Nachtrag und hier); die Ursache (Streuung der Fahrer, Verschleiß, Pack-Pace O-02/O-119) ist nicht zerlegt.

### 12.6 Konstantes und wechselndes Wetter (Schritt 1)

| Profil | Wetter | Rennen | Feld Median gegen trocken (gleiche Saat) | Fahrer mit Stopp | Stopps | Start auf Nass/Schnee | Wechsel auf Nass/Schnee | Stürze (Routen) | 12 von 12 im Ziel |
|---|---|---|---|---|---|---|---|---|---|
| Encore | `wet_day` | 8 | +55,4 s | 95 von 96 | 110 | 96 von 96 | 0 | 2 | 8 von 8 |
| Encore | `rain_front` | 8 | +27,5 s | 83 von 96 | 96 | 0 von 96 | 68 | 17 | 8 von 8 |
| Encore | `clearing_rain` | 4 | +14,7 s | 48 von 48 | 51 | 42 von 48 | 0 | 0 | 4 von 4 |
| Encore | `heavy_snow` | 2 | +75,0 s | 24 von 24 | 25 | 15 von 24 | 9 | 0 | 2 von 2 |
| Encore | `snow_front` | 2 | +35,9 s | 24 von 24 | 26 | 2 von 24 | 22 | 1 | 2 von 2 |
| Legendary Set | `wet_day` | 8 | +78,2 s | 96 von 96 | 151 | 96 von 96 | 0 | 2 | 8 von 8 |
| Legendary Set | `rain_front` | 8 | +33,1 s | 96 von 96 | 135 | 0 von 96 | 92 | 3 | 8 von 8 |
| Legendary Set | `clearing_rain` | 4 | +25,6 s | 48 von 48 | 60 | 40 von 48 | 0 | 3 | 4 von 4 |
| Legendary Set | `heavy_snow` | 2 | +78,7 s | 24 von 24 | 41 | 12 von 24 | 12 | 2 | 2 von 2 |
| Legendary Set | `snow_front` | 2 | +55,8 s | 24 von 24 | 34 | 2 von 24 | 23 | 1 | 2 von 2 |

* **Konstant nass/Schnee:** der Stoppzeitpunkt bleibt gebündelt (stärkste Runde 4 bzw. 5, Anteil 26 bis 81 %), Legendary Set stoppt öfter zweimal (`wet_day` 52 von 96, `heavy_snow` 17 von 24) als Encore (15 von 96, 1 von 24). Die Stoppgründe im Wetter sind zusätzlich WEATHER (Wechsel bei `rain_front`/`snow_front`: 101 + 39 Stopps mit Grund WEATHER, 58 bei `clearing_rain`, 16 bei `heavy_snow`).
* **Wechselndes Wetter:** der Wechsel löst den Stopp aus (`rain_front` 68 / 92 Wechsel auf Nass in Encore / Legendary Set von je 96 Fahrer-Rennen, `snow_front` 22 / 23 von je 24); in Encore `rain_front` fahren 13 von 96 ohne Stopp durch. 12 von 12 im Ziel in allen 48 Wetterrennen.
* **Encore `heavy_snow` (Frostfire Run): 23 von 24 Fahrer kommen mit einem verbrauchten Satz ins Ziel** (Median 0,000), Runden unter 0,15 kosten dort +20,0 s (Encore; Legendary Set +22,7 s) gegen +11,6 / +12,5 s bei `wet_day`, die letzte Runde +21,3 s gegen die beste eigene. 18 der 25 Stopps liegen in Runde 4, ein zweiter Stopp (Kosten etwa +17 s auf der Stopprunde) kommt nur 1 Mal vor; in Legendary Set mit mehr Restdistanz stoppen 17 von 24 zweimal. Das sieht nach der bekannten Unterschätzung des Verschleißes in der Strategiekurve (O-45) aus, ist aber **nicht** mit einem Gegenversuch (zwei bestellte Stopps) getrennt worden: O-123, Hypothese, kein Spieleingriff.
* **Stürze der Routen im `rain_front` (Encore 17 in 96 Fahrer-Rennen):** bekanntes Muster aus S5-26 (Trackrisiko im Regen, S26-2), hier nicht neu untersucht.
* **Ausreißer:** Legendary Set `rain_front` hat ein Rennen mit Abstand 1.–12. von 70,3 s (kleinster 15,4 s); ein Einzelrennen der 8, nicht weiter zerlegt.

### 12.7 Vergleich mit der Abnahme (Schritt 6 und Testszenarien)

| Abnahmekriterium / Szenario | Befund | Beleg |
|---|---|---|
| strategische Entscheidungen haben spürbaren, nicht erzwungenen Einfluss | **erfüllt** (Stopp gegen Bleiben 13 bis 63 s; Termin ± 1 Runde 0,3 bis 11,4 s; kein Pflichtstopp; Termin nicht festgelegt) | 12.2, 12.3 |
| sehr schwere Rennen bleiben regelklar | **erfüllt** (130 von 130 Rennen 12 von 12 im Ziel, Integrität 0, kein Stopp in den letzten zwei Runden, keine Zwangsspirale, WORN OUT nie Ursache) | 12.1, 12.4, 12.5 |
| keine künstliche Leistungssteigerung | **erfüllt** (kein Spielcode, keine Parameter geändert; `protected-paths.sha256` ohne Abweichung) | Paket |
| 9 Runden trocken, 12 Fahrer | gemessen (15 Rennen) | 12.2 bis 12.5 |
| 9 Runden mit Wetterwechsel | gemessen (`rain_front` 8, `snow_front` 2, `clearing_rain` 4) | 12.6 |
| 11 Runden trocken und wechselnd | gemessen (15 + 14) | 12.2, 12.6 |
| späte Box / späte Reifenwahl | gemessen bis Runde 8 (Legendary Set) und 6 (Encore); später **NOT TESTED**, die Sperre `left < 1,25` hält die letzte Runde frei | 12.3 |
| Rennende ohne Platz-/Zeitfehler | **erfüllt** (Integrität 0 Verletzungen in 130 Rennen) | 12.1 |
| geschützte KI/Rivalität unverändert | **erfüllt** (`competitive_ai`, `ai_calibration`, `rivalry` PASS) | Paket |

**Änderung:** keine. Ein Eingriff in die Reifen-/Boxenwerte wäre nur bei einem belegten Defekt zulässig. Belegt ist keiner; die zwei Auffälligkeiten (unterbliebene Stopps auf Iron Chorus/Razorline Riot in Encore, verbrauchter Satz im Encore-Schnee) hängen an der Strategiekurve der KI, die der Inhaber bis Sprint 8 unverändert lässt (O-45), und die Gegenprüfung für den zweiten Fall fehlt. **Offen:** Mensch/Gamepad, Engine, Schadenszeitpunkt je Runde, mehr Strecken im Gegenversuch (O-121..O-124 in `11` §4ab).

## 13. S5-30: Fairnessaudit ohne Rubberbanding und Teleports

Stand: 2026-12-04, Start-Commit `3b24cae9`, Branch `0.2.0-alpha.1`. **Ergebnis: Fairnessvertrag bereits erfüllt; eine Änderung an der KI-Planung nach Freigabe des Inhabers (O-125, 13.9)** (`game.project` unverändert; `protected-paths.sha256` ohne Abweichung). Paketstatus und Pflichtbericht: [`packages/S5-30.md`](packages/S5-30.md). Rohdaten: [`baseline/S5-30-fairness-raw.txt`](baseline/S5-30-fairness-raw.txt), Auswertung: [`baseline/S5-30-fairness-report.txt`](baseline/S5-30-fairness-report.txt).

### 13.1 Was gemessen wurde

Werkzeug: `tools/validation/fairness_probe.lua` (lesend; analytischer Boden des Lap-Harness, echte Laufzeit `game/main/runtime.lua`, echte KI, zwölf Fahrer, **keine Engine, kein Mensch, kein Pad**), `tools/validation/fairness_report.py` (Tabellen), `tests/fairness_audit.lua` (Negativtest, Gate, 203 Prüfungen), `tests/test_fairness_report.py` (10 Fälle). Slot 1 trägt im Harness den Typ „human“, wird aber vom Autopilot der KI gefahren; der Schalter `slotai` setzt ihn nur im Speicher auf „ai“.

| Block | Rennen | Inhalt |
|---|---|---|
| trocken, Slot 1 „human“ | 35 | Warm-Up 15, Headliner 15, Legendary Set 5 (Saaten 731/741/751, fünf Strecken, Wettersaat 11 klar) |
| trocken, Slot 1 als KI (`slotai`) | 19 | Warm-Up 15, Headliner 4 (Saat 731) |
| Wetter | 9 | `wet_day` (Wettersaat 21) vier Strecken je ohne/mit `slotai`, `heavy_snow` (Wettersaat 41) Frostfire Run |
| Spieler weit hinten (`slow1=0.85`) / weit vorn (`fast1=1.08`) | 5 / 9 | Höchsttempo von Slot 1 im Speicher skaliert, Headliner, 5 Strecken, bei `fast1` 9 Rennen auf 5 Strecken |
| Gegenprobe ohne Pack-Pace (`pack0`, `pack0+fast1=1.08`) | 3 + 3 | Iron Chorus 731, Cathedral Circuit 741, Machine Reign 741 |
| zusammen | 83 | alle in der Rohdatei, je Rennen ein `DIGEST` |

Wiederholbarkeit: ein Rennen achtmal wiederholt gibt achtmal denselben Fingerabdruck (`e56e5238`). Ein Messlauf wurde **verworfen und wiederholt**: während der Gegenprobe des Negativtests war `game/main/runtime.lua` für etwa zwei Minuten absichtlich verändert (Test ob er fängt, danach `git checkout`); die gleichzeitig laufenden Warm-Up-Rennen waren damit verfälscht (kein reproduzierbarer Fingerabdruck) und wurden alle 30 neu gefahren; **nur die Neufahrt steht in der Rohdatei**. 24 von 30 Fingerabdrücke waren trotzdem gleich, sechs nicht.

### 13.2 Schritt 1: jede dynamische Änderung von Tempo, Haftung und Zeit im echten Code

| Stelle (reale Datei) | Was sie ändert | Wirkt auf | Einstufung |
|---|---|---|---|
| `game/core/ai/pace.lua` (Pack-Pace, `rubber_band` 1,0 in allen Profilen; `docs/ai-pressure.md` §6–7; O-02, O-119) | Verfolger: Ausführungsmerkmale der KI Richtung fehlerfreier Fahrer **desselben Karts**; Führender: Gasziel bis 12 % tiefer (Legendary Set `pace_lift` 0,5) | nur KI-Fahrer; nie über die Kartgrenze | **bewusste dokumentierte Architektur**, kein Tempobonus (13.3) |
| `game/main/runtime.lua` 186–300: `speed_scale`, `grip_scale`, `traction_scale`, `slide_scale`, `yaw_scale` | Zonen, Wetter (`weather/gameplay.lua`), Pfützen, Reifen (`tyres.scale`, `pace`, Schaden), Boxengasse (`pit_pace`) | **jeden Kart auf dem gleichen Pfad**, ohne Blick auf Typ oder Platz | Bauweise, durch Quelltextprüfung gesichert (13.4) |
| `game/core/race/contact.lua` | Kontakt, gewichtsabhängig, symmetrisch | beide Karts | Bauweise |
| `game/main/runtime.lua:144` `respawn` und `game/core/race/manager.lua:122` `recovery_spawn` | setzt den Kart zurück auf die Straße | Kart; **berührt Gates, Rundenuhr und Rennuhr nie** | bewusst, Zeit zählt weiter (13.5) |
| `game/core/race/manager.lua:69` | Zielzeit = **interpolierter Gate-Durchgang**, Reihenfolge nach `finish_time` | alle gleich | Bauweise |
| Schreiber der Uhr / der Gate-Tabellen | nur `race/manager.lua` und `coop/results.lua`; `rewind/` ist ausgenommen (Wiedergabe, nicht Rennen) | | durch Quelltextprüfung gesichert |

Nicht vorhanden (belegt durch die Prüfung und die Rennen): ein Tempobonus für zurückliegende Karts, ein Schalter „Spieler vorn/hinten“, ein Platz- oder Zeittausch, eine künstliche Zielkorrektur, eine Teleportation außer dem Respawn.

### 13.3 Schritt 2: späte Phase, vorn und hinten, mehrere Saaten

* **Kein Tempo über der Grenze:** Höchsttempo 0,946 der eigenen Kartgrenze in den 66 Rennen ohne skalierten Slot 1 (0,996 der dort geltenden, im Speicher skalierten Grenze von Slot 1 in den `fast1`-Rennen), **0 Ticks darüber** in allen 83 Rennen, **0 unerklärte Sprünge** (eine Bewegung über das hinaus, was der Kart fahren konnte, ohne Respawn im selben Schritt), Zeitschritt immer genau 1/60 s.
* **Pack-Pace gemessen** (Fahrer-Rennen 165 / 165 / 55 in Warm-Up / Headliner / Legendary Set): Verfolgung im Median 58,5 / 252,0 / 444,9 s je Rennen, Heben des Führenden 0,1 / 0,4 / 1,7 s. Verfolgungsrunden sind **0,47 % schneller** als die eigene Median-Runde (Grad ab 0,5, 508 Runden, gegen 82 ohne), Heben des Führenden macht die Runde **1,14 % langsamer** (38 gegen 896). Das ist die dokumentierte Wirkung, in ihren Grenzen: ein Fahrer in voller Verfolgung ist der „Referenzfahrer“ seines eigenen Karts.
* **Spieler weit hinten** (`slow1=0.85`, 5 Strecken): Slot 1 wird Letzter (Platz 12 in 5 von 5, Rückstand 38,9 bis 127,4 s); das KI-Feld ändert sich nicht systematisch (Rennzeit Median gegen Grundrennen −3,6 / +1,9 / −2,1 / −2,1 / −0,7 s, Rundenzeit −0,66 bis +0,71 s). Kein Gummiband für den Spieler hinten: **NICHT vorhanden**.
* **Spieler weit vorn** (`fast1=1.08`, 9 Rennen auf 5 Strecken): Slot 1 gewinnt in 7 von 9 (Platz 5 auf Razorline Riot 731, Platz 3 auf Machine Reign 741; die Gegenprobe ohne Pack-Pace gewinnt dort). Das Feld ist im Median 4,2 s schneller (Spanne −17,5 bis +3,6 s, Seed-Streuung der Feldmediane derselben Strecke 2,8 bis 9,8 s). In der Gegenprobe (3 Rennen) ist die Beschleunigung **mit** Pack-Pace −15,4 s, **ohne** −2,5 s (−12,3 / −2,5 / +3,7 s). Das passt zur dokumentierten Verfolgung (der Zweite jagt einen enteilten Kart mit voller Verfolgung, jeder Fahrer jagt den Kart vor sich), ist aber **mit drei gekoppelten Rennen nicht beweisend**; die Wirkung bleibt innerhalb der Kartgrenze (siehe oben) und ist die dokumentierte Pack-Pace-Entscheidung O-02/O-119. **Geschlossen in 13.9:** zehn Paare zeigen −2,6 s mit und −2,5 s ohne Pack-Pace, also keinen Pack-Pace-Effekt.
* **Letzte Runde:** der Sieger war zu Beginn der letzten Runde Führender in 5 / 7 / 4 von 15 / 15 / 5 Rennen (Warm-Up / Headliner / Legendary Set), unter den ersten drei in 13 / 14 / 5; Abstand 1.–2. zu Beginn der letzten Runde 30,4 / 34,2 / 64,5 m (Median). Wechsel an der Spitze im ganzen Rennen 141 / 222 / 112, in der letzten Runde 51 / 22 / 1, davon im letzten Rundenzwanzigstel 0 / 1 / 0. Der Sieger wird durch die Zielzeit bestimmt, nicht durch einen späten Eingriff: 0 Abweichungen zwischen Platz und Reihenfolge der Zielzeiten in 83 Rennen (13.5).
* **Zu den vielen Wechseln an der Spitze:** 190 der 191 Wechsel an der Spitze mit zwei Karts weiter als 8 m auseinander (von 475 Wechseln, nur trockene Rennen) haben einen Rangzahl-Abstand von höchstens 2 m (Gleichstand der Wertung, die Karts liegen nebeneinander auf einer breiten Strecke); die Wertung ist die Streckenstrecke `routes.distance` (S5-26, O-107). Der Rest sind wenige Wechsel mit großem Abstand (in allen 83 Rennen vier mit mehr als 5 m: Frostfire Run Runde 1 und 3, Iron Chorus Runde 6), erklärbar durch Abkürzung und Respawn des Führenden (−42 m im Median), nicht einzeln nachverfolgt. Die Wertung dient nur der Anzeige der Reihenfolge, **Zeit und Zielreihenfolge hängen nicht an ihr**. Entschieden in 13.9 (O-127: keine Änderung).

### 13.4 Schritt 3: Spieler gegen KI bei gleichem Untergrund und Reifenzustand

* **Quelltextprüfung** (`tests/fairness_audit.lua`, läuft im Gate): in `game/core/kart/*`, `game/core/ai/*`, `weather/gameplay`, `puddles`, `lines`, `pit/tyres`, `pit/damage`, `track/zones`, `gimmicks`, `routes`, `race/manager`, `race/contact` kommt weder `participants` noch `.type ==` noch `"human"` noch `is_human` noch `player_slot` vor; die Schreiber der Kart-Skalen sind auf die Dateien der Liste (`zones.lua`, `puddles.lua`, `weather/gameplay.lua`, `main/runtime.lua`, `weather/response.lua`, `main/automation_inspect.lua`) beschränkt; alle zwölf Karts haben dieselben Handlingwerte. Gegenprobe: eine eingebaute Ungleichbehandlung (+3 % Haftung für KI-Karts) lässt den Test scheitern.
* **Typunabhängigkeit gemessen:** Slot 1 als Mensch gegen als KI, gleiche Saat: **16 von 19 trockenen Rennen mit gleichem Fingerabdruck und gleichen zwölf Zielzeiten**. Die drei Abweichungen (Warm-Up Cathedral Circuit 731 und 751, Headliner Cathedral Circuit 731) liegen **nicht** in Haftung oder Tempo: die zwei Warm-Up-Rennen kamen aus dem KI-Fehler F-07 (nach dem Fix 13.9 gleich), das Headliner-Rennen daraus, dass ein als KI getypter Slot 1 an der Boxenstrategie teilnimmt und stoppt (Runde 2 mit 114,1 s gegen 95,1 s), der Autopilot des Mensch-Slots nie (F-04, bewusst). Im Test ohne Respawns (Momentaufnahme bei Tick 2400) sind alle zwölf Karts identisch.
* **Wetter:** ein Mensch-Slot im Harness startet auf dem trockenen Satz und wechselt nie (der Autopilot hat keine Reifenwahl): Slot 1 verliert im Regen gegen das Feld +17 bis +20 s (Iron Chorus, Machine Reign, Razorline Riot; Cathedral Circuit −8 s, Slot 1 war schon trocken hinten). Mit `slotai` (gleiche Reifenentscheidungen wie das Feld) liegt Slot 1 in 3 von 4 Rennen **innerhalb der Spanne der KI** (Cathedral +46,4 s bei Spanne +0,8..+54,5 s; Machine Reign +50,3 bei +38,6..+65,6; Razorline Riot +64,2 bei +45,7..+73,8) und in einem knapp darüber (Iron Chorus +53,5 bei +29,3..+49,9: 3,6 s über dem schlechtesten KI-Wert, ein Rennen, Ursache nicht zerlegt, Streuung der Feldwerte dort 20,6 s). Einfluss von Wetter und Reifen ist derselbe Pfad für alle; **ein Mensch mit eigener Reifenwahl ist NOT TESTED**.
* **Dokumentierte Unterschiede nach Teilnehmertyp** (alle bewusst, keiner betrifft Haftung oder Tempo): (1) KI steht nach einem Respawn 1,0 s still (`quality.parameters.recover_reset_penalty`, `game/main/runtime.lua:157`), ein Mensch nicht; (2) KI setzt sich nach 6,0 s Stillstand zurück (`recover_reset_after`, `game/core/ai/recovery.lua:21`), ein Mensch nach 3,0 s mit Hilfe (`tuning.recovery_timeout`, `runtime.lua:289`); (3) Boxenentscheidung und Reifenwahl: Mensch über das Panel, KI über die Vorhersage (`pit/strategy.lua:32`, `pit/choice.lua`); (4) Hinweise, Banner, Ton und Wertungsanzeige nur für Menschen. Der Mensch-Respawn ist schneller (keine Pause), der KI-Respawn setzt eher zurück: beides verfälscht keine Zeit (13.5).

### 13.5 Schritt 4: Respawns, Zeitkorrekturen, Zielkorrekturen

* **Respawns in den Läufen** (8, alle Gründe: `offtrack` KI 4, Mensch 3, `fell` Mensch 1): Gate-Zustand geändert **0**, Rundenuhr verschoben **0**, Gewinn der Rangzahl im Median −42,4 / −17,1 / −182,8 m, **kein Respawn mit Gewinn über 0**. Das ist zu klein für eine Aussage über Häufigkeit; dafür 12 gezielte Respawn-Proben im Negativtest (alle Gründe, KI und Mensch, mit und ohne Abkürzung): Gates, Uhr und Rundenzähler unverändert, der Kart liegt auf der Straße, zurückgelegte **Straßenmeter** nie gewonnen (≤ 0,5 m); die Wertungszahl kann auf einer Abkürzung bis 4,9 m gewinnen (Iron Chorus, `amp_cut`, Wegstreckentabelle `routes.distance`) bei physisch zurückgesetztem Kart (F-06).
* **Zielzeit und Reihenfolge** in allen 83 Rennen (996 Fahrer-Rennen): Rundensumme = Zielzeit 996 von 996, letzter Gate = Zielzeit 996 von 996, Zielzeit im Schritt des Zieleinlaufs 996 von 996, Platz = Reihenfolge der Zielzeiten 996 von 996. Alle zwölf im Ziel in 83 von 83.
* **Keine Zielkorrektur:** die Zielzeit ist der interpolierte Gate-Durchgang (`race/manager.lua:69`), kein späterer Eingriff; der Negativtest fängt das Setzen von `finish_time`, `elapsed`, `lap_start`, `gate_times`, `lap_times` außerhalb der zwei erlaubten Dateien. **Kein künstlicher Fotofinish**: es gibt keinen Code, der Karts am Ziel zusammenführt; die knappen Zieleinläufe stammen aus der dokumentierten Pack-Pace-Kopplung (O-119).

### 13.6 Schritt 5: Einstufung jeder Abweichung

| ID | Befund | Einstufung | Belegt durch |
|---|---|---|---|
| F-01 | Pack-Pace (Verfolgung/Heben), `rubber_band` 1,0 | **bewusste dokumentierte Architektur** (O-02, O-119); kein Bonus über die Kartgrenze (Höchsttempo 0,946 der Grenze, 0 Ticks darüber) | 13.2, 13.3; `docs/ai-pressure.md` §7 |
| F-02 | Das Feld wird schneller, wenn ein Spieler enteilt (Median −4,2 s, 9 Rennen; in der Gegenprobe mit −15,4 s gegen −2,5 s ohne Pack-Pace) | folgt aus F-01; **nicht beweisend** (3 Rennen, Streuung ±10 s); **kein Defekt**; mit zehn Paaren kein Pack-Pace-Effekt (13.9, O-126 geschlossen) | 13.3 |
| F-03 | KI 1,0 s Pause nach Respawn, 6,0 gegen 3,0 s Zurücksetzen | **bewusste dokumentierte Abweichung**, keine Haftung/kein Tempo | 13.4 |
| F-04 | Boxen-/Reifenentscheidung Mensch gegen KI | **bewusst** (Mensch entscheidet) | 13.4 |
| F-05 | Rangzahl an der Spitze: Gleichstände wechseln | **Buchführung der Anzeige** (O-107), ohne Wirkung auf Zeit und Zielreihenfolge | 13.3, O-127 |
| F-06 | Rangzahl nach Respawn von einer Abkürzung bis +4,9 m | **Buchführung** (`routes.distance`), Straßenmeter nie gewonnen | 13.5 |
| F-07 | **behoben nach Freigabe (13.9).** **`ai.plan` war eine Tabelle für zwei Dinge:** die Boxenstrategie (`pit/strategy.lua:191–206`) **ersetzt die ganze Tabelle** bei jeder Neubewertung (Stempel, alle 10 s Uhrzeit), die Routenwahl der KI (`ai/navigation.lua:61`, `ai/special.lua:161–215`) legt ihre Entscheidungen als `ai.plan["<Route>:<Runde>"]` in dieselbe Tabelle | **Fehler in der KI, kein Fairnessfehler.** Folgen gemessen (Headliner 731, drei Strecken): 659 bis 884 Ersetzungen je Rennen, davon 108 bis 206 mit verlorenen Routenentscheidungen (85 bis 172 `true`, 23 bis 34 `false`); später neu entschieden gleich 29 bis 50, anders 1 bis 2 je Rennen. Sie zeigt sich im Typtest: ein Slot 1 als KI nimmt an der Boxenstrategie teil und verliert Routenschlüssel, ein Mensch-Slot nicht; danach weicht die Streckenwahl der KI-Karts ab (Cathedral Circuit 731, Warm-Up: erste Abweichung der Bewegung bei Tick 8909, Kart 11 hat dort eine `corridor`-Route, die im anderen Lauf fehlt; der Zustand von Slot 1 unterscheidet sich schon bei Tick 8890). Der Mechanismus (Ersetzen der Tabelle, gemeinsame Bewertungszeit `session.strategy_time` verschiebt die Bewertung der anderen) ist plausibel, die Kette bis Kart 11 nicht lückenlos verfolgt, und die zwei weiteren Abweichungen derselben Strecke wurden nicht einzeln zerlegt Betrifft nur die KI, nie Spieler-Haftung oder -Tempo | 13.4; Messung der Ersetzungen (Zahlen oben; Messskript im Arbeitsverzeichnis, nicht im Repository) |
| F-08 | 8 „Sprung“-Zeilen im ersten Messlauf (bis 97 m in einem Schritt) | **kein Teleport:** jede fällt auf einen Respawn desselben Fahrers im selben Schritt (das Ereignis kommt innerhalb des Schritts, die Prüfung sieht den Sprung im nächsten); Abgleich je Fahrer und Zeit, 0 unerklärte Sprünge | 13.3 |

### 13.7 Schritt 6 und 7: Änderung und Gegenprobe

**Der Fairnessvertrag brauchte keine Änderung.** F-07 ist ein belegter Fehler in der KI-Planung (nicht im Fairnessvertrag); der Eingriff liegt in `game/core/pit/strategy.lua` und `pit/manager.lua`, also nahe der geschützten KI, und wurde erst nach Freigabe des Inhabers gemacht („entscheide du, was am besten für das Spiel wäre“, 2026-12-05): 13.9.

### 13.8 Vergleich mit der Abnahme

| Abnahmekriterium / Szenario | Befund | Beleg |
|---|---|---|
| Spieler klar vorn/hinten ohne unerklärtes Tempo | **erfüllt, mit dokumentierter Pack-Pace** (kein Tempo über der Kartgrenze; Feld-Mehrtempo bei enteiltem Spieler gemessen, aber nicht beweisend zugeordnet) | 13.3 |
| Ziel genau nach Zeit und Gate-Reihenfolge | **erfüllt** (996 von 996, Zielzeit = Gate-Durchgang) | 13.5 |
| Wetter und Reifen für alle gleich | **erfüllt** (Quelltextprüfung, 16 von 19 identisch, Rest F-07 ohne Haftung/Tempo); Mensch mit Reifenwahl NOT TESTED | 13.4 |
| Respawn ändert die Zeit nicht heimlich | **erfüllt** (Gate-Zustand 0, Uhr 0; Rangzahl-Buchführung F-06) | 13.5 |
| keine erzwungenen Siegerwechsel in 12-Fahrer-Rennen | **erfüllt** (kein Code, Sieger = Zielzeit; Sieger vor der letzten Runde unter den ersten drei in 32 von 35) | 13.3 |
| keine unzulässige Ergebnisdramaturgie | **erfüllt für den Code**; die Pack-Pace ist bewusste Dramaturgie (O-02/O-119) und als solche dokumentiert | 13.2, 13.6 |
| NOT TESTED | Mensch, Gamepad, Engine, Co-op, Rewind-Wiedergabe, Mensch-Reifenwahl | O-128 |

### 13.9 Entscheidung des Inhabers und Nachmessung (O-125, O-126, O-127)

Der Inhaber hat die Entscheidung über die drei offenen Punkte an mich übergeben („Entscheide du, was am besten für das Spiel wäre“). Entscheidungen:

* **O-125, behoben.** Die Boxenstrategie legt ihren Plan jetzt unter `ai.pit_plan` ab (`game/core/pit/strategy.lua:191/206`, gelesen in `game/core/pit/manager.lua:174`); `ai.plan` gehört wieder allein der Routenwahl (`ai/navigation.lua`, `ai/special.lua`). Begründung: belegter Fehler (659 bis 884 Tabellenersetzungen je Rennen), kleinster möglicher Eingriff (drei Zeilen, kein neuer Zustand, keine Zahl geändert), ohne Wirkung auf Tempo, Haftung oder Zeit. Die Tests, die den Plan von Hand setzen, folgen dem Feld (`tests/race_length.lua`, `tests/pit_tactics.lua`); das Gate `fairness_audit` hat eine Quelltextprüfung, dass kein Modul `ai.plan` als Ganzes ersetzt (204 Prüfungen).
* **Nachmessung (45 Rennen, `baseline/S5-30-fairness-postfix-raw.txt`):** von 30 Rennen, die vor und nach dem Fix gefahren wurden, haben **28 denselben Fingerabdruck**; verändert haben sich nur die zwei Warm-Up-Rennen mit als KI getyptem Slot 1 (Cathedral Circuit 731, 751), und sie sind jetzt **identisch mit dem Mensch-Slot-Rennen** (`faf9471d`, `7f844174`). Die Typunabhängigkeit der trockenen Rennen ist damit 18 von 19 (Rest: der Boxenstopp des KI-Slots, F-04). Der Fehler hat die Rennausgänge der KI also in diesen Läufen nicht verändert, weil die neu gezogenen Entscheidungen gleich ausfielen (deterministischer Würfel je Fahrer, Runde und Route). Folge: keine Neukalibrierung, keine Änderung der Balance-Zahlen aus S5-27 bis S5-29.
* **O-126, geschlossen.** Mit zehn gekoppelten Paaren (Slot 1 8 % schneller, mit und ohne Pack-Pace, fünf Strecken): Feld Median **−2,6 s mit** und **−2,5 s ohne** Pack-Pace (Spanne mit −17,5 bis +3,6 s, ohne −14,8 bis +3,7 s). Es gibt keinen von der Pack-Pace abhängigen Beschleunigungseffekt; die früheren 3 Paare (−15,4 gegen −2,5 s) waren Streuung durch Verkehr. Pack-Pace bleibt, wie vom Inhaber in O-119 entschieden.
* **O-127, entschieden: keine Änderung jetzt.** Die Wertungszahl wechselt bei Gleichstand (Abstand höchstens 2 m), das ist die richtige Abbildung zweier gleichauf liegender Karts; Zeit und Zielreihenfolge hängen nicht daran. Eine Hysterese der Anzeige wäre eine Entscheidung der HUD-Gestaltung (Sprint 6/8), kein Fairnessthema, und würde `race.order` berühren, das die KI liest. Übergabe an Sprint 6/8.
* **Gates:** `./tools/validate` (voll, nicht `--quick`) PASS in 590 s (alle 18 langsamen Module, 204 Prüfungen `fairness_audit`), `sha256sum -c protected-paths.sha256` ohne Abweichung (die zwei geänderten Spieldateien stehen nicht in der Liste), `game.project` unverändert.

## 14. S5-31: natürliche Rennvariation (betroffene Profile)

Stand: 2026-12-05, Start-Commit `ce33d12a`. **Ergebnis: bereits erfüllt, keine Spieländerung.** Auswertung und Rohdaten: [`06-race-variation.md`](06-race-variation.md), `baseline/S5-31-variation-*.txt`, Paketstatus [`packages/S5-31.md`](packages/S5-31.md).

| Profil | Rennen (12 gleich gefahren) | Streuung über Saaten | Dominanz | Stopps |
|---|---|---|---|---|
| Warm-Up (3) | 30 trocken | 4 bis 6 Sieger in 6 Saaten je Strecke, Rangkorrelation −0,15 bis +0,18 | Fahrer 3,1 % der Platzvarianz (Zufall 3,1 %) | 0 von 360 (gewollt) |
| Opening Act (5) | nicht erneut gefahren (S5-28: 15 Rennen) | NOT TESTED in S5-31 | NOT TESTED | 3 von 180 (S5-28) |
| Headliner (7) | 40 trocken, 20 `rain_front`, 4 `snow_front` | 6 bis 7 Sieger in 8 Saaten (trocken), 3 bis 4 in 4 (Regenfront) | Fahrer 0,6 % (Zufall 2,3 %), kein Sieganteil über 15 % (trocken) | 21 % der Fahrer-Rennen trocken, alle mit Grund |
| Encore (9) | 15 trocken, 24 Wetter (S5-29) | 2 bis 3 Sieger in 3 Saaten | Fahrer 8,4 % (Zufall 6,1 %) | 123 ein, 8 zwei+ von 180 |
| Legendary Set (11) | 15 trocken, 24 Wetter (S5-29) | 3 von 3 Siegern auf allen fünf Strecken | Fahrer 12,1 % (Zufall 6,1 %), Startplatz 11,0 % | 159 ein, 14 zwei+ von 180 |

Nachtrag O-129 (06 §13): 90 weitere Rennen (Headliner trocken 80, Encore trocken 40, Legendary Set trocken 40 insgesamt) zeigen keinen auffälligen Fahrer (0 von 48) und einen kleinen Startplatz-Vorteil (Korrelation +0,05 bis +0,18); keine Zahl geändert.

Es wurde keine Zahl (Profil, Pack-Pace, Verschleiß, Boxen) geändert; die Aussagen von S5-27 bis S5-29 bleiben gültig. Neu ist nur: Variation zwischen Saaten gemessen, keine identischen Ergebnisse, keine Fahrerdominanz in Warm-Up und Headliner, schwacher Fahrer- und Startplatzeinfluss auf den langen Profilen (O-129).
