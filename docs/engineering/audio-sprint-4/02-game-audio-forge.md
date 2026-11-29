# Sprint 4 (Audio) — S4-04: Game Audio Forge, Preflight

Stand: 2026-11-22, Basis `HEAD` `f6d44c2` (Riff Racers, Branch `feat/sprint4-audio-forge`). Paket S4-04 (Teilbereich A, Audit und Schutz). **Dieses Paket erzeugt kein Projekt-Asset und ändert weder das GAF-Repository noch eine Laufzeit-, Audio- oder Konfigurationsdatei.** Genau ein GPU-Auftrag lief: der Rauchtest in §7a (eine 10-s-Testdatei in `game-audio-forge/output/`, git-ignoriert). Es fügt ein Prüfwerkzeug, einen Test und Dokumentation hinzu. Lizenzfragen: [`14-licenses.md`](14-licenses.md).

Kennzeichnung wie in den gemeinsamen Regeln: `NOT MEASURED`, `NOT TESTED`, `BLOCKED`. Alle Zahlen stammen aus `gaf-preflight.json` (Werkzeug `tools/audio_pipeline/gaf_preflight.py`, Lauf 2026-11-22 18:37 UTC, 6 s) oder tragen eine Herkunft.

## 1. Kurzfassung

* **Das lokale GAF ist vollständig und unverändert gegenüber der Produktion vom 2026-11-08.** Alle fünf Binaries sind gebaut (keine fehlende Bibliothek), alle neun Modelldateien, die die Produktion aufgezeichnet hat, sind **bit-identisch** (SHA-256 und Größe), `acestep.cpp` (`de858d8`) und `sa3.cpp` (`4259362`) stehen auf denselben Commits. Das GAF-Repository selbst ist seit dem Produktionsstand (`35b45f1`) um **einen** Commit weitergegangen (`88ce28a`: Verlagerung von `tools/` und `bin/` ins Repository, nur Pfade).
* **ACE-Step 1.5 (`acestep.cpp`) und Stable Audio 3 Small SFX (`sa3.cpp`) sind tatsächlich vorhanden** (Binary, Modelle, Konfiguration), nicht nur dokumentiert. **Belegt durch einen Rauchtest** (§7a): eine kurze ACE-Step-Erzeugung (10 s angefordert, 14,9 s Wandzeit, Exit 0, 48 kHz Stereo, nicht still) lief nach der Freigabe der GPU durch; CUDA und das Zusammenspiel Binary/Modelle funktionieren. Der Test erzeugt kein Projekt-Asset (die Datei bleibt in `game-audio-forge/output/`, git-ignoriert). Stable Audio 3 wurde **nicht** gestartet (Lizenzstufe REVIEW).
* **Die GPU wird von einem fremden Dienst mitbenutzt.** Zum ersten Prüfzeitpunkt war die RTX 5070 Laptop (8151 MiB, Treiber 620.70.06, Compute 12.0) zu **100 % ausgelastet** und hatte nur **3712 MiB frei** (Bedarf einer Musikerzeugung laut GAF-Dokument ≈ 4,5 GB): `sd-server` (Bildgenerierung) hielt 3994 MiB. Nach Ihrer Meldung „GPU ist frei“ ergab die Messung **7422 MiB frei, 0 %, 40 °C** (`sd-server` im Leerlauf mit 284 MiB). **`gaf` prüft das nicht** — sein „GPU busy“ sieht nur eigene Prozesse (`pgrep` auf `ace-lm|ace-synth|sa3-generate|dasheng-audiogen`), nicht `nvidia-smi`. Eine Erzeugung gleichzeitig mit dem Bilddienst kann am Speicher scheitern oder beide ausbremsen; `gaf_smoke.py` und die künftige Jobqueue (S4-06) prüfen deshalb vorher den freien VRAM.
* **Lizenzlage (Ergebnis in `14-licenses.md`):** 21 Quellen bewertet: **15 CLEAR, 5 REVIEW, 1 BLOCKED**. BLOCKED ist die Legacy-Runtime `audiogen.cpp` (Checkout ohne Lizenzdatei). Wichtigstes REVIEW: die **Stable-Audio-3-Gewichte** verlangen für jede kommerzielle Nutzung die **Registrierung** bei Stability AI — auch unter 1 Mio. USD Umsatz; die Registrierung ist nicht belegt, **fünf bereits eingehängte Ambience-Dateien stammen aus dieser Kette**, und die GAF-Dokumentation nennt die Pflicht nicht.
* **Status PASS** für S4-04 (Abnahmekriterien in §9). Folge für die nächsten Pakete: S4-07 (SFX) darf Kandidaten erzeugen, aber nichts übernehmen, solange L13/L21 offen sind; S4-08 (Musik) ist lizenzrechtlich frei, braucht aber freie GPU-Kapazität.

