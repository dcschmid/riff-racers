# Sprint 5 — Rollback, Commit-Karte und Integrationsstand (`12-rollback.md`)

Stand: 2026-12-06 (Paket S5-37). Jede Zahl stammt aus einem Befehl in diesem Paket; die Rücknahmeläufe liefen in einem **Scratch-Klon** (`git clone --no-hardlinks`, nichts am Arbeitsbaum, nichts gepusht). Reale Commits, keine Worktrees.

## 1. Integrationsstand und Eckdaten

| Feld | Wert | Herkunft |
|---|---|---|
| Branch | `0.2.0-alpha.1`, gepusht (`origin/0.2.0-alpha.1` = `HEAD`) | `git status -sb` |
| Sprint-Start | `4a6bfc69` (= `main` = `origin/main`) | `git rev-parse` |
| Stand vor S5-37 | `a8c5e54f` (S5-36 Folge-Commit); S5-37 selbst: `bf4189e4` (nur Dokumentation, gepusht). Die Zahlen unten (72 Commits) zählen bis `a8c5e54f` | `git log` |
| Commits seit dem Start | **72** (36 Pakete S5-01..S5-36 plus drei Commits ohne Paketnummer: `f4d6a822` O-26, `e9b6cdb6` O-20, `d6655e52` Validierungsläufer) | `git log 4a6bfc69..HEAD` |
| `main` gegenüber Branch | 0 hinter, 72 voraus: ein Fast-Forward wäre möglich | `git rev-list --left-right --count main...HEAD` |
| **Integration in `main`** | **nicht erfolgt, nicht freigegeben.** Der Merge ist eine Entscheidung des Inhabers (04 Handover: kein ungefragter Eingriff in Branches laufender Sprints; Sprint-3-Regel: nichts geht in `main`, bis der Inhaber es sagt) | – |
| Worktrees, Stash | ein Worktree (der Hauptbaum), kein Stash, keine weiteren Branches | `git worktree list`, `git stash list` |
| `game.project` | **unverändert**: `git diff 4a6bfc69 HEAD -- game.project` leer, sha256 `e2e0641a6fb054cf…` | `git diff`, `sha256sum` |
| Dateien unter `game/` und `assets/` gegenüber dem Start | 37 unter `game/`, 7 unter `assets/processed/metal` (Cathedral und Thunderforge, siehe §3) | `git diff --name-only 4a6bfc69 HEAD` |

## 2. Rücknahmewege (alle im Scratch-Klon gelaufen)

| Weg | Befehl | Ergebnis |
|---|---|---|
| **A. Ganzer Sprint** | `git revert --no-commit 4a6bfc69..HEAD` (dann `git commit`) | **sauber, 0 Konflikte, Baum gleich dem Sprint-Start** (`git diff --cached --name-only 4a6bfc69` leer). Alternativ ohne neue Historie: `git reset --hard 4a6bfc69` auf einem Rettungsbranch, nur mit Freigabe (verwirft die Commits im Branch) |
| **B. Zurück bis zu einer Paketgrenze** (alle Pakete **nach** N zurücknehmen) | `git revert --no-commit <letzter Commit von N>..HEAD` | **35 von 35 Grenzen S5-01..S5-35 sauber und exakt** (Rückgabe 0, Baum gleich dem Stand der Grenze). Die Grenzen sind in §3 die jeweils letzte Hash-Angabe der Spalte „Commits“ |
| **C. Ein einzelnes Paket allein** | `git revert --no-commit <Commits von S5-NN, neueste zuerst>` | **sauber nur für S5-36** (und den Läufer-Commit `d6655e52`); für 20 Pakete **nur Doku-Konflikte** (`11-open-issues.md`, `07-telemetry.md`, `10-regression-tests.md` u. a. wuchsen in jedem Paket), für 15 Pakete **auch Code- oder Test-Konflikte** in gemeinsam gepflegten Dateien (§4). Ein Einzelpaket-Rollback ist also **von Hand** zu lösen (Konfliktdateien in §3) |
| **D. Nur der Code eines Pakets** (ohne Doku) | `git show --format= <Commit> -- game assets game.project tests tools \| git apply -R --index --3way`, neueste Commits zuerst | für 7 von 36 Paketen sauber (S5-12, S5-25, S5-29, S5-31, S5-34, S5-35, S5-36; dazu die Commits O-20, O-26 und der Läufer), sonst Konflikt, weil spätere Pakete dieselben Zeilen und Zählungen (`tests/test_validate_suite.py`, `tools/validation/lua_modules.py`) berührt haben |

