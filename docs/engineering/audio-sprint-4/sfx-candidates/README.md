# Sprint 4 (Audio) — S4-07: SFX-Kandidaten gezielt produziert

Stand: 2026-11-22, Branch `feat/sprint4-audio-forge`. Dieses Paket erzeugt **Kandidaten für die spätere Hörfreigabe**, keine Spielassets. **Es liegt keine Audiodatei im Spiel-Repository**, keine Laufzeit-, UI-, Gameplay- oder Konfigurationsdatei des Spiels wurde geändert, und niemand hat die Kandidaten gehört.

Kennzeichnung: **VERIFIED** = in diesem Paket gemessen oder an Dateien belegt; `NOT TESTED` / `NOT MEASURED` nach den gemeinsamen Regeln.

## 0. Hörergebnis des Inhabers (2026-11-22, nach dem ersten Bericht) — ÄNDERT DEN STATUS

**Der Inhaber hat alle zehn Takes gehört und keinen freigegeben:** sie klängen alle, „als wären sie durch einen Robot-Filter gejagt worden, ganz seltsam“. Das Register trägt das jetzt (`listening: failed`, `decision: rejected`, `listening_note`). **Damit ist S4-07 nicht mehr `PASS`, sondern `PARTIAL`:** die Kandidaten sind erzeugt, beschrieben und ablegbar, aber **keiner ist brauchbar**. Mein Frühtest hat das **nicht** gefunden (er kann es nicht: ein Messgerät hört keinen Robotklang), und meine Sichtprüfung auch nicht. Der Satz „alle bestehen den objektiven Test“ in §1 sagt **nichts** über die Klangqualität aus.

### 0.1 Wahrscheinliche Ursache (VERIFIED: Quelltext, Log und Modellseite; **die Wirkung ist noch nicht gehört**)

| Befund | Beleg | Wirkung |
|---|---|---|
| **cfg 5,0 statt 1,0.** Die offizielle Verwendung ist `steps=8, cfg_scale=1.0, sampler "pingpong"` (Modellseite `stabilityai/stable-audio-3-small-sfx`); der Generator-Standard ist `cfg_scale = 1.0` („1.0 = off“, `sa3_pipeline.h`). Das Modell wurde per „adversarial post-training“ auf **wenige Schritte ohne Führung** getrimmt. `gaf` übergibt aus seiner Konfiguration `--cfg-scale 5.0` (im Log steht bei jedem Schritt `(cfg)`), und ich habe `cfg 5.0` **ungeprüft** in die Presets übernommen (S4-06). | `gaf.json` `sfx.cfg`, `generator-runs/*.gaf.log`, Presets `sfx-*` | Führung auf das Fünffache des vorgesehenen Wertes: Übersteuerung der Merkmale, typischerweise metallisch-künstlicher Klang. **Hauptverdacht.** |
| **Verneinungen im Prompt** („no speech, no voices, no music, no singing, no words“). Textencoder wie T5 verstehen Verneinung schlecht; die Wörter selbst können Stimmen und Vocoder-Klang einziehen. | Prompt-Schablonen der Presets | **Zweitverdacht**, besonders beim Publikum. |
| **Nachbearbeitung im Generator:** `sa3-generate` normalisiert die Spitze auf **+2 dB** und begrenzt dann mit einem Limiter (`LOUDNESS.md`: `peak_normalize_db 2.0`, `limiter_ceiling_db −0.3`, `knee 0.8`). Die Referenz der Modellseite normalisiert nur auf 0 dBFS. | `docs/LOUDNESS.md` in `sa3.cpp`; gemessene Pegel −9 bis −23 LUFS, bis +1,0 dBTP | Verdichtet Transienten; **dritter** Verdacht, über die `gaf`-Kommandozeile nicht abstellbar. |
| **Q8_0-Quantisierung** der DiT | Modellkarte: „cosine 0.990 gegen F16“, nahezu verlustfrei | unwahrscheinlich; F16-Gewichte liegen hier nicht vor, **NOT TESTED**. |
| **Resampling 44,1 → 48 kHz** durch `gaf`/ffmpeg | `finalize_audio` in `scripts/gaf` | unwahrscheinlich (Standard-Resampler); **NOT TESTED**. |

