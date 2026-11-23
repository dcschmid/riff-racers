# Sprint 4 (Audio) — S4-07: Publikum aus echten CC0-Aufnahmen (Kandidaten)

Stand: 2026-11-23, Branch `feat/sprint4-audio-forge`. **Kandidaten; der Inhaber hat alle sieben gehört und für gut befunden (2026-11-23: „ja die sind jetzt alle gut“). Nichts davon ist formal freigegeben oder im Spiel; vom Autor gehört wurde nichts.** Es liegt keine Audiodatei im Spiel-Repository.

## 1. Warum und was

Modell und Synthesizer sind beim Publikum durchgefallen (`sfx-candidates/README.md` §0.3, §0.4; `crowd-synth/README.md`). Der Inhaber hat zugestimmt, **freie Aufnahmen** zu nehmen. Vorgehen: Quellen auf Freesound suchen (Filter „Creative Commons 0“), die Lizenz **auf der Seite jeder Datei** lesen, die HQ-Vorschau laden, Schwälle schneiden, Sie hören.

* **Nur CC0.** Das passt zur Projektpraxis (`14-licenses.md`, L31–L33 CLEAR). CC-BY bräuchte Namensnennung, CC-BY-NC ist für ein kommerzielles Spiel unzulässig; das Werkzeug **lehnt** jede Quelle ab, deren Lizenz nicht die CC0-Adresse ist (Test).
* **Herkunftsregister:** `sources.json` (Urheber, Titel, Seiten-URL, Lizenz-URL, Vorschau-URL, SHA-256 der geladenen Datei, Abrufdatum) und `manifest.json` (jeder Schnitt mit Start, Länge, Blenden, Gain, SHA-256, Messwerten, Frühtest).
* **Schnitt = nur Ausschnitt, Ein-/Ausblendung (Kosinus) und ein Gain** auf −16 LUFS mit Spitzenbegrenzung −1 dBFS. Keine Filter, keine Dynamikbearbeitung, kein Hall.
* **Vorschau-MP3:** die Dateien sind die HQ-Vorschauen von Freesound (verlustbehaftet; das Original lässt sich nur mit Anmeldung laden). Das Projekt nutzt Freesound-Vorschauen schon so (`assets/audio/source/freesound/`). Für die Übernahme bleibt zu klären, ob die Vorschau reicht oder das Original geholt werden soll.

## 2. Die sieben Schnitte

Gleiche Stücke und Längen wie bei Modell und Synthese: `start` ≈ 3,2 s, `last_lap` ≈ 3,6–4 s, `finish` 4 s.

| Schnitt | Quelle (Urheber) | Art | Dauer | Pegel | Gain | Frühtest |
|---|---|---|---:|---|---:|---|
| `crowd-start-r1` | CRWDCheer_Cheering, Whistling, No Clapping_Shane… (ShangusBurger) | natural attack | 3.2 s | -16.0 LUFS, -5.9 dBTP | -3.9 dB | – |
| `crowd-start-r2` | CRWDReac-SOCCER_Millerntor Stadium Crowd Reactio… (itmightgetloud) | natural | 3.4 s | -16.0 LUFS, -6.7 dBTP | -6.0 dB | – |
| `crowd-last-lap-r1` | Madison Square Garden New York Rangers Atmospher… (nyseagull) | natural | 4.0 s | -16.0 LUFS, -1.4 dBTP | +5.9 dB | – |
| `crowd-last-lap-r2` | Crowd Cheer (FoolBoyMedia) | enveloped | 3.6 s | -16.0 LUFS, -4.3 dBTP | -6.6 dB | lead silence 210 ms (trim); one impulse stands 8.2 dB above its surroundings (swells 3 to 5 dB): normalisation would bury the bed, declick or trim |
| `crowd-finish-r1` | concert crowd cheering (fxcv) | natural | 4.0 s | -16.0 LUFS, -2.8 dBTP | -1.9 dB | – |
| `crowd-finish-r2` | R19-31-Crowd Cheers and Claps.wav (craigsmith) | natural | 4.0 s | -16.0 LUFS, -3.9 dBTP | +12.6 dB | – |
| `crowd-finish-r3` | CRWDReac-SOCCER_Millerntor Stadium Crowd Reactio… (itmightgetloud) | natural | 4.0 s | -16.0 LUFS, -6.0 dBTP | -5.3 dB | – |

*Art:* **natural** = Anstieg und Abfall stammen aus der Aufnahme selbst (nur kurze Blenden gegen Knackser); **enveloped** = gleichmäßiger Jubel unter meiner Schwallkurve; **natural attack** = natürlicher Einsatz, Ausblendung von mir.

