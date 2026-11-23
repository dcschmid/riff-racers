# Sprint 4 (Audio) — S4-06: GAF-Presets, deterministische Jobliste, serielle Queue

Stand: 2026-11-22, Branch `feat/sprint4-audio-forge`. Dieses Paket **ändert weder das GAF-Repository noch dessen Konfiguration noch eine Datei des Spiels**; es fügt Presetdaten, ein Werkzeug (`tools/audio_pipeline/gaf_jobs.py`), einen Test und diese Dokumentation hinzu. **Es ist kein zweiter Generator:** das Werkzeug ruft ausschließlich `scripts/gaf music|sfx … --seed N` auf.

Kennzeichnung: **VERIFIED** = in diesem Paket am Quelltext oder in einem Lauf belegt; `NOT MEASURED` / `NOT TESTED` nach den gemeinsamen Regeln.

| Datei (in `docs/engineering/audio-sprint-4/`) | Inhalt |
|---|---|
| `gaf-presets/*.json` | **6 Riff-Racers-Presets** (4 SFX, 2 Musik), je mit Einsatzfall, Prompt-Schablone, Lizenzstufe, VRAM-Bedarf |
| `gaf-jobs.example.json` | die maschinenlesbare Beispiel-Jobliste: **2 Werkzeugtest-Jobs** (kein Kandidat) |
| `gaf-jobs.example.md` | dieses Dokument |
| `tools/audio_pipeline/gaf_jobs.py`, `tests/test_gaf_jobs.py` | Planer (Dry-Run) und serieller Läufer, 15 Testfälle |

## 1. Was `gaf` wirklich kann (VERIFIED: `gaf help`, `scripts/gaf` ganz gelesen, `gaf-quality.py`)

| Funktion | Stand | Folge für dieses Paket |
|---|---|---|
| Befehle | `music`, `sfx`, `ui`, `status`, `help` | nur `music` und `sfx` werden benutzt |
| **Dry-Run** | **nicht vorhanden** | das Werkzeug löst Jobs selbst zu Kommandozeilen auf und druckt sie (`plan`) |
| **Presets** | `gaf` liest **keine** Presets: die 4 Dateien in `GAF/presets/` (Felder `name`, `type`, `prompt`, `duration`, `notes`) werden von **keinem Skript** gelesen, nur die README nennt sie (G-08: `metal-racing-track` nennt „Turbo“, die Konfiguration erzeugt mit SFT) | Riff-Racers-Presets liegen **in diesem Repository**; `GAF/presets/` bleibt unberührt |
| **Seed** | `--seed N` bei `music` und `sfx`; ohne Angabe **zeitbasiert** (`date +%s%N`) | das Werkzeug übergibt **immer** einen Seed |
| Kommandozeilen-Parameter | `music`: `--bpm --duration --seed --steps` (+ Cover/Repaint/Ref); `sfx`: `--backend --duration --steps --cfg --seed` | Presets dürfen **nur** diese Parameter setzen |
| Nur über die **globale** Konfiguration | `music.keyscale/timesignature/lm_temperature/lm_cfg_scale/lm_top_p/lm_top_k/use_cot_caption/solver/peak_clip/vae_chunk`, `sfx.encoding`, `ffmpeg.*`, `output_root` | **nicht** von einem Job änderbar (keine globale Setupänderung); der Läufer **liest** sie und schreibt sie je Job in die Metadaten (`gaf_config`, `gaf_config_sha256`) |
| Ausgabeordner | nur `config output_root` (Standard `GAF/output/{music,sfx}`), **kein** Kommandozeilenargument | der Läufer **kopiert** das neue Ergebnis in den Kandidatenspeicher (§3); `gaf` behält sein Original |
| Warteschlange | `gpu_busy`: wartet, solange ein **eigener** Generator läuft (`pgrep`); **nicht** auf fremde GPU-Nutzer (G-01) und **nicht** atomar: zwei gleichzeitig startende Aufrufe sehen beide „frei“ | eigene Sperre (§4) plus Prüfung des freien VRAM vor **jedem** Job |
| Qualität | `scripts/gaf-quality.py FILE`: Dauer, Rate, BPM mit Konfidenz, RMS, Peak, Stereo-Korrelation, Höhenanteil | wird je Job aufgerufen und gespeichert; **Lautheit, True Peak und Stille** misst zusätzlich `gaf_smoke.measure_wav` (ffmpeg `ebur128`, schon in S4-04) |
| Export | WAV; `ffmpeg.target_format/target_rate` **global**: SFX kommt von `sa3` mit 44,1 kHz und wird von `gaf` auf **48 kHz** gewandelt (gemessen: `48000 Hz`, `pcm_s16le`, stereo) | Ogg/Mono/Trimmen gehört zu S4-09, nicht hierher |
| `--negative-prompt` | der Generator `sa3-generate` hat ihn, `gaf` reicht ihn **nicht** durch | Verbote („kein Gesang, keine Sprache“) stehen im Prompt-Text; eine GAF-Änderung wäre nötig, ist **nicht belegt** und unterbleibt |

