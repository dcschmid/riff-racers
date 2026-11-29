# Sprint 4 (Audio) — S4-07: Publikum und Schläge aus freien CC0-Aufnahmen (Kandidaten)

Stand: 2026-11-23, Branch `feat/sprint4-audio-forge`. **Kandidaten; der Inhaber hat alle damaligen 22 Schnitte gehört und für gut befunden (2026-11-23: Publikum „ja die sind jetzt alle gut“, Schläge „ja passt alles“); **seitdem ist ein Publikumsschnitt wegen Herkunft zurückgezogen (siehe §2a), es bleiben 21.** Nichts davon ist formal freigegeben oder im Spiel; vom Autor gehört wurde nichts.** Es liegt keine Audiodatei im Spiel-Repository.

> **Nachtrag S4-09 (2026-11-23):** diese Schnitte sind freigegeben und im Spiel **registriert** (21 Effekte in 8 Klängen mit Varianten; `approved-assets.csv`, `03-audio-assets.md` §16); ausgelöst werden sie erst in S4-19, S4-20 und S4-27. Die Felder `listening`/`approved` bleiben in diesem Kandidatenregister `pending`/`false`; die Freigabe führt `approved-assets.csv`.

## 1. Warum und was

Modell und Synthesizer sind beim Publikum durchgefallen (`sfx-candidates/README.md` §0.3, §0.4; `crowd-synth/README.md`). Der Inhaber hat zugestimmt, **freie Aufnahmen** zu nehmen. Vorgehen: Quellen auf Freesound suchen (Filter „Creative Commons 0“), die Lizenz **auf der Seite jeder Datei** lesen, die HQ-Vorschau laden, Schwälle schneiden, Sie hören.

* **Nur CC0.** Das passt zur Projektpraxis (`14-licenses.md`, L31–L33 CLEAR). CC-BY bräuchte Namensnennung, CC-BY-NC ist für ein kommerzielles Spiel unzulässig; das Werkzeug **lehnt** jede Quelle ab, deren Lizenz nicht die CC0-Adresse ist (Test).
* **Herkunftsregister:** `sources.json` (Urheber, Titel, Seiten-URL, Lizenz-URL, Vorschau-URL, SHA-256 der geladenen Datei, Abrufdatum) und `manifest.json` (jeder Schnitt mit Start, Länge, Blenden, Gain, SHA-256, Messwerten, Frühtest).
* **Schnitt = nur Ausschnitt, Ein-/Ausblendung (Kosinus) und ein Gain** auf −16 LUFS mit Spitzenbegrenzung −1 dBFS. Keine Filter, keine Dynamikbearbeitung, kein Hall.
* **Vorschau-MP3:** die Dateien sind die HQ-Vorschauen von Freesound (verlustbehaftet; das Original lässt sich nur mit Anmeldung laden). Das Projekt nutzt Freesound-Vorschauen schon so (`assets/audio/source/freesound/`). Für die Übernahme bleibt zu klären, ob die Vorschau reicht oder das Original geholt werden soll.

## 2. Die Publikumsschnitte (sechs, nach dem Rückzug von `crowd-finish-r2`)

Gleiche Stücke und Längen wie bei Modell und Synthese: `start` ≈ 3,2 s, `last_lap` ≈ 3,6–4 s, `finish` 4 s.

| Schnitt | Quelle (Urheber) | Art | Dauer | Pegel | Gain | Frühtest |
|---|---|---|---:|---|---:|---|
| `crowd-start-r1` | CRWDCheer_Cheering, Whistling, No Clapping_Shane… (ShangusBurger) | natural attack | 3.2 s | -16.0 LUFS, -5.9 dBTP | -3.9 dB | – |
| `crowd-start-r2` | CRWDReac-SOCCER_Millerntor Stadium Crowd Reactio… (itmightgetloud) | natural | 3.4 s | -16.0 LUFS, -6.7 dBTP | -6.0 dB | – |
| `crowd-last-lap-r1` | Madison Square Garden New York Rangers Atmospher… (nyseagull) | natural | 4.0 s | -16.0 LUFS, -1.4 dBTP | +5.9 dB | – |
| `crowd-last-lap-r2` | Crowd Cheer (FoolBoyMedia) | enveloped | 3.6 s | -16.0 LUFS, -4.3 dBTP | -6.6 dB | lead silence 210 ms (trim); one impulse stands 8.2 dB above its surroundings (swells 3 to 5 dB): normalisation would bury the bed, declick or trim |
| `crowd-finish-r1` | concert crowd cheering (fxcv) | natural | 4.0 s | -16.0 LUFS, -2.8 dBTP | -1.9 dB | – |
| `crowd-finish-r3` | CRWDReac-SOCCER_Millerntor Stadium Crowd Reactio… (itmightgetloud) | natural | 4.0 s | -16.0 LUFS, -6.0 dBTP | -5.3 dB | – |

