# Sprint 4 (Audio) — Rollback (`16-rollback.md`)

Stand: 2026-11-29, Endstand `a3c0da89` plus S4-40. Dieses Dokument sagt, **wie man den ganzen Sprint und wie man jedes Paket zurücknimmt**, was dabei mit zurückgeht, und was davon getestet ist. Die Prüfung läuft mit `tools/audio_pipeline/final_audit.py rollback` (Ergebnis: `final/rollback-check.json`, Test: `tests/test_audio_final.py`). Sie **prüft Text, nicht Spiel**: jeder Commit wird in einem Wegwerf-Klon ohne Arbeitsbaum zurückgerechnet (`git merge-tree`), nichts wird gebaut. **Was daraus folgt, ist unbequem und wird hier nicht beschönigt:**

1. **Der ganze Sprint und „zurück auf den Stand vor Paket N“ (alle Commits ab Paket N, neu nach alt) sind exakt:** jede der 124 Rücknahmen ist sauber, und nach jedem Schritt ist der Baum gleich dem Baum vor dem zurückgenommenen Commit (40 von 40 Paketen).
2. **Ein Paket allein (ohne die späteren) lässt sich fast nie sauber zurücknehmen:** nur S4-39 und S4-40, die letzten, sind sauber; 5 weitere Pakete (S4-01, S4-08, S4-36, S4-37, S4-38) haben Konflikte nur in Dokumenten; **33 Pakete haben Konflikte in Code oder Assets**, weil spätere Pakete dieselben Dateien weiterentwickelt haben (`session.lua`, `banks.lua`, `sounds.lua`, die Welten …). Wer ein frühes Paket allein will, muss die späteren mit zurücknehmen (Weg 3a unten) oder von Hand auflösen.
3. **Nicht getestet** ist, dass das Spiel nach einer Rücknahme baut und läuft, mit **einer** Ausnahme (§7, S4-39).

## 1. Ausgangslage

* Der Branch `feat/sprint4-audio-forge` ist **nur lokal**: nichts ist gepusht, nichts in `demo` oder `main` gemergt (`demo` und `origin/demo` stehen auf `118b04c`, der Basis). **Der einfachste und sicherste Rollback des ganzen Sprints ist, den Branch nicht zu mergen.**
* Es gibt keinen Zustand außerhalb des Repositorys, den ein Rollback braucht, mit drei Ausnahmen (§5): den gespeicherten Mute eines PipeWire-Stroms (A-20), den lokalen Commit im Game-Audio-Forge-Repository (A-09) und die git-ignorierten Master-WAVs der Musik.
* `game.project` trägt gegen die Basis **eine** zusätzliche Zeile (`max_sound_data = 160`, A-13); die Rücknahme steht in §4.

## 2. Der ganze Sprint

| Weg | Befehl | Wirkung | Getestet |
|---|---|---|---|
| **A. Branch nicht mergen** | — | `demo`/`main` bleiben, wie sie sind | trivial |
| **B. Zurück auf die Basis, Verlauf behalten** | `git revert --no-commit 118b04c..HEAD && git commit` | ein Commit, der alle 124 zurücknimmt | **getestet, exakt:** alle 124 Rücknahmen sauber, der Baum danach ist der Baum von `118b04c` (0 Dateien weichen ab; `final/rollback-check.json`, `whole_sprint`) |
| **C. Zurück auf die Basis, Verlauf verwerfen** | erst `git branch backup/sprint4-audio-$(date +%F)`, dann `git reset --hard 118b04c` | der Branch ist wieder `demo` | `git rev-parse 118b04c^{tree}` ist der Baum von `demo` (Definition) |
| **D. Nur Dateien** | `git checkout 118b04c -- game/core/audio game/content/audio assets/audio tools/audio_pipeline tests docs/engineering/audio-sprint-4` plus die Dateien der Ausnahmen (§3) | stellt Pfade her, ohne den Verlauf anzufassen; neue Dateien bleiben liegen (`git clean` mit Vorsicht) | nicht getestet |

Danach in jedem Fall: `./tools/defold build`, `./tools/validate` (und `./tools/defold smoke`). Nach Weg B ist der Baum **identisch mit der Basis**, also mit dem Stand, der in Sprint 3 geprüft wurde; mehr Beweis braucht es dafür nicht.