**Empfehlung für den Ernstfall:** B (von hinten nach vorn bis zum letzten guten Paket) oder A. C und D nur mit Sachkenntnis und danach `./tools/validate` (die Prüfsummen und Modulzählungen in `tests/test_validate_suite.py` müssen zum Rest passen).

Nach jedem Rollback gilt: `./tools/defold build`, `./tools/validate`; `./tools/defold smoke`, wenn Rendering, Physik oder Rennlogik zurückgenommen wurden; danach `sha256sum -c docs/engineering/gameplay-sprint-5/protected-paths.sha256` (nach A oder B auf einen Stand vor S5-24 zeigt die Datei die Hashes **nach** den freigegebenen Änderungen an `game/core/ai/special.lua` und `tests/competitive_ai.lua`; die Datei wird mit zurückgenommen, die alten Hashes stehen in ihren Kommentaren).

## 3. Commit-Karte je Paket

| Paket | Titel | Status | Commits (alt → neu) | Einzel-Rollback (C) | Code-Rollback (D) | Spieldateien (`game/`, `assets/`) |
|---|---|---|---|---|---|---|
| S5-01 | Repository-Inventar und Schutzgrenzen | PASS | `c69b466c` | Konflikt nur in Doku | – | keine |
| S5-02 | Schnittstellen und Sprint-Zuständigkeiten | PARTIAL | `f7eb03d1` | Konflikt nur in Doku | – | keine |
| S5-03 | Telemetrie und reproduzierbare Testläufe | PARTIAL | `cccd5911` | Konflikt auch in Code/Test | Konflikt | keine |
| S5-04 | Gameplay- und Radeon-Baseline | PARTIAL | `001b1211` `ffdb87dd` `1be24b6e` `12ac83b6` | Konflikt auch in Code/Test | Konflikt | keine |
| S5-05 | Beschleunigung und Bremsen | PARTIAL | `6a98dbe7` | Konflikt auch in Code/Test | Konflikt | `content/foundation/pitstop.json`, `content/foundation/pitstop.lua`, `core/kart/controller.lua`, `core/kart/tuning.lua`, `core/pit/tyres.lua`, `main/devcap.lua`, `main/runtime.lua` |
| S5-06 | Lenkung und Controller-Latenz | PARTIAL | `ae932002` | Konflikt auch in Code/Test | Konflikt | `core/kart/input_config.lua`, `core/kart/input_preferences.lua`, `main/devcap.lua` |
| S5-07 | Traktion, Reifen und Oberflächen | PASS | `d411a560` `9d392d0b` | Konflikt nur in Doku | Konflikt | `ui/hud/present.lua` |
| S5-08 | Drift-Einleitung, Kontrolle und Ausleitung | PARTIAL | `3760509a` `f813bb62` | Konflikt nur in Doku | Konflikt | keine |
| S5-09 | Kollisionen, Sprunglandungen und Recovery | PARTIAL | `96d25609` `3797bcf6` | Konflikt nur in Doku | Konflikt | keine |
| S5-10 | Federungsreaktion und Gameplay-Feedback | PARTIAL | `6ca824af` `d9ca3ff9` | Konflikt auch in Code/Test | Konflikt | `core/camera/chase.lua`, `core/preferences/schema.lua`, `core/racers/view.lua`, `main/bootstrap.script` |
| S5-11 | Reifenverschleiß und Reifentypen | PARTIAL | `321423dc` | Konflikt auch in Code/Test | Konflikt | keine |
| S5-12 | Reifenschäden und Plattfüße | PASS | `53ccfd76` | Konflikt nur in Doku | sauber | `core/pit/damage.lua`, `core/pit/tyres.lua`, `main/collision_probe.lua` |
| S5-13 | Wetter und abtrocknende Ideallinie | PASS | `a5dfdbae` `7e524824` | Konflikt nur in Doku | Konflikt | `core/racers/tyres.lua`, `core/racers/view.lua`, `render/weather_marks.lua`, `render/weather_spray.lua`, `ui/hud/weather.lua` |
| S5-14 | Rennlängen und Boxenregeln | PASS | `655e21c9` | Konflikt auch in Code/Test | Konflikt | keine |
| S5-15 | Boxeneinfahrt, Stellplatz und Ausfahrt | PASS | `8666e824` | Konflikt auch in Code/Test | Konflikt | `core/pit/manager.lua` |
| S5-16 | Reifenwechsel, Servicezeit und Crew-Events | PASS | `b3359ccf` | Konflikt auch in Code/Test | Konflikt | keine |
| S5-17 | Vorrenn-Reifenwahl und Pit-Empfehlungen | PASS | `afbc3adb` `c326d496` | Konflikt nur in Doku | Konflikt | `core/pit/advisor.lua`, `core/pit/manager.lua`, `core/pit/road_call.lua` |
| S5-18 | Undercut, Overcut und Verkehr nach Pitout | PASS | `d3121f16` `5f45ca41` | Konflikt nur in Doku | Konflikt | `content/foundation/pitstop.json`, `content/foundation/pitstop.lua`, `core/pit/manager.lua` |
| S5-19 | Situative KI-Boxenstrategien | PASS | `f2eca270` | Konflikt auch in Code/Test | Konflikt | keine |
| S5-20 | Streckeninventar und Elementkatalog | PASS | `f8092464` `77857f7a` | Konflikt nur in Doku | Konflikt | keine |
| S5-21 | Iron Chorus: Shortcuts und Sprünge einzeln | PASS | `1c7d1c75` `230895f8` | Konflikt auch in Code/Test | Konflikt | `main/cut_probe.lua`, `ui/hud/layout.lua`, `ui/hud/present.lua`, `ui/hud/tokens.lua`, `ui/hud/w_guidance.lua` |
| S5-22 | Razorline Riot: Shortcuts und Sprünge einzeln | PASS | `1256e5fe` `bcbd07a9` | Konflikt auch in Code/Test | Konflikt | `main/cut_probe.lua`, `ui/hud/layout.lua`, `ui/hud/w_guidance.lua` |
| S5-23 | Into the Cathedral (Cathedral Circuit): Shortcuts und Sprünge einzeln | PASS | `38fcd7cd` `c2bfa66c` `5aa9f347` `631937e1` `b44cdf43` | Konflikt nur in Doku | Konflikt | `a/metal/cathedral_of_ash/build-manifest.json`, `a/metal/cathedral_of_ash/metal-circuit-c07_south_transept.glb`, `a/metal/cathedral_of_ash/metal-circuit-c08_cloister.glb`, `main/cut_probe.lua`, `ui/hud/w_callouts.lua`, `ui/hud/w_guidance.lua`, `worlds/metal/cathedral_of_ash/circuit.collection`, `worlds/metal/cathedral_of_ash/track.json`, `worlds/metal/cathedral_of_ash/track.lua` |
| S5-24 | Thunderforge: Abkürzungen und Sprünge einzeln | PASS mit Bedingungen | `d15d0987` `62a4e536` `cca32796` | Konflikt nur in Doku | Konflikt | `a/metal/machine_reign/build-manifest.json`, `a/metal/machine_reign/circuit-report.json`, `a/metal/machine_reign/metal-circuit-c13_tunnel.glb`, `a/metal/tf-tunnel-portal.glb`, `core/ai/special.lua`, `main/cut_probe.lua`, `ui/hud/layout.lua`, `ui/hud/w_guidance.lua` |
| S5-25 | Frostfire Run: Abkürzungen und Sprünge einzeln | PASS mit Bedingungen | `2d36749c` `31d9bf3d` `a5b54f53` | Konflikt nur in Doku | sauber | keine |
| S5-26 | Fairnessvergleich und KI-Routenregression | PASS mit Bedingungen | `299c6785` `1d24da1f` | Konflikt auch in Code/Test | Konflikt | `core/ai/special.lua`, `core/track/routes.lua` |
| S5-27 | Schwierigkeits-Testmatrix und Renndaten | PARTIAL | `c616b3eb` `4791f92a` | Konflikt auch in Code/Test | Konflikt | keine |
| S5-28 | Balance für 3/5/7 Runden | PARTIAL | `0efc725a` `7d3fffc0` | Konflikt nur in Doku | Konflikt | keine |
| S5-29 | Balance für 9 / 11 Runden | PARTIAL | `3b24cae9` | Konflikt nur in Doku | sauber | keine |
| S5-30 | Fairnessaudit ohne Rubberbanding und Teleports | PARTIAL | `34453b60` `ce33d12a` | Konflikt auch in Code/Test | Konflikt | `core/pit/manager.lua`, `core/pit/strategy.lua` |
| S5-31 | Natürliche Rennvariation | PARTIAL | `7e0ea552` `bac7c332` | Konflikt nur in Doku | sauber | keine |
| S5-32 | Foto-Finish und Ergebnisintegrität | PARTIAL | `f653499a` `eaecf627` | Konflikt nur in Doku | Konflikt | `core/rewind/detect.lua` |
| S5-33 | Riff-Rewind-Highlight-Events validieren | PARTIAL | `de6e2b33` `4134b954` | Konflikt nur in Doku | Konflikt | keine |
| S5-34 | Controller- und Accessibility-Regression | PARTIAL | `952c9c64` `efe03710` `5824c44a` `148ca0a5` | Konflikt nur in Doku | sauber | `core/pit/manager.lua`, `main/pit_probe.lua`, `ui/hud/present.lua` |
| S5-35 | Radeon-890M-Performance vor/nach | PARTIAL | `151ff796` `ae6799cf` | Konflikt nur in Doku | sauber | `main/render_benchmark.lua` |
| S5-36 | Langzeittest und KI-/Rivalitätsregression | PARTIAL | `14171c82` `a8c5e54f` | sauber | sauber | keine |