## 2. Reproduzierbarer Status (Befehle)

```sh
python3 -I tools/audio_pipeline/gaf_preflight.py                 # schreibt docs/engineering/audio-sprint-4/gaf-preflight.json (≈ 6 s, keine Erzeugung)
python3 -m unittest tests.test_gaf_preflight                      # 7 Fälle
# die zugrunde liegenden GAF-Befehle (read-only):
cd ~/dev/github/game-audio-forge && source scripts/gaf-env && scripts/gaf help && scripts/gaf status
git -C ~/dev/github/game-audio-forge status --short ; git -C ~/dev/github/game-audio-forge rev-parse HEAD
timeout -s KILL 20 nvidia-smi --query-gpu=name,memory.total,memory.used,memory.free,driver_version,compute_cap --format=csv
```

`nvidia-smi` läuft immer unter hartem Zeitlimit (der NVIDIA-Treiber hing auf diesem Rechner am 2026-11-21 14:12 einmal; seit dem Neustart um 09:25:43 am 2026-11-22 zeigt das Kernel-Journal nur die Lade-Meldung `NVRM: loading NVIDIA UNIX Open Kernel Module … 620.70.06`, **keinen** NVRM-Fehler).

## 3. Das GAF-Repository

| Punkt | Befund |
|---|---|
| Pfad, Remote | `~/dev/github/game-audio-forge`, `git@github.com:dcschmid/game-audio-forge.git` |
| Commit, Branch | `88ce28a81eff…` („Relocate tools/ and bin/ into the repo, gitignored“, 2026-11-13), Branch `main` (der einzige) |
| Verfolgte Änderungen | **keine** |
| Ungetrackt | **`riff-racers-music/`** (3 Dateien: `gaf_riff_racers_generate.sh`, `RIFF_RACERS_ACE_STEP_PROMPTS.md`, `riff_racers_ace_step_world01.json`). Nicht in `.gitignore`. Fremd/vorbestehend, **nicht angefasst**; bei einem GAF-Commit nur gezielt stagen (nie `git add -A`) |
| Seit der Produktion | `35b45f1` (Produktionsstand, in `docs/audio-production/environment.json`) ist Vorfahre von `HEAD`; dazwischen liegt **ein** Commit (`88ce28a`), der neun Dateien berührt: `config/gaf.json` (nur die Pfadschlüssel `tools_root`/`output_root` entfernt), `scripts/gaf` (lädt `gaf-env`, Standard-`tools_root` im Repository), `scripts/gaf-env`, `setup.sh`, `setup-cuda.sh`, `gaf-serve-install.sh`, `docs/SETUP.md`, `README.md`, `.gitignore`. **Erzeugungsparameter, Modelle und Generatoren sind unverändert** (`git diff 35b45f1 HEAD`) |
| CLI | `scripts/gaf` (604 Zeilen): `music`, `sfx`, `ui`, `status`, `help`; `gaf help` (47 Zeilen) und `gaf status` laufen mit Exit 0 |
| Konfiguration | `config/gaf.json` (SHA-256 `81c72debcfa6…`): Musik LM `acestep-5Hz-lm-0.6B-Q8_0.gguf`, DiT `acestep-v15-sft-Q8_0.gguf`, Gerät `CUDA0`, 32 s, `wav16`; SFX `sa3`, `q8_0`, 8 Schritte, 5 s, `CUDA0`; FFmpeg an (WAV, 48 kHz) |
| Presets | 4 Dateien: `presets/music/metal-racing-track.json` (Notiz nennt „Turbo“, die Konfiguration benutzt SFT), `presets/sfx/{kart-engine,rain,tire-drift}.json` |
| `output/` | `music/` (48 Einträge), `sfx/` (45), `riff-racers-v2/` (Produktion 2026-11-08), `tests/`, `riff-racers-production.log`; **gitignoriert** (`output/`, alle Audioformate) |
| Dokumentation | `README.md`, `docs/{SETUP,PROMPTING,LICENSES}.md` (Hashes in `gaf-preflight.json`) |

