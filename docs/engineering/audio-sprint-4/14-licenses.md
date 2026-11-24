# Sprint 4 (Audio) — S4-04: Lizenzmatrix (initialer Check)

Stand: 2026-11-22. Paket S4-04. **Das ist eine sorgfältige Lesart der Lizenztexte, kein Rechtsrat.** Maschinenlesbar: [`license-matrix.csv`](license-matrix.csv) (22 Zeilen, Spalten `id, kind, component, license, evidence, commercial_use, obligations, status, reason, affects, next_action`).

**Bedeutung der Stufen:**

| Stufe | Bedeutung | Folge für neue Assets |
|---|---|---|
| **CLEAR** | Lizenztext gelesen oder Kennzeichnung belegt; kommerzielle Nutzung erlaubt; keine offene Voraussetzung | darf erzeugt/übernommen werden (zusätzlich gilt das Qualitätsgate S4-09) |
| **REVIEW** | erlaubt unter einer Voraussetzung, die **nicht belegt** ist, oder Herkunft nicht abschließend geklärt | Kandidaten dürfen **außerhalb des Repositorys** entstehen; **keine Übernahme ins Spiel**, bis der Punkt geschlossen und hier nachgetragen ist |
| **BLOCKED** | keine Berechtigung nachweisbar | **keine neuen Assets**; kein Ersatz ohne ausdrückliche Freigabe |

Belegarten: **lokal** = Datei im Repository oder im GAF-Checkout gelesen; **Web (2026-11-22)** = Seite an diesem Tag abgerufen; **Dokument** = nur ein Projektdokument.

## 1. Ergebnis

**23 Quellen: 15 CLEAR · 7 REVIEW · 1 BLOCKED** (Stand 2026-11-24: **L37** neu, eine Freesound-CC0-Aufnahme für den Kerb-Klang; davor 2026-11-23 **L36**, Freesound-CC0-Aufnahmen für Publikumsschwälle).

| Stufe | IDs |
|---|---|
| **BLOCKED** | **L04** audiogen.cpp / `dasheng-audiogen` (Legacy-SFX-Runtime) |
| **REVIEW** | **L13** Stable-Audio-3-Gewichte (Registrierung) · **L21** Ausgaben dieser Kette (5 Ambience-Dateien bereits im Spiel) · **L30** OpenGameArt-Motorschleife `loop_0.wav` (Herkunftskette) · **L36** Freesound-CC0-Publikumsaufnahmen (Herkunftskette, S4-07) · **L37** Freesound-CC0-Rüttelschwelle für den Kerb-Klang (Herkunftskette, Nachtrag zu S4-16) · **L22** ältere Projektmusik (nicht im Spiel) · **L05** Dasheng-Gewichte (nicht nutzbar) |
| **CLEAR** | L01 acestep.cpp · L02 sa3.cpp · L03 ggml · L06 CUDA · L07 FFmpeg · L10–L12 ACE-Step-Gewichte, GGUFs, Qwen3-Embedding · L14 T5Gemma · L20 ACE-Step-Ausgaben · L31–L33 CC0-Samples · L34–L35 eigene Klänge |

## 2. Die wichtigen Fälle im Einzelnen

### L13 — Stable Audio 3 Small-SFX: **REVIEW**

Gewichte `stabilityai/stable-audio-3-small-sfx` (hier als GGUF von `thepatch`), Lizenz **Stability AI Community License Agreement, Last Updated July 5, 2024**. Belegt: die Modellseite (Web 2026-11-22) kennzeichnet `stable-audio-community` und verlinkt denselben Lizenztext (`stable-audio-open-1.0/LICENSE.md`); `stability.ai/community-license-agreement` trägt dieselbe Fassung; die lokale Kopie (`docs/audio-production/licenses/stable-audio-community.txt`) stimmt inhaltlich überein.

Was der Text verlangt (Zitate sinngemäß, Abschnitt in Klammern):

