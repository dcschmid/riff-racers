# Regressionstests (Phase F) — Matrix und Ergebnisse

Stand: 2026-11-11. Alle Tests liefen **auf beiden Seiten** (Baseline 1.14.0 / Kandidat 1.14.1, saubere Worktrees von `70ed8cf`) in einem privaten nested Xwayland,
Audio auf dem Null-Gerät. Sich nicht Ausgeführtes steht in `09-open-issues.md`. Ersetzt die Matrix des ersten Durchlaufs, deren Verweise („Anhänge", `defold-1141-run/`) ins Leere liefen.

## F1 — Gameplay und Funktion (A/B)

| Test (`./tools/defold …`) | 1.14.0 | 1.14.1 | Urteil |
|---|---|---|---|
| `smoke` (5 Fahrer, Bullet-Ground/Ramp-Queries, 3 gültige Runden) | PASS (279 s) | PASS (291 s) | gleich |
| `input-smoke` (echte Tastatur: Start, Beschleunigung, Drift/Boost, Pause/Resume, Recovery, Restart) | PASS | PASS | gleich |
| `lap-probe` (novice / normal / expert, je 3 Runden) | siehe unten | siehe unten | **identisch auf 0,01 s** |
| `pit-probe` (lane, lane_slow, noisy, main, late, reverse, pocket, garage …) | PASS | PASS | Kennzahlen identisch (`lane_time`, `credited`, `time`) |
| `collision-probe` | PASS, 391 Trials | PASS, 391 Trials | gleich |
| `polish-smoke` (Bullet-Solo-Traversal, bezahltes Amplify) | PASS | PASS | gleich |
| `menu-gamepad-smoke` (echter Linux-Gamepad-Treiber, D-Pad, Sticks, Pause/Return, Disconnect) | PASS | PASS | gleich (Wiederholung einzeln, s. u.) |
| `cut-probe` (Abkürzungen/Sprünge, 17 Szenarien) | 7 FAIL | 7 FAIL — **dieselben 7, dieselben Zeiten** | **[vorbestehend]**, kein Engine-Unterschied |
| `menu-smoke` (tastengesteuerte Menü-Reise) | FAIL | FAIL — gleiche Stelle | Umgebung/vorbestehend, nicht engine-spezifisch |
| `automation-smoke` (Bridge 2.6.0 auf 1.14.1) | nicht nötig | PASS (34 Capabilities, 15 Namen, Screenshot) | siehe `04` |

**Lap-Probe (deterministisch, fester Seed):** Rundenzeiten, Groove, Treffer, Recovery, Abkürzungs-Zähler stimmen auf beiden Engines überein:

| Profil | Rundenzeiten (s) | Mittel | Groove | Treffer |
|---|---|---:|---:|---:|
| novice | 86,75 / 86,38 / 86,20 | 86,29 | 66 | 0 |
| normal | 79,20 / 78,62 / 78,43 | 78,53 | 66 | 0 |
| expert | 70,32 / 69,03 / 69,58 | 69,31 | 100 | 0 |

Das ist der härteste Beleg im Paket für „Fahrphysik, Lenkung, Drift, Kollisionssystem und Abkürzungslogik unverändert": ein Unterschied in Physik oder Zeitschritt würde sich in den
Hundertstelsekunden niederschlagen. Ebenso identisch: Boxenstopp-Kennzahlen (z. B. `lane_time` 15,98 / 17,05 / 16,18 / 7,87 / 7,00 s) und die `cut-probe`-Zeiten
(Safe-Loop 10,25 s, sauberer Sprung 9,07 s, Fall 16,93 s bzw. 13,07 s).

**Einordnung der Fehlschläge**
* `cut-probe`: 7 von 17 Szenarien schlagen fehl (`slow`, `too_slow`, `bad_angle_l`, `offset_l`, `offset_r`, `timed_fall_10`, `timed_fall_14` – erwartet wurde `failed:deck/recovery`, beobachtet `timeout`/`complete`). Auf beiden Engines identisch, deshalb vorbestehend (Probe-Erwartungen oder Strecken-Inhalt), **nicht** durch 1.14.1 verursacht. Offen für die Inhaltsseite.
* `menu-smoke`: `RuntimeError: Timeout SHELL_STATE PAUSE` bei beiden — die tastengesteuerte Journey hängt im nested X (bekanntes Problem key-getriebener Probes dort). Kein Engine-Befund, aber auch **kein Beleg** für den Menüablauf; dafür gilt der Gamepad-Menü-Test.
* Erste Runde: `menu-gamepad-smoke` schlug auf dem Kandidaten fehl, **während beide Seiten parallel liefen** — der Probe erzeugt ein echtes virtuelles Gamepad (uinput), zwei gleichzeitige Probes stören sich. Einzeln nacheinander: PASS/PASS. `smoke` und `lap-probe` des Kandidaten waren in einer früheren Runde wegen Fehlern meines Xvfb-Helfers abgebrochen (Display-Kollision zwischen Sitzungen, Skript-Edit im Lauf); alle Zahlen oben stammen aus Wiederholungen.

## F2 — Visuelle Regression (`benchmarks/defold-1.14.1/visual-regression.py`, Ergebnisse `results/visual/`)

17 Szenen (5 Strecken mit Standardfahrer; 12 Fahrer mit ihren festen Karts auf Iron Chorus), je 1280×720, eingefrorene Startaufstellung (`racing.benchmark_static`, Seed 731), ausgewertet wird das häufigste
stabile Bild; für 6 Szenen zusätzlich eine zweite Baseline-Aufnahme (A/A = natürliche Streuung).

| Gruppe | Pixel mit Abweichung | davon > 8/255 | davon > 32/255 | A/A (zum Vergleich) |
|---|---:|---:|---:|---|
| Iron Chorus, Razorline, Cathedral (Szene mit A/A) | 2,2–2,9 % | 0,14–0,46 % | 0,04–0,13 % | 0,76–0,99 % / 0,18–0,21 % |
| 12 Fahrer-Szenen (Iron Chorus) | 2,2–2,6 % | 0,21–0,32 % | 0,08–0,12 % | `rhythm_kaur`: 0,85 % / 0,28 % |
| Thunderforge (Regen) | 22,9 % | 3,6 % | 2,1 % | **21,4 % / 3,8 %** (gleich) |
| Frostfire Run (Schnee) | 34,8 % | 8,2 % | 4,6 % | **39,4 % / 10,6 %** (gleich) |

Klassifikation:
* **Erwartet und akzeptabel:** schwache Textkanten im HUD (SDF-Antialiasing durch das aktualisierte `font-df.material` von 1.14.1) und winzige Abweichungen an Rändern. Im ×8-verstärkten Diff sichtbar als dünne Konturen um „IRON CHORUS", Zeit/Runde, „PAUSED"; Streckengeometrie, Texturen, Himmel, Beleuchtung und Karts sind **pixelgleich** (schwarz im Diff). Mittlere Abweichung 0,05–0,12 von 255.
* **Nicht engine-bedingt:** Regen- und Schneepartikel (Position zufällig; Engine-Diff entspricht der A/A-Streuung) und einzelne Fahrer-Idle-Animationsposen (Wanduhr-Takt).
* **Unbeabsichtigt / kritisch:** keine gefunden.
* **Bildproblem im Verfahren:** zwei frühe Versuche fotografierten den Ladebildschirm bzw. verschiedene Startplätze (kein fester Seed); verworfen, siehe Kopf von `visual-regression.py`. Nicht verglichen: Siegerehrung, Boxencrew-Nahaufnahmen, Partikeleffekte außer Wetter, Zielfoto, Menü-Szenen (nur das HUD der Aufstellung).

## F3 — UI und Controller

* `menu-gamepad-smoke` PASS auf beiden Engines (A/B/Start, D-Pad, Sticks, Welt/Strecke, Pause/Return, Bestätigungen, Controls/Settings, Disconnect).
* HUD bei 1280×720 in den Bildvergleichs-Szenen: Layout identisch (siehe F2); Vektor-/SDF-Probe bei 1280×800 und 1280×720 in `03`, D4.
* **Nicht ausgeführt:** Pixelvergleiche der Menü-/Ergebnis-/Fahrerwahl-/Meisterschaftsseiten bei 1280×720/800 (`menu-shots`, `results-shots`, `select-shots`, `hud-shots`), tastengesteuerte Menü-Journey (nested-X-Problem), Pause-Menü-Optik. → `09`.

## F4 — Langzeit / Ressourcen

**NOT MEASURED.** Vorbereitet (`rss-watch.py`, `championship-smoke`), nicht ausgeführt. Was belegt ist: 60-s-RSS-Steigungen im Rauschen und gleiche Ladezeit (`06`, `07`). Ein Leak-Verdacht oder dessen Ausschluss ist damit **nicht** gezeigt.