## 4. Generatoren und Binaries

| Generator | Commit | Remote | Lizenzdatei | Binary |
|---|---|---|---|---|
| acestep.cpp | `de858d8e1a94…` (= Produktion) | `github.com/ServeurpersoCom/acestep.cpp` | `LICENSE` (MIT, „The acestep.cpp authors“, SHA-256 `43e561084674…`) | `ace-lm` 740 368 B, `ace-synth` 926 392 B, `ace-server` 2 404 968 B (gebaut 2026-11-04) |
| sa3.cpp | `425936252152…` (= Produktion) | `github.com/betweentwomidnights/sa3.cpp` | `LICENSE` (MIT, „betweentwomidnights“, SHA-256 `522b5a432d43…`) | `sa3-generate` 416 016 B (gebaut 2026-11-05, CUDA) |
| audiogen.cpp | `5409d7fef4ac…` | `github.com/audiohacking/audiogen.cpp` | **keine** (kein LICENSE/COPYING; die README enthält nur einen Abschnitt „License“) | `dasheng-audiogen` 53 736 B (Legacy) |

* Alle fünf Binaries: **0 nicht aufgelöste Bibliotheken** (`ldd` mit dem `LD_LIBRARY_PATH` aus `gaf-env`), keine verfolgten Änderungen in den Checkouts. `ggml` ist als Submodul eingebunden (acestep.cpp: `cc5df49`, sa3.cpp: `b77ae79` auf dem Zweig `feature/shared-sa3-acestep-v0.17` — ein Entwicklungszweig, kein Release; `ggml/LICENSE` in allen drei Checkouts „MIT License“).
* **CUDA:** Toolkit 12.8 im GAF-Ordner (`nvcc` Release 12.8, V12.8.93); die Binaries sind für diese Karte gebaut (SETUP: `sm_120a`).
* **Grenze:** Das Werkzeug **führt kein Binary aus** außer `ldd` und `scripts/gaf help|status`.

## 5. Modelle (alle SHA-256 gerechnet, `gaf-preflight.json`)

| Generator | Datei | Größe | SHA-256 | Gegen Produktionsprotokoll 2026-11-08 |
|---|---|---|---|---|
| acestep.cpp | `acestep-5Hz-lm-0.6B-Q8_0.gguf` | 677 MiB | `bdaf9e292d44…` | IDENTICAL |
| acestep.cpp | `acestep-v15-sft-Q8_0.gguf` | 2431 MiB | `17f1984e48aa…` | IDENTICAL |
| acestep.cpp | `Qwen3-Embedding-0.6B-Q8_0.gguf` | 748 MiB | `972f23255e46…` | IDENTICAL |
| acestep.cpp | `vae-BF16.gguf` | 322 MiB | `0599862ac5d1…` | IDENTICAL |
| acestep.cpp | `acestep-v15-turbo-Q8_0.gguf` | 2431 MiB | `288f708a61cf…` | nicht im Protokoll (wird nicht benutzt; `gaf.json` nennt SFT) |
| sa3.cpp | `stable-audio-3-small-sfx-dit-0.5B-v1.0-Q8_0.gguf` | 471 MiB | `cceae541b724…` | IDENTICAL |
| sa3.cpp | `stable-audio-3-small-sfx-same-s-v1.0-F32.gguf` | 413 MiB | `6868bc2b7c4e…` | IDENTICAL |
| sa3.cpp | `stable-audio-3-small-sfx-conditioner-v1.0-F32.gguf` | 1 MiB | `c4f253c47d8f…` | IDENTICAL |
| sa3.cpp | `t5gemma-b-b-ul2-encoder-0.3B-v1.0-F16.gguf` | 537 MiB | `26d7da5bdbe7…` | IDENTICAL |
| sa3.cpp | `t5gemma-b-b-ul2-v1.0-vocab.gguf` | 13 MiB | `d58ef7556878…` | IDENTICAL |
| audiogen.cpp | `dit.gguf`, `dit_Q4_0.gguf` (gleicher Inhalt), `t5_encoder.gguf`, `vocoder.gguf`, `spiece.model` | 1240/1240/1302/332/1 MiB | siehe JSON | nicht im Protokoll (Legacy, **BLOCKED**, L04) |