Die Fenster stammen aus einer Suche nach Pegelverläufen (Anstieg ≥ 12 dB, Abfall ≥ 10 dB, Halten ≥ 0,5 s) und der Sicht auf 0,5-s-Pegelkurven. **Zwei Fenster habe ich nach dem ersten Lauf wegen Frühtest-Befunden verschoben** (`crowd-start-r1`: Einsatz sass 0,45 s nach dem Anfang; `crowd-last-lap-r2`: anderes Stück des gleichmäßigen Jubels). `crowd-last-lap-r2` ist **weiter markiert** (der Anfang ist wegen der langsamen Einblendung bewusst leise; ein Einzelimpuls des Originals steht 8,2 dB über der Umgebung): ein Grund zum genauen Hinhören, kein Urteil.

Hinweise: `crowd-finish-r2` stammt aus einer **leisen** Aufnahme (+12,6 dB Gain); dort wird auch das Grundrauschen der Vorschau mit angehoben. `crowd-last-lap-r1` brauchte +5,9 dB.

## 3. Was ich dazu sagen kann und was nicht

* **Gehört habe ich nichts**; ob ein Schnitt „nach Crowd“ klingt, entscheidet Ihr Ohr. Der Vorteil gegenüber Modell und Synthese ist nur, dass es **echte Mengen** sind.
* **Die Stimmkennzahl taugt nicht zur Beurteilung:** 18 echte CC0-Aufnahmen liegen bei 0,17–0,66 und überdecken die Modell-Takes (0,36–0,45) und die Synthese (0,21–0,34). (Messung: lautester 6-Sekunden-Abschnitt je Datei; gemessen, nicht gehört.) Eine frühere Aussage von mir dazu ist in `crowd-synth/README.md` zurückgenommen.
* **Lizenz:** Die CC0-Adresse steht auf der Seite jeder Datei als einzige Creative-Commons-Verknüpfung (gelesen 2026-11-23). Das ist die Angabe der Hochladenden; Freesound weist selbst darauf hin, dass Nutzer **unwissentlich Fremdes** hochladen können (FAQ). Ich habe **keine** Urheberkette geprüft. Die Zeilen `L31–L33`-Art (Register in `14-licenses.md`) trage ich erst bei einer Übernahme ein; hier steht **keine** Freigabe.
* Weitere zwölf Vorschauen liegen unregistriert im Kandidatenspeicher (`candidates/crowd-recorded/freesound-<id>/`); sie werden nicht benutzt und können gelöscht werden.

## 4. Zum Anhören (außerhalb des Repositorys)

`~/dev/github/game-audio-forge/output/riff-racers-s4/listening/crowd-recorded-1/`: `start_1`, `start_2`, `last_lap_1`, `last_lap_2`, `finish_1`, `finish_2`, `finish_3` (Zuordnung zu den Schnitten: `start_1` = `crowd-start-r1` usw.). Stereo, 48 kHz, ≈ −16 LUFS.

Gefragt: **klingt eine davon nach Publikum, so wie Sie es im Spiel wollen?** Wenn ja, welche; wenn nein, was stört (zu hallig, zu dünn, zu laut, zu lang, zu viele einzelne Rufe).

## 5. Stand, offene Punkte, Rollback

* **Hörergebnis des Inhabers:** alle sieben gut (`owner_heard` im Manifest). Das Feld `listening` bleibt trotzdem `pending` und `approved` bleibt `false`: ein bestandenes Hören und die Freigabe setzt nur das Gate S4-09, nicht dieses Paket. Welcher der Schnitte je Stück genommen wird (es gibt 2 bis 3), ist noch **nicht entschieden**.
* **Offen:** Auswahl je Stück; Entscheidung Vorschau oder Original; Lizenzregister (`14-licenses.md`) bei Übernahme; Matrixzeile `GM-AMB-06` nennt noch `gaf_sa3` als Erzeuger.
* **Befehle:** `.cache/ui-qa/bin/python tools/audio_pipeline/recorded_sources.py build|verify`; Tests: `.cache/ui-qa/bin/python -m unittest tests.test_recorded_sources`.
* **Rollback:** `docs/engineering/audio-sprint-4/recorded-sources/`, `tools/audio_pipeline/recorded_sources.py`, `tests/test_recorded_sources.py` löschen, die Zeile `recorded_sources` aus dem Freeze-Muster in `00-scope-and-safety.md` entfernen; außerhalb des Repositorys `candidates/crowd-recorded/` und `listening/crowd-recorded-1/`. Kein Spiel-, Asset- oder Konfigurationsstand ist berührt.