* **Registrierung für jede kommerzielle Nutzung** (III): „If You are using or distributing the Stability AI Materials for a Commercial Purpose, You must register with Stability AI at stability.ai/community-license.“ „Commercial Purpose“ umfasst ausdrücklich „creating, modifying, or distributing Your product or service“. Die **Registrierung gilt auch unterhalb** der Umsatzgrenze. Das GAF-Dokument (README Z. 112–115, `docs/LICENSES.md` Z. 15 und 29) verlegt sie fälschlich auf „above that“ (G-05). **Belegt ist keine Registrierung** (`GENERATED_OUTPUTS.md`: „commercial workshop registration is not verified here“).
* **Umsatzgrenze** (III): erzeugen Sie und Ihre Verbundenen zusammen **mehr als 1 000 000 USD Jahresumsatz** (aus welcher Quelle auch immer), **enden alle Rechte**; dann ist eine Enterprise-Lizenz nötig (nach Ermessen von Stability).
* **Weitergabe und Namensnennung** (IV.a): wer „the Stability AI Materials or a Derivative Work“ **oder „a product or service that uses any portion of them“** weitergibt, muss die Lizenz mitgeben, den Hinweis „This Stability AI Model is licensed under the Stability AI Community License, Copyright © Stability AI Ltd.“ in einer Notice-Datei führen und **„Powered by Stability AI“** sichtbar anzeigen. **Ob ein Spiel, das nur erzeugte Klänge ausliefert, darunter fällt, ist nicht eindeutig**: Derivative Works schließen „the output of any Model“ ausdrücklich aus (V), das Spiel liefert die Gewichte nicht aus; „uses any portion of them“ lässt Spielraum. Kostengünstige Vorsorge: Hinweis im Abspann (Entscheidung des Inhabers, Übergabe an Sprint 2).
* **Nutzungsregeln** (IV.b): die Acceptable Use Policy gilt auch für Ausgaben; Ausgaben dürfen **nicht zum Erstellen oder Verbessern eines Foundation-Modells** verwendet werden.
* **Eigentum an Ausgaben** (IV.c.iii): „You own any outputs … to the extent permitted by applicable law.“ Diese Klausel steht **nicht** in der Liste der Klauseln, die eine Kündigung überdauern (IV.f nennt nur (d), (e), (g)). Ob die Rechte an bereits erzeugten Ausgaben nach einem Erlöschen der Lizenz bestehen bleiben, ist offen (Rechtsfrage).

**Betroffen:** SFX-Erzeugung (S4-07) und die **fünf bereits im Spiel liegenden** Ambience-Dateien `assets/audio/processed/gaf/ambient_{arena,scrapyard,cathedral,forge,frostfire}.ogg` (L21). Der Text von **T5Gemma** (L14, Gemma Terms) ist unabhängig davon in Ordnung (Ausgaben sind keine Model Derivatives, „Google claims no rights in Outputs“); die Nutzungsbeschränkungen (Prohibited Use Policy) gelten für das Betreiben.

**Vorgehen (Vorschlag):** (1) Der Inhaber registriert sich **kostenlos** unter `stability.ai/community-license` und legt die Bestätigung (ohne Zugangsdaten) ab → L13 auf CLEAR; (2) Entscheidung über „Powered by Stability AI“ im Abspann; (3) beim Überschreiten von 1 Mio. USD Jahresumsatz Enterprise-Lizenz oder Ersatz der SA3-Klänge. **Solange (1) fehlt:** keine weitere SA3-Ausgabe ins Spiel; Kandidaten dürfen zur Prüfung entstehen (Abschnitt II der Lizenz erlaubt „evaluation and testing“ als Non-Commercial Purpose), bleiben aber in `game-audio-forge/output/` und werden nicht committet.

### L04 — audiogen.cpp / Dasheng: **BLOCKED**