**Herkunft der Checkpoints:** ACE-Step 1.5 GGUF von `Serveurperso/ACE-Step-1.5-GGUF` (Basis `ACE-Step/Ace-Step1.5`), SA3 GGUF von `thepatch` (Basis `stabilityai/stable-audio-3-small-sfx`), T5Gemma-GGUF von `thepatch/t5gemma-b-b-ul2-GGUF` (Basis `google/t5gemma-b-b-ul2`) — jeweils belegt durch die Modellseiten (Abruf 2026-11-22) und die Modellkarten in `docs/audio-production/licenses/`. Die Hashes **sind** der Herkunftsnachweis gegenüber dem Protokoll der Produktion; einen Vergleich mit den Hugging-Face-Dateihashes habe ich nicht gemacht (`NOT VERIFIED`, die Seiten sind teils nur mit Anmeldung lesbar).

## 6. GPU und CUDA

| Punkt | Befund (2026-11-22) |
|---|---|
| Karte | NVIDIA GeForce RTX 5070 Laptop, 8151 MiB VRAM, Compute Capability 12.0, Treiber **620.70.06** (offenes Kernelmodul), Kernel 7.3.4-200 |
| Zustand, erster Lauf (18:37 UTC) | **100 % Auslastung, 3712 MiB frei** (4057 MiB belegt); 75,9 °C; Halter `sd-server` (Bildgenerierung des Dienstes `local-image-ai`, 3994 MiB) und `kwin_wayland` (7 MiB); Urteil `TOO LITTLE (3712 MiB free, 4600 MiB needed)` |
| Zustand nach Freigabe (2026-11-22 19:39 UTC, `gaf-preflight.json`) | **7422 MiB frei, 0 % Auslastung, 40 °C**; Halter `kwin_wayland` und `sd-server` im Leerlauf (284 MiB); Urteil `ENOUGH` |
| Bedarf (GAF-Dokument) | Musik ≈ 4,5 GB VRAM (30 s ≈ 9 s Rechenzeit), SFX ≈ 2 s je 5 s Klang. **Gemessen** für eine 10-s-Musikerzeugung: **+2703 MiB** (Spitze 3050 MiB), 14,9 s Wandzeit inklusive Modellladen (§7a). Längere Stücke (die Produktion erzeugte Rohtakes von 44 bis 225 s, `takes.json`): `NOT MEASURED`; die Schwelle 4600 MiB bleibt deshalb vorsichtig bestehen |
| Treiber/Kernel | seit dem Neustart 2026-11-22 09:25 nur die Lade-Meldung von NVRM; ein amdgpu-Display-Warnhinweis um 18:50 (`dc_dmub_srv.c`, Radeon, nicht NVIDIA) |
| Referenz Spielmessung | Radeon 890M, nie die RTX 5070 (Regeln des Sprints) |

## 7. Befunde