Ohne Paketnummer: `f4d6a822` (O-26, nur Doku und Werkzeuge), `e9b6cdb6` (O-20, `game/core/kart/controller.lua`: Ausrollen über der Obergrenze addiert sich nicht mehr zur Bremse), `d6655e52` (Validierungsläufer, nur Werkzeug). Abkürzung `a/` = `assets/processed/`.

## 4. Abhängigkeiten zwischen den Paketen (warum C und D Konflikte haben)

| Gemeinsame Datei | Berührt von | Folge beim Einzel-Rollback |
|---|---|---|
| `tests/test_validate_suite.py`, `tools/validation/lua_modules.py` (Modulzählung und Pins der Gate-Module) | S5-05, S5-06, S5-07, S5-10, S5-11, S5-13, S5-14, S5-15, S5-16, S5-17, S5-19, S5-26, S5-30, S5-32..S5-34 | jedes Paket verschiebt die Zählung des nächsten; ein Paket aus der Mitte zu entfernen verlangt, die Pins neu zu setzen |
| `game/core/pit/manager.lua` | S5-15 (Protokoll der Gasse), S5-17 (Standardwahl), S5-18 (Plan-Felder), S5-30 (`ai.pit_plan`), S5-34 (`bay_distance`) | später stehende Zeilen greifen in frühere; nur in umgekehrter Reihenfolge sauber |
| `game/content/foundation/pitstop.json` und das erzeugte `.lua` | S5-05 (Bremswerte der Reifen), S5-18 (Gassenverluste) | die `.lua` wird aus der `.json` erzeugt (`foundation.py`): nach einem Rollback neu erzeugen |
| `game/core/pit/tyres.lua`, `game/core/racers/{view,tyres}.lua` | S5-05, S5-10, S5-12, S5-13 | `damage_incident` (S5-12) und `tyre_brake` (S5-05) sind getrennte Felder, aber im selben Reset |
| `game/ui/hud/{layout,w_guidance,present}.lua` | S5-07, S5-21, S5-22, S5-23, S5-24, S5-34 | HUD-Zeilen späterer Pakete sitzen auf den Maßen früherer (`HOLD_Y`, `BC`) |
| `game/core/ai/special.lua` | S5-24 (`entry_ready`, O-78), S5-26 (Reifenbedingung, O-108) | **geschützte Datei**: beide Änderungen sind vom Inhaber freigegeben (Kommentare in `protected-paths.sha256`); die Hash-Zeilen der Datei gehören zum jeweiligen Stand |
| `game/worlds/metal/cathedral_of_ash/*`, `assets/processed/metal/*` | S5-23 (Schutt von der Fahrbahn, O-96), S5-24 (Tunnelportal, O-101) | Rollback gilt mit den Dateien aus `a/…/build-manifest.json`; danach Strecken neu bauen (`./tools/validate` prüft die Geometrie gegen die Manifeste) |
| `docs/engineering/gameplay-sprint-5/*.md` | alle Pakete | Konflikte nur in Doku; bei A und B kein Konflikt |