*Art:* **natural** = Anstieg und Abfall stammen aus der Aufnahme selbst (nur kurze Blenden gegen Knackser); **enveloped** = gleichmäßiger Jubel unter meiner Schwallkurve; **natural attack** = natürlicher Einsatz, Ausblendung von mir.

Die Fenster stammen aus einer Suche nach Pegelverläufen (Anstieg ≥ 12 dB, Abfall ≥ 10 dB, Halten ≥ 0,5 s) und der Sicht auf 0,5-s-Pegelkurven. **Zwei Fenster habe ich nach dem ersten Lauf wegen Frühtest-Befunden verschoben** (`crowd-start-r1`: Einsatz sass 0,45 s nach dem Anfang; `crowd-last-lap-r2`: anderes Stück des gleichmäßigen Jubels). `crowd-last-lap-r2` ist **weiter markiert** (der Anfang ist wegen der langsamen Einblendung bewusst leise; ein Einzelimpuls des Originals steht 8,2 dB über der Umgebung): ein Grund zum genauen Hinhören, kein Urteil.

Hinweis: `crowd-last-lap-r1` brauchte +5,9 dB Gain.

### 2a. Herkunft je Quelle (Beschreibungen der Freesound-Seiten gelesen, 2026-11-23) und ein Rückzug

Die CC0-Kennzeichnung stammt von den Hochladenden. Ich habe deshalb **den Beschreibungstext jeder Quellseite gelesen** (Wortlaut je Quelle in `sources.json`, Felder `provenance_note` und `provenance_risk`):

| Schnitt | Quelle | Was die Seite sagt | Risiko |
|---|---|---|---|
| `crowd-last-lap-r2` | 397434 FoolBoyMedia | „Recorded using Tascam DR-05 inside my hooded jumper sleeve“ (eigene Aufnahme) | gering |
| `crowd-start-r2`, `crowd-finish-r3` | 829453 itmightgetloud | „Authentic live recording from FC St. Pauli’s Millerntor Stadium“, Paket „Sound Of Sankt Pauli“ | gering |
| `crowd-start-r1` | 764164 ShangusBurger | große Menge, Credits mit „SAG AFTRA VOICE OVER TALENT“; Freigabe der Sprecher nicht genannt | gering bis mittel |
| `crowd-last-lap-r1` | 398258 nyseagull | Rangers-Spiel 2010 mit Gesängen, Klatschen, **Orgel** (Hallenton als Beiwerk) | gering bis mittel |
| `crowd-finish-r1` | 645337 fxcv | Konzertmitschnitt (Lady Gaga, Düsseldorf 2022) | gering bis mittel |
| ~~`crowd-finish-r2`~~ | ~~480772 craigsmith~~ | „copies of Hollywood original optical and mag effects from the 1930s through the ’60s … I have digitized them“ | **zurückgezogen** |

**Rückzug:** `craigsmith` hat das nicht aufgenommen, sondern digitalisiertes Studio-Archivmaterial hochgeladen; seine CC0-Angabe ist deshalb nicht verlässlich. Der Schnitt `crowd-finish-r2` (den Sie mit gehört haben) ist aus Register, Hörordner und Kandidatenspeicher entfernt; ein Test stellt sicher, dass die Quelle nie wieder verwendet wird. Beim Stück `finish` bleiben zwei Schnitte (`r1`, `r3`). **Empfehlung für die Übernahme:** je Stück die Variante mit der klarsten Herkunft nehmen, wo sie Ihnen klanglich genügt: `crowd-start-r2`, `crowd-last-lap-r2`, `crowd-finish-r3`. Lizenzregister: neue Zeile **L36 (REVIEW, geringes bis mittleres Risiko)** in `14-licenses.md`; die schon eingebauten L33-Dateien habe ich mitgeprüft (nichts Auffälliges).