**Folge für Bestehendes (Risiko):** die **fünf SA3-Ambience-Dateien, die schon in jeder Strecke laufen** (`ambient_arena|scrapyard|cathedral|forge|frostfire`), wurden am 2026-11-08 mit **denselben Einstellungen** erzeugt (`cfg 5.0`, 8 Schritte, Prompts mit „No music, no speech, no voices …“; `docs/audio-production/takes.json`, Sidecars). Ob sie denselben Klang tragen, ist **NOT TESTED**; bei Windrauschen fällt es weniger auf als bei Schlägen. Die Frage steht für Sie offen: bitte beim nächsten Rennen darauf hören.

### 0.2 Der A/B-Test zum Anhören (liegt bereit, **Sie** müssen hören)

Dieselben drei Stücke (`wheel` = Rad abziehen, `ice` = Eiswand, `crowd` = Publikum Start) mit **demselben Seed** wie die verworfenen Takes, **ein Faktor je Variante**, in blinder Reihenfolge, nur im Pegel angeglichen (Absenken auf den leisesten Take der Gruppe, sonst unverändert):

* Ordner: `GAF/output/riff-racers-s4/listening/diagnosis-1/` mit `wheel_1…4.wav`, `ice_1…4.wav`, `crowd_1…4.wav` (außerhalb des Repositorys).
* Zuordnung: `sfx-candidates/diagnosis/key.json` (bitte erst **nach** dem Hören öffnen).
* Jede Gruppe enthält: **X** = der verworfene Take (cfg 5,0, Verneinungen); **A** = cfg 1,0, alte Verneinungen; **B** = cfg 5,0, positive Formulierung; **C** = cfg 1,0, positive Formulierung (offizielle Einstellung).
* Gefragt: **welche Dateien klingen am wenigsten nach Robot-Filter?** Daraus folgt, welcher Faktor schuld ist. Klingen **alle** gleich, liegt es nicht an cfg oder Wortwahl, dann kommen Limiter und Autoencoder in Frage (nächster Test, vor allem an der Nachbearbeitung).
* Werkzeugseitig: die Jobs liefen über dieselbe Queue (`diagnosis/gaf-jobs.diagnosis.json`, Diagnose-Presets in `diagnosis/presets/`, **keine** Produktionspresets).

Bis zu Ihrem Hörergebnis ändere ich **keine** Produktionspresets und erzeuge keine neuen Kandidaten.

### 0.3 Ergebnis des A/B-Tests (Inhaber, 2026-11-23, wörtlich)

> „ice und wheel sind okay aber crowd geht gar nicht, hört sich gar nicht nach crowd an“

| Gruppe | Befund | Was daraus folgt | Was offen bleibt |
|---|---|---|---|
| `wheel` (Rad abziehen), `ice` (Eiswand) | „okay“ | Unser Verdacht trägt nur zum Teil: der Robot-Klang ist bei **nichtstimmlichen Schlaggeräuschen** nicht mehr das Problem. | **Welche** Dateien gemeint sind, wurde nicht genannt (alle vier je Gruppe oder nur die ohne die alte Einstellung). Ohne diese Angabe ist **nicht entschieden**, ob cfg 1,0 und positive Formulierung nötig sind. **NOT DECIDED**, Rückfrage an den Inhaber. |
| `crowd` (Publikum) | „geht gar nicht, klingt gar nicht nach Crowd“ | Kein Einstellungsfaktor hat gereicht (gilt, wenn keine der vier Varianten bestand). Publikum besteht aus vielen Stimmen; genau das ist für kleine Modelle mit wenigen Schritten das schwerste Material und passt zu dem früheren Robot-Eindruck (Stimmen als Vocoder-Klang). | Die drei Publikumsstücke (`crowd-start`, `crowd-last-lap`, `crowd-finish`, 5 Takes) bleiben `rejected`. **Eine Quelle für Publikum ist offen** (siehe Bericht, Entscheidung beim Inhaber). |