| ID | Befund | Beleg | Folge |
|---|---|---|---|
| G-01 | Die GPU wird von einem fremden Dienst (`sd-server`) belegt; **`gaf` erkennt das nicht** (nur eigene Prozesse zählen als „busy“) | `gaf-preflight.json` → `gpu`; `scripts/gaf` Zeilen 127–131 (Kommentar: bewusst nicht `nvidia-smi`, weil kwin und Dienste die GPU immer „belegt“ zeigten) | Vor jeder Erzeugung freien VRAM prüfen (≥ 4600 MiB); S4-06 baut diese Prüfung in die Jobqueue |
| G-02 | `gaf status` ruft `nvidia-smi` ohne Zeitlimit auf | `scripts/gaf` Zeile 488 | der Treiber hing am 2026-11-21 einmal: das Werkzeug dieses Pakets benutzt ein hartes Limit; GAF unverändert |
| G-03 | `riff-racers-music/` im GAF-Repository ist ungetrackt und nicht ignoriert | `git status` | nicht anfassen (siehe §3) |
| G-04 | Reproduzierbarkeit: laut `gaf help` ergibt derselbe Seed „ähnliche, nicht bit-identische“ Musik, **der LM-Lauf ist immer zufällig** | `scripts/gaf help` | für S4-06: Produktionsdaten müssen die Rohdatei hashen (wie `prepared.json`), ein Seed allein reproduziert nicht. **S4-06:** mit drei Läufen gemessen (Musik dreimal anderer Hash, SFX dreimal gleicher); jeder Sidecar trägt den SHA-256 der Datei |
| G-05 | Das GAF-Dokument verlegt die Registrierung der SA3-Gewichte **über** die Umsatzgrenze („attribution plus registration above that“, README Z. 112–115; LICENSES.md Z. 15 und 29); die Lizenz verlangt sie für **jede** kommerzielle Nutzung (Abschnitt III). Qwen3-Embedding und die Gemma-Bedingungen stehen im Dokument gar nicht | `docs/LICENSES.md`, README, gegen `14-licenses.md`. **Korrigiert** am 2026-11-22 auf Ihre Anweisung: GAF-Commit `96e6425`, lokal (nicht gepusht) | siehe L13, L12, L14; Dokumentkorrektur im GAF-Repository nur auf Anweisung (A-09) |
| G-06 | Zwei Modelldateien der Legacy-Kette (`dit.gguf`, `dit_Q4_0.gguf`) sind inhaltsgleich | gleicher SHA-256 `12263ee787cc…` | Legacy, ohne Folge |
| G-07 | `sa3.cpp` baut gegen einen `ggml`-Entwicklungszweig | `submodule status` | kein Lizenz-, aber ein Stabilitätshinweis: kein Neubau ohne Grund |
| G-08 | Das Preset `metal-racing-track.json` beschreibt „Turbo“, die Konfiguration erzeugt mit SFT | Preset-Notiz, `gaf.json` | Presets in S4-06 vereinheitlichen — **S4-06:** erledigt auf anderem Weg: kein GAF-Skript liest `GAF/presets/` (nur die README nennt es); die Riff-Racers-Presets liegen im Spiel-Repository (`gaf-presets/`), `GAF/presets/` bleibt unberührt (`gaf-jobs.example.md` §1, §2) |
| G-09 | Rohausgabe ist zu laut: −11,4 LUFS, True Peak +0,2 dBTP; gelieferte Länge 9,2 s statt 10 s | `gaf-smoke.json` | Nachbearbeitung Pflicht (S4-09); Länge immer nachmessen |
| G-10 | **`gaf`-Konfiguration `sfx.cfg = 5.0`** liegt beim Fünffachen des vorgesehenen `cfg_scale = 1.0` des Few-Step-Modells (Modellseite, `sa3_pipeline.h`); Verdacht auf den „Robot-Filter“-Klang aller S4-07-Kandidaten (Hörergebnis des Inhabers 2026-11-22) und der 5 SA3-Betten im Spiel | `config/gaf.json`, Modellseite `stable-audio-3-small-sfx`, `sfx-candidates/README.md` §0 | Wirkung noch **ungehört**; A/B-Test bereit (`sfx-candidates/diagnosis/`). Presets erst nach dem Hörergebnis ändern |
| G-11 | **`gaf` wartet auf „GPU frei“ mit `pgrep -f 'ace-lm\|ace-synth\|sa3-generate\|dasheng-audiogen'` über die ganze Kommandozeile:** jeder Prozess, dessen Kommandozeile diese Wörter **enthält** (auch eine Shell, die ein Kommando mit diesen Wörtern ausführt), lässt `gaf` endlos warten | in S4-07 selbst ausgelöst (Lauf hing >4 min) | keine Befehle mit diesen Wörtern neben `gaf` ausführen; `gaf_smoke.running_generators()` nutzt dagegen `/proc/*/comm` (exakter Name) |
| G-12 | `sa3-generate` normalisiert die Spitze standardmäßig auf **+2 dB** und begrenzt (`limiter_ceiling −0.3`, `knee 0.8`); über `gaf` nicht abstellbar | `sa3.cpp/docs/LOUDNESS.md` | Rohpegel heiß (bis +1,0 dBTP gemessen); dritter Verdacht für den Klang |
| G-13 | **`--bpm` wird von `gaf music` erzwungen** (`gaf help`: „force tempo“; in die Anfrage an `acestep.cpp` als `bpm` geschrieben, `.gaf.meta.json` zeigt `"bpm": 110`). **Meine S4-06-Preset-Notiz „`--bpm` wird nicht ausgeführt“ war falsch** (sie stützte sich auf ein GAF-Dokument, nicht auf eine Messung) und ist berichtigt | `scripts/gaf` Z. 149/547; S4-08-Messung: fünf Vorgaben (110, 200, 95, 120, 158), **alle fünf auf 2 % genau getroffen**, bei 3 davon als halbe oder doppelte Zeit (112; 100 = 200/2; 190 = 95·2; 60 = 120/2; 160) | Tempo lässt sich für Musik-Kandidaten vorgeben; trotzdem wird jedes Ergebnis gemessen. Die **alten** Rennstücke haben nur einen Bereich im Prompt-Text bekommen und ihn nicht getroffen (siehe `09-adaptive-music.md` §3) |
| G-14 | `gaf music` hat **`--cover SRC`** (Umgestaltung einer Quelle, ohne LM), `--cover-strength`, `--noise-strength`, **`--repaint SRC --from --to`** und `--ref`; die Länge folgt der Quelle. Die S4-06-Warteschlange kannte nur Text-zu-Musik. **Jetzt kennt sie Cover-Jobs** (`cover: {source, source_sha256, length_s, strength}`, Quelle im Kandidatenspeicher, Hash wird vor dem Aufruf geprüft, Plan ohne Pfade) | `scripts/gaf` Z. 138–160, 208–290; `gaf_jobs.py`, 2 neue Tests; Versuch: Cover der Eisen-Chor-Quelle gab **110,0 BPM wie die Quelle**, 60,0 s wie die Quelle | Cover bewahrt **Tempo und Takt-Einsatz exakt** (Taktgitter beginnt bei 0,00 s), **nicht die Tonart** (bei 4 von 5 Strecken wanderte sie; siehe `09-adaptive-music.md` §5) |
| G-15 | Die **Tonart** (`music.keyscale`) und die Taktart gibt es **nur in `config/gaf.json`**, nicht als Kommandozeilenoption; `GAF_HOME` und damit der Config-Pfad ergeben sich aus dem Ort des Skripts (kein Umgebungs-Override) | `scripts/gaf` Z. 20–42, 194 | Tonart ist je Aufruf nicht vorzugeben. **Nicht geändert:** die globale Konfiguration bleibt unberührt, und eine `--keyscale`-Option im GAF-Repository wäre eine Änderung an einem Repository des Inhabers (nur auf Anweisung). Vorschlag steht in `09-adaptive-music.md` §8 |