Der Checkout `tools/audiogen.cpp` (Commit `5409d7f`) enthält **keine Lizenzdatei** (S4-04-Lauf: `license_files = NONE`; die README enthält nur einen Abschnitt „License“ mit der Behauptung Apache-2.0). Ohne Lizenzdatei gilt „alle Rechte vorbehalten“; eine README-Angabe ist keine wirksame Erteilung (GAF `docs/LICENSES.md`, geprüft 2026-11-05: `LICENSE` auf `main` und `master` 404, GitHub-API `license: null`). **Aus dieser Kette liegt nichts im Spiel** (Produktion 2026-11-08: „No legacy Dasheng“; `gaf sfx` benutzt standardmäßig `sa3`). **Keine neuen Assets**, `--backend dasheng` bleibt gesperrt, bis der Urheber eine Lizenz erteilt.

### L36 — Freesound-CC0-Aufnahmen für Publikumsschwälle (S4-07): **REVIEW (geringes bis mittleres Risiko)**

Fünf Freesound-Seiten zeigen CC0 (Web 2026-11-23). Die **Beschreibungen** habe ich gelesen und die Herkunftsangaben je Quelle in `recorded-sources/sources.json` festgehalten: `397434` (FoolBoyMedia: „Recorded using Tascam DR-05 … my hooded jumper sleeve“) und `829453` (itmightgetloud: „Authentic live recording from FC St. Pauli’s Millerntor Stadium“, Paket „Sound Of Sankt Pauli“) sind gering riskant; `764164` (ShangusBurger; genannt werden ein Sprecher/Mitwirkende mit „SAG AFTRA VOICE OVER TALENT“, eine Freigabe der Sprecher steht nicht da), `398258` (nyseagull: Hallenatmosphäre mit Orgel) und `645337` (fxcv: Konzertmitschnitt) gering bis mittel. **Eine sechste Quelle wurde zurückgezogen:** `480772` (craigsmith) ist laut Seite digitalisiertes Hollywood-Archivmaterial der 1930er bis 1960er, vom Hochladenden nicht aufgenommen; seine CC0-Kennzeichnung ist deshalb nicht verlässlich (Schnitt `crowd-finish-r2` entfernt, Dateien gelöscht). Eine Urheberkette habe ich bei **keiner** Quelle geprüft. **Stand S4-09 (2026-11-23):** die sechs verbliebenen Schnitte sind **im Spiel registriert** (`crowd_*_swell`, noch nicht ausgelöst), mit Zustimmung des Inhabers: er hat die Herkunftsangaben und das Risiko in S4-07 gesehen, die Richtung („freie Pakete zuerst“) freigegeben und „alle rein“ verlangt. Die Stufe bleibt **REVIEW** (keine Urheberkette geprüft), genau wie bei **L30**. **Rückbau je Quelle:** Schnitt aus `assets/audio/recipes.json` und `sounds.json` nehmen, `./tools/audio process`/`generate`, Szenen und Credits neu erzeugen; die sicherste Auswahl je Stück ist `crowd-start-r2`, `crowd-last-lap-r2`, `crowd-finish-r3`. **L33** (drei Freesound-Dateien, bereits im Spiel): Beschreibungen am selben Tag gelesen; `189628` „Recorded with iPodTouch 4G“ (eigene Aufnahme), `678542` „originally recorded for a basketball game“, `453462` ohne Herkunftsangabe; nichts Auffälliges, Stufe CLEAR bleibt. **Kenney** (L32) ist unverändert CLEAR (License.txt im Archiv).

### L37 — Freesound-CC0-Aufnahme für den Kerb-Klang (Nachtrag zu S4-16): **REVIEW (geringes Risiko)**