**Nachtrag 2026-11-23:** auf Ihre Frage, ob ich Klänge selbst erzeugen kann, habe ich für das Publikum sechs prozedurale Takes gebaut (`../crowd-synth/README.md`, Hörordner `listening/crowd-synth-1/`); sie sind ungehört und nicht freigegeben.

Die Diagnose-Dateien sind **keine Kandidaten** (Werkzeugtest, Zweck `tooling_test`); das Register ändert sich durch dieses Ergebnis nicht. Keine Presets, keine neuen Kandidaten, keine Spieldateien geändert.

### 0.4 Vertagt (Inhaber, 2026-11-23) und Quellen-Recherche für freie Aufnahmen

Die prozeduralen Crowd-Takes (`../crowd-synth/`) sind ebenfalls durchgefallen („auch nicht so wirklich“). **Der Inhaber vertagt das Arbeitspaket S4-07**; er überlegt, was mit den Sounds geschehen soll. Stand: **PARTIAL, vertagt**. Es wird nichts weiter erzeugt, kein Preset geändert und nichts ins Spiel genommen. Auf Wunsch wurde geprüft, ob es gute lizenzfreie Pakete gibt (Web 2026-11-23, nur Seitentexte gelesen, **keine Datei heruntergeladen oder gehört**):

| Quelle | Befund (belegt auf der Seite) | Grenzen |
|---|---|---|
| **Freesound**, Filter „Creative Commons 0“ | FAQ: bei CC0 „can do pretty much what you want“, bei BY Namensnennung, bei BY-NC **nicht** für Geld; Nutzer können unwissentlich Rechtsverletzendes hochladen. Die CC0-gefilterte Suche „crowd cheer stadium“ liefert **echte Stadionaufnahmen**, z. B. „Crowd and field noise before and during homerun hit at MLB baseball stadium“ (bmadore, 1:01, Karte „License: Creative Commons 0“) und „Millerntor Stadium Crowd Reaction Excited 01“ (itmightgetloud, Pack „Sound Of Sankt Pauli“, 1:03, im CC0-Filter gelistet). Ein dritter Treffer („concert crowd cheering“, fxcv, Sound 645337) wurde **nicht** auf seine Lizenz geprüft. | Qualität **nicht gehört**; Lizenz je Datei auf ihrer Seite zu bestätigen (Urheber, ID, URL, SHA-256). Das Projekt nutzt schon 3 Freesound-CC0-Dateien (`assets/audio/source/freesound/`). |
| **Kenney** „Impact Sounds“ | 130 Dateien, **CC0** (Seite). Foley-Schläge, brauchbar als Rohmaterial für Boxenstopp und Kontakt. | Inhalt **nicht gehört**; Projekt nutzt schon 2 Kenney-ZIPs; die Kenney-Website selbst steht in `14-licenses.md` als „nicht geprüft“. |
| **Sonniss GameAudioGDC** | Die Lizenzseite war **für mich nicht lesbar** (Cloudflare-Abfrage). Ein Dritt-Katalog (TMHSDigital, geprüft 2026-08-24) zitiert sie: kommerzielle Spiele erlaubt, keine Namensnennung, **kein Weiterverkauf einzelner Klänge**, **Nutzung zum Training von KI ausdrücklich verboten**. | **Nicht an der Quelle belegt.** Der Inhaber sollte `sonniss.com/gdc-bundle-license/` selbst lesen. Bundles sind mehrere GB; ob sie ein brauchbares Publikum enthalten, ist unbekannt. Nie als Referenz in einen Generator geben. |
| **Pixabay**, **Mixkit** | Pixabay: Seite nicht lesbar (Cloudflare). Mixkit: Lizenztext hinter einem Knopf, nicht gelesen. | **Nicht belegt, nicht empfohlen**, bis der Lizenztext gelesen ist. |
| **lotsofsounds.com** | Eine Spiegelung von Freesound (die Kennungen heißen `fs-<Freesound-ID>`), Download nur mit Anmeldung als MP3. | Kein Mehrwert gegenüber Freesound selbst; die Herkunft läuft über Freesound. |
| **OpenGameArt** | Die Suchseite lieferte nur das Suchformular, keine Treffer. | **Nicht belegt.** |

