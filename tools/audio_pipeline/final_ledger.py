#!/usr/bin/env python3
"""S4-40: the ledger of the acceptance criteria of Sprint 4: every criterion of every package (the two acceptance lines of each of the forty package files, S4-01 to S4-40) with a status, what a person heard, the evidence and what is still open.

  final_ledger.py write [--out FILE]      docs/engineering/audio-sprint-4/final/criteria-ledger.csv
  final_ledger.py check                   the rules below, nothing is written

The rules (the package asks: "no PASSED claim without a licence, a real listening test or a benchmark"):
  * status is one of PASS, PARTIAL, BLOCKED, FAIL, NOT TESTED.
  * `judgment` = yes when the criterion is a judgment of the ear or of taste (plausible, dramatic, high quality, understandable, noticeable ...). Such a criterion is PASS only when
    `hearing` = "owner heard" (the owner's own words, with date, are in listening-approvals.json or in the package report); otherwise it is at most PARTIAL.
  * `open` on a PASS row is a note about something OUTSIDE the criterion (a missing template, a decision of the owner); on a PARTIAL row it is what the criterion still lacks.
  * the "22 original acceptance criteria" of the sprint plan are not in the repository nor in the package folder: they are one BLOCKED row (S4-40.1), not 22 invented ones.
The criteria are the checkbox lines of the package files (~/Downloads/Riff_Racers_Sprint_4/S4-NN-*.md); the texts below are copied from them.
"""
import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'docs/engineering/audio-sprint-4/final/criteria-ledger.csv'
STATUSES = ('PASS', 'PARTIAL', 'BLOCKED', 'FAIL', 'NOT TESTED')
HEARING = ('n.a.', 'owner heard', 'provisional', 'not heard')
LISTEN_OPEN = 'A-21 / nur der Inhaber kann hören'