Die Seite `freesound.org/people/bsumusictech/sounds/62652/` zeigt **Creative Commons 0** (Web 2026-11-24; „You can copy, modify, distribute and perform the sound, even for commercial purposes, all without the need of asking permission to the author“). Beschreibung: „Getting off of I69. Zoom recorder for group JAA.“ (16,6 s, hochgeladen 2008-11-07, 360 Downloads): eine Autofahrt über eine Rüttelschwelle der Autobahnausfahrt, aufgenommen im Fahrzeug. Verwendet wird die HQ-Vorschau-MP3 (SHA-256 `d491a2a2…` im Register `audio-kerb-62652`); das verlustfreie Original braucht ein Freesound-Konto. **Wie bei L36 ist das CC0-Etikett keine Urheberkette**: wer die Aufnahme gemacht hat („group JAA“), steht nicht da; der Hochladende nennt sie als seine. Deshalb **REVIEW**, geringes Risiko (kein fremdes Werk erkennbar, ein Geräusch, kein Sprecher, keine Musik). Dazu kommt ein Korn aus Kenney „Impact Sounds“ (L32, CLEAR). Zwei weitere CC0-Treffer der Suche (`176215`, `104634`) sind **nicht verwendet** (klangliche Gründe: `kerb-candidates.json`). Credits: `game/content/credits.json` nennt den Urheber (die Credits-Prüfung verlangt jeden registrierten Urheber).

### L30 — OpenGameArt „racing car engine sound loops“: **REVIEW (geringes Risiko)**

Die Seite weist **CC0** aus (Web 2026-11-22). Im Seitentext steht aber, die Schleifen seien aus einem **Public-Domain-Stück von pdsounds.org** geschnitten; ein Kommentar von 2011 hat die Lizenzverträglichkeit infrage gestellt, der Urheber wollte prüfen oder neu erzeugen — das Ergebnis ist auf der Seite nicht festgehalten. Das ist die **Herkunftsfrage einer CC0-Schleife**, kein Verbot. Betroffen: die Motorklänge `engine_low`, `engine_high`, `engine_opponent` (Kern des Fahrklangs). Entscheidung des Inhabers: Restrisiko annehmen oder die Motoren in S4-07/12 neu erzeugen (SA3 erst nach L13).

### L20 — ACE-Step-Musik: **CLEAR (Lizenzlage)**

Runtime MIT, Gewichte MIT (Web 2026-11-22: `ACE-Step/Ace-Step1.5`, `Serveurperso/ACE-Step-1.5-GGUF` „License: mit“; Modellkarte: „You can strictly use the generated music for commercial purposes“); Textencoder Qwen3-Embedding: Apache-2.0. **Trennen Sie das vom Qualitätsgate:** alle Takes sind vorläufig und ohne Hörfreigabe (`LISTENING.md`). Die urheberrechtliche Bewertung KI-erzeugter Musik ist nicht Teil dieser Prüfung.

### L22 — ältere Projektmusik: **REVIEW, nicht im Spiel**

Erklärung des Inhabers vom 2026-10-04 („ORIGINAL PROJECT MUSIC“, Erstellung mit AceMusic); die Nutzungsbedingungen des Dienstes liegen im Repository nicht vor, die Master fehlen auf dem Datenträger (S4-02 F-008…F-014), die Dateien nennen den Dienst teils „mureka“, teils „AceMusic“. Kein Cue verweist auf die sieben Altdateien. Nur klären, falls sie wieder benutzt werden sollen.

## 3. Regeln für die nächsten Pakete

| Paket | Folge aus der Matrix |
|---|---|
| S4-06 (GAF-Presets, Jobqueue) | Jobs tragen das Lizenzkennzeichen der Quelle (`CLEAR`/`REVIEW`); Jobs der Kette L13 (`sa3`) werden als `REVIEW` markiert; der Weg `dasheng` wird **gesperrt**; vor jedem GPU-Job freien VRAM prüfen (G-01) |
| S4-07 (SFX) | Kandidaten ja, aber **nur außerhalb des Repositorys**; Übernahme erst nach Abschluss von L13 |
| S4-08 (Musik) | lizenzrechtlich frei (L20); Hörfreigabe bleibt Pflicht |
| S4-09 (Gate) | Ein Asset ist nur freigegeben, wenn Quelle **CLEAR**, Produktionsmetadaten vollständig (Quelle, Modellversion/-hash, Prompt, Seed, Rohhash, Verarbeitung) und Hörfreigabe vorhanden sind |
| S4-40 (Abnahme) | prüft, dass kein REVIEW/BLOCKED-Asset im Spiel liegt oder jedes eine ausdrückliche Entscheidung des Inhabers trägt (heute: L21, L30) |