## 3. Jedes Paket

**Regel A (empfohlen, exakt getestet): zurück auf den Stand vor Paket N.** Alle Commits vom Kopf bis zum ersten Commit des Pakets N **von neu nach alt** zurücknehmen: `git revert --no-commit <erster Commit von N>^..HEAD` (git nimmt den Bereich von neu nach alt zurück; Spalte „Commits (neu → alt)“ ist die Zahl) oder, mit demselben Ergebnis, auf einem Wegwerf-Zweig `git reset --hard <erster Commit von N>^`. Der Baum ist danach **genau** der Baum vor Paket N (Spalte „exakt“). Damit gehen auch alle späteren Pakete mit zurück.

**Regel B (ein Paket allein): `git revert --no-commit <h_n> … <h_1>`** (neu nach alt, die Commits der Zeile). Das gelingt nur in der Spalte „Einzeln zurücknehmen“ = „sauber“; bei „Konflikt nur in Dokumenten“ nimmt man dort die Dokumente des Kopfes (`git checkout HEAD -- docs/...`) und den Rest der Rücknahme; bei „Konflikt in Code/Assets“ sind die genannten Dateien von späteren Paketen verändert, die in der letzten Spalte stehen (Abhängigkeitstabelle `final_audit.DEPENDS`, aus den Paketen selbst): diese zuerst oder zugleich zurücknehmen. Die Konfliktdateien je Paket stehen vollständig in `final/rollback-check.json` (`conflicts_outside_documents`).