## 7a. Rauchtest: eine kurze ACE-Step-Erzeugung (nach Freigabe der GPU)

Werkzeug `tools/audio_pipeline/gaf_smoke.py` (**startet einen GPU-Auftrag**, nur auf Aufruf; verweigert den Start bei zu wenig freiem VRAM, bei laufendem GAF-Generator oder wenn `nvidia-smi` nicht antwortet). Es startet genau **einen** `gaf music`-Auftrag mit der ACE-Step-Kette (Lizenzstufe CLEAR) und misst; die erzeugte Datei bleibt in `game-audio-forge/output/music/` (git-ignoriert), ist **kein Projekt-Asset** und wird nicht ins Repository kopiert.

| Messgröße | Ergebnis (`gaf-smoke.json`) |
|---|---|
| Aufruf | `gaf music "<Testprompt, ohne Gesang>" --duration 10 --seed 4`, Exit 0, **PASS** |
| Wandzeit | **14,9 s** (inklusive Laden von LM 0,6B, DiT SFT, VAE und Textencoder) |
| GPU | vorher 347 MiB belegt, 0 %, 40,0 °C → Spitze **3050 MiB** (**+2703 MiB**), Auslastung 98 %, 56,8 °C (29 Proben im Abstand von 0,5 s) |
| Ausgabe | WAV 16 bit, **48 kHz Stereo, 9,2 s** (angefordert 10 s), SHA-256 `04a583898c5b…`, nicht still |
| Pegel der Rohdatei | integrierte Lautheit **−11,4 LUFS**, True Peak **+0,2 dBTP** |
| Sidecar | `.meta.json` mit Prompt, Seed 4, Modellen (`acestep-5Hz-lm-0.6B-Q8_0`, `acestep-v15-sft-Q8_0`), Gerät `CUDA0`, Solver `euler`, `lm_temperature` 0,85 |

Folgerungen: (1) CUDA, Binaries und Modelle arbeiten zusammen; (2) die **Rohdatei ist heiß** (+0,2 dBTP) — jede GAF-Musik braucht die vorhandene Nachbearbeitung (Aufbereitung auf −18 LUFS, True-Peak-Decke −2 dBTP, `tools/audio_pipeline/music.py`), sie ist nicht direkt einsetzbar; (3) angeforderte und gelieferte Länge weichen ab (10 s → 9,2 s): bei Loop-Arbeit (S4-08/36) die tatsächliche Länge messen, nicht die angeforderte annehmen; (4) die Wandzeit ist ≈ 1,6-fach Echtzeit bei 10 s, die GAF-Angabe „30 s in ≈ 9 s“ ist damit nicht verglichen (anderes Stück, unklar ob mit Laden).