### 2b. Reicht die Vorschau? (gemessen, nicht gehört)

Die Vorschau-MP3 der fünf Quellen haben **169 bis 218 kbit/s**; 99,9 % der Energie liegen bei vier Quellen **unter 7 kHz** (bei `397434` unter 15 kHz). Der Verlust durch die MP3-Obergrenze (≈ 16 kHz) betrifft Publikumsmaterial also kaum. Eine zweite verlustbehaftete Stufe (Ogg Vorbis im Spiel) bleibt. **Ich halte die Vorschau für ausreichend** und brauche kein Freesound-Original (damit entfällt auch Ihre Anmeldung); das ist eine Messung, kein Hörurteil.

## 3. Was ich dazu sagen kann und was nicht

* **Gehört habe ich nichts**; ob ein Schnitt „nach Crowd“ klingt, entscheidet Ihr Ohr. Der Vorteil gegenüber Modell und Synthese ist nur, dass es **echte Mengen** sind.
* **Die Stimmkennzahl taugt nicht zur Beurteilung:** 18 echte CC0-Aufnahmen liegen bei 0,17–0,66 und überdecken die Modell-Takes (0,36–0,45) und die Synthese (0,21–0,34). (Messung: lautester 6-Sekunden-Abschnitt je Datei; gemessen, nicht gehört.) Eine frühere Aussage von mir dazu ist in `crowd-synth/README.md` zurückgenommen.
* **Lizenz (siehe §2a):** Die CC0-Adresse steht auf der Seite jeder Datei als einzige Creative-Commons-Verknüpfung (gelesen 2026-11-23). Das ist die Angabe der Hochladenden; Freesound weist selbst darauf hin, dass Nutzer **unwissentlich Fremdes** hochladen können (FAQ). Ich habe **keine** Urheberkette geprüft. Die Zeilen `L31–L33`-Art (Register in `14-licenses.md`) trage ich erst bei einer Übernahme ein; hier steht **keine** Freigabe.
* Weitere zehn Vorschauen liegen unregistriert im Kandidatenspeicher (`candidates/crowd-recorded/freesound-<id>/`); sie werden nicht benutzt und können gelöscht werden. **Nicht verwenden:** Quellen von `craigsmith` (Archivmaterial).

## 4. Zum Anhören (außerhalb des Repositorys)

`~/dev/github/game-audio-forge/output/riff-racers-s4/listening/crowd-recorded-1/`: `start_1`, `start_2`, `last_lap_1`, `last_lap_2`, `finish_1`, `finish_3` (Zuordnung zu den Schnitten: `start_1` = `crowd-start-r1` usw.; `finish_2` ist entfernt, siehe §2a). Stereo, 48 kHz, ≈ −16 LUFS.

Gefragt: **klingt eine davon nach Publikum, so wie Sie es im Spiel wollen?** Wenn ja, welche; wenn nein, was stört (zu hallig, zu dünn, zu laut, zu lang, zu viele einzelne Rufe).

## 5. Stand, offene Punkte, Rollback

* **Hörergebnis des Inhabers:** alle sieben (damals) gut (`owner_heard` im Manifest). Das Feld `listening` bleibt trotzdem `pending` und `approved` bleibt `false`: ein bestandenes Hören und die Freigabe setzt nur das Gate S4-09, nicht dieses Paket. Welcher der Schnitte je Stück genommen wird (es gibt 2 bis 3), ist noch **nicht entschieden**.
* **Offen:** Auswahl je Stück; Entscheidung Vorschau oder Original; Lizenzregister (`14-licenses.md`) bei Übernahme; Matrixzeile `GM-AMB-06` nennt noch `gaf_sa3` als Erzeuger.
* **Befehle:** `.cache/ui-qa/bin/python tools/audio_pipeline/recorded_sources.py build|verify`; Tests: `.cache/ui-qa/bin/python -m unittest tests.test_recorded_sources`.
* **Rollback:** `docs/engineering/audio-sprint-4/recorded-sources/`, `tools/audio_pipeline/recorded_sources.py`, `tests/test_recorded_sources.py` löschen, die Zeile `recorded_sources` aus dem Freeze-Muster in `00-scope-and-safety.md` entfernen; außerhalb des Repositorys `candidates/crowd-recorded/` und `listening/crowd-recorded-1/`. Kein Spiel-, Asset- oder Konfigurationsstand ist berührt.