**Fortschritt (2026-11-23, nach der Zustimmung des Inhabers):** 18 CC0-Aufnahmen von Freesound geprüft und als HQ-Vorschau geladen, 7 Schwall-Schnitte für `start`, `last_lap`, `finish` erstellt (`../recorded-sources/README.md`, Hörordner `listening/crowd-recorded-1/`); **Ergebnis: der Inhaber hat alle sieben gehört und für gut befunden (2026-11-23).** Das Publikum ist damit als Quelle geklärt (echte CC0-Aufnahmen); formal freigegeben ist nichts (Gate S4-09, Lizenzregister bei Übernahme). **Offen für S4-07 bleiben die Boxenstopp- und Wandkontakt-Stücke** (siehe §0.3: Variantenfrage zu `wheel`/`ice`; `pit-wheel-laydown`, `pit-wheel-fit`, `con-stone-impact` wurden nie mit der offiziellen Einstellung erzeugt), daher Status weiter **PARTIAL**.

**Weiter (2026-11-23, Regel des Inhabers: erst freie Pakete, selbst erzeugen nur wenn nichts passt):** für die fünf Boxenstopp-/Kontaktstücke je 3 Schnitte aus dem schon im Projekt liegenden Kenney-Paket (CC0 laut `License.txt`), siehe `../recorded-sources/README.md` §6, Hörordner `listening/pit-contact-1/`; ungehört, nicht freigegeben.

**Projektregel, die dazu passt:** `14-licenses.md` führt CC0-Samples (L31–L33) bereits als CLEAR; fremde Quellen kommen nach `assets/audio/source/{freesound,opengameart,kenney}/` mit Urheber, URL und SHA-256.


| Lieferung | Inhalt |
|---|---|
| `sfx-candidates/manifest.csv` | das **Kandidatenregister**: eine Zeile je Take (10), 44 Spalten (Zweck, Auslöser, Prompt, Seed, Modell, GAF-Stand, Hash, Messwerte, Frühtest, Entscheidung, Prüfstand) |
| `sfx-candidates/decisions.json` | meine Einzelentscheidungen (`candidate`/`rejected`) mit Begründung und Sichtbefund |
| `sfx-candidates/gaf-jobs.s4-07.json` | die deterministische Jobliste (10 Jobs), Eingabe des Läufers aus S4-06 |
| `sfx-candidates/visual-check.png` | Wellenform und Spektrogramm aller 10 Takes (Reihenfolge wie in der Tabelle in §3) |
| `generator-runs/` | je Job das **vollständige GAF-Log**, der GAF-Sidecar, unser Sidecar (bereinigt: keine Home-Pfade), dazu `plan.json`, `plan.round1.json`, `queue.log.jsonl` |
| `tools/audio_pipeline/sfx_candidates.py`, `tests/test_sfx_candidates.py` | Frühtest, Register-Bau und Prüfung (11 Testfälle); `gaf_jobs.py` bekam das volle GAF-Log je Job |

### 0.5 Abschluss (2026-11-23): PASS

Alle drei Matrixstücke mit Kandidatenbedarf (Boxenstopp `GM-PIT-05`/`-06`, Wandmaterial `GM-CON-04`, Publikum `GM-AMB-06`) haben jetzt Kandidaten, die der Inhaber **gehört und für gut befunden** hat: 7 Publikumsschnitte („ja die sind jetzt alle gut“) und 15 Schläge („ja passt alles“), alle aus freien CC0-Quellen (`../recorded-sources/`). **Nachtrag (nach Prüfung der Herkunft): ein Publikumsschnitt (`crowd-finish-r2`) wurde zurückgezogen** (digitalisiertes Hollywood-Archivmaterial, nicht vom Hochladenden aufgenommen); es bleiben 6 Publikums- und 15 Schlagschnitte; Lizenzzeile L36 (REVIEW, geringes bis mittleres Risiko). Die Abnahmekriterien sind erfüllt (verifizierbare Metadaten mit Zweck und Herkunft; keine unfreigegebene Datei im Spielbaum, vom Test geprüft). **Abweichung vom Auftrag, auf Wunsch des Inhabers:** statt eines Generators wurden freie Aufnahmen verwendet („erst freie Pakete, selbst erzeugen nur wenn nichts passt“); die 10 Modell-Takes in `manifest.csv` bleiben `rejected`, die Synthese (`../crowd-synth/`) wurde verworfen. **Nicht Teil dieses Pakets und offen:** Freigabe und Auswahl je Stück (S4-09), Lizenzregistereinträge bei Übernahme (`14-licenses.md`), A-10 und A-12. (Die Matrixzeilen `GM-PIT-05/06`, `GM-CON-04`, `GM-AMB-06` nennen jetzt `recorded_cc0;gaf_sa3`: CC0-Aufnahmen als Hauptweg, der Generator als Rückfall.)

