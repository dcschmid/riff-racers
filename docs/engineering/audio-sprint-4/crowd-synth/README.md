# Sprint 4 (Audio) — S4-07, Nachtrag: Publikum selbst erzeugt (prozedural)

Stand: 2026-11-23, Branch `feat/sprint4-audio-forge`. **Kandidaten für das Hören, nichts davon ist freigegeben oder im Spiel; der Inhaber hat sie gehört und für nicht gut befunden (2026-11-23: „auch nicht so wirklich“).** Es liegt keine Audiodatei im Spiel-Repository.

## 1. Warum

Der Inhaber hat vier Einstellungen des Modells (Stable Audio 3 small-sfx) gehört: **Publikum „klingt gar nicht nach Crowd“** (`sfx-candidates/README.md` §0.3). Ein Publikum besteht aus vielen Stimmen, und das kleine Modell macht daraus keine. Der Inhaber hat gefragt, ob ich selbst Klänge erzeugen kann: ja, **mit Signalverarbeitung statt mit einem Modell**, so wie das Projekt Glocke (`bell.py`) und Reifenquietschen (`skid.py`) schon erzeugt.

## 2. Was `tools/audio_pipeline/crowd_synth.py` macht

Ein Take wird aus drei Teilen gebaut und durch einen Stadionhall geschickt:

| Teil | Aufbau |
|---|---|
| **Stimmen** | je Stimme ein Glottis-Pulszug (Rosenberg-Puls) mit eigener Tonhöhe (Männer ≈125 Hz, Frauen ≈215 Hz, Kinder ≈300 Hz), wandernder Tonhöhe, Vibrato und zwei offenen Vokalen (a, o, ae, e) über Formantfilter, die ineinander übergehen; gesprochen in kurzen Stößen, häufiger wo der Jubel hoch ist. Niemand sagt ein Wort. |
| **Rauschbett** | diffuses Rauschen, auf dieselben Vokalformanten und einen Brustkorb-Bereich (150–500 Hz) geformt, auf der Schwallkurve |
| **Klatschen** | kurze bandpassgefilterte Rauschklicks, Rate wächst mit dem Schwall (nur bei „letzte Runde“ und „Ziel“) |
| **Raum** | ein synthetischer Hallschweif (≈1,6 s) und ein Tiefpass nach Entfernung |

Die Teile werden nach RMS gemischt, nicht nach Zufallspegel. Gleiche Eingaben ergeben **dieselbe Datei** (alle 6 Takes zweimal gerendert, SHA-256 gleich; VERIFIED). 48 kHz mono, Spitze −6 dBFS vor dem Anheben in der Hördatei.

## 3. Die sechs Takes

Zwei Charaktere je Stück, damit Sie die Richtung wählen können:

* **tribune** (Take 1): Tribüne nah genug, einzelne Stimmen hörbar (33 bis 39 Stimmen, wenig Rauschbett)
* **wash** (Take 2): ferner Stadionteppich (82 bis 98 Stimmen, viel Rauschbett, mehr Hall)

| Stück | Dauer | Form (Schwallkurve) | Klatschen |
|---|---:|---|---|
| `start` | 3,2 s | explodiert in 0,35 s, fällt in 2,4 s ab | nein |
| `last_lap` | 3,6 s | steigt 1,5 s, hält, fällt in 1,6 s | wenig |
| `finish` | 4,0 s | steigt 0,5 s, hält 1,4 s, fällt in 2,1 s | viel |

Messwerte (VERIFIED, aus `manifest.json`; Pegel gemessen mit ffmpeg `ebur128`): −20,8 bis −22,0 LUFS, −6,0 dBTP, **kein Frühtest-Befund** (kein Übersteuern, endet nicht abrupt, kein einzelner Impuls, Höhepunkt nicht im letzten Fünftel). Pegel gemessen über das Anschwellen: `crowd-start-t1` steigt in 0,5 s von −35 auf −17 dB und fällt bis −34 dB ab.

## 4. Was ich damit sagen kann und was nicht