## 4. Die vier Entscheidungen des Inhabers (Stand nach Ihrer Anweisung „mach das“, 2026-11-22)

| ID | Gegenstand | Stand | Was noch fehlt |
|---|---|---|---|
| **A-09** | GAF-Dokumentation korrigieren | **ERLEDIGT, lokal.** Im GAF-Repository Commit `96e6425` („docs: Stable Audio 3 weights need registration for any commercial use; add Gemma Terms and Qwen3-Embedding“): `README.md` (Tabelle und Abschnitt Licensing) und `docs/LICENSES.md` (Zeile SA3, neue Zeilen T5Gemma und Qwen3-Embedding, Abschnitt „Default SFX chain“). Nur diese beiden Dateien gestaged; `riff-racers-music/` blieb ungetrackt. **Nicht gepusht** (`main` ist 1 Commit vor `origin/main`) | Push nach Ihrer Entscheidung |
| **A-10** | Stability-AI-Registrierung | **Nur Sie können sie ausführen** (§6): das Formular verlangt Ihre persönlichen Angaben, und „Submit“ nimmt die Lizenz für Sie verbindlich an und willigt in die Verarbeitung Ihrer Daten ein. Ich habe die Seite nur gelesen und die Felder samt Antwortvorschlag aufgelistet | Sie registrieren sich; Sie nennen mir **nur das Datum** der Bestätigung; ich trage L13/L21 auf CLEAR nach |
| **A-11** | „Powered by Stability AI“ im Abspann | **ANGEWENDET (2026-11-22, auf Ihre Anweisung):** `game/content/credits.json`, Abschnitt „MUSIC & AUDIO“: dritter Chip **„Powered by Stability AI“** (hervorgehoben wie die beiden anderen) und die Notiz „Atmosphere beds generated with Stable Audio 3 (Stability AI). External sound effects credited under Third-party & Licenses.“ — damit nennt der Abspann auch Stable Audio 3 als Quelle der Ambience-Dateien. Erzeugt: `game/content/credits.lua` (Generator `tools/asset_import/generate.py`); `THIRD_PARTY_NOTICES.txt` unverändert | Sichtprüfung im Spiel (Credits, Abschnitt Music & Audio) bei Gelegenheit |
| **A-12** | Motorschleife `loop_0.wav` (L30) | **Empfehlung: annehmen** (Begründung in §8). Keine Änderung am Spiel; ohne Ihr Einspruch bleibt der Zustand | Ihre Bestätigung oder Ihr Einspruch |

## 5. Was geprüft wurde und was nicht

* **Geprüft (Web 2026-11-22):** Hugging-Face-Seiten von `stable-audio-3-small-sfx`, `Ace-Step1.5`, `ACE-Step-1.5-GGUF`, `t5gemma-b-b-ul2-GGUF`, `Qwen3-Embedding-0.6B`; Lizenztext von `stable-audio-open-1.0` und die Community-License-Seite; OpenGameArt (2 Seiten) und Freesound (3 Seiten); GitHub-Seite `acestep.cpp`. **Lokal:** LICENSE-Dateien von `acestep.cpp`, `sa3.cpp`, drei `ggml`-Kopien, Kenney-`License.txt` (beide ZIP, Hash = Register), Gemma-Bedingungen und Modellkarten in `docs/audio-production/licenses/`.
* **Nicht geprüft:** Kenney-Website; die Datei `LICENSE_GEMMA.md` der SA3-Modellseite (nur mit Anmeldung lesbar); `sa3.cpp/docs/DISTRIBUTION.md` (nicht abrufbar); Nutzungsbedingungen von AceMusic; Dasheng-Gewichte auf Hugging Face; die Hashes der Hugging-Face-Dateien gegen die lokalen Dateien; Marken-/Titelrechte; rechtliche Wirkung der Lizenzen in Ihrem Land.