# id, package title, criterion, judgment, status, hearing, evidence, open
L = [
    ('S4-01.1', 'Worktree, Projektregeln & Übergabeschnittstellen', 'Keine fremden Änderungen verloren oder angefasst.', 'no', 'PASS', 'n.a.',
     'Arbeitsbaum zu Beginn sauber, keine Stashes (00-scope §1, §8). S4-40-Freeze-Audit (`final/freeze-audit.json`): 1202 Dateien gegen die Basis 118b04c geändert, 36 davon außerhalb der S4-Pfade, jede einer benannten Ausnahme zugeordnet (S4-E1..E7, A-13, S4-31/32), 0 ohne. GAF-Repo: nur der schon vorher ungetrackte Ordner riff-racers-music/, ein eigener Commit 96e6425 (A-09, nicht gepusht).', ''),
    ('S4-01.2', 'Worktree, Projektregeln & Übergabeschnittstellen', 'Branch, Ausgangs-Commits und Sperrzonen dokumentiert.', 'no', 'PASS', 'n.a.',
     '00-scope-and-safety.md §1 (Basis 118b04c, Branch feat/sprint4-audio-forge), §4 (Besitzmatrix), §5 (wiederholbarer Freeze-Befehl; `final_audit.py freeze` rechnet ihn nach).', ''),
    ('S4-02.1', 'Audioinventar & bestehende Soundarchitektur', 'Ein Inventareintrag pro produktiver Audiodatei und eine Architekturübersicht sind vorhanden.', 'no', 'PASS', 'n.a.',
     'audio-inventory.csv (209 Einträge, Stand S4-02) + 01-audio-audit.md + audio-routing-map.md. Seit S4-02 kamen 59 getrackte Audiodateien dazu: die produktiven stehen alle in audio-runtime-manifest.csv (132 Klänge) und `final/asset-list.csv` (Herkunft, Lizenz, Hörstand je Klang).', 'das Inventar selbst wurde nach S4-02 nicht neu erzeugt (inventory.py würde es tun)'),
    ('S4-02.2', 'Audioinventar & bestehende Soundarchitektur', 'Bestehende funktionierende Musikzuordnungen sind als Schutzliste dokumentiert.', 'no', 'PASS', 'n.a.',
     'audio-music-assignments.csv; docs/audio-production/{protected-files,preserved-processed-audio,baseline-hashes}.json; S4-40: kein bestehender Klang verändert oder entfernt (`final/license-audit.json`: audio_files_changed_or_removed_that_existed_before_the_sprint = []).', ''),
    ('S4-03.1', 'Spiel-Audio-Baseline & Testmatrix', 'Baselinedaten lassen sich später mit identischen Szenarien vergleichen.', 'no', 'PASS', 'n.a.',
     '12-performance.md Teil I (Protokoll, zehn feste Szenarien, Bedingungen); S4-39 und S4-40 haben dieselben Szenarien mit demselben Werkzeug wiederholt (benchmark-before-after.csv, final/benchmark-final.csv).', 'die Vorlage AUDIO-01..15 fehlt (BLOCKED), die Szenarien heißen AB-01..AB-12'),
    ('S4-03.2', 'Spiel-Audio-Baseline & Testmatrix', 'Kein geschätzter Wert wird als Messergebnis präsentiert.', 'no', 'PASS', 'n.a.',
     'nicht messbare Werte stehen als NOT MEASURED (12-performance.md §3, benchmark-before-after.csv), jede Spalte nennt ihren Messweg.', ''),
    ('S4-04.1', 'GAF-Preflight & initialer Lizenzcheck', 'Reproduzierbarer GAF-Status dokumentiert.', 'no', 'PASS', 'n.a.',
     'gaf-preflight.json und 02-game-audio-forge.md (gaf_preflight.py, tests/test_gaf_preflight.py).', ''),
    ('S4-04.2', 'GAF-Preflight & initialer Lizenzcheck', 'Keine ungeklärte Assetquelle als kommerziell freigegeben bezeichnet.', 'no', 'PASS', 'n.a.',
     'license-matrix.csv: 23 Quellen, 15 CLEAR, 7 REVIEW, 1 BLOCKED; jede REVIEW/BLOCKED-Zeile ist als solche benannt (14-licenses.md).', ''),
    ('S4-05.1', 'Sound-Gap-Matrix mit Prioritäten', 'Kein Kandidat wird ohne konkreten Einsatzfall erzeugt.', 'no', 'PASS', 'n.a.',
     'audio-gap-matrix.csv + gap_matrix.py: Kandidat nur bei Status GAP/PARTIAL und verifiziertem Auslöser (Regel im Werkzeug, tests/test_audio_gap_matrix.py).', ''),
    ('S4-05.2', 'Sound-Gap-Matrix mit Prioritäten', 'P0-Lücken und Abhängigkeiten sind explizit priorisiert.', 'no', 'PASS', 'n.a.',
     'audio-gap-matrix.csv (Priorität, Zielpaket, Abhängigkeit je Zeile), gap-matrix-check.json.', ''),
    ('S4-06.1', 'Reproduzierbare GAF-Presets & Jobqueue', 'Ein dokumentierter Testjob lässt sich ohne globale Setupänderung reproduzieren.', 'no', 'PASS', 'n.a.',
     'gaf_jobs.py plan/run (serielle Warteschlange), gaf-jobs.example.md, gaf-smoke.json; keine globale Einstellung geändert (Freeze-Audit, GAF-Repo unverändert bis auf A-09).', ''),
    ('S4-06.2', 'Reproduzierbare GAF-Presets & Jobqueue', 'Kein zweiter konkurrierender Generator eingeführt.', 'no', 'PASS', 'n.a.',
     'alle Jobs rufen das vorhandene `gaf` auf (gaf_jobs.py, gaf-presets/); der Dasheng-Weg ist gesperrt (14-licenses.md L04).', ''),
    ('S4-07.1', 'SFX-Kandidaten gezielt produzieren', 'Jeder Kandidat hat verifizierbare Metadaten und Zweck.', 'no', 'PASS', 'n.a.',
     'sfx-candidates/manifest.csv (Quelle, Seed/Aufnahme, Hash, Zweck), recorded-sources/sources.json; tests/test_sfx_candidates.py, test_recorded_sources.py.', ''),
    ('S4-07.2', 'SFX-Kandidaten gezielt produzieren', 'Keine unfreigegebenen Kandidaten im Defold-Runtime-Assetordner.', 'no', 'PASS', 'n.a.',
     'S4-40-Audit: von 31 durch Sprint 4 hinzugefügten Laufzeit-Klängen sind 28 im Gate (approved-assets.csv, Hörwortlaut mit Datum), einer ist der Kerb-Klang (vorläufige Freigabe, kerb-candidates.json), zwei sind Musik (siehe S4-08.2); die zehn abgelehnten SA3-Takes und die vier Limiter-Kandidaten liegen außerhalb des Repositorys.', 'die Musik-Ausnahmen stehen unter S4-08.2 / S4-09.1'),
    ('S4-08.1', 'Metal-Musik-Kandidaten & Varianten', 'Jeder neue Musikkandidat hat vorgesehenen Spielzustand und Trackbezug.', 'no', 'PASS', 'n.a.',
     'music-candidates/ (Ledger je Take: Track, Zustand), 09-adaptive-music.md §1-§9, §11.10; audio-music-assignments.csv.', ''),
    ('S4-08.2', 'Metal-Musik-Kandidaten & Varianten', 'Keine Musikdatei wird ohne Hör- und Lizenzprüfung ins Spiel aufgenommen.', 'no', 'PARTIAL', 'provisional',
     'Sieben Stücke (vier Final-Lap, drei Stinger): Hörwortlaut 2026-11-23 „ich finde die alle gut geworden“, Lizenz L20 CLEAR. ABER zwei weitere Final-Lap-Stücke (Iron Chorus t9, Thunderforge t18) sind auf Anweisung des Inhabers („ja mach das bitte“, 2026-11-26) VOR dem Hören eingebaut (music.json review_note; `final/asset-list.csv`: „not heard“); die zwölf Rennstücke und Menüstücke der Lieferung vom 2026-11-08 sind weiter `provisional`.', 'Hörprüfung von w01_01_iron_chorus_final_lap_v1 und w01_04_machine_reign_final_lap_v2 (und der zwölf älteren Stücke); die urheberrechtliche Bewertung KI-erzeugter Musik ist nicht geklärt (L20)'),
    ('S4-09.1', 'Asset-Quality-Gate, Freigaben & Exporte', 'Nur technische UND manuelle Freigaben gelangen in Runtime.', 'no', 'PARTIAL', 'provisional',
     'Gate (asset_gate.py, approved-assets.csv): 28 Klänge mit technischer Prüfung und Hörwortlaut mit Datum. Ausnahmen, die ohne vollständiges Gate in der Laufzeit liegen: der Kerb-Klang (vorläufig freigegeben, nicht in listening-approvals.json), zwei Final-Lap-Stücke (ungehört), sechs Publikumsklänge (Lizenz REVIEW, mit Zustimmung des Inhabers).', 'Hörfreigabe für die drei Ausnahmen; Lizenzzeile L36/L37 auf CLEAR oder ausdrückliche Annahme'),
    ('S4-09.2', 'Asset-Quality-Gate, Freigaben & Exporte', 'Jedes Runtime-Asset ist einer Quelle/Version/Verarbeitung zugeordnet.', 'no', 'PASS', 'n.a.',
     '`final/asset-list.csv`: 132 von 132 Laufzeit-Klängen mit Herkunft (Pack oder Generator mit Modellstand), Lizenzzeile, Hash gegen das Manifest (0 Abweichungen, 0 unbekannte Herkunft); Verarbeitung: recipes.json und music manifest.json.', ''),
    ('S4-10.1', 'Read-only Fahrdaten-Adapter', 'Audio kann Zustände interpretieren, ohne die Fahrlogik zu verändern.', 'no', 'PASS', 'n.a.',
     'drive_state.lua schreibt nichts zurück (04-engine-audio.md, tests/audio_drive_state.lua); Freeze-Audit: kein Gameplay-Pfad außer der benannten S4-E4 geändert.', ''),
    ('S4-10.2', 'Read-only Fahrdaten-Adapter', 'Fehlende Sensorwerte führen zu sicherem Fallback statt Error-Spam.', 'no', 'PASS', 'n.a.',
     'Klemmung, Halten 0,25 s, dann neutraler Rückfall; beschädigte Eingaben getestet (tests/audio_engine_inputs.lua); S4-37: 0 Skriptfehler in 4 Läufen.', ''),
    ('S4-11.1', 'Player-Engine-Loop & Layer-Grundgerüst', 'Spielerkart über alle Fahrsituationen lückenlos und ohne Doppelloops hörbar.', 'yes', 'PASS', 'owner heard',
     'Schleifen starten einmal (tests/audio_engine_lifecycle.lua; S4-37: Motor höchstens 1+1 je Spieler in allen Messpunkten); Hörurteil des Inhabers „passt“ (Commit ecc39a5a).', ''),
    ('S4-11.2', 'Player-Engine-Loop & Layer-Grundgerüst', 'Keine spürbaren Übergangsklicks und keine Gameplay-Diff.', 'no', 'PASS', 'n.a.',
     'weiche Freigabe der Stufen (04-engine-audio.md), Mix-Check ohne Sprünge; Freeze-Audit leer für Gameplay.', ''),
    ('S4-12.1', 'Motor-Interpolation, Lastwechsel & optional Kart-Timbre', 'Kontinuierlicher Übergang ohne hörbares Pumpen oder Pitch-Artefakte.', 'yes', 'PARTIAL', 'provisional',
     'gemessen an der echten Bullet-Runde (65 Gaslifte/min ließen den Pegel 8,2-mal/min um mehr als 3 dB einbrechen; daraufhin lässt der Motor das Gas langsamer los und folgt über der Höchstgeschwindigkeit der Geschwindigkeit: engine-tuning-notes.md); die Hörproben sind am 2026-11-24 „erstmal freigegeben“ (Commit 509d2886).', 'endgültiges Hörurteil'),
    ('S4-12.2', 'Motor-Interpolation, Lastwechsel & optional Kart-Timbre', 'Keine Pflicht zu zwölf getrennten Motor-Sets.', 'no', 'PASS', 'n.a.',
     'drei Profile (light/standard/heavy) über dieselben Assets; kein neues Motor-Asset (S4-E3: Feld audio_profile).', ''),
    ('S4-13.1', 'Kamerabezogenes Stereo-Raumklangmodell', 'Links/rechts wandernde Gegner sind wahrnehmbar und kamerakonsistent.', 'yes', 'PASS', 'owner heard',
     'Modell gegen echte Bullet-Daten, der gespiegelte Schwenk behoben (05-spatial-audio.md); Hörproben am 2026-11-23 freigegeben („ist freigegeben die hörprobe“, Commit 74d84bf1).', ''),
    ('S4-13.2', 'Kamerabezogenes Stereo-Raumklangmodell', 'Mono-Downmix löscht keine wichtigen Rennsignale aus.', 'no', 'PASS', 'n.a.',
     '05-spatial-audio.md: Mono-Downmix gemessen (Verlust und Kanalkorrelation je Signal); 08-… §13.5: Mono-Verlust der Runde höchstens 0,42 dB.', ''),
    ('S4-14.1', 'Defold-Voice-Control & Lebenszyklus', 'Jede laufende Voice kann gezielt aktualisiert/gestoppt werden.', 'no', 'PASS', 'n.a.',
     'voice-lifecycle-test-results.md: 20 Messprüfungen in der echten Engine (play_id, set_gain, set_pan, Stopp), 148 Lua-Prüfungen; S4-39 spart nun unveränderte Aufrufe (tests/audio_redundant_calls.lua).', ''),
    ('S4-14.2', 'Defold-Voice-Control & Lebenszyklus', 'Kein Hängenbleiben oder Doppeln von Gegnerloops beim Reload.', 'no', 'PASS', 'n.a.',
     'Neustart/Koop/Verlassen/Replay in der Engine geprüft (voice-lifecycle-test-results.md); S4-37: 40 Zyklen, Boden der Voices 10 = 10, 0 doppelte Motoren (13-qa-results.md §3).', ''),
    ('S4-15.1', 'Zwölf Fahrer: Relevanz & Voice-Budget', 'Zwölf-Fahrer-Rennen ohne Audioaussetzer oder Voice-Leaks.', 'no', 'PASS', 'n.a.',
     'Stresstest in der echten Engine (AB-11, S4-39: höchstens 21 von 48 Stimmen); S4-40: Zwölf-Fahrer-Läufe auf allen fünf Strecken ohne Audio-Problemzeilen (`final/benchmark-final.csv`).', ''),
    ('S4-15.2', 'Zwölf Fahrer: Relevanz & Voice-Budget', 'Spieler und unmittelbare Gegner stets nachvollziehbar hörbar.', 'yes', 'PARTIAL', 'provisional',
     'Rangfolge nach Pegel mit Hysterese, Sofort-Stufe für die unmittelbaren Gegner (10-mixing.md §1-§9, tests/audio_field_relevance.lua); Hörproben am 2026-11-24 „erstmal freigegeben“.', 'endgültiges Hörurteil im vollen Feld'),
    ('S4-16.1', 'Oberflächen- und Wetteraudio-Matrix', 'Jeder verwendete SFX-Typ ist einem realen Spielzustand zugeordnet.', 'no', 'PASS', 'n.a.',
     'surface-audio-matrix.csv (20 Zeilen) und audio-registry-usage.csv, gespeist vom Sprint-3-Klassifizierer track/material.lua.', ''),
    ('S4-16.2', 'Oberflächen- und Wetteraudio-Matrix', 'Kein Soundwechsel-Spam an Grenzflächen.', 'no', 'PASS', 'n.a.',
     'Grenzversuche in der echten Engine (surface_trials.py): Verweildauer absorbiert Flackern, Stimmen je Wechsel gezählt (06-tires-and-physics-sfx.md §S4-16).', ''),
    ('S4-17.1', 'Reifenrollen, Drift & Bremsen', 'Drift ist proportional zur realen Driftintensität und nur dann hörbar.', 'no', 'PARTIAL', 'not heard',
     'Pegel folgt der Schlupfstärke (kontinuierliche Kurve), Engine-Lauf AUDIO_DRIFT (slide_race.py, Fixture); kein Hörurteil.', 'ob die Schwellen „nur dann hörbar“ klingen: Hören'),
    ('S4-17.2', 'Reifenrollen, Drift & Bremsen', 'Keine wiederholten Loop-Neustarts, Klicks oder unpassende Permanentgeräusche.', 'no', 'PASS', 'n.a.',
     'Starts und Wiederaufnahmen gezählt (resumes/starts, tests/fixtures/slide_engine_1_14_1.json); S4-37: jede Schleife endet genau einmal.', ''),
    ('S4-18.1', 'Sprung-, Flug- & Landegeräusche', 'Jede reale Landung erzeugt maximal den beabsichtigten Effekt.', 'no', 'PASS', 'n.a.',
     'ein Auslöser je Landung, entprellt (06-… §S4-18, tests/audio_air.lua, Engine-Läufe mit Rampen); Landungen Rewind-Wiedergabe über S4-E4 gleich.', ''),
    ('S4-18.2', 'Sprung-, Flug- & Landegeräusche', 'Keine Geräusche bei nicht stattgefundenem Sprung/Kontakt.', 'no', 'PASS', 'n.a.',
     'Flug-Schleife nur zwischen Absprung und Landung; Kontaktflattern entprellt (tests/audio_air.lua); Gegner nur bis 50 m.', ''),
    ('S4-19.1', 'Kollisionen & Materialkontakte', 'Keine falschen Impacts und keine unangenehmen Soundstapel.', 'yes', 'PARTIAL', 'not heard',
     'ein Schlag je Druck, stetige Stärke, Stapel auf zwei Gegnerklänge begrenzt (06-… §S4-19, tests/audio_contact.lua); „unangenehm“ ist eine Hörfrage.', LISTEN_OPEN),
    ('S4-19.2', 'Kollisionen & Materialkontakte', 'Kollisionen bleiben ohne Gameplay-Änderung unterscheidbar.', 'yes', 'PARTIAL', 'not heard',
     'Klassensätze je Material (Stein/Eis/Wand/Kart) in der Engine gespielt; Freeze-Audit: keine Kollisionslogik geändert; „unterscheidbar“ nicht gehört.', LISTEN_OPEN),
    ('S4-20.1', 'Boxenstopp: Sound-Event-Vertrag', 'Jeder geplante Sound besitzt einen verifizierten Trigger/Animationsbezug.', 'no', 'PASS', 'n.a.',
     'pitstop-audio-event-contract.md; Marken aus der Eigenbewegung der Szene gelesen (pit_reference.py), Engine-Lauf pit_stop_run.py.', ''),
    ('S4-20.2', 'Boxenstopp: Sound-Event-Vertrag', 'Keine fiktiven Crew-Bewegungen durch unpassende Sounds suggeriert.', 'no', 'PASS', 'n.a.',
     'Vertrag §4: sichtbare Vorgänge ohne Ton werden nicht vertont (kein Halt-Ton, kein Limiter ohne Asset); der Ton folgt der sichtbaren Mannschaft (pit.lua M.visible, Differenztest gegen pit_service.lua).', ''),
    ('S4-21.1', 'Boxenstopp: Synchronität, Raum & Mix', 'Reifenwechsel/Kontakte akustisch plausibel und zeitlich synchron.', 'yes', 'PARTIAL', 'not heard',
     'Bild-für-Bild-Synchronität gemessen (pit_sync.py, 07-pitstop-audio.md §S4-21); „plausibel“ nicht gehört.', LISTEN_OPEN),
    ('S4-21.2', 'Boxenstopp: Synchronität, Raum & Mix', 'Kein Audio-Restzustand nach Ausfahrt, Pause oder Abbruch.', 'no', 'PASS', 'n.a.',
     'Pause/Abbruch/Wiederholung in der Engine geprüft (07-… §S4-21); S4-37: Ende jeder der 154 Rennsitzungen ohne Rest (13-qa-results.md §3.2).', ''),
    ('S4-22.1', 'Iron Chorus: Arena & Konzertpublikum', 'Arena ist akustisch erkennbar, Gameplay-Sounds bleiben verständlich.', 'yes', 'PARTIAL', 'not heard',
     'ein Publikumsloop je Zone, Pegel gemessen (08-… §14); nicht gehört.', LISTEN_OPEN),
    ('S4-22.2', 'Iron Chorus: Arena & Konzertpublikum', 'Keine doppelte permanente Crowd-Schleife.', 'no', 'PASS', 'n.a.',
     'vorher zwei Schleifen in vier Zonen, jetzt eine je Zone (Commit b5b25e84, Engine vorher/nachher, 08-… §14).', ''),
    ('S4-23.1', 'Razorline Riot: aggressive Track-Sounds', 'Razorline hat eigene Soundfarbe; Rennen bleibt akustisch lesbar.', 'yes', 'PARTIAL', 'not heard',
     'eigene Farbe in Zahlen (Spektrum, Pegel; kein Bett lauter als Iron Chorus; world_mix.py check); Klangfarbe nicht gehört (08-… §S4-23, Status PARTIAL).', LISTEN_OPEN),
    ('S4-23.2', 'Razorline Riot: aggressive Track-Sounds', 'Keine falschen Kollisionsereignisse.', 'no', 'PASS', 'n.a.',
     'der Ton erzeugt keine Ereignisse und schreibt nichts zurück (Freeze-Audit: Kollisionslogik unberührt); Hazard-Klänge laufen an den Objekten (08-… §S4-23, Engine-Evidenz der Registrierungskette).', ''),
    ('S4-24.1', 'Into the Cathedral: gotische Räumlichkeit', 'Kathedralencharakter klar, Motor/Drift nicht durch Hall verschleiert.', 'yes', 'PARTIAL', 'not heard',
     'Glocke und Zonen so abgestimmt, dass die Motorbänder frei bleiben (gemessen, 08-… §13); Klangfarbe nicht gehört.', LISTEN_OPEN),
    ('S4-24.2', 'Into the Cathedral: gotische Räumlichkeit', 'Keine erfundene Reverb-API-Abhängigkeit.', 'no', 'PASS', 'n.a.',
     'in der Engine bewiesen: die Engine hat keinen Hall (08-… §13); nur vorgerenderte Dateien, keine Hall-API.', ''),
    ('S4-25.1', 'Thunderforge: Schmiede & Maschinen', 'Industrieller Charakter ohne dauerhafte Klangüberlastung.', 'yes', 'PARTIAL', 'not heard',
     'Gefahren-Cues erreichen das Ohr (184 von 184, vorher 104), maskierte Ebenen entfernt, die Schmiede läuft nicht mehr aus Stimmen (08-… §15); der „industrielle Charakter“ ist eine Hörfrage.', LISTEN_OPEN),
    ('S4-25.2', 'Thunderforge: Schmiede & Maschinen', 'Keine Soundleaks beim Entfernen aus einer Zone.', 'no', 'PASS', 'n.a.',
     'Zonen- und Emitterstimmen enden mit der Zone (tests/audio_forge.lua); S4-37: Ende jeder Rennsitzung ohne Ambience-Rest.', ''),
    ('S4-26.1', 'Frostfire Run: Wind, Schnee & Eis', 'Differenzierte Frostkulisse mit verständlichen Rennen und Musik.', 'yes', 'PARTIAL', 'not heard',
     'Böen statt Windteppich, Schnee in der Engine gemessen, Eisrollen gemessen (08-… §17); „differenziert“ nicht gehört.', LISTEN_OPEN),
    ('S4-26.2', 'Frostfire Run: Wind, Schnee & Eis', 'Keine nicht existierende Oberflächen-/Wetterart akustisch behaupten.', 'no', 'PASS', 'n.a.',
     'Klänge folgen dem Sprint-3-Klassifizierer und dem Wetterzustand (surface-audio-matrix.csv); keine eigenen Wetterarten (08-… §17).', ''),
    ('S4-27.1', 'Publikumsreaktionen & Sprint-3-Audio-Handoff', 'Publikum reagiert auf reale Spielereignisse, ohne 5 Tracks zu vereinheitlichen.', 'no', 'PASS', 'n.a.',
     'drei Schwälle an den Kanten des Sprint-3-Zustands (Regeln R14-R16), Differenztest gegen die echten Sprint-3-Module; Profile je Track bleiben getrennt (08-… §18, sprint3-audio-handoff.md).', 'Pegel und Klangfarbe nicht gehört (der Status des Pakets bleibt PARTIAL)'),
    ('S4-27.2', 'Publikumsreaktionen & Sprint-3-Audio-Handoff', 'Kein Duplicate Event oder exponentieller Voice-Anstieg.', 'no', 'PASS', 'n.a.',
     'Kanten statt Pegel (ein Auslöser je Kante); S4-37: Voices bleiben bei 10..12 über 40 Zyklen; Fünf-Strecken-Lauf in 08-… §18.', ''),
    ('S4-28.1', 'Musikzustände & vorhandenes Routing auditieren', 'Bestehende Musik und Crossfades funktionieren weiter.', 'no', 'PASS', 'n.a.',
     'Plan mit Rückfall auf die alten Pfade; ein ganzes Zwölf-Kart-Rennen durch alle Hauptzustände in der Engine (Commit b278b3f0); S4-37: 0 Crossfade-Reste.', ''),
    ('S4-28.2', 'Musikzustände & vorhandenes Routing auditieren', 'Musikzustandsübergänge sind deterministisch dokumentiert.', 'no', 'PASS', 'n.a.',
     'music-state-contract.md, 09-adaptive-music.md §10, tests/music_state.lua.', ''),
    ('S4-29.1', 'Final Lap: musikalische Intensität', 'Final-Lap-Zustand ist wahrnehmbar stärker oder begründet als PARTIAL ausgewiesen.', 'yes', 'PARTIAL', 'not heard',
     'am Wechsel auf allen fünf Strecken messbar stärker (K-gewichtet, 09-… §11); „wahrnehmbar“ ist ungehört, deshalb wie vom Kriterium vorgesehen als PARTIAL ausgewiesen.', LISTEN_OPEN),
    ('S4-29.2', 'Final Lap: musikalische Intensität', 'Keine Clicks/harten Musikneustarts.', 'no', 'PASS', 'n.a.',
     'Wechsel auf einer Marke, Einstieg hinter dem Loch, gleichstarke Überblendung, gemessene Sprünge (09-… §11.5, tests/music_final.lua, 111 Prüfungen).', ''),
    ('S4-30.1', 'CHASE: Duel-Mix & Anti-Pumping', 'Duelle sind hörbar dramatischer, Musik bleibt präsent.', 'yes', 'PARTIAL', 'not heard',
     'Musik −2,5 dB im Duell (−1,5 dB in der letzten Runde), in der Engine auf 0,5 dB genau aufgenommen (09-… §12); „dramatischer“ gehört niemand.', LISTEN_OPEN),
    ('S4-30.2', 'CHASE: Duel-Mix & Anti-Pumping', 'Kein Pegelpumpen durch enges Überholen.', 'no', 'PASS', 'n.a.',
     'Simulation: Wendepunkte der Musik 9559 → 0, steilster Weg 1,6 dB/s; in der Engine: fünf Flackerer machen keine CHASE (09-… §12.4-§12.5).', ''),
    ('S4-31.1', 'Finish, Podium & Meisterschaftsabschluss', 'Finale klingt hochwertig ohne doppelte Stinger oder Loop-Reste.', 'yes', 'PARTIAL', 'not heard',
     'ein Stinger je Moment, ohne Stapel, gemessene Zeiten 2,21/4,41/7,43 s gegen Soll 2,2/4,4/7,4; S4-40 auf dem Endstand: finish_call 9 von 9 Fällen (32 Prüfungen), results_standings 2 von 2 (15), Stinger gegen den Engine-Fixture von S4-31 ohne Abweichung in 13 Fällen, 0 verworfene (`final/e2e-results.json` flows); „hochwertig“ nicht gehört.', LISTEN_OPEN),
    ('S4-31.2', 'Finish, Podium & Meisterschaftsabschluss', 'Alle Audioereignisse überstehen Skip/Back/Restart.', 'no', 'PARTIAL', 'n.a.',
     'Proben plain, skip-early, replay, pad, repeat, finale-* in der Engine (presentation-audio-events.md §6, tests/music_presentation.lua); S4-40 auf dem Endstand: alle neun finish_call-Fälle und beide results_standings-Fälle bestanden, demo_finale recap und skip bestanden, aber der Fall `series` (Neustart der Engine mitten im Ablauf) brach in vier von vier Versuchen schon bei den ersten Tasten ab (kein Audiobefund: „no engine acknowledgement of Return“ bzw. Zeitüberschreitung beim Start der Szene; die Probe nennt diese Schwäche selbst). Der Neustart-Beleg ist deshalb nur der von S4-31, nicht auf dem Endstand wiederholt.', 'der Fall `series` auf dem Endstand wiederholen (ein stabiler Taststart der Probe, Sprint 2)'),
    ('S4-32.1', 'Menü-, Fahrerwahl- & Riff-Rewind-Sounds', 'Kein dauernder Klickspam oder störender Sound beim schnellen Navigieren.', 'yes', 'PARTIAL', 'not heard',
     'Governor (ui_cue.lua): Klicks je Sekunde und Pegel beim Halten gemessen, bei Stummschaltung 0 (ui-audio-handoff.md §§3-8); „störend“ nicht gehört.', LISTEN_OPEN),
    ('S4-32.2', 'Menü-, Fahrerwahl- & Riff-Rewind-Sounds', 'UI-Sprint-Dateien nicht ungefragt editiert.', 'no', 'PARTIAL', 'n.a.',
     'Vier Einzeilen-Änderungen in Sprint-2-Dateien (game/ui/championship/audio.lua, game/ui/common/commands.lua, game/app/pause_flow.lua, game/ui/championship/finish.lua) in einem eigenen Commit f81716b1 „zur Bestätigung“, und die fünf Audio-Haken von S4-31 (flow, results_flow, results/cues, finish, ceremony): sie wurden gemeldet und begründet, vorher aber nicht erfragt. Ausdrücklich freigegeben ist nur S4-E7 (A-04).', 'Bestätigung des Inhabers für die vier Zeilen (S4-32) und die fünf Haken (S4-31), sonst Rücknahme: git revert f81716b1 (ui ohne Zeilen) bzw. S4-31-Commits'),
    ('S4-33.1', 'Soundgruppen, Routing & Pegelhierarchie', 'Jedes relevante Runtime-Asset gehört zu einem nachvollziehbaren Routing.', 'no', 'PASS', 'n.a.',
     'audio-bus-map.csv (134 Zeilen) und audio-bus-map.md; Feld `bus` je Registry-Eintrag (tests/test_audio_buses.py).', ''),
    ('S4-33.2', 'Soundgruppen, Routing & Pegelhierarchie', 'Bestehende Gruppeneinstellungen und Audiofunktionen bleiben erhalten.', 'no', 'PASS', 'n.a.',
     'Master/Mute-Korrekturen ohne Änderung der gespeicherten Pegel 0..1; Gruppenprobe in der Engine (group_protocol.py, Fixture audio_groups_engine_1_14_1.json).', ''),
    ('S4-34.1', 'Dynamische Mix-Prioritäten & Peak-Schutz', 'Keine unkontrollierten Lautheitsspitzen oder hart springende Pegel.', 'no', 'PASS', 'n.a.',
     'mix_plan.lua (tiefste Ursache gewinnt, Anstieg/Abfall/Haltezeit), mix_check.py; statische Spitze je Registry-Klang; S4-40: Aufnahmen der fünf Strecken ohne übersteuerte Samples (`final/benchmark-final.csv`: rec_clipped_samples).', 'A/B-Hörprobe des Pit-Ducks (10-mixing.md §13.7)'),
    ('S4-34.2', 'Dynamische Mix-Prioritäten & Peak-Schutz', 'Spieler und wichtige Gegner bleiben hörbar; Pit-Metallaktionen verständlich.', 'yes', 'PARTIAL', 'not heard',
     'Pit-Duck −6 dB, Warnung −1,5 dB mit Halt, Ereignis −3 dB gemessen (10-mixing.md §13); „verständlich“ nicht gehört.', LISTEN_OPEN),
    ('S4-35.1', 'Audiooptionen, Persistenz & Sprint-2-Handoff', 'Audio bleibt ohne Sound hör-/spielbar durch visuelle Pflichtsignale.', 'no', 'PASS', 'n.a.',
     '11-accessibility.md §6: sichtbare Pflichtsignale, jede Stelle von tests/test_audio_access.py geprüft; kein Menüklang ist Pflichtsignal.', 'Gehörlose, Hörgeräte, Mono: nicht behauptet (NOT TESTED)'),
    ('S4-35.2', 'Audiooptionen, Persistenz & Sprint-2-Handoff', 'Einstellungen greifen sofort und bleiben nach Neustart bestehen, sofern UI-Schnittstelle verfügbar.', 'no', 'PASS', 'n.a.',
     'drei Optionen (A-04, S4-E7) gegen das echte Schema und Sprint-2-Tests (tests/audio_access_persistence.lua, 118 Prüfungen), Engine-Lauf der Settings-Oberfläche (access_ui_probe.py).', ''),
    ('S4-36.1', 'Game-Ready-Formats, Loops & Bundlegröße', 'Kein falscher Codec und keine defekten Loopgrenzen in Runtime.', 'yes', 'PARTIAL', 'not heard',
     'Codec, Rate und Kanäle aller 132 Klänge richtig; 45 Schleifen ohne Stille am Rand, Master schließen (Faktor höchstens 0,86), Wrap der Vorbis-Dateien geprüft (03-audio-assets.md §17.5, audio-runtime-manifest.csv); S4-40: Hashes aller 132 gleich dem Manifest. EIN Befund: `w01_03_into_the_cathedral` (199,6 s) beginnt 15,9 dB leiser als sie endet, der Pegel springt am Wrap nach 3,3 Minuten hart (kein Dateifehler, ein Befund fürs Ohr).', 'Entscheidung des Inhabers über die Cathedral-Schleife (§17.5): das Stück am Wrap angleichen oder so lassen; ungehört'),
    ('S4-36.2', 'Game-Ready-Formats, Loops & Bundlegröße', 'Bundlegrößen und Audio-RAM-/Ladezeit-Auswirkung dokumentiert.', 'no', 'PASS', 'n.a.',
     '03-audio-assets.md §17 (Archivgröße, Speicher ≈ Dateigröße ohne Streaming, Ladezeit); S4-37: 100 Klangdateien, 4,95 MB im Rennen.', 'Ladezeit bei kaltem Cache NOT MEASURED'),
    ('S4-37.1', 'Ressourcen-/Szenen-Lifecycle & Leak-Regression', 'Keine wachsende Voice-/RAM-Zahl bei wiederholtem Szenenwechsel.', 'no', 'PASS', 'n.a.',
     '13-qa-results.md Teil I: 40 Zyklen, Voices-Boden 10 = 10, RAM-Steigung −0,55 MB je Zyklus; S4-40 auf dem Endstand: Tour über die fünf Strecken (10 Wechsel, 2 Besuche je Strecke, 308 Messpunkte): 0 Befunde der anwendbaren Regeln, Voices je Strecke bei beiden Besuchen gleich oder ±3 (10 bis 13), nicht erfasste Voices 0, Fehlstarts/Fehlstopps 0; die Prozessspeicher-Regel braucht 9 Zyklen nach dem Aufwärmen und gilt für den 10-Wechsel-Lauf nicht: der zweite Besuch liegt bei 518 bis 608 MiB (Razorline 480 → 608), wie schon in S4-37 §3.1 (574 bis 592 gegen 450 bis 566).', 'Prozessspeicher im Mehrstreckenlauf: zweiter Besuch höher, ein Trend ist mit zwei Besuchen nicht zu prüfen (NOT MEASURED)'),
    ('S4-37.2', 'Ressourcen-/Szenen-Lifecycle & Leak-Regression', 'Alle Loops stoppen oder wechseln an vorgesehenen Stellen.', 'no', 'PASS', 'n.a.',
     'gestartet − beendet = laufend in allen 1683 Messpunkten, kein Rest an 154 Rennenden (13-qa-results.md §3.2).', ''),
    ('S4-38.1', 'Sicherer Audio-Smoke-Test, Capture & Hörprotokoll', 'Abspielbarkeit und Signalroute nachgewiesen; Hörtest nicht nur aus Dateianalyse abgeleitet.', 'yes', 'PARTIAL', 'not heard',
     'Signalroute: Sinus links −20,0 dBFS / rechts −78,3 dBFS durch die isolierte Senke, der Pulse-Treiber stimmt mit dem Wave-Treiber auf 0,33 dB überein (audio-captures/); der Hörtest wurde nicht aus Dateianalyse abgeleitet, sondern gar nicht behauptet.', 'das Hörprotokoll (audio-captures/listening-protocol.md) ist nicht ausgefüllt (A-21); der Inhaber hat noch nicht bestätigt, dass er das Spiel jetzt hört (A-20)'),
    ('S4-38.2', 'Sicherer Audio-Smoke-Test, Capture & Hörprotokoll', 'Systemweites Standard-Audiogerät unverändert.', 'no', 'PASS', 'n.a.',
     'Wächter in jedem capture.json: Standardsenke unverändert, fremde Ströme nicht verschoben, temporäre Senke entladen. Die einzige Änderung am Audiosystem war der Mute des Stroms `dmengine` mit ausdrücklicher Freigabe (A-20).', ''),
    ('S4-39.1', 'Radeon-890M-Benchmark & Voice-Stress', 'Reproduzierbare Messdaten und transparente Unterschiede verfügbar.', 'no', 'PASS', 'n.a.',
     'benchmark-before-after.csv (100 gültige Läufe, A/A-Kontrolle, alternierende Arme), benchmark-optimization.csv; S4-40: `final/benchmark-final.csv` auf dem Endstand mit demselben Werkzeug.', 'die Vorlage AUDIO-01..15 fehlt (BLOCKED); die Szenarien heißen AB-01..AB-12'),
    ('S4-39.2', 'Radeon-890M-Benchmark & Voice-Stress', 'Keine Änderung ohne Freigabe an globalen Soundlimits.', 'no', 'PASS', 'n.a.',
     'Freeze-Audit: game.project trägt gegen die Basis genau eine zusätzliche Zeile (`max_sound_data = 160`, A-13, vom Inhaber freigegeben am 2026-11-24, nicht aus S4-39); S4-39 selbst hat kein Limit geändert.', ''),
    ('S4-40.1', 'Fünf-Strecken-Abnahme, Lizenzen, Report & Rollback', 'Alle 22 ursprünglichen Sprint-4-Abnahmekriterien haben Status/Evidenz.', 'no', 'BLOCKED', 'n.a.',
     'Die 22 ursprünglichen Kriterien stehen weder im Repository noch im Paketordner (README und Regeln nennen den Masterplan „vom Nutzer bereitgestellt, Stand 13. November 2026“, das Dokument liegt nicht vor). Ersatz, nicht Erfindung: diese Liste mit den 80 Kriterien der 40 Paketdateien, je Status und Beleg.', 'der Masterplan vom 13. November 2026 mit seinen 22 Kriterien: der Inhaber legt ihn ab, dann ordne ich jedes einer Zeile dieser Liste zu'),
    ('S4-40.2', 'Fünf-Strecken-Abnahme, Lizenzen, Report & Rollback', 'Keine PASSED-Behauptung bei fehlender Lizenz, echtem Hörtest oder Benchmark.', 'no', 'PASS', 'n.a.',
     'Regeln dieser Liste, vom Test tests/test_audio_final.py erzwungen: Urteilskriterien sind ohne „owner heard“ höchstens PARTIAL; 15 Laufzeit-Klänge mit Lizenzstufe REVIEW und 26 ungehörte stehen als PARTIAL in `final/asset-list.csv`; der Benchmark liegt als Daten vor.', ''),
]