## 6. Nachtrag: Boxenstopp- und Kontakt-Schläge aus Kenney „Impact Sounds“ (2026-11-23)

Auf Ihre Regel „erst nach freien Paketen schauen, nur wenn nichts dabei ist, selbst erzeugen“ habe ich für die fünf übrigen Stücke von S4-07 (`pit-wheel-off`, `pit-wheel-laydown`, `pit-wheel-fit`, `con-stone-impact`, `con-ice-impact`) je **drei** Varianten aus dem Kenney-Paket geschnitten. Das Paket liegt schon im Projekt (`assets/audio/source/kenney/kenney_impact-sounds.zip`, SHA-256 `029d734a…`, seit Commit `d8eea34`, 2026-10-06), **es wurde nichts heruntergeladen.**

* **Lizenz an der Quelle belegt:** die `License.txt` im Zip nennt „License: (Creative Commons Zero, CC0)“; die Paketseite kenney.nl/assets/impact-sounds nennt ebenfalls CC0 (gelesen 2026-11-23). Der Test liest die Datei im Zip bei jedem Lauf.
* **Nur ungenutzte Mitglieder:** das Spiel nutzt aus dem Paket schon `impactMetal_{light,medium,heavy}_000–002` und `impactGeneric_light_001` (Kollision, Landung). Ich nehme andere, damit nichts doppelt klingt.
* **Schnitt:** ab Dateianfang, Dauer = Dateilänge, bei den Steinen und einem Eis-Treffer auf **0,5 s gekürzt** (Budget des Kontakt-Presets) mit 120 ms Ausblendung, sonst 30 ms Ausblendung; **Gain auf −3 dBFS Spitze** (die Clips sind kürzer als 0,4 s oder knapp darüber, daher keine LUFS-Messung; `integrated_lufs` ist dort `null`). Keine Filter, kein Hall, keine Mischung mehrerer Dateien.
* **Frühtest:** kein Befund (Frühtest ist an freigegebenen Einzelschlägen des Projekts geeicht, §4 von `sfx-candidates/README.md`).

| Schnitt | Kenney-Datei | Dauer | Art | Was ich erwarte (nach Name und Messung, **nicht gehört**) |
|---|---|---:|---|---|
| `pit-wheel-off-r1` | `impactPlate_heavy_001` | 0.34 s | plain | a heavy steel plate ringing out after the hit: the wheel leaving the hub with a clunk |
| `pit-wheel-off-r2` | `impactMetal_heavy_003` | 0.20 s | plain | a short hard metal clunk |
| `pit-wheel-off-r3` | `impactPlate_medium_003` | 0.65 s | plain | a longer plate clunk with more ring |
| `pit-wheel-laydown-r1` | `impactSoft_heavy_001` | 0.56 s | plain | a dull low thud (about 180 Hz): a rubber wheel set down |
| `pit-wheel-laydown-r2` | `impactPunch_heavy_002` | 0.45 s | plain | a dull heavy thump with some body (about 330 Hz) |
| `pit-wheel-laydown-r3` | `impactPlate_heavy_004` | 0.55 s | plain | a metallic drop with a softer onset: the rim touching the ground |
| `pit-wheel-fit-r1` | `impactMetal_light_004` | 0.21 s | plain | a bright short metal click: the wheel seating on the hub |
| `pit-wheel-fit-r2` | `impactTin_medium_000` | 0.15 s | plain | a tin-like tick |
| `pit-wheel-fit-r3` | `impactMetal_medium_004` | 0.10 s | plain | a short mid metal knock |
| `con-stone-impact-r1` | `impactMining_004` | 0.49 s | trimmed | the dullest of the rock hits (about 600 Hz), trimmed to 0.5 s |
| `con-stone-impact-r2` | `impactMining_002` | 0.49 s | trimmed | a rock hit with a bit more body, trimmed to 0.5 s |
| `con-stone-impact-r3` | `impactMining_001` | 0.49 s | trimmed | the brightest rock hit, trimmed to 0.5 s |
| `con-ice-impact-r1` | `impactGlass_heavy_000` | 0.23 s | plain | a heavy glass crack, the closest thing to a block of ice in this pack |
| `con-ice-impact-r2` | `impactGlass_medium_004` | 0.49 s | trimmed | a longer glass crack, trimmed to 0.5 s |
| `con-ice-impact-r3` | `footstep_snow_001` | 0.37 s | plain | a crunch of snow: the chips of an ice wall |