## 6. A-10: Registrierung bei Stability AI (Anleitung für Sie)

Seite: `https://stability.ai/community-license` (gelesen am 2026-11-22; ich habe **nichts abgeschickt**). Beobachtete Felder des Formulars (die Liste ist möglicherweise nicht vollständig, Namensfelder lagen im abgerufenen Ausschnitt nicht vor):

| Feld | Hinweis / Vorschlag |
|---|---|
| Land (Auswahl) | Ihr Wohn- bzw. Firmenland |
| Company legal name* | bei Einzelentwicklung Ihr Name oder die Bezeichnung Ihres Einzelunternehmens, **wie es rechtlich zutrifft** |
| Number of employees* | 1–10 |
| What type of usage are you expecting?* | Vorschlag: **Customer-facing** (ein Spiel, das an Spieler ausgeliefert wird) |
| Are you a creator, developer or organisation with less than $1M in annual revenue?* | nach Ihren tatsächlichen Zahlen (Umsatz **einschließlich Verbundener** unter 1 Mio. USD pro Jahr) |
| Checkbox „I agree to receive marketing communications“ | freiwillig, **nicht** anhaken |
| **Submit** | „By clicking Submit, you accept the Community License Agreement and consent to Stability AI storing and processing your personal information“ — das ist die **verbindliche Annahme** der Lizenz (Fassung July 5, 2024) |

Danach: Bestätigung (Seite, E-Mail) **außerhalb des Repositorys** aufbewahren; in `docs/` gehört nur das **Datum**. Sagen Sie mir das Datum, dann setze ich in `license-matrix.csv` L13 und L21 auf `CLEAR (registriert am <Datum>)` und öffne die SA3-Kette für S4-07. Bis dahin gelten die Regeln aus §3 (Kandidaten ja, Übernahme nein). **Grenzen nach der Registrierung bleiben:** Umsatz über 1 Mio. USD beendet die Lizenz; Acceptable Use Policy und Verbot, Ausgaben zum Training eines Foundation-Modells zu verwenden, gelten weiter.

## 7. A-11: Änderung am Abspann (angewendet am 2026-11-22)

Datei `game/content/credits.json`, Abschnitt `id: "music"`, Feld `note` (Zeile 50). Heute: `"Atmosphere production powered by Stability AI. External sound effects credited under Third-party & Licenses."`

Umgesetzt (anders als zunächst vorgeschlagen, weil die Chips die auffälligere Stelle sind): `items` bekommt als dritten Eintrag **`"Powered by Stability AI"`** (die Lizenzformel in ihrer Schreibweise), und `note` lautet jetzt `"Atmosphere beds generated with Stable Audio 3 (Stability AI). External sound effects credited under Third-party & Licenses."`.

Vorgehen: `credits.json` ändern, `credits.lua` und `THIRD_PARTY_NOTICES.txt` über den vorhandenen Generator neu erzeugen (`tools/asset_import/shell_assets.py` / `./tools/assets data`), `tests/test_credits_parse.py` und die Credits-Probe laufen lassen (das Layout ist auf Textlänge geprüft). Zusätzlich fällt dort auf: **der Abspann nennt ACE-Step und das Game Audio Forge für die Musik, aber nicht Stable Audio 3 als Quelle der Ambience-Dateien** — das gehört mit zur selben Änderung (S4-35, Übergabe an Sprint 2).