def rows():
    return [dict(zip(('id', 'package', 'criterion', 'judgment', 'status', 'hearing', 'evidence', 'open'), r)) for r in L]


def problems(rs=None):
    """The rules of the ledger as a list of violations (empty = the ledger keeps its own rules)."""
    rs = rs if rs is not None else rows()
    out, seen = [], set()
    for r in rs:
        if r['id'] in seen:
            out.append('%s: id twice' % r['id'])
        seen.add(r['id'])
        if r['status'] not in STATUSES:
            out.append('%s: status %r' % (r['id'], r['status']))
        if r['hearing'] not in HEARING:
            out.append('%s: hearing %r' % (r['id'], r['hearing']))
        if r['judgment'] not in ('yes', 'no'):
            out.append('%s: judgment %r' % (r['id'], r['judgment']))
        if r['status'] == 'PASS' and r['judgment'] == 'yes' and r['hearing'] != 'owner heard':
            out.append('%s: PASS on a judgment criterion without the owner having heard it' % r['id'])
        if r['status'] == 'PASS' and r['hearing'] in ('provisional', 'not heard') and r['judgment'] == 'yes':
            out.append('%s: PASS with a hearing that is %s' % (r['id'], r['hearing']))
        if r['status'] == 'PASS' and r['open'] and r['judgment'] == 'yes':
            out.append('%s: PASS with something open on a judgment criterion' % r['id'])
        if not r['evidence']:
            out.append('%s: no evidence' % r['id'])
    expected = ['S4-%02d.%d' % (n, k) for n in range(1, 41) for k in (1, 2)]
    if [r['id'] for r in rs] != expected:
        out.append('the ids are not S4-01.1 .. S4-40.2 in order')
    return out