## 2. Presets und Jobliste

### 2.1 Welche Presets es gibt — und welche nicht

Presets entstehen **nur**, wo die Lückenmatrix (S4-05) einen Kandidaten plant. Für Motor, UI und Wetter gibt es **kein** Preset, weil dort kein Kandidat geplant ist (Zeilen `COVERED`/`DEFERRED`; „Kein Kandidat ohne Einsatzfall“).

| Preset | Art | Matrixzeilen | Einsatzfall | Lizenzstufe (aus `license-matrix.csv`) | `min_free_mib` |
|---|---|---|---|---|---:|
| `sfx-pit` | SFX | `GM-PIT-03`, `-05`, `-06` | Radwechsel im Servicefenster, optional Halt im Boxenplatz | REVIEW (L13) | 2000 |
| `sfx-contact` | SFX | `GM-CON-04` | Wandaufprall Stein und Eis | REVIEW (L13) | 2000 |
| `sfx-crowd` | SFX | `GM-AMB-06` | Jubel-Schwall der Tribünen, ohne Sprache | REVIEW (L13) | 2000 |
| `sfx-tyre` | SFX, Schleife | `GM-DRF-08` | Rollen auf den Frostzonen (nur bedingt) | REVIEW (L13) | 2000 |
| `music-stinger` | Musik | `GM-MUS-02` | Stinger Sieg / Rekord / Freischaltung | CLEAR (L20) | 4600 |
| `music-final-lap` | Musik, Schleife | `GM-MUS-03` | Final-Lap-Variante je Strecke | CLEAR (L20) | 4600 |

### 2.2 Aufbau eines Presets (`gaf-presets/<name>.json`)

`preset`, `version`, `kind` (`sfx`|`music`), `generator` (**nur** `gaf_sa3` für SFX und `gaf_acestep` für Musik), `pack`, `gap_rows` (die Matrixzeilen, für die es gedacht ist), `use_case`, `playback` (`one_shot`|`loop`), `gaf` (nur Kommandozeilenparameter; bei SFX `backend` muss `sa3` sein), `prompt.template` (mit `{subject}`), `delivery` (Zielhinweise für S4-09), `vram` (`min_free_mib` mit Begründung), `license` (`stage`, `ref` → Zeile der Lizenzmatrix), `notes`. Die **Stufe** (CLEAR/REVIEW/BLOCKED) wird **zur Laufzeit aus `license-matrix.csv`** gelesen: wird L13 nach der Registrierung CLEAR, ziehen alle SA3-Jobs mit.

Prompt-Schablonen folgen GAF `docs/PROMPTING.md` (Absätze statt Schlagworte, Verbote im Text). Tempo und Tonart sind bei Musik **nicht steuerbar** (`--bpm` wird vom DiT nicht ausgeführt, PROMPTING.md); gemessen wird mit `gaf-quality.py`.

### 2.3 Aufbau der Jobliste (`gaf-jobs.*.json`, Schema `rr-gaf-jobs/1`)

```json
{"schema": "rr-gaf-jobs/1", "jobs": [
  {"id": "pit-wheel-off", "preset": "sfx-pit", "gap_id": "GM-PIT-05",
   "subject": "a wheel pulled off a hub and set down on the asphalt", "variants": 2}
]}
```