## 5. Was bei einem Rollback nicht zurückkommt

* **Rohdaten und Bilder in `build/`** (z. B. `build/s535/`, `build/s536/`, `build/evidence/`) sind **nicht versioniert** und bleiben liegen; sie sind löschbar. Die für die Nachprüfung nötigen Zahlen stehen in `docs/engineering/gameplay-sprint-5/baseline/`.
* **Die Felder „Commit“ in den Paketdateien S5-04..S5-35** geben den Stand **zum Zeitpunkt des Pakets** wieder („nicht committet“, „lokal, nicht gepusht“); die Paketdateien wurden in S5-37 nicht umgeschrieben. Maßgeblich für Commits und Push-Stand ist **diese Datei** (§3, §1).
* Spielstände und Einstellungen von Spielern ändert kein Paket dieses Sprints (`game/core/preferences/schema.lua` nur im Text, S5-10). Eine Wirkung auf gespeicherte Werte hat S5-06 nicht, aber auf das Spielgefühl: der Totbereich des Sticks wird in `input_preferences.lua` auf 0..1 umgerechnet (O-27, auf Wunsch des Inhabers); ein Rollback von S5-06 stellt die alte Kennlinie wieder her.

## 6. Prüfung der Schutzgrenzen (Git-Diff gegen `4a6bfc69`)