| Paket | Commits (alt → neu) | Einzeln zurücknehmen (Text) | Konflikte: Dokumente / Code+Assets | Zurück auf den Stand vor dem Paket: Commits (neu → alt) | exakt | Spätere Pakete, die darauf bauen |
|---|---|---|---|---:|---|---|
| S4-01 | `de443b57` | Konflikt nur in Dokumenten | 1 / 0 | 124 | ja | S4-02, S4-03, S4-04 |
| S4-02 | `d543cc9d` `51c134ff` | Konflikt in Code/Assets | 3 / 1 | 123 | ja | S4-03, S4-05, S4-08, S4-10, S4-16, S4-20, S4-28, S4-32, S4-33 |
| S4-03 | `1ce92f42` `b22a90a3` `32f9f0d6` `8108711d` | Konflikt in Code/Assets | 2 / 2 | 121 | ja | S4-38, S4-39 |
| S4-04 | `972120ab` `f6d44c22` `2dffbd27` `bd2b6287` `383ab75d` `9ea6cace` `0b226c8c` | Konflikt in Code/Assets | 4 / 1 | 117 | ja | S4-05, S4-06, S4-08 |
| S4-05 | `8dd024df` | Konflikt in Code/Assets | 4 / 2 | 110 | ja | S4-06, S4-07, S4-08 |
| S4-06 | `07a1fe6e` | Konflikt in Code/Assets | 5 / 2 | 109 | ja | S4-07, S4-08 |
| S4-07 | `7f4bbeea` `824650cd` `6781fecf` `a93d548a` `4a86daa4` `52c8c9f6` `f542c5b0` `b6c9369b` `80b9a5dc` `13c81425` | Konflikt in Code/Assets | 8 / 5 | 108 | ja | S4-09 |
| S4-08 | `3ef1ed05` `e415c9fe` `e8c56c1c` | Konflikt nur in Dokumenten | 2 / 0 | 98 | ja | S4-09, S4-29 |
| S4-09 | `a30d5b32` `7c3624ea` `141fe59d` `b130974e` | Konflikt in Code/Assets | 7 / 58 | 95 | ja | S4-11, S4-16, S4-18, S4-19, S4-20, S4-22, S4-23, S4-24, S4-25, S4-26, S4-28, S4-29, S4-31, S4-32, S4-36, S4-40 |
| S4-10 | `a5846fd2` `f1dd8ab3` `677b8df7` | Konflikt in Code/Assets | 2 / 5 | 92 | ja | S4-11, S4-13, S4-16, S4-18, S4-19 |
| S4-11 | `d580753c` `ecc39a5a` | Konflikt in Code/Assets | 2 / 7 | 89 | ja | S4-12, S4-14 |
| S4-12 | `e1a8b59c` `a94122b6` | Konflikt in Code/Assets | 3 / 2 | 87 | ja | — |
| S4-13 | `7ea8062c` `74d84bf1` | Konflikt in Code/Assets | 2 / 6 | 85 | ja | S4-14, S4-15, S4-24 |
| S4-14 | `23f1e5fe` `71c5d7cf` `c749ba14` | Konflikt in Code/Assets | 3 / 15 | 83 | ja | S4-15, S4-21, S4-33 |
| S4-15 | `e14c5e83` `a70c4ebd` | Konflikt in Code/Assets | 4 / 12 | 80 | ja | S4-30, S4-34, S4-37 |
| S4-16 | `a9a34adf` `e8b0f5b6` `3ab7c538` `2a45e0db` `509d2886` | Konflikt in Code/Assets | 6 / 18 | 78 | ja | S4-17, S4-22, S4-23, S4-24, S4-25, S4-26 |
| S4-17 | `7b6f6140` `b9b3dad9` | Konflikt in Code/Assets | 2 / 4 | 72 | ja | S4-26, S4-34 |
| S4-18 | `a2a7a2b7` `3ef33f74` `c22a0945` | Konflikt in Code/Assets | 4 / 4 | 70 | ja | — |
| S4-19 | `e82d5adc` `1654a6e4` `bf3f368b` | Konflikt in Code/Assets | 5 / 9 | 67 | ja | S4-23, S4-25, S4-34 |
| S4-20 | `2ac8d790` `55e1ed17` | Konflikt in Code/Assets | 5 / 9 | 64 | ja | S4-21 |
| S4-21 | `338291da` `ea991157` `1a3ce5da` `202727e2` | Konflikt in Code/Assets | 3 / 7 | 62 | ja | S4-37, S4-40 |
| S4-22 | `b5b25e84` | Konflikt in Code/Assets | 3 / 8 | 54 | ja | S4-27 |
| S4-23 | `c1ee8b03` `7d8db89f` `bb06551c` | Konflikt in Code/Assets | 5 / 10 | 58 | ja | S4-27 |
| S4-24 | `0ca6675b` | Konflikt in Code/Assets | 4 / 7 | 55 | ja | S4-27 |
| S4-25 | `e52a201d` `b349ae56` `23aebf0b` `82c40c7f` `eda4a6ff` `8104d1ad` | Konflikt in Code/Assets | 5 / 14 | 53 | ja | S4-27 |
| S4-26 | `291f94b8` `c6d161e2` `88e9310c` `e6d87d10` | Konflikt in Code/Assets | 3 / 6 | 48 | ja | S4-27 |
| S4-27 | `5a0f481d` `bb01dc39` | Konflikt in Code/Assets | 2 / 3 | 43 | ja | S4-37, S4-40 |
| S4-28 | `809d1529` `b278b3f0` | Konflikt in Code/Assets | 4 / 5 | 41 | ja | S4-29, S4-30, S4-31 |
| S4-29 | `f5794b79` `4fabd1c9` `9e7afbe3` `aa11ee37` `b151881c` `d60a5d9f` `1ca7e5be` `f7e70728` | Konflikt in Code/Assets | 3 / 7 | 39 | ja | S4-40 |
| S4-30 | `eecf5233` `e6187c69` | Konflikt in Code/Assets | 5 / 3 | 31 | ja | S4-40 |
| S4-31 | `c707088f` `6a4010e2` `c0b0209e` `b3df3208` | Konflikt in Code/Assets | 2 / 7 | 29 | ja | S4-37, S4-40 |
| S4-32 | `0be727d6` `7a213ad1` `f81716b1` | Konflikt in Code/Assets | 2 / 2 | 25 | ja | S4-35, S4-37, S4-40 |
| S4-33 | `f3451243` `87a8bcf9` | Konflikt in Code/Assets | 2 / 6 | 22 | ja | S4-34, S4-35, S4-36, S4-40 |
| S4-34 | `bbb46fc3` `65c757f8` | Konflikt in Code/Assets | 1 / 4 | 20 | ja | S4-21, S4-30, S4-35, S4-40 |
| S4-35 | `f4dcba85` `0d4810d4` `648cd98f` `e4959449` | Konflikt in Code/Assets | 1 / 2 | 18 | ja | S4-40 |
| S4-36 | `9cbe29ae` `d40f9b13` `3341a34c` | Konflikt nur in Dokumenten | 1 / 0 | 14 | ja | S4-37, S4-40 |
| S4-37 | `49dbdf24` `9fa9a1e5` `a8438f09` | Konflikt nur in Dokumenten | 2 / 0 | 11 | ja | S4-38, S4-39, S4-40 |
| S4-38 | `13b9d760` `3ad06dd1` `ec2c473c` | Konflikt nur in Dokumenten | 1 / 0 | 8 | ja | S4-39, S4-40 |
| S4-39 | `67c43a61` `f09570d5` `896ddcdf` `a3c0da89` | sauber | 0 / 0 | 5 | ja | S4-40 |
| S4-40 | `297d660a` | sauber | 0 / 0 | 1 | ja | — |