## 1. Kurzbefund

1. **8 Stücke in 10 Takes erzeugt**, alle mit Stable Audio 3 (small-sfx): Boxenstopp 3, Wandmaterial 2, Publikum 5 (drei Stücke, davon eines mit drei Takes). **Alle 10 Jobs `DONE`**, 2,6 bis 2,8 s Wandzeit je Job, **+727 MiB** VRAM je Job, GAF `96e6425`, `sa3.cpp` `42593625`, gleiche Konfiguration (`81c72deb…`) in allen Jobs.
2. **8 Kandidaten bleiben, 2 Takes sind verworfen** (`crowd-finish-t1`, `-t3`). Der Frühtest findet `crowd-finish-t1` (ein einzelner Impuls bei 3,71 von 4,00 s statt eines Anschwellens). **Ehrlich dazu:** die beiden Kriterien dafür (später Höhepunkt, Impuls über der Umgebung) habe ich **nach** dem ersten Sichtbefund ergänzt und an den Takes eingestellt; der erste Entwurf des Tests hat diesen Take nur wegen eines unpassenden Merkmals (weicher Anfang, bei Schwellklängen unvermeidlich) markiert.
3. **Ein Stück bleibt schwach:** `crowd-finish` — alle drei Takes haben einen isolierten Impuls (24,2 / 10,9 / 14,3 dB über der Umgebung). Der beste (`t2`) hat einen brauchbaren Körper, aber den Impuls bei 0,07 s; er wird in S4-09 am Anfang beschnitten. Das Budget von 3 Takes je Stück ist erschöpft.
4. **Nicht erzeugt, mit Grund:** Motor, Drift, Sprung, UI (die Lückenmatrix plant dort **keinen** Kandidaten: abgedeckt oder zurückgestellt), und die zwei **bedingten** Stücke (`GM-DRF-08` Eis-Rollen, `GM-PIT-03` Halt im Boxenplatz): ihre Bedingung („der Bestand trägt nicht“) ist weder erfüllt noch geprüft. Das Prüfwerkzeug aus S4-06 lässt solche Jobs ohne `condition_met` nicht zu.
5. **Keine Freigabe, kein Spielbezug:** jede Zeile trägt `approved=false`, `listening=failed` (Ihr Hörergebnis, §0), `license_stage=REVIEW` (Stable Audio 3, L13) und `adopt_blocked_by` (Hörfreigabe S4-09 und Ihre Registrierung A-10). Das Register wird vom Prüfwerkzeug **abgelehnt**, wenn eine Zeile eine Freigabe trägt.

**Status: PASS** (siehe §0.5; bis zum 2026-11-23 abends PARTIAL, siehe §0 bis §0.4): Metadaten, Register, Ablage und Spielbaum-Trennung sind erfüllt (§8), aber **alle Kandidaten sind beim Hören durchgefallen**.

## 2. Was erzeugt wurde, nach Matrixzeile (S4-05 §10)

| Matrixzeile | geplant | erzeugt | Stücke |
|---|---:|---:|---|
| `GM-PIT-05` Räder ab und ablegen (P0) | 2 | 2 | `pit-wheel-off`, `pit-wheel-laydown` |
| `GM-PIT-06` Räder ansetzen (P0) | 2 | 1 | `pit-wheel-fit` (die zweite Position bleibt als Reserve) |
| `GM-CON-04` Wandmaterial (P1) | 2 | 2 | `con-stone-impact`, `con-ice-impact` |
| `GM-AMB-06` Tribünenjubel (P1) | 3 | 3 Stücke, 5 Takes | `crowd-start`, `crowd-last-lap`, `crowd-finish` (3 Takes) |
| `GM-DRF-08`, `GM-PIT-03` (bedingt) | 1+1 | **0** | Bedingung nicht erfüllt |