| Klasse | Diff | Bewertung |
|---|---|---|
| `game.project` | leer | unverändert |
| P1 allgemeine KI, Persönlichkeiten, Schwierigkeit, Rivalität, Reaktionen (`game/core/ai/*`, `game/content/foundation/{ai,personalities,difficulties,rivalry,reactions}.*`, `game/core/race/{blame,incidents,contact,difficulty}.lua`, `game/core/reactions/*`) | **eine Datei:** `game/core/ai/special.lua` (S5-24: `entry_ready`, 9 Zeilen; S5-26: eine Bedingung zur Reifenfähigkeit), beide mit Freigabe des Inhabers | alle übrigen P1-Dateien bitgleich (52 Prüfsummen in `protected-paths.sha256`, `sha256sum -c`: 0 Abweichungen) |
| P1 Regressionstests (`tests/ai_*`, `competitive_*`, `pace_lab`, `race_pace_report`, `rivalry`, `revenge`, `reactions*`, `weather_ai`, `weather_puddle_ai`) | **eine Datei:** `tests/competitive_ai.lua` (S5-26, zwei Zeilen, Freigabe O-107) | die anderen unverändert |
| P2 Schnittstellen (`race/{manager,participants,telemetry,segments}`, `pit/{manager,strategy,choice,advisor}`, `weather/{gameplay,response}`, `audio/events`) | `pit/manager.lua`, `pit/strategy.lua`, `pit/advisor.lua` (S5-15, S5-17, S5-18, S5-30, S5-34; S5-30 mit Freigabe des Inhabers für O-125) | `race/*`, `weather/*`, `audio/events.lua` unverändert |
| Fahrerzahl, Engine, Grafik | zwölf Fahrer in jedem Lauf; Defold 1.14.1; keine Grafikeinstellung | unverändert |

Befehle: `git diff --stat 4a6bfc69 HEAD -- game.project`, `sha256sum -c docs/engineering/gameplay-sprint-5/protected-paths.sha256 | grep -v ': OK'`, `git diff --name-only 4a6bfc69 HEAD -- <geschützte Pfade>`.
