# Sprint 4 (Audio) — S4-04: Game Audio Forge, Preflight

Stand: 2026-11-22, Basis `HEAD` `8108711` (Riff Racers, Branch `feat/sprint4-audio-forge`). Paket S4-04 (Teilbereich A, Audit und Schutz). **Dieses Paket erzeugt keine Audiodatei, startet keinen Generator und keinen GPU-Auftrag und ändert weder das GAF-Repository noch eine Laufzeit-, Audio- oder Konfigurationsdatei.** Es fügt ein Prüfwerkzeug, einen Test und Dokumentation hinzu. Lizenzfragen: [`14-licenses.md`](14-licenses.md).

Kennzeichnung wie in den gemeinsamen Regeln: `NOT MEASURED`, `NOT TESTED`, `BLOCKED`. Alle Zahlen stammen aus `gaf-preflight.json` (Werkzeug `tools/audio_pipeline/gaf_preflight.py`, Lauf 2026-11-22 18:37 UTC, 6 s) oder tragen eine Herkunft.

## 1. Kurzfassung

* **Das lokale GAF ist vollständig und unverändert gegenüber der Produktion vom 2026-11-08.** Alle fünf Binaries sind gebaut (keine fehlende Bibliothek), alle neun Modelldateien, die die Produktion aufgezeichnet hat, sind **bit-identisch** (SHA-256 und Größe), `acestep.cpp` (`de858d8`) und `sa3.cpp` (`4259362`) stehen auf denselben Commits. Das GAF-Repository selbst ist seit dem Produktionsstand (`35b45f1`) um **einen** Commit weitergegangen (`88ce28a`: Verlagerung von `tools/` und `bin/` ins Repository, nur Pfade).
* **ACE-Step 1.5 (`acestep.cpp`) und Stable Audio 3 Small SFX (`sa3.cpp`) sind tatsächlich vorhanden** (Binary, Modelle, Konfiguration), nicht nur dokumentiert. Eine **Erzeugung wurde in diesem Paket nicht gefahren** (`NOT TESTED`): die Arbeitsfähigkeit stützt sich auf identische Dateien und Commits wie beim erfolgreichen Produktionslauf, nicht auf einen neuen Lauf.
* **Die GPU ist heute für GAF nicht frei.** Die RTX 5070 Laptop (8151 MiB, Treiber 620.70.06, Compute 12.0) war zum Prüfzeitpunkt zu **100 % ausgelastet** und hatte **3712 MiB frei** (Bedarf einer Musikerzeugung laut GAF-Dokument ≈ 4,5 GB): ein fremder Dienst, `sd-server` (Bildgenerierung), hielt 3994 MiB. **`gaf` prüft das nicht** — sein „GPU busy“ sieht nur eigene Prozesse (`pgrep` auf `ace-lm|ace-synth|sa3-generate|dasheng-audiogen`), nicht `nvidia-smi`. Eine Erzeugung gleichzeitig mit dem Bilddienst kann am Speicher scheitern oder beide ausbremsen.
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
| Zustand | **100 % Auslastung, 3712 MiB frei** (4057 MiB belegt); Temperatur 75,9 °C |
| Halter | `sd-server` (Bildgenerierung des Dienstes `local-image-ai`, 3994 MiB) und `kwin_wayland` (7 MiB) |
| Bedarf (GAF-Dokument) | Musik ≈ 4,5 GB VRAM (30 s ≈ 9 s Rechenzeit), SFX ≈ 2 s je 5 s Klang — **nicht neu gemessen** (`NOT TESTED`) |
| Urteil | `vram_verdict_for_music = TOO LITTLE (3712 MiB free, 4600 MiB needed)` |
| Treiber/Kernel | seit dem Neustart 2026-11-22 09:25 nur die Lade-Meldung von NVRM; ein amdgpu-Display-Warnhinweis um 18:50 (`dc_dmub_srv.c`, Radeon, nicht NVIDIA) |
| Referenz Spielmessung | Radeon 890M, nie die RTX 5070 (Regeln des Sprints) |

## 7. Befunde