def package_status(rs=None):
    """{package id: (status, title)}: BLOCKED if any criterion is, else FAIL, else PARTIAL if any criterion is, else PASS (a package is only as good as its weakest criterion)."""
    rs = rs if rs is not None else rows()
    out = {}
    for r in rs:
        pkg = r['id'].split('.')[0]
        status, title = out.get(pkg, ('PASS', r['package']))
        for worse in ('BLOCKED', 'FAIL', 'NOT TESTED', 'PARTIAL'):
            if r['status'] == worse and ('PASS', 'PARTIAL', 'NOT TESTED', 'FAIL', 'BLOCKED').index(worse) > ('PASS', 'PARTIAL', 'NOT TESTED', 'FAIL', 'BLOCKED').index(status):
                status = worse
        out[pkg] = (status, title)
    return out


def write(path=OUT):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    rs = rows()
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rs[0].keys()))
        w.writeheader()
        w.writerows(rs)
    return rs


def summary(rs=None):
    rs = rs if rs is not None else rows()
    out = {s: len([r for r in rs if r['status'] == s]) for s in STATUSES}
    out['judgment_criteria'] = len([r for r in rs if r['judgment'] == 'yes'])
    out['judgment_heard_by_owner'] = len([r for r in rs if r['judgment'] == 'yes' and r['hearing'] == 'owner heard'])
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[1])
    sub = parser.add_subparsers(dest='cmd', required=True)
    w = sub.add_parser('write')
    w.add_argument('--out', default=str(OUT))
    sub.add_parser('check')
    sub.add_parser('packages')
    args = parser.parse_args(argv)
    bad = problems()
    if bad:
        print('\n'.join(bad))
        return 1
    if args.cmd == 'write':
        write(args.out)
    if args.cmd == 'packages':
        for pkg, (status, title) in package_status().items():
            print('%s\t%s\t%s' % (pkg, status, title))
    print(summary())
    return 0


if __name__ == '__main__':
    sys.exit(main())