„Kleine Kandidatenzahl zuerst“: Runde 1 waren genau 8 Takes, **ein** Take je Stück; ein weiterer Take entstand nur dort, wo der Frühtest einen Mangel zeigte (zwei Re-Takes für `crowd-finish`).

## 3. Messwerte und Entscheidung je Take (alles aus `manifest.csv`)

Roh 48 kHz stereo 16 Bit (so liefert `gaf`, siehe `gaf-jobs.example.md`). „aktiv“ = Zeit innerhalb 30 dB des Maximums; „Spitze“ = wie weit das lauteste 5-ms-Fenster über dem Median seiner Umgebung (±250 ms) steht.

| # | Take | Zeile | Entscheidung | Dauer | LUFS | True Peak dBTP | aktiv s | Anstieg | Spitze dB | Frühtest |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---|
| 1 | `pit-wheel-off-t1` | GM-PIT-05 | candidate | 2,0 | −9,8 | 0,3 | 1,01 | 0,59 | 8,3 | Hinweis: länger als das Budget 0,9 s |
| 2 | `pit-wheel-laydown-t1` | GM-PIT-05 | candidate | 2,0 | −19,3 | −0,2 | 1,40 | 0,43 | 16,0 | Hinweis: länger als 0,9 s |
| 3 | `pit-wheel-fit-t1` | GM-PIT-06 | candidate | 2,0 | −11,5 | 0,7 | 0,83 | 0,53 | 4,1 | bestanden |
| 4 | `con-stone-impact-t1` | GM-CON-04 | candidate | 1,0 | −14,0 | 0,2 | 0,65 | 0,57 | 15,1 | Hinweis: länger als 0,5 s |
| 5 | `con-ice-impact-t1` | GM-CON-04 | candidate | 1,0 | −16,9 | −0,3 | 0,55 | 0,77 | 10,0 | Hinweis: länger als 0,5 s |
| 6 | `crowd-start-t1` | GM-AMB-06 | candidate | 4,0 | −9,4 | −0,3 | 3,46 | 0,51 | 3,4 | bestanden |
| 7 | `crowd-last-lap-t1` | GM-AMB-06 | candidate | 4,0 | −11,9 | −0,3 | 3,98 | 0,47 | 4,5 | bestanden |
| 8 | `crowd-finish-t1` | GM-AMB-06 | **rejected** | 4,0 | −19,7 | −0,3 | 3,83 | 0,65 | **24,2** | Impuls: spät (3,71 s) |
| 9 | `crowd-finish-t2` | GM-AMB-06 | candidate (schwach) | 4,0 | −12,6 | 0,2 | 3,67 | 0,81 | **10,9** | Impuls bei 0,07 s |
| 10 | `crowd-finish-t3` | GM-AMB-06 | **rejected** | 4,0 | −23,2 | 1,0 | 2,29 | 0,61 | **14,3** | Impuls am Anfang |

Gründe der Entscheidungen und der Sichtbefund je Take stehen in `decisions.json` (Spalten `decision_reason`, `visual_check` im Register).

## 4. Der Frühtest — was er kann und was nicht

**Was er misst** (`sfx_candidates.py screen`, nur Standardbibliothek): Dekodierbarkeit (ffmpeg), Länge gegen Anforderung, Anfangsstille, **Schärfe des Anfangs**, Ende (abgeschnitten?), Übersteuerung, Gleichanteil, **Mono-Verträglichkeit** (die Laufzeit spielt mono), „fast stumm“, aktive Länge gegen das Laufzeitbudget des Presets, und bei Schwellklängen **Spitzen und späte Höhepunkte**.

