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

- S5-28 (3/5/7 Runden): H-5 (Razorline Riot Warm-Up Runde 2), H-4 (Headliner-Stopps streuen nach Strecke).
- S5-29 (9/11 Runden): H-1 ist als Messung erledigt (§7a, `slotai`); für Spannen und Plätze ab Encore die Spalte „als KI“ benutzen, H-2.
- S5-30 (Fairnessaudit): O-02 Pack-Pace (Tabelle §7) als Eingangsdaten.