| ID | Befund | Beleg | Folge |
|---|---|---|---|
| G-01 | Die GPU wird von einem fremden Dienst (`sd-server`) belegt; **`gaf` erkennt das nicht** (nur eigene Prozesse zählen als „busy“) | `gaf-preflight.json` → `gpu`; `scripts/gaf` Zeilen 127–131 (Kommentar: bewusst nicht `nvidia-smi`, weil kwin und Dienste die GPU immer „belegt“ zeigten) | Vor jeder Erzeugung freien VRAM prüfen (≥ 4600 MiB); S4-06 baut diese Prüfung in die Jobqueue |
| G-02 | `gaf status` ruft `nvidia-smi` ohne Zeitlimit auf | `scripts/gaf` Zeile 488 | der Treiber hing am 2026-11-21 einmal: das Werkzeug dieses Pakets benutzt ein hartes Limit; GAF unverändert |
| G-03 | `riff-racers-music/` im GAF-Repository ist ungetrackt und nicht ignoriert | `git status` | nicht anfassen (siehe §3) |
| G-04 | Reproduzierbarkeit: laut `gaf help` ergibt derselbe Seed „ähnliche, nicht bit-identische“ Musik, **der LM-Lauf ist immer zufällig** | `scripts/gaf help` | für S4-06: Produktionsdaten müssen die Rohdatei hashen (wie `prepared.json`), ein Seed allein reproduziert nicht |
| G-05 | Das GAF-Dokument verlegt die Registrierung der SA3-Gewichte **über** die Umsatzgrenze („attribution plus registration above that“, README Z. 112–115; LICENSES.md Z. 15 und 29); die Lizenz verlangt sie für **jede** kommerzielle Nutzung (Abschnitt III). Qwen3-Embedding und die Gemma-Bedingungen stehen im Dokument gar nicht | `docs/LICENSES.md`, README, gegen `14-licenses.md` | siehe L13, L12, L14; Dokumentkorrektur im GAF-Repository nur auf Anweisung (A-09) |
| G-06 | Zwei Modelldateien der Legacy-Kette (`dit.gguf`, `dit_Q4_0.gguf`) sind inhaltsgleich | gleicher SHA-256 `12263ee787cc…` | Legacy, ohne Folge |
| G-07 | `sa3.cpp` baut gegen einen `ggml`-Entwicklungszweig | `submodule status` | kein Lizenz-, aber ein Stabilitätshinweis: kein Neubau ohne Grund |
| G-08 | Das Preset `metal-racing-track.json` beschreibt „Turbo“, die Konfiguration erzeugt mit SFT | Preset-Notiz, `gaf.json` | Presets in S4-06 vereinheitlichen |

## 8. Was nicht geprüft wurde

* **Keine Erzeugung** (Musik, SFX), kein CUDA-Testlauf, keine Laufzeit-/VRAM-Messung eines Auftrags (`NOT TESTED`): die GPU war belegt, und die SA3-Kette ist lizenzrechtlich noch `REVIEW`.
* Hugging-Face-Dateihashes gegen die lokalen Dateien (`NOT VERIFIED`); `thepatch/DISTRIBUTION.md` war nicht abrufbar (GitHub-Fehlerseite).
* Rechtsberatung: die Bewertung in `14-licenses.md` ist eine Lesart der Texte, kein Rechtsrat.

## 9. Abnahmekriterien

* [x] **Reproduzierbarer GAF-Status dokumentiert:** §2, `gaf-preflight.json`, Test `tests/test_gaf_preflight.py`.
* [x] **Keine ungeklärte Assetquelle als kommerziell freigegeben bezeichnet:** `14-licenses.md` führt jede Quelle als CLEAR/REVIEW/BLOCKED mit Beleg; die fünf REVIEW- und die eine BLOCKED-Quelle sind namentlich mit den betroffenen Assets genannt.

## 10. Tests

| # | Prüfung | Ergebnis |
|---|---|---|
| 1 | `python3 -W error -m unittest tests.test_gaf_preflight` | 7 Fälle **OK** (Modellvergleich, VRAM-Schwelle, keine Pfade in der Ausgabe, kleine Test-GAF mit/ohne Lizenzdatei, fehlende Teile = MISSING, fehlendes GAF = BLOCKED Exit 2, Quelltextwächter: kein Generator wird gestartet, `nvidia-smi` mit Zeitlimit) |
| 2 | `python3 -I tools/audio_pipeline/gaf_preflight.py` auf dem echten GAF | Exit 0, 6 s, Bericht `gaf-preflight.json` |
| 3 | `./tools/validate --quick` (alle Dateien des Pakets im Baum) | **PASS** (kein Release-Gate): 599 Python-Tests OK (592 + 7 neue), Lua-Teil Exit 0, 240 s; 17 langsame Module und 2 lange Testdateien laut Ausgabe übersprungen |
| 4 | Freeze-Prüfung (drei Befehle aus `00-scope-and-safety.md` §5, gegen den gestageten Stand) | **0 / 0 / 0 Treffer**; `game.project` SHA-256 `ce8129984f02d4da…` unverändert; im GAF-Repository keine Änderung (`git status` unverändert: nur `riff-racers-music/` ungetrackt) |

## 11. Risiken, Freigaben, Rollback

* **Risiken:** (1) Die GPU-Konkurrenz (G-01) bremst oder verhindert Erzeugung, solange der Bilddienst läuft; (2) die SA3-Kette hängt an einer Registrierung des Inhabers (L13); (3) der Prüfstand ist ein Momentbild: VRAM und Auslastung ändern sich minütlich.
* **Freigaben:** keine für dieses Paket. Vorgemerkt (Freigabeprotokoll `00-scope-and-safety.md` §7): **A-09** GAF-Dokumentation korrigieren (`docs/LICENSES.md`, README: Registrierung, Qwen3, Gemma) — Änderung im Repository des Inhabers nur auf Ihre Anweisung; **A-10** Stability-Registrierung durch den Inhaber (kein Eingriff im Code); **A-11** Entscheidung „Powered by Stability AI“ im Abspann (Sprint-2-Fläche, Übergabespezifikation).
* **Rollback:** `git revert` der S4-04-Commits; keine Laufzeitfolge, kein GAF-Eingriff.