## 8. A-12: Motorschleife `loop_0.wav` — was ist besser?

**Empfehlung: annehmen, nicht aus Lizenzgründen neu erzeugen.**

1. **Die Lizenzlage ist belegt, nur ihre Vorgeschichte nicht.** Die Seite weist CC0 aus (Abruf 2026-11-22). Offen ist allein die Aussage des Urhebers, die Schleife sei aus einem Public-Domain-Stück von pdsounds.org geschnitten. Die Datei ist zudem stark bearbeitet (Rezept in `assets/audio/recipes.json`: Mono, Resampling, Ausschnitt, Bandpass, Sättigung, Tonhöhe/Schichtung, Überblendung zu einer eigenen Schleife), `engine_low` und `engine_high` mischen `loop_0.wav` mit einer CC0-Freesound-Aufnahme (Karting, qubodup), `engine_opponent` besteht nur aus `loop_0.wav`. Ein Anspruch gegen so ein Schnipsel ist unwahrscheinlich; das Restrisiko ist gering, aber nicht null.
2. **Ein Ersatz ist weder frei von Aufwand noch von Risiko.** SA3 liefert erst nach Ihrer Registrierung (A-10) übernehmbare Klänge, ACE-Step erzeugt Musik, keine sauberen Motorschleifen. Die Motoren sind der Kern des Fahrklangs und hängen an `engine.lua` (Mischung `low`/`high`, Tonhöhe `0,92…1,58`, Gegnerlautstärke): ein neuer Klang braucht neue Abstimmung und einen Hörtest.
3. **S4-12 ist der richtige Ort.** Dort wird das Motormodell (Interpolation, Lastwechsel, optional Kart-Timbre) ohnehin angefasst. Entsteht dort eine **klanglich** klar bessere Schleife, ersetzen wir sie dann; die Lizenz wäre ein Nebengewinn.
4. **Wann ich zum Ersetzen raten würde:** wenn ein Veröffentlichungsweg (Plattform, Publisher) ein lückenloses Herkunftsprotokoll aller Klänge verlangt. Dann lieber früh neu erzeugen (nach A-10).

## 4. S4-09: was im Spiel ist und warum (Stand 2026-11-23)

Das Gate (`tools/audio_pipeline/asset_gate.py`, `approved-assets.csv`) lässt nur Dateien in die Laufzeit, die **beides** haben: technische Prüfung mit echten Decodern **und** die Hörfreigabe des Inhabers (`listening-approvals.json`, Wortlaut mit Datum). Lizenzlage der 28 freigegebenen Laufzeit-Dateien:

| Gruppe | Anzahl | Quelle | Lizenzzeile | Stufe |
|---|---:|---|---|---|
| Boxenstopp- und Wandkontakt-Schläge | 15 | Kenney „Impact Sounds“ (Zip des Projekts, `License.txt`: CC0) | **L32** | **CLEAR** |
| Publikumsschwälle | 6 | Freesound-CC0-Aufnahmen (Vorschau-MP3, 5 Quellen) | **L36** | **REVIEW**, mit Zustimmung des Inhabers im Spiel (siehe L36) |
| Final-Lap-Stücke und Stinger | 7 | ACE-Step 1.5 über GAF, eigene Ausgaben (`LicenseRef-Project-Generated`) | **L20** | **CLEAR** (die urheberrechtliche Bewertung KI-erzeugter Musik ist nicht geklärtes Recht, siehe L20) |

**Stable Audio 3 (L13) ist hier nicht beteiligt:** keiner der freigegebenen Klänge stammt aus dieser Kette; A-10 wird für diese Dateien nicht gebraucht. Credits: der Eintrag „Crowd recordings“ in `game/content/credits.json` nennt die fünf neuen Freesound-Urheber (die Credits-Prüfung verlangt jedes externe Pack); die Kenney-Zeile nennt jetzt auch Boxenstopp und Wände.