**Dateien außerhalb der S4-Pfade, die ein Paket mit zurücknimmt** (benannte Ausnahmen, `00-scope-and-safety.md` §7): S4-E1 `credits.json/lua` (S4-04), S4-E2 erzeugte Dateien (`race_*.collection`, `main.collection`, `app.collection`, `registry.json`, `THIRD_PARTY_NOTICES.txt`, S4-09 und S4-16), S4-E3 `racers.json/lua` (S4-12), S4-E4 `game/core/rewind/audio.lua` (S4-18), S4-E5 `game/core/racers/pit_service.lua` (S4-21), S4-E6 `game/app/race_options.lua` (S4-26), S4-E7 `schema.lua`, `settings_probe.lua`, `settings_save_probe.py` (S4-35), die fünf Haken von S4-31 und die vier Zeilen von S4-32 (Commit `f81716b1` einzeln zurücknehmbar).

## 4. Asset-Manifest, Konfiguration, erzeugte Dateien

* **Laufzeit-Klänge.** Alle 31 Klänge, die Sprint 4 dem Spiel hinzugefügt hat, kamen mit **drei** Commits: `7c3624ea` (S4-09: 28 Klänge: 15 Boxen- und Wandschläge, 6 Publikumsschwälle, 4 Final-Lap-Stücke, 3 Stinger), `2a45e0db` (S4-16: der Kerb-Klang), `1ca7e5be` (S4-29: zwei Final-Lap-Stücke). Die Liste mit Hash und Herkunft: `final/asset-list.csv` (Spalte `in_base` = `no (added by Sprint 4)`). Wer sie zurücknimmt, muss danach **die erzeugten Dateien** neu machen oder mit zurücknehmen (S4-E2: `race_*.collection`, `main.collection`, `app.collection`, `registry.json`, `THIRD_PARTY_NOTICES.txt`; Werkzeuge `tools/asset_import`, `./tools/assets data`) und `./tools/defold build` laufen lassen (die Kapazitätsprüfung ist Teil des Builds).
* **Kein vor Sprint 4 ausgelieferter Klang wurde verändert oder entfernt** (`final/license-audit.json`: `audio_files_changed_or_removed_that_existed_before_the_sprint` ist leer). Entfernt wurden nur zwei **Bank-Komponenten** ohne Aufrufer (`a_industrial_hum_0_0.sound`, `a_mw_factory_hum_0_0.sound`, S4-25 und Nachträge).
* **`game.project`:** `./tools/riff-capacity rollback` (das Protokoll `build/capacity/changes.jsonl` hält die Zeile) oder `git checkout 118b04c -- game.project`. **Nicht allein:** der Endstand braucht `max_sound_data = 160` (S4-36: 131 gleichzeitig ladbare Klangdateien gegen das Standardlimit 128). Die Zeile darf nur **zusammen mit den Klängen** zurückgehen (Wege B und C, oder Regel A bis vor S4-09 bzw. S4-16/S4-29); wer sie allein zurücknimmt, überschreitet das Limit (**nicht getestet**, die Folge wäre ein Ladefehler der Klangdaten im Spiel).
* **Hörfreigaben** (`listening-approvals.json`, `approved-assets.csv`) gehören zu den Dokumenten; sie bleiben als Beleg, auch wenn ein Klang geht.