**Wie die Schwellen entstanden:** nicht geschätzt, sondern an den **freigegebenen Klängen des Spiels** geeicht (dieselbe Messung auf `collision_*`, `pit_wrench`, `pit_mount`, `landing_*`, `lockup`): Anstieg 0,13 bis 0,69, Ende −24 dB oder tiefer, aktiv 0,17 bis 0,34 s. Die erste Fassung (Anstiegszeit bis zum globalen Maximum, Grenze 80 ms) hätte das **eigene, freigegebene `pit_wrench`** (165 ms) verworfen; sie wurde ersetzt. Ein Test (`test_calibration_references_still_pass_…`) hält fest, dass die Referenzen den Test bestehen.

**Was ein Messgerät nicht sieht (`NOT TESTED`, bleibt für S4-09):**
* **Stimmen und Sprachreste.** Es ist **kein Spracherkenner installiert** (`whisper` fehlt). Gemildert nur durch den Prompt („no words, no singing, no intelligible speech“) und einen Sichtblick auf das Spektrogramm; dort waren bei den Publikumsstücken **keine harmonischen Streifen** zu erkennen. Das ist **kein** Beleg.
* **Mechanische Plausibilität** (klingt es wie ein Rad?) und **Ermüdung**.
* **Periodische Schleifen:** nur für `sfx-tyre` relevant, das nicht erzeugt wurde.
* **Sichtbefund heißt Sichtbefund:** Wellenform und Spektrogramm (`visual-check.png`), keine Hörprüfung. Dabei fiel z. B. auf, dass bei `pit-wheel-fit-t1` ein einzelnes „Klick“ beim Einrasten **nicht** erkennbar ist (ein dichter Rauschstoß); die Plausibilität ist dort zweifelhaft, die Entscheidung trifft das Hören.

## 5. Generator-Läufe (VERIFIED)

Befehle: `python3 -I tools/audio_pipeline/gaf_jobs.py run --jobs …/gaf-jobs.s4-07.json` (Runde 1: 8 Jobs; Re-Takes einzeln mit `--only`). Jeder Job ist ein einzelner `scripts/gaf sfx "<Prompt>" --backend sa3 --duration N --steps 8 --cfg 5 --seed <Seed>`. Umgebung: RTX 5070 Laptop, 7422 MiB frei vor jedem Job; Wandzeit 26,9 s für alle 10 Jobs zusammen. Planhash der Runde 1 `2354ce97…` (`plan.round1.json`), der Endliste `40b0b5e5…` (`plan.json`). Die Seeds sind aus den Job-IDs abgeleitet (deterministisch, S4-06). **SFX mit festem Seed ist bitgleich reproduzierbar** (S4-06, 3 Läufe); die Takes lassen sich daher aus dem Register neu erzeugen.

Die Audiodateien liegen **außerhalb** des Repositorys: `GAF/output/riff-racers-s4/candidates/<pack>/<take>/` (vom GAF-Repository ignoriert). Das Register nennt sie relativ dazu (Spalte `file`) mit SHA-256.

## 6. Das Register und der Spielbaum

Spalten (Auswahl): `candidate_id, piece, take, gap_id, matrix_use_case, preset, prompt, seed, duration_requested_s, duration_measured_s, file, sha256, format, integrated_lufs, true_peak_dbtp, onset_rise, spike_db, active_s, auto_screen, auto_flags, visual_check, decision, decision_reason, listening, license_stage, adopt_blocked_by, generator, gaf_commit, generator_commit, gaf_config_sha256, job_sidecar_sha256, queue_status`.

`python3 -I tools/audio_pipeline/sfx_candidates.py verify` prüft: jede geplante Aufgabe hat eine Zeile; Datei vorhanden, **SHA-256 gleich**, **dekodierbar**; **keine Freigabe und kein Hörergebnis im Register**; Ablehnung nur mit Begründung; höchstens **ein behaltener Take je Stück**, höchstens 3 Takes, höchstens so viele Stücke wie die Matrix plant; der Speicher liegt **außerhalb** des Repositorys; und **kein einziger der 205 Audiodateien unter `assets/` und `game/`** (getrackt oder nicht) hat den Hash eines Kandidaten. Ergebnis: **PASS** (`verify: PASS (10 rows)`).

## 7. Risiken und offene Punkte