* `id`: `[a-z0-9][a-z0-9_-]{2,60}`; bei `variants` N entstehen `<id>-v1 … -vN`.
* **Seed:** fehlt `seed`, gilt `SHA-256(id)[:8] mod 2 000 000 000`; Variante *i* bekommt `Seed + i`. Dieselbe Liste ergibt **immer** dieselben Seeds, Befehle und denselben **Planhash** (`plan_sha256`, über alle aufgelösten Jobs samt Preset-Hash; ohne Uhr, Pfad oder Umgebung).
* `purpose`: `candidate` (Standard) oder `tooling_test`.
* **Kandidat** braucht `gap_id` einer Zeile von `audio-gap-matrix.csv` mit `candidate = yes|conditional`, **gleicher Quelle** wie das Preset, Zeile in `preset.gap_rows`, `variants` ≤ geplante Varianten; bei `conditional` zusätzlich `condition_met` (Begründung, warum der Bestand nicht trägt). Damit ist „kein Kandidat ohne Einsatzfall“ **technisch erzwungen**.
* `tooling_test`: kein `gap_id`, Ausgabe nur unter `_test/`, im Sidecar `adoptable: false`.
* `duration`, `steps`, `cfg`, `bpm` dürfen je Job überschrieben werden, **sofern** `gaf` sie auf der Kommandozeile kennt; Musik 10 bis 600 s.

Der Befehl eines Jobs ist **genau** der, den man von Hand tippen würde, z. B.:

```
scripts/gaf sfx "a wheel pulled off a hub …, close single sound event, dry, no reverb tail, no music, no speech, no voices" \
    --backend sa3 --duration 2 --steps 8 --cfg 5 --seed 1206361595
```

## 3. Ablage: Kandidaten gegen Freigegebenes

Wurzel (außerhalb des Spiel-Repositorys, vom GAF-Repository ignoriert): `GAF/output/riff-racers-s4/` oder `--root` / `$RR_GAF_ROOT`. Dort liegen auch die Altlieferungen `output/riff-racers-v2/` (Rohdaten und Master von 2026-11-08).

```
<root>/candidates/<pack>/<job-id>/   <job-id>.wav, <job-id>.gaf.meta.json (Original-Sidecar von gaf), <job-id>.job.json (unser Sidecar)
<root>/_test/<job-id>/               dasselbe für Werkzeugtests; nie übernehmbar
<root>/failed/<job-id>.job.json      Diagnose gescheiterter Jobs, nie in den Kandidatenordnern
<root>/queue.log.jsonl               eine Zeile je Job: Zeit, Status, Wandzeit, VRAM
<root>/approved/                     wird von NICHTS in diesem Paket beschrieben: Besitzer ist das Qualitätsgate S4-09
GAF/output/.rr-queue.lock            die Sperre (§4), neben dem eigenen Ausgabeordner von gaf
```

`gaf` behält seine Originale in `GAF/output/{music,sfx}/`; der Läufer **kopiert** (kein Verschieben) und prüft, dass die Kopie denselben SHA-256 hat. Ins Spiel-Repository (`assets/audio/…`) gelangt **nichts** aus diesem Paket; das ist Aufgabe von S4-09 nach technischer **und** Hörfreigabe **und** Lizenz.

### 3.1 Metadaten je Job (`<job-id>.job.json`, Schema `rr-gaf-job/1`)

Angelehnt an die Felder der Produktion vom 2026-11-08 (`docs/audio-production/{environment,takes}.json`):

| Block | Inhalt |
|---|---|
| `job` | aufgelöster Job: `id, purpose, gap_id, pack, preset, preset_version, preset_sha256, kind, generator, subject, prompt, seed, duration_s, gaf_argv, license_ref, license_stage, min_free_mib, playback, out_rel` |
| `environment` | `gaf_commit`, `gaf_config_sha256`, `gaf_wrapper_sha256`, `gaf_config` (alle `music`, `sfx`, `ffmpeg`-Werte), je Generator `commit` und `model_bytes` (Name → Größe; die SHA-256 der Modelle stehen in `gaf-preflight.json`), `output_root` |
| `gpu` | `vram_free_before_mib`, `vram_used_before_mib`, `vram_used_peak_mib`, `vram_added_mib`, `utilization_peak_pct`, `temperature_peak_c`, `samples` (nvidia-smi alle 0,5 s, mit Zeitlimit) |
| `result` | `status` (`DONE`/`FAILED`/`BLOCKED`/`SKIPPED`), `gaf_exit`, `wall_seconds`, `wav`, `gaf_original`, `requested_duration_s`, `measured` (Codec, Rate, Kanäle, **tatsächliche** Dauer, Lautheit, True Peak, SHA-256, `silent`), `quality` (`gaf-quality.py`) |
| `review` | `technical: pending`, `listening: pending`, `license: CLEAR|REVIEW`, `approved: false`, `adoptable: true|false` — **jede Freigabe trägt später S4-09** |
| `log_tail` | die letzten Zeilen der gaf-Ausgabe (ohne Home-Pfad) |