**Was ich nicht sagen kann:** welche davon wie ein Rad oder eine Wand klingt. Die Zuordnung (Platte = Rad-Klonk, Soft/Punch = Reifen-Aufsetzen, Mining = Stein, Glas/Schnee = Eis) ist **meine Vermutung aus den Dateinamen und den Messwerten**. Für Eis gibt es im Paket nichts Eindeutiges; Glas und Schnee sind Näherungen. Falls nichts passt, bleibt für diese Stücke die Rückfalllösung der Presets (`metal_clank` und die vorhandenen `collision_*`).

**Zum Anhören:** `~/dev/github/game-audio-forge/output/riff-racers-s4/listening/pit-contact-1/` mit `pit_wheel_off_1…3`, `pit_wheel_laydown_1…3`, `pit_wheel_fit_1…3`, `con_stone_impact_1…3`, `con_ice_impact_1…3` (Nummer = Zahl hinter `-r` im Schnitt). Gefragt: **je Stück: passt eine, und wenn ja welche?** Ihre frühere Rückfrage zu `wheel`/`ice` aus dem Modelltest ist damit hinfällig.

**Hörergebnis des Inhabers (2026-11-23):** „ja passt alles“ für alle 15 Schläge (`owner_heard` im Manifest). `listening` bleibt `pending`, `approved` bleibt `false` (Gate S4-09). Welche Variante je Stück genommen wird, ist **nicht entschieden**; da alle passen, kann S4-09 nach Qualität und Pegel im Spiel wählen.

**A-19, Boxenlimiter (2026-11-25): vier Kandidaten, ungehört.** Zwei neue Freesound-Quellen (beide CC0 auf der Seite gelesen, Beschreibung gelesen, Herkunft je Quelle im Register): `369797` (t33kno, „subaru impreza start up-idle-launch limiter.wav“, Beschreibung „2003 Impreza sounds, including start up - idle - launch rev limiter“; wer aufgenommen hat, steht nicht da: `low-medium`) und `651534` (overmedium, „v8 engine rev.wav“, „This recording was done with binaural mics“, vom Hochladenden hochpassgefiltert: `low`). Vier Schnitte in zwei Stücken (`pit-limiter-on` r1/r2, `pit-limiter-off` r1/r2); die Fenster sind **nach Zahlen gewählt, nicht nach Gehör** (07-pitstop-audio.md §17.2). `owner_heard` ist `null`, `listening` bleibt `pending`, `approved` bleibt `false`; das Tor S4-09 nimmt nur gehörte Schnitte, und `sounds.json` kennt keinen `pit_limiter`. **Zum Anhören:** `~/dev/github/game-audio-forge/output/riff-racers-s4/listening/pit-limiter-1/` mit `pit_limiter_on_1`, `pit_limiter_on_2`, `pit_limiter_off_1`, `pit_limiter_off_2`. Gefragt: **passt eine (und welche) für „das Kart ist in der Boxengasse an die Grenze gebunden“ und für „die Grenze ist weg“, oder soll es still bleiben?** Die Quellen stehen in der Lizenzliste erst mit einer L-Nummer, wenn etwas davon ausgeliefert wird.