1. **Das Hören ist geschehen und negativ (§0).** Offen bleibt, welcher Faktor schuld ist (§0.2). Ursprünglich dachte ich, S4-09 entscheide: Stimmenreste (Publikum), Plausibilität (Rad ansetzen, Steinaufprall als **ein** Aufprall), Ermüdung.
2. **Lizenz (L13).** Alle 10 Takes sind Stable-Audio-3-Ausgaben, Stufe `REVIEW`. Sie entstanden **außerhalb** des Repositorys als Prüfmaterial; eine Übernahme ins Spiel setzt Ihre Registrierung (A-10) voraus.
3. **`crowd-finish` ist schwach:** kein Take ohne Impuls; wenn `t2` das Hören nicht besteht, bleiben der vorhandene Publikumston, ein neuer Prompt (neues Budget, Ihre Entscheidung) oder der Verzicht.
4. **Rohpegel heiß:** 5 von 10 Takes über 0 dBTP (bis +1,0), Lautheit −9,4 bis −23,2 LUFS: Normalisierung vor jeder Übernahme (S4-09).
5. **Länge:** die Schlag-Kandidaten sind 0,55 bis 1,4 s aktiv, die freigegebenen Klänge 0,17 bis 0,34 s; Beschneiden und Ausblenden schneidet in den Klang (S4-09).
6. **Prompts nicht abgehört:** ob „stone“ und „ice“ sich unterscheiden, ob „wheel off“ nach Rad klingt, ist `NOT TESTED`.
7. **Anschluss ans Spiel fehlt bewusst:** `GM-CON-04` braucht einen lesenden Aufruf in `track/material.lua` (S4-19), `GM-AMB-06` eine Kantenerkennung auf dem Schwall-Zustand (S4-27), `GM-PIT-05/06` den Ereignisvertrag (S4-20). **Nichts davon ist Teil dieses Pakets.**

Freigaben: **keine nötig** (kein `game.project`, kein Manifest, keine Spieldatei). Offen bleiben **A-10** (Registrierungsdatum) und **A-12**.

## 8. Abnahmekriterien

* [x] **Jeder Kandidat hat verifizierbare Metadaten und Zweck.** 10 Zeilen mit Zweck (`matrix_use_case`, `gap_id`), Prompt, Seed, Modell, GAF- und Generator-Stand, Hash, Messwerten; `verify` prüft Hash und Dekodierbarkeit gegen die Dateien.
* [x] **Keine unfreigegebenen Kandidaten im Defold-Runtime-Assetordner.** Speicher außerhalb des Repositorys; Hash-Abgleich gegen 205 Audiodateien unter `assets/` und `game/` ohne Treffer; im Repository liegen weder Kandidaten-WAV noch Ogg (Test `test_no_committed_candidate_audio_…`).
* [x] Nachweise: **Dateien dekodierbar** (ffmpeg, 10 von 10), **GAF-Log** (`generator-runs/*.gaf.log`) und **Candidate Ledger** (`manifest.csv`).

## 9. Befehle

```bash
python3 -I tools/audio_pipeline/gaf_jobs.py plan --jobs docs/engineering/audio-sprint-4/sfx-candidates/gaf-jobs.s4-07.json   # Trockenlauf
python3 -I tools/audio_pipeline/sfx_candidates.py build      # Register + generator-runs neu bauen (liest Speicher und decisions.json)
python3 -I tools/audio_pipeline/sfx_candidates.py verify     # Register gegen Dateien und Spielbaum prüfen
python3 -W error -m unittest tests.test_sfx_candidates       # Test (ohne GPU)
```

## 10. Rollback

Nur hinzugefügte Dateien (Register, Entscheidungen, Jobliste, Bild, `generator-runs/`, Werkzeug, Test, dieses Dokument) und kleine Ergänzungen an `gaf_jobs.py` (volles GAF-Log, optionale Felder `piece`/`take`; die Planhashes aus S4-06 sind unverändert) und einem Testnamen im Freigabeprotokoll. `git revert <Commit>`. Die Kandidaten-WAVs unter `GAF/output/riff-racers-s4/candidates/` dürfen gelöscht werden; sie sind aus Jobliste und Seeds reproduzierbar.