## 4. Serielle GPU-Vergabe (8-GB-RTX-5070)

Ein `run` nimmt **eine Sperre** (`flock`) für die ganze Liste, unabhängig vom Kandidatenordner. Vor **jedem** Job:

1. freier VRAM ≥ `min_free_mib` des Presets (`nvidia-smi` mit hartem Zeitlimit; ohne Antwort → blockiert), und
2. **kein** GAF-Generator läuft (`ace-lm`, `ace-synth`, `sa3-generate`, `dasheng-audiogen`).

Sonst Status `BLOCKED`, Abbruch mit Exit 2, **kein** `gaf`-Aufruf. Fremde GPU-Nutzer (heute `sd-server` mit 284 MiB) werden nicht gezählt, sondern über den **freien VRAM** erfasst (G-01). Nach dem Lauf: genau **eine** neue WAV muss entstanden sein, ihr `gaf`-Sidecar muss Prompt **und** Seed des Jobs tragen (Zuordnung), sie darf nicht still sein; sonst `FAILED`, Diagnose unter `failed/`, Abbruch (`--keep-going` macht weiter). Fertige Jobs werden beim erneuten Start **übersprungen** (`SKIPPED`), die Liste ist also wiederaufnehmbar. Eine zweite Sitzung wartet `--wait-seconds` (Standard 600) und meldet dann `BLOCKED` mit Halter und Zeit (Exit 3).

## 5. Der Testjob und seine Ergebnisse (alle Zahlen gemessen)

Umgebung: Fedora 44, RTX 5070 Laptop (8151 MiB, davon 347 MiB belegt: `kwin_wayland` 7 MiB, `sd-server` 284 MiB), GAF `96e6425`, `acestep.cpp` `de858d8e`, `sa3.cpp` `42593625`, GAF-Konfiguration unverändert (`gaf_config_sha256` `81c72deb…`). Beide Jobs stehen in `gaf-jobs.example.json`.

### 5.1 Trockenlauf (kein GPU, nichts geschrieben)

`python3 -I tools/audio_pipeline/gaf_jobs.py plan` → 2 Jobs, `plan_sha256 f9e4ba03…` (S4-06; seit S4-08 `e4d94180…`, weil die Anmerkung im Preset `music-stinger` zum BPM berichtigt wurde: das Preset ist Teil des Plans), **identisch** in mehreren Läufen und in einem Unit-Test (gleiche Eingabe → gleicher Hash; geänderter Prompt oder Preset → anderer Hash).

Ein realistischer Kandidaten-Plan (nur geplant, **nicht** ausgeführt; das ist die Arbeit von S4-07): zwei Jobs `pit-wheel-off`, `pit-wheel-fit` mit je zwei Varianten ergeben vier Befehle mit den Seeds `1206361595/6` und `1443390581/2`. Ein Job für `GM-ENG-01` (Motor, abgedeckt) oder mit 3 statt der geplanten 2 Varianten wird **abgelehnt** (`row GM-ENG-01 plans no candidate`, `3 variants exceed the 2 planned in row GM-PIT-05`).

### 5.2 Echte Läufe über die Queue

| Messung | SFX `tooling-test-sfx-v1` (2 s, SA3) | Musik `tooling-test-music-v1` (10 s, ACE-Step) |
|---|---|---|
| Wandzeit | 2,6 bis 3,5 s | 7,5 bis 8,2 s |
| VRAM zusätzlich / belegt am Peak | **+727 MiB** / 1074 MiB | **+2705 MiB** / 3052 MiB (S4-04: +2703) |
| GPU-Auslastung am Peak | 29 bis 73 % | 98 % |
| gelieferte Datei | **2,0 s**, 48 kHz stereo, 16 bit | **9,2 bis 9,84 s**, 48 kHz stereo, 16 bit |
| Rohpegel | −13,1 LUFS, True Peak −0,0 dBTP | −9,1 bis −12,1 LUFS, True Peak 0,0 bis +0,1 dBTP |
| Wiederholung mit gleichem Seed (3 Läufe, 3 Ordner) | **bitidentisch** (`c71b0f2d39c3…` dreimal) | **nicht identisch** (`4d7a356b…`, `09815e7d…`, `4dcd3999…`); Dauer 9,6 / 9,2 / 9,84 s; Lautheit −9,4 / −9,1 / −12,1 LUFS |