## 8. Was nicht geprüft wurde

* **Keine SFX-Erzeugung** (Stable Audio 3, Lizenzstufe REVIEW) und keine lange Musikerzeugung: Laufzeit und VRAM-Bedarf von Stücken mit 44–225 s Rohlänge (Produktionsmaß) sind `NOT MEASURED`. Die Musik-Erzeugung selbst ist durch den Rauchtest belegt.
* Hugging-Face-Dateihashes gegen die lokalen Dateien (`NOT VERIFIED`); `thepatch/DISTRIBUTION.md` war nicht abrufbar (GitHub-Fehlerseite).
* Rechtsberatung: die Bewertung in `14-licenses.md` ist eine Lesart der Texte, kein Rechtsrat.

## 9. Abnahmekriterien

* [x] **Reproduzierbarer GAF-Status dokumentiert:** §2, `gaf-preflight.json`, Rauchtest `gaf-smoke.json`, Tests `tests/test_gaf_preflight.py` und `tests/test_gaf_smoke.py`.
* [x] **Keine ungeklärte Assetquelle als kommerziell freigegeben bezeichnet:** `14-licenses.md` führt jede Quelle als CLEAR/REVIEW/BLOCKED mit Beleg; die fünf REVIEW- und die eine BLOCKED-Quelle sind namentlich mit den betroffenen Assets genannt.

## 10. Tests

| # | Prüfung | Ergebnis |
|---|---|---|
| 1 | `python3 -W error -m unittest tests.test_gaf_preflight` | 7 Fälle **OK** (Modellvergleich, VRAM-Schwelle, keine Pfade in der Ausgabe, kleine Test-GAF mit/ohne Lizenzdatei, fehlende Teile = MISSING, fehlendes GAF = BLOCKED Exit 2, Quelltextwächter: kein Generator wird gestartet, `nvidia-smi` mit Zeitlimit) |
| 2 | `python3 -I tools/audio_pipeline/gaf_preflight.py` auf dem echten GAF (zweimal: GPU belegt, dann frei) | Exit 0, 6 s, Bericht `gaf-preflight.json` (zuletzt `vram: ENOUGH`) |
| 2a | `python3 -I tools/audio_pipeline/gaf_smoke.py --duration 10 --seed 4` | **PASS**, 14,9 s, siehe §7a; Test `python3 -W error -m unittest tests.test_gaf_smoke` 5 Fälle OK |
| 3 | `./tools/validate --quick` (alle Dateien des Pakets im Baum) | **PASS** (kein Release-Gate): 604 Python-Tests OK (592 + 12 neue), Lua-Teil Exit 0, 222 s; 17 langsame Module und 2 lange Testdateien laut Ausgabe übersprungen |
| 4 | Freeze-Prüfung (drei Befehle aus `00-scope-and-safety.md` §5, gegen den gestageten Stand) | **0 / 0 / 0 Treffer**; `game.project` SHA-256 `ce8129984f02d4da…` unverändert; im GAF-Repository keine Änderung (`git status` unverändert: nur `riff-racers-music/` ungetrackt; die Rauchtest-Datei liegt in dem ignorierten `output/`) |

## 11. Risiken, Freigaben, Rollback

* **Risiken:** (1) Die GPU-Konkurrenz (G-01) bremst oder verhindert Erzeugung, wenn der Bilddienst arbeitet (im Leerlauf belegt er nur 284 MiB); (2) die SA3-Kette hängt an einer Registrierung des Inhabers (L13); (3) der Prüfstand ist ein Momentbild: VRAM und Auslastung ändern sich minütlich.
* **Freigaben:** keine für dieses Paket. Vorgemerkt (Freigabeprotokoll `00-scope-and-safety.md` §7): **A-09** GAF-Dokumentation korrigieren (`docs/LICENSES.md`, README: Registrierung, Qwen3, Gemma) — Änderung im Repository des Inhabers nur auf Ihre Anweisung; **A-10** Stability-Registrierung durch den Inhaber (kein Eingriff im Code); **A-11** Entscheidung „Powered by Stability AI“ im Abspann (Sprint-2-Fläche, Übergabespezifikation).
* **Rollback:** `git revert` der S4-04-Commits; keine Laufzeitfolge, kein GAF-Eingriff.
