# S5U-01 — Alpha-Baseline (Linux x64 und Windows x64)

Stand: 2026-12-06. Paket S5U-01 des Desktop-Release-Nachtrags „Sprint 5 Update 01“. Nur Lesen und Dokumentieren: **kein `butler push`, keine Änderung an `game.project`, kein Spielcode, keine Konfiguration geändert.** Die Arbeit liegt auf dem Branch `0.2.0-alpha.1` (Entscheidung des Inhabers 2026-12-06), kein Worktree, kein weiterer Branch.

## 1. Werkzeuge und Projekt (gemessen)

| Feld | Wert | Herkunft |
|---|---|---|
| Projektwurzel | `/home/danielschmid/dev/github/riff-racers` | `pwd` |
| Defold / bob | `bob.jar version: 1.14.1  sha1: ee283d4dad9fa451dd6399d83602e1dc25133681  built: 2026-11-10  channel: stable` (`.cache/defold/bob.jar`) | `java -jar .cache/defold/bob.jar --version` |
| bob SHA-256 | `f47e0d21…b45`, gleich `tools/defold-version.json` | `sha256sum` |
| Java | OpenJDK 25.0.5 (2026-10-20) | `java -version` |
| butler | `v15.32.0` (ref `336f9541…`), `~/.local/bin/butler`, SHA-256 `85ee65c7…7129` = `tools/release/butler-lock.json` | `butler --version`, `sha256sum` |
| Release-Skripte | `scripts/build-release.sh`, `scripts/publish-itch.sh`, `scripts/prepare-update.sh`, `tools/release/publish_itch.py` (Modi `validate`, `dry-run`, `push`), `fetch_butler.py`, `verify_download.py`, `itch-targets.json` (Allowlist), `butler-lock.json` | `ls` |
| Ausgabe | `dist/<channel>/<version>/{windows,linux,packages,manifests,checksums,reports}` (in `.gitignore`) | `ls dist` |
| Branch / HEAD | `0.2.0-alpha.1` / `6dd14dae` (PR #5, offen), Start der Alpha: `v0.1.0-alpha.1` = `1db484ef` (Vorfahr von `HEAD`) | `git` |
| `game.project` | **unverändert seit der Alpha**: `git diff 1db484ef HEAD -- game.project` leer; **kein `icon`-Eintrag** (nur `title = RIFF RACERS`) | `git diff`, `grep` |

## 2. Die ausgelieferte Alpha (Vergleichsbasis)

| Feld | Wert |
|---|---|
| Version | `0.1.0-alpha.1`, Kanal `beta`, Build-ID `0.1.0-alpha.1-beta-1db484e-4ad859e8a893`, Commit `1db484effe47ae739737a267a20660cf085b8dba`, Spielstand-Version (`SAVE_VERSION`) 5 |
| Engine | Defold 1.14.1, sha1 `ee283d4d…3133681` |
| Quell-Fingerabdruck | `4ad859e8a8930c79f0510ecf67db1fdd290d386b24c9f31203776738069fe23f` |
| RC-Manifest | `docs/releases/alpha/artifacts/final/rc-manifest.json`, SHA-256 `df032464f5f86913549046b5ad5c266387c783c252bb16d330ec507d6d5b5f84`, `frozen` |

| Artefakt | Größe (Byte) | Dateien | SHA-256 |
|---|---|---|---|
| `RiffRacers-Alpha-v0.1.0-alpha.1-beta-Linux-x86_64.zip` | 148 103 498 | 100 | `6f9d623feddf53a769fd4aa6dfe7b29d273da89e1dfb9887673c2c422e9ec7a3` |
| `RiffRacers-Alpha-v0.1.0-alpha.1-beta-Windows-x86_64.zip` | 141 769 881 | 57 | `ab3994030c34096750b69f4fbda6d5a5699e15a070ae48a0f168935cce03ade8` |

* **Prüfung heute:** `sha256sum -c checksums/SHA256SUMS.txt` im Archiv `~/dev/backups/riff-racers-alpha/0.1.0-alpha.1-final-1db484ef/`: beide ZIPs **OK**. Die ZIPs in `dist/beta/0.1.0-alpha.1/packages/` haben dieselben Hashes (identisch zum Archiv).
* **Flags und Rechte (Linux-ZIP):** drei ausführbare Dateien (`RiffRacers/RIFFRACERS.x86_64`, `RIFFRACERS.opengl.x86_64`, `riff-racers`), Modus `rwxr-xr-x`; Windows-ZIP enthält `RiffRacers/RiffRacers.exe`.
* **Beipackzettel:** `README.txt` im Paket (Linux: „Launch `./riff-racers`… Player saves/settings are outside the application files; never delete them when replacing this folder“), `FEEDBACK.txt`, `LICENSE.txt`, `build-info.txt`, `licenses/`.
* Daneben liegt in `dist/beta/0.1.0/packages/` ein **älteres** Demo-Paket (`RiffRacers-Demo-v0.1.0-beta-*`). Es ist nicht die Alpha und wird nicht als Vergleichsbasis benutzt.

## 3. Was an die ausgelieferte Alpha gebunden ist (nicht überschreiben)

| Bindung | Befund | Folge für das Update |
|---|---|---|
| Spielstand | `SAVE_VERSION = 5` (`game/core/version.lua`); Profil `preferences` unter `~/.local/share/riff_racers/` (Unterstrich), Rewind-Dateien unter `~/.local/share/riff-racers/` (Bindestrich); Windows-Pfade laut Installationshinweisen, **nicht gemessen**. Details `docs/releases/alpha/save-compat.md` | Icon und Verpackung dürfen weder Ordner noch Namen noch `SAVE_VERSION` ändern |
| Versionstext | `core/version.lua` `GAME_VERSION = "0.1.0-alpha.1"`; `core/build_info.lua` baut das Label „Alpha v…“ aus Kanal, `release.rc` und Commit | eine neue Auslieferung braucht eine **neue** Version (`0.1.0-alpha.2` laut `hotfix-rollback-plan.md`), nie dieselbe Nummer mit anderem Inhalt |
| Build-ID | `<version>-<channel>-<commit7>-<fingerprint12>` aus dem Release-Manifest; hängt am Quellstand | ein Icon-Build ergibt zwingend eine neue Build-ID |
| Update-Abfrage | das Spiel fragt itch.io (`{"latest":"0.1.0-alpha.1"}`); gleiche Version zeigt keine Meldung (`docs/releases/alpha/update-check.md`) | eine neue Version erscheint dort als neues `latest` |
| Controller-Mapping | nicht Teil der Pakete; `game/` seit der Alpha geändert, siehe unten | nicht angefasst |

**Abstand zwischen Alpha und `HEAD`:** `0.2.0-alpha.1` enthält 77 Commits seit `v0.1.0-alpha.1`, darunter Sprint 5 (siehe `docs/engineering/gameplay-sprint-5/`). Der heutige Spielstand ist also **nicht** der ausgelieferte; die Vergleichsbasis für Release-Fragen bleibt das Archiv oben.

## 4. Rückfall und Sicherung

* **Unveränderte Kopie des funktionierenden Builds:** `~/dev/backups/riff-racers-alpha/0.1.0-alpha.1-final-1db484ef/` (ZIPs, `manifests/release.json`, `checksums/SHA256SUMS.txt`, Berichte, Belege, RC-Manifest). Daneben `0.1.0-alpha.1-rc1-dcc468cd-stale` (überholt, nicht verwenden).
* **Rückfall bei einem schlechten Update:** `docs/releases/alpha/hotfix-rollback-plan.md` (Uploads verbergen; Hotfix `0.1.0-alpha.2`). Der Rückweg ins Spiel wird nicht durch Löschen von Release-Dateien gebildet.
* **Nichts gelöscht, nichts überschrieben:** `dist/` und das Archiv wurden in S5U-01 nur gelesen. (Die Aufräumaktion `build/` vom selben Tag hat `dist/` und `~/dev/backups` nicht berührt.)
* **Arbeitsort für das Update:** Branch `0.2.0-alpha.1` (Entscheidung des Inhabers), Ergebnisdateien unter `docs/releases/sprint5-update/`.

## 5. Offene Punkte

* Windows-Savegame-Pfad und Windows-Lauf des Alpha-Builds: aus Dokumenten übernommen, in S5U-01 **nicht gemessen** (kein Windows-Rechner).
* Ob die Alpha-Uploads inzwischen im Dashboard sichtbar geschaltet sind, ist **nicht geprüft**: das Protokoll vom 2026-11-30 nennt „Zeitpunkt Public: offen, Inhaber“; `butler status` zeigt nur Kanäle und Builds, nicht die Sichtbarkeit (siehe `01-existing-channels.md`).