## 5. Zustand außerhalb des Repositorys

| Was | Stand | Zurück |
|---|---|---|
| **PipeWire-Strom `Playback Stream` (A-20)** | der gespeicherte Mute (`~/.local/state/wireplumber/stream-properties`) steht seit 2026-11-28 auf `"mute":false`, mit Freigabe des Inhabers, nur für den Strom `dmengine` | nicht zurückzunehmen: der Mute war die Ursache, dass das Spiel stumm startete; wer ihn will, setzt ihn mit `pactl set-sink-input-mute` oder in WirePlumber selbst |
| **Game-Audio-Forge-Repository** | ein lokaler Commit `96e6425` (A-09, Lizenzdokumentation), nicht gepusht; der ungetrackte Ordner `riff-racers-music/` unberührt | `git -C ../game-audio-forge reset --hard 88ce28a` (verwirft den Commit; der Ordner bleibt) |
| **Temporäre Senke `s438_test`** (S4-38) | nach jedem Lauf entladen (Wächter in jedem `capture.json`) | nichts zu tun |
| **Master-WAVs der Musik** (`assets/audio/source/gaf/*.wav`, git-ignoriert) | die zwei Final-Lap-Master von S4-29 liegen nur lokal; Hash in `music.json` | aus dem Kandidatenspeicher mit `asset_gate.py apply-music-provisional` reproduzierbar (`09-adaptive-music.md` §11.11) |
| **`build/`** (Messdaten, Hörproben, Scratch-Bäume) | nicht im Repository, nie gelöscht | bleibt liegen; nichts hängt davon ab |

## 6. Nicht getestet (und warum es ehrlich so heißt)

* Die Rücknahme **eines einzelnen Pakets** wurde als **Text** geprüft (clean oder Konflikt), nicht als Build: nach `git revert` eines frühen Pakets fehlen Dateien, die spätere voraussetzen; das ist die Aufgabe der Spalte „Hängt davon ab“.
* Ein Rollback **mit Spielstart** wurde für **S4-39** (das letzte Paket, die einzige Rücknahme, die textuell sauber ist) gefahren (§7), für die übrigen Pakete nicht.
* Die Rücknahme der Hörfreigaben und der Inhaber-Entscheidungen ist eine Handlung des Inhabers, kein Git-Befehl.

## 7. Funktionaler Rollback-Versuch

**Versuch (S4-40, einmalig, S4-39):** die vier Commits von S4-39 (`a3c0da89`, `896ddcdf`, `f09570d5`, `67c43a61`) wurden in einem Wegwerf-Klon von neu nach alt zurückgenommen (sauber, 483 Dateien geändert, Baum `39fa591a29dc`), der Baum mit `git archive` entpackt und **in diesem Baum** alle `tests/audio_*.lua` mit dem Lua-Läufer des Projekts gestartet.

**Ergebnis:** 27 von 27 Dateien beendet mit Rückgabewert 0 (28 im Endstand: `audio_redundant_calls.lua` gehört zu S4-39 und fällt mit weg). Beleg: `build/s440/rb39_result.json` (nicht im Repository, Scratch), Skript `build/s440/rb39.py` (nicht im Repository).

**Was das beweist und was nicht:** der Audiocode des Standes vor S4-39 ist in sich stimmig und seine Lua-Tests sind grün. **Nicht gebaut, nicht gestartet:** kein `./tools/defold build`, kein Spielstart, keine Python-Tests, kein Smoke; für die übrigen 38 Pakete gar kein funktionaler Versuch.

## 8. Sprint 5 bis 7

Nichts von Sprint 4 ändert Gameplay, Debugger/Aufnahmen oder die Demo-Gesamtprüfung (Freeze-Audit: `final/freeze-audit.json`, einzige benannte Ausnahmen S4-E4 und S4-E5 für Darstellung). Ein Rollback von Sprint 4 berührt diese Sprints nicht; umgekehrt: ändert Sprint 5 etwas in `game/core/pit` oder `game/core/rewind`, prüft er die beiden Audio-Bindungen (`pit.lua M.visible`, `rewind/audio.lua`) mit `tests/audio_pit.lua` und `tests/audio_rewind.lua`.