**Queue-Verhalten (Zeitlinie eines Beobachtungslaufs, `HH:MM:SS`):** 22:20:50 Läufer A (SFX) hält die Sperre; 22:20:50 Läufer B startet mit `--wait-seconds 0` und wird **sofort** abgewiesen (`BLOCKED: another Riff-Racers GAF run holds the queue (pid … since …)`, Exit 3); 22:20:50 Läufer C (Musik, **anderer** Kandidatenordner, `--wait-seconds 300`) wartet; 22:20:55 A fertig; C erst danach, fertig 22:21:06; ein erneuter Start von A wird als `SKIPPED` übersprungen. Der `gaf`-Aufruf von C begann frühestens bei 22:21:06 − 8,2 s Wandzeit ≈ 22:20:58, also **nach** dem Ende von A (22:20:55); die Prozessliste wurde dabei nicht mitgeschrieben (`NOT MEASURED`: gleichzeitige Generatoren sind aus den Zeiten ausgeschlossen, nicht direkt beobachtet). Der Test belegt die Sperre des Läufers; das `gaf`-eigene Warten auf einen Generator wurde **nicht** getrennt beobachtet (es greift dahinter).

## 6. Was daraus für die nächsten Pakete folgt

* **Reproduzierbarkeit hat zwei Klassen.** SFX (SA3): aus Prompt, Seed, GAF-Stand und Konfiguration **neu erzeugbar**. Musik (ACE-Step): **nicht** neu erzeugbar (der LM-Lauf ist zufällig, `gaf help` sagt es, hier mit 3 verschiedenen Hashes belegt). Ein gewählter Musik-Kandidat muss daher als **Datei archiviert** werden (WAV + SHA-256), nicht als Rezept (S4-08/S4-09; `prepared.json` tut das schon).
* **Musiklänge sind nicht zusagbar:** 10 s angefordert ergaben 9,2 bis 9,84 s; Stinger sind **zugeschnittene Ausschnitte** (S4-09), sehr kurze native Ausgaben bleiben `NOT TESTED`.
* **Rohpegel ist heiß:** SFX −13 LUFS bei −0,0 dBTP, Musik bis +0,1 dBTP: Normalisierung und Peak-Begrenzung sind Pflicht vor jeder Übernahme (S4-09; die Spielbestände liegen bei −38 bis −17 LUFS und höchstens −3,7 dBTP, `01-audio-audit.md`).
* **BPM-Messung** auf 10-s-Stücken ist unbrauchbar (223, Konfidenz 1,5 bis 1,6); Tempo-Entscheidungen für Final-Lap-Varianten brauchen die langen Stücke (S4-08).
* **VRAM:** Musik braucht heute +2,7 GiB bei 10 s; ob 60 bis 200 s mehr braucht, ist `NOT MEASURED` und wird beim ersten echten Lauf **automatisch** im Sidecar festgehalten (`gpu.vram_added_mib`). Die Schwelle 4600 MiB ist GAFs eigene Zahl; SFX-Schwelle 2000 MiB (Faktor 2,7 über dem Messwert) gilt, bis längere SFX gemessen sind.

## 7. Grenzen und Risiken

0. **Korrektur nach dem Hörergebnis zu S4-07 (2026-11-22):** die vier SFX-Presets tragen `gaf.cfg = 5.0`. Das ist der Wert aus `config/gaf.json`, **nicht** der Modellstandard (`cfg_scale = 1.0`, Few-Step-Modell); ich habe ihn in S4-06 ohne Gegenprüfung übernommen. Der Inhaber hat alle damit erzeugten Kandidaten als „Robot-Filter“-Klang verworfen (`sfx-candidates/README.md` §0). **Die SFX-Presets gelten bis zum Ergebnis des A/B-Tests als ungeprüft;** die Reproduzierbarkeits-Aussagen dieses Dokuments (SFX bitgleich) bleiben davon unberührt, die Klangqualität nicht. Ebenso gehören die Verneinungen in den Prompt-Schablonen („no speech, no voices …“) zu den Verdachtsmomenten.