* **Korrektur (2026-11-23): die Stimmkennzahl `tonal_ridge` taugt nicht, um echt von künstlich zu trennen.** Ich hatte geschrieben, die Werte (Modell-Takes 0,36–0,45, vorhandene Betten 0,50/0,59, neue Takes 0,21–0,34) „passen zu Ihrem Eindruck“. Danach habe ich 18 echte CC0-Publikumsaufnahmen gemessen (jeweils der lauteste 6-Sekunden-Abschnitt): sie liegen bei **0,17 bis 0,66**, überdecken also alle drei Gruppen. Die Aussage ist **zurückgenommen**; die Kennzahl bleibt im Manifest als Messwert, aber sie sagt über „klingt nach Crowd“ nichts. Der Test in `test_crowd_synth.py` zeigt nur, dass sie eine einzelne Stimme von einem Chor trennt.
* **Ich habe die Takes nicht gehört und kann es nicht.** Im Spektrogramm sehen die neuen Takes wie ein gleichmäßiger Rauschteppich ohne sichtbare Tonbögen aus. Ob das „nach Crowd“ klingt oder nach Wind/Meeresrauschen, entscheidet nur Ihr Ohr. Das ist der wahrscheinlichste Fehlerfall, besonders bei `wash`.
* Der Pegel ist bewusst niedrig gelassen (Dateien im Repo-freien Speicher: −6 dBFS Spitze); die Hördateien sind um 5 dB angehoben.

## 5. Zum Anhören (außerhalb des Repositorys)

`~/dev/github/game-audio-forge/output/riff-racers-s4/listening/crowd-synth-1/` mit `start_tribune/wash.wav`, `last_lap_tribune/wash.wav`, `finish_tribune/wash.wav`.

Gefragt: **klingt irgendeine davon nach Publikum?** Wenn ja welche Richtung (`tribune` oder `wash`), und was fehlt (zu viel Rauschen, zu wenig Stimmen, zu hell, zu lang …). Wenn nein, sagen Sie bitte, **wonach** sie klingt (Wind, Wasser, Rauschen, Roboter); das lenkt die nächste Fassung. Pro Stück sind höchstens 3 Takes erlaubt, es bleibt also Platz für eine Überarbeitung.

## 6. Stand und offene Punkte

* **Nicht im Spiel, nicht freigegeben, nicht gehört.** `approved: false`, `listening: pending` in `manifest.json`; ein bestandenes Hören setzt nur das Gate S4-09.
* **Lizenz:** eigene Synthese ohne Fremdquelle. Die CC0-Widmung folgt der Projektkonvention für `dsp.py`/`skid.py` und wird erst bei der Übernahme (S4-10) im Register festgehalten; hier steht **keine** Freigabe.
* **Lückenmatrix:** `GM-AMB-06` nennt noch `gaf_sa3` als Erzeuger. Das wird erst bei der nächsten Matrixfassung nachgezogen, wenn Sie den Weg bestätigt haben.
* **Das Register der Modellkandidaten** (`sfx-candidates/manifest.csv`) bleibt unverändert; die Crowd-Takes des Modells bleiben `rejected`.
* Wheel und Ice: unverändert offen (Rückfrage zur Variante), unabhängig von diesem Nachtrag.

## 7. Befehle und Rollback

```bash
.cache/ui-qa/bin/python tools/audio_pipeline/crowd_synth.py          # rendert die 6 Takes in den Kandidatenspeicher, schreibt manifest.json (ca. 25 s)
.cache/ui-qa/bin/python -m unittest tests.test_crowd_synth           # 6 Tests
```

**Rollback:** `docs/engineering/audio-sprint-4/crowd-synth/`, `tools/audio_pipeline/crowd_synth.py`, `tests/test_crowd_synth.py` löschen und die Zeile `crowd_synth` aus dem Freeze-Muster in `00-scope-and-safety.md` entfernen. Außerhalb des Repositorys: `candidates/crowd-synth/` und `listening/crowd-synth-1/` im Kandidatenspeicher. Kein Spiel-, Asset- oder Konfigurationsstand ist berührt.