1. **Globale Konfiguration:** Jobs können `lm_temperature`, `solver`, `ffmpeg.target_rate` usw. nicht ändern. Das ist gewollt (keine globale Setupänderung), heißt aber: ändert jemand `config/gaf.json`, ändern sich die Ergebnisse; der Läufer **schreibt** deshalb den Konfigurations-Hash in jeden Sidecar (Abgleich nach der Tat, kein Schutz davor).
2. **Fremde `gaf`-Aufrufe** während eines Laufs (von Hand) werden über Prompt+Seed-Abgleich erkannt (`FAILED`), nicht verhindert.
3. **Sperre nur zwischen Läufern dieses Werkzeugs:** ein Handaufruf von `gaf` oder ein anderer GPU-Dienst nimmt sie nicht. Davor schützt nur die VRAM-Prüfung.
4. **SA3-Jobs sind `REVIEW`:** sie erzeugen Kandidaten **außerhalb** des Repositorys; Übernahme erst nach A-10 (Stability-Registrierung) und Hörfreigabe (14-licenses.md §3). Die Dasheng-Kette ist **gesperrt** (Preset-Prüfung `BLOCKED, licence L04`).
5. **Testdateien bleiben liegen:** `GAF/output/riff-racers-s4/`, `…-s4-repro/`, `…-s4-final/` enthalten nur Werkzeugtests (je 2 kleine WAV mit Sidecars); sie dürfen gelöscht werden. Die abgelegten Sidecars der ersten beiden Ordner tragen noch den Preset-Hash vor der Aufnahme der Messwerte (Befehle identisch); `…-s4-final/` entspricht dem eingecheckten Stand.
6. **Prompts sind Platzhalter-Qualität:** die Schablonen folgen GAF-Regeln, ob die Klänge gut klingen, ist **NOT TESTED** (kein Hörtest, S4-07).

## 8. Befehle

```bash
python3 -I tools/audio_pipeline/gaf_jobs.py plan                         # Trockenlauf der Beispielliste
python3 -I tools/audio_pipeline/gaf_jobs.py plan --jobs MEINE.json --out plan.json
python3 -I tools/audio_pipeline/gaf_jobs.py run  --only tooling-test-sfx-v1   # echter Lauf, ein Job
python3 -W error -m unittest tests.test_gaf_jobs                          # Test (ohne GPU, Stub-gaf)
```

## 9. Abnahmekriterien

* [x] **Ein dokumentierter Testjob lässt sich ohne globale Setupänderung reproduzieren.** Zwei Testjobs (§5), je dreimal in getrennten Ordnern gelaufen; `config/gaf.json`, `scripts/gaf` und das GAF-Repository sind unverändert (`gaf_config_sha256` und `gaf_wrapper_sha256` in jedem Sidecar; `git status` des GAF-Repositorys unverändert). SFX bitgleich; Musik ist **dokumentiert nicht bitgleich** (Eigenschaft von ACE-Step, nicht des Werkzeugs).
* [x] **Forderungen aus `14-licenses.md` §3 an S4-06:** Jobs tragen das Lizenzkennzeichen (`license_stage` aus der Lizenzmatrix, im Plan und im Sidecar), SA3-Jobs sind `REVIEW`, die Dasheng-Kette ist gesperrt (Preset-Prüfung), vor jedem GPU-Job wird der freie VRAM geprüft (G-01).
* [x] **Kein zweiter konkurrierender Generator eingeführt.** Das Werkzeug ruft nur `scripts/gaf`; Presets mit anderem Generator oder `--backend dasheng` werden abgelehnt; der Test prüft beides.

## 10. Rollback

Nur hinzugefügte Dateien (Presets, Beispielliste, Werkzeug, Test, dieses Dokument) und ein Testname im Freigabeprotokoll. `git revert <Commit>`; das GAF-Repository wurde nicht verändert. Die Testdateien unter `GAF/output/riff-racers-s4*/` sind löschbar.
