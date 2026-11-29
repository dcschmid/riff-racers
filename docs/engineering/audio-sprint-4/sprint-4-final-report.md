# Sprint 4 (Game Audio Forge & Immersive Racing Audio) — Abschlussbericht (`sprint-4-final-report.md`)

Stand: 2026-11-29, Endstand `a3c0da89` plus die Dokumente und Werkzeuge von S4-40. Branch `feat/sprint4-audio-forge` (nur lokal, nicht gepusht), Basis `118b04c` (Sprint 3, `demo`). Alle Zahlen stammen aus Befehlen, die in Sprint 4 oder in S4-40 gelaufen sind (Beleg je Zahl); was nicht gemessen oder gehört wurde, steht als `NOT MEASURED`, `NOT TESTED` oder `PARTIAL`. **Gehört hat der Inhaber nur das, was in `listening-approvals.json` und in den Paketberichten mit seinem Wortlaut steht. Ich habe nichts gehört.**

## 1. Urteil

**Status Sprint 4: `PARTIAL`.** Alle messbaren und prüfbaren Ziele sind belegt; die Ziele, die ein Ohr, eine Lizenzentscheidung oder ein fehlendes Dokument brauchen, sind es nicht, und der Bericht behauptet sie nicht.

**Zahlen (aus `final/criteria-ledger.csv`, `.cache/ui-qa/bin/python tools/audio_pipeline/final_ledger.py check`):** 80 Kriterien (die zwei Abnahmezeilen jedes der 40 Paketdokumente): **57 PASS, 22 PARTIAL, 1 BLOCKED, 0 FAIL**. Pakete (das schwächste Kriterium zählt): **20 PASS, 19 PARTIAL, 1 BLOCKED** (S4-40). Von den 80 Kriterien sind 19 **Urteile des Ohrs**; davon hat der Inhaber **2** gehört (S4-11.1, S4-13.1); die übrigen 17 sind höchstens `PARTIAL`.

**Warum nicht `PASS`:**

1. **BLOCKED: die 22 ursprünglichen Abnahmekriterien des Sprint-Masterplans** liegen weder im Repository noch im Paketordner (O-01). Ich habe sie nicht rekonstruiert und keine 22 Zeilen erfunden; die Kriterienliste führt eine einzige Zeile `S4-40.1` mit `BLOCKED`.
2. **Hören.** Nichts in diesem Sprint ist von mir gehört. Hörproben sind gebaut (`build/s438/listening/`), das Hörprotokoll (A-21) ist offen; Freigaben des Inhabers stehen in §9.
3. **Lizenz.** Von 132 Laufzeitklängen sind 117 `CLEAR` und 15 `REVIEW` (L21 Stable-Audio-3-Ambience ×5 bis zur Registrierung A-10, L30 Motorschleife ×3 bis A-12, L36 Publikum ×6, L37 Kerb ×1); 41 Dateien sind aus Gründen von Lizenz oder fehlendem Hörvermerk `PARTIAL` (`14-licenses.md` §9). Kein Hash weicht vom Manifest ab, **keine Herkunft ist unbekannt**.
4. **Kosten.** Die Audio-Rechenzeit je Bild liegt im Endstand **12 bis 50 % über dem Sprintanfang** (0,42 → 0,55 ms im vollen Feld, 0,43 → 0,64 ms auf Razorline Riot); die Optimierung von S4-39 hat davon ein Viertel bis ein Drittel zurückgenommen. Die Bildrate liegt in 8 von 10 verglichenen Szenarien innerhalb der Streuung; **AB-06 (−9,3 %) und AB-07 (−10,1 %) sind außerhalb** (§4). Die Ursache ist nicht getrennt (`NOT MEASURED`).
5. **Ein Ablauf der Abnahme ist durchgefallen:** der Fall `series` der Finale-Probe brach in **vier von vier** Versuchen bei den ersten Tasten ab (die Probe nennt diese Schwäche selbst; kein Audiobefund, aber auch kein Beleg auf dem Endstand, §7).
6. **Rollback:** der ganze Sprint und „zurück auf den Stand vor Paket N“ sind **exakt** getestet (40 von 40); ein einzelnes Paket lässt sich meist nicht sauber allein zurücknehmen (33 Pakete mit Konflikten in Code oder Assets; `16-rollback.md`).

**Was belegt ist:** Freeze: 1202 Dateien gegen die Basis geändert, 36 außerhalb der S4-Pfade, **alle einer benannten Ausnahme zugeordnet** (S4-E1…E7, A-13, die fünf Haken von S4-31, die vier Zeilen von S4-32); `game.project` trägt eine Zeile mehr (`max_sound_data = 160`, A-13). Kein vor Sprint 4 ausgelieferter Klang ist verändert oder entfernt. 0 audiobezogene Fehlerzeilen, 0 Skriptfehler, 0 übersteuerte Samples in allen gültigen Benchmarkläufen; die Lebenszyklus-Läufe (Kaltstart, Fünf-Strecken-Tour, Rennen mit Rewind) ohne Befund; alle zehn Smokes des Spiels bestanden (§7).

## 2. Was der Sprint geliefert hat (belegt)

Die Lieferung steht als Pakete in §3 (Titel, Kriterienstatus, Commits, Beleg). Der Umfang in Zahlen (VERIFIED, `final/commits-by-package.csv`, `final/freeze-audit.json`, `final/license-audit.json`):

* **124 Commits** in 40 Paketen (mit dem Werkzeug-Commit von S4-40; der Dokument-Commit von S4-40 kommt dazu), Basis `118b04c`; **1202 Dateien** gegen die Basis geändert; Audio unter `assets/audio` und `game/content/audio`: 116 hinzugefügt, 24 geändert (Manifeste, Banken), 2 entfernt (zwei Bank-Komponenten ohne Aufrufer).
* **132 Laufzeitklänge** im Bundle, davon **31 von Sprint 4 hinzugefügt** (15 Boxen- und Wandschläge, 6 Publikumsschwälle, 1 Kerb-Klang, 9 Musikstücke) und 101 aus der Basis; **kein vor Sprint 4 ausgelieferter Klang verändert**.
* **Engine- und Raumklang** (S4-10…15): Fahrdaten-Adapter, Motorschichten mit Lastwechsel, Stereo nach der Kamera, Voice-Steuerung, zwölf Fahrer mit Relevanz und Stimmenbudget; **Fahrphysik und Umgebung** (S4-16…19): Oberflächen- und Wettermatrix, Reifen/Drift/Bremsen, Sprünge, Kollisionen; **Boxenstopp** (S4-20/21); **die fünf Welten** (S4-22…26) und die Publikumsreaktionen (S4-27); **adaptive Musik** (S4-28…31: Zustände, Final Lap, CHASE, Podium/Finale); **Menüs, Mix und Optionen** (S4-32…35); **Formate, Lebenszyklus, Smoke, Benchmark** (S4-36…39).
* **Werkzeuge und Tests**: die Pipeline unter `tools/audio_pipeline/` mit ihren Python-Tests (`tests/test_*.py`) und den Lua-Prüfungen des echten Moduls (`tests/audio_*.lua`, `tests/music_*.lua`).
* **Grenzen:** keine native Erweiterung, kein FMOD, keine Änderung an Gameplay, Debugger oder Aufnahmen; jede Ausnahme ist in `00-scope-and-safety.md` §5/§7 benannt und in §9 aufgeführt.

## 3. Die 40 Pakete

Die Spalte „Kriterien“ ist der Stand der Kriterienliste (`final/criteria-ledger.csv`, Regeln im Kopf der Datei): ein Paket ist so gut wie sein schwächstes Kriterium. Die Berichte der Pakete selbst sagen teils etwas anderes: S4-03, S4-27 und S4-39 nennen sich `PARTIAL`, weil Vorlagen fehlen (AUDIO-01…15) oder der Pegel ungehört ist, obwohl ihre beiden Kriterien erfüllt sind; die Liste bewertet die Kriterien, nicht die Berichte.

| Paket | Titel | Kriterien | Commits | Beleg |
|---|---|---|---|---|
| S4-01 | Worktree, Projektregeln & Übergabeschnittstellen | **PASS** | `de443b57` | 00-scope-and-safety.md |
| S4-02 | Audioinventar & bestehende Soundarchitektur | **PASS** | `d543cc9d` `51c134ff` | 01-audio-audit.md, audio-routing-map.md |
| S4-03 | Spiel-Audio-Baseline & Testmatrix | **PASS** | `1ce92f42` `b22a90a3` `32f9f0d6` `8108711d` | 12-performance.md Teil I, baseline/ |
| S4-04 | GAF-Preflight & initialer Lizenzcheck | **PASS** | `972120ab` `f6d44c22` `2dffbd27` `bd2b6287` `383ab75d` `9ea6cace` `0b226c8c` | 02-game-audio-forge.md, 14-licenses.md |
| S4-05 | Sound-Gap-Matrix mit Prioritäten | **PASS** | `8dd024df` | 03-audio-assets.md, audio-gap-matrix.csv |
| S4-06 | Reproduzierbare GAF-Presets & Jobqueue | **PASS** | `07a1fe6e` | gaf-jobs.example.md, gaf-presets/ |
| S4-07 | SFX-Kandidaten gezielt produzieren | **PASS** | `7f4bbeea` `824650cd` `6781fecf` `a93d548a` `4a86daa4` `52c8c9f6` `f542c5b0` `b6c9369b` `80b9a5dc` `13c81425` | sfx-candidates/, recorded-sources/ |
| S4-08 | Metal-Musik-Kandidaten & Varianten | **PARTIAL** | `3ef1ed05` `e415c9fe` `e8c56c1c` | 09-adaptive-music.md §1-§9, music-candidates/ |
| S4-09 | Asset-Quality-Gate, Freigaben & Exporte | **PARTIAL** | `a30d5b32` `7c3624ea` `141fe59d` `b130974e` | approved-assets.csv, listening-approvals.json |
| S4-10 | Read-only Fahrdaten-Adapter | **PASS** | `a5846fd2` `f1dd8ab3` `677b8df7` | audio-state-contract.md, 04-engine-audio.md |
| S4-11 | Player-Engine-Loop & Layer-Grundgerüst | **PASS** | `d580753c` `ecc39a5a` | 04-engine-audio.md |
| S4-12 | Motor-Interpolation, Lastwechsel & optional Kart-Timbre | **PARTIAL** | `e1a8b59c` `a94122b6` | engine-tuning-notes.md |
| S4-13 | Kamerabezogenes Stereo-Raumklangmodell | **PASS** | `7ea8062c` `74d84bf1` | 05-spatial-audio.md |
| S4-14 | Defold-Voice-Control & Lebenszyklus | **PASS** | `23f1e5fe` `71c5d7cf` `c749ba14` | voice-lifecycle-test-results.md |
| S4-15 | Zwölf Fahrer: Relevanz & Voice-Budget | **PARTIAL** | `e14c5e83` `a70c4ebd` | 10-mixing.md |
| S4-16 | Oberflächen- und Wetteraudio-Matrix | **PASS** | `a9a34adf` `e8b0f5b6` `3ab7c538` `2a45e0db` `509d2886` | 06-tires-and-physics-sfx.md, surface-audio-matrix.csv |
| S4-17 | Reifenrollen, Drift & Bremsen | **PARTIAL** | `7b6f6140` `b9b3dad9` | 06-tires-and-physics-sfx.md |
| S4-18 | Sprung-, Flug- & Landegeräusche | **PASS** | `a2a7a2b7` `3ef33f74` `c22a0945` | 06-tires-and-physics-sfx.md |
| S4-19 | Kollisionen & Materialkontakte | **PARTIAL** | `e82d5adc` `1654a6e4` `bf3f368b` | 06-tires-and-physics-sfx.md |
| S4-20 | Boxenstopp: Sound-Event-Vertrag | **PASS** | `2ac8d790` `55e1ed17` | 07-pitstop-audio.md, pitstop-audio-event-contract.md |
| S4-21 | Boxenstopp: Synchronität, Raum & Mix | **PARTIAL** | `338291da` `ea991157` `1a3ce5da` `202727e2` | 07-pitstop-audio.md |
| S4-22 | Iron Chorus: Arena & Konzertpublikum | **PARTIAL** | `b5b25e84` | 08-metal-world-soundscapes.md §14 |
| S4-23 | Razorline Riot: aggressive Track-Sounds | **PARTIAL** | `c1ee8b03` `7d8db89f` `bb06551c` | 08-metal-world-soundscapes.md |
| S4-24 | Into the Cathedral: gotische Räumlichkeit | **PARTIAL** | `0ca6675b` | 08-metal-world-soundscapes.md §13 |
| S4-25 | Thunderforge: Schmiede & Maschinen | **PARTIAL** | `e52a201d` `b349ae56` `23aebf0b` `82c40c7f` `eda4a6ff` `8104d1ad` | 08-metal-world-soundscapes.md §15 |
| S4-26 | Frostfire Run: Wind, Schnee & Eis | **PARTIAL** | `291f94b8` `c6d161e2` `88e9310c` `e6d87d10` | 08-metal-world-soundscapes.md §17 |
| S4-27 | Publikumsreaktionen & Sprint-3-Audio-Handoff | **PASS** | `5a0f481d` `bb01dc39` | 08-metal-world-soundscapes.md §18, sprint3-audio-handoff.md |
| S4-28 | Musikzustände & vorhandenes Routing auditieren | **PASS** | `809d1529` `b278b3f0` | 09-adaptive-music.md §10, music-state-contract.md |
| S4-29 | Final Lap: musikalische Intensität | **PARTIAL** | `f5794b79` `4fabd1c9` `9e7afbe3` `aa11ee37` `b151881c` `d60a5d9f` `1ca7e5be` `f7e70728` | 09-adaptive-music.md §11 |
| S4-30 | CHASE: Duel-Mix & Anti-Pumping | **PARTIAL** | `eecf5233` `e6187c69` | 09-adaptive-music.md §12, 10-mixing.md §11 |
| S4-31 | Finish, Podium & Meisterschaftsabschluss | **PARTIAL** | `c707088f` `6a4010e2` `c0b0209e` `b3df3208` | presentation-audio-events.md, 09-adaptive-music.md §13 |
| S4-32 | Menü-, Fahrerwahl- & Riff-Rewind-Sounds | **PARTIAL** | `0be727d6` `7a213ad1` `f81716b1` | ui-audio-handoff.md |
| S4-33 | Soundgruppen, Routing & Pegelhierarchie | **PASS** | `f3451243` `87a8bcf9` | audio-bus-map.md |
| S4-34 | Dynamische Mix-Prioritäten & Peak-Schutz | **PARTIAL** | `bbb46fc3` `65c757f8` | 10-mixing.md §13 |
| S4-35 | Audiooptionen, Persistenz & Sprint-2-Handoff | **PASS** | `f4dcba85` `0d4810d4` `648cd98f` `e4959449` | 11-accessibility.md, sprint2-audio-settings-handoff.md |
| S4-36 | Game-Ready-Formats, Loops & Bundlegröße | **PARTIAL** | `9cbe29ae` `d40f9b13` `3341a34c` | 03-audio-assets.md §17, audio-runtime-manifest.csv |
| S4-37 | Ressourcen-/Szenen-Lifecycle & Leak-Regression | **PASS** | `49dbdf24` `9fa9a1e5` `a8438f09` | 13-qa-results.md Teil I |
| S4-38 | Sicherer Audio-Smoke-Test, Capture & Hörprotokoll | **PARTIAL** | `13b9d760` `3ad06dd1` `ec2c473c` | 13-qa-results.md Teil II, audio-captures/ |
| S4-39 | Radeon-890M-Benchmark & Voice-Stress | **PASS** | `67c43a61` `f09570d5` `896ddcdf` `a3c0da89` | 12-performance.md Teil II, benchmark*.csv |
| S4-40 | Fünf-Strecken-Abnahme, Lizenzen, Report & Rollback | **BLOCKED** | `41f10fc8` und der Dokument-Commit (`git log --grep "S4-40"`) | dieses Dokument, 13-qa-results.md Teil III, final/ |

## 4. Vorher / Nachher (S4-03 gegen den Endstand)

**Messbedingungen** (gleich für beide Arme; `build/s440/series_a/facts.json`, `series_c/facts.json`): *vorher* = Commit `b22a90a` (S4-03, die Baseline), frisch gebaut (Archiv-SHA-256 `b82d5dbd78fdfc95…`); *Endstand* = `HEAD` `a3c0da89` (Archiv `a65f0d590e9e0568…`, `game.project` mit `max_sound_data = 160`); **dieselbe Debug-Engine** (SHA-256 `a4a9d86d3dd0971e…`); Läufe **abwechselnd** vorher/nachher/nachher/vorher; Radeon 890M (`VK_DRIVER_FILES`, Beleg je Lauf: `gpu_proof`); `gamescope --backend headless` 1280×720, vsync und Bildbegrenzung aus, Qualität HIGH, Seed 731, zwölf Fahrer, Headliner, trocken; privater Netzwerk-Namensraum; Annahme nur bei ruhigem Rechner (≤ 12 % fremde Last); mindestens 3 gültige Läufe je Seite, Urteil „real“ erst bei Abstand über der Streuung (≥ 3 %). 29 + 33 gültige Läufe (Serie A: AB-01…05; Serie C: AB-06…AB-11), verworfene Versuche stehen in `status.jsonl` (gpu_proof, other_cpu_low, 9 × marker bei AB-11 vorher). Zahlen: Median der Läufe, Pfeil = außerhalb der Streuung (▲ schlechter, ▼ besser); `[n a/b]` = weniger als drei gültige Läufe.

| Szenario | Fall | fps | P99 ms | RSS MiB | Stimmen Spitze | Audio-Update ms | True Peak dBTP |
|---|---|---|---|---|---|---|---|
| AB-01 | twelve drivers, full field | 89.47 → 91.43 (2.2 %) | 23.23 → 22.62 (-2.6 %) | 411.0 → 415.1 (1.0 %) | 20 → 22 (10.0 %) | 0.424 → 0.546 (28.8 %) ▲ | -6.8 → -7.3 |
| AB-02 | other track: Razorline Riot | 90.61 → 86.05 (-5.0 %) | 21.93 → 25.15 (14.7 %) | 486.2 → 489.2 (0.6 %) | 23 → 22 (-4.3 %) | 0.429 → 0.642 (49.7 %) ▲ | -7.7 → -7.8 |
| AB-03 | other track: Into the Cathedral | 103.455 → 101.15 (-2.2 %) [n 2/3] | 20.115 → 20.95 (4.2 %) [n 2/3] | 300.85 → 303.6 (0.9 %) [n 2/3] | 21.0 → 20 (-4.8 %) [n 2/3] | 0.428 → 0.622 (45.3 %) [n 2/3] | -7.85 → -8.7 [n 2/3] |
| AB-04 | other track: Thunderforge | 76.85 → 84.5 (10.0 %) | 24.59 → 23.69 (-3.7 %) | 319.0 → 322.4 (1.1 %) | 23 → 23 (0.0 %) | 0.466 → 0.66 (41.6 %) ▲ | -9.7 → -8.8 |
| AB-05 | other track: Frostfire Run | 89.5 → 87.91 (-1.8 %) | 23.23 → 22.18 (-4.5 %) | 309.3 → 311.5 (0.7 %) | 23 → 20 (-13.0 %) | 0.395 → 0.572 (44.8 %) ▲ | -8.4 → -8.7 |
| AB-06 | single kart | 141.63 → 128.47 (-9.3 %) ▲ | 12.65 → 14.64 (15.7 %) ▲ | 391.1 → 396.2 (1.3 %) | 11 → 13 (18.2 %) | 0.253 → 0.315 (24.5 %) | -7.9 → -8.1 |
| AB-07 | injected drifts, landings, collisions, pause/resume | 92.93 → 83.53 (-10.1 %) ▲ | 21.44 → 24.03 (12.1 %) | 403.8 → 406.9 (0.8 %) | 19 → 16 (-15.8 %) | 0.429 → 0.609 (42.0 %) ▲ | -7.1 → -7.5 |
| AB-08 | menus, track select, race transition, music restart | 416.88 → 400.6 (-3.9 %) | 4.11 → 4.31 (4.9 %) | 150.0 → 150.6 (0.4 %) | — | — | -9.3 → -9.3 |
| AB-09 | final lap | 119.97 → 117.4 (-2.1 %) | 13.95 → 14.41 (3.3 %) | 397.9 → 403.7 (1.5 %) | 16 → 18 (12.5 %) | 0.327 → 0.365 (11.6 %) | -6.7 → -5.2 |
| AB-10 | pit stop with crew | 76.72 → 77.23 (0.7 %) | 24.71 → 24.39 (-1.3 %) | 399.1 → 404.4 (1.3 %) | 9 → 9 (0.0 %) | 0.334 → 0.405 (21.3 %) ▲ | -8.6 → -8.2 |

**Lesart (nur was die Zahlen tragen):**

* **Audio-Rechenzeit je Bild** (`audio_update_ms_mean`, Metrik `update_ms` des Spiels): im Endstand **höher** als im Sprintanfang, in allen Rennszenarien (+12 bis +50 %; außerhalb der Streuung in AB-01, 02, 04, 05, 07, 10; AB-03 hat vorher nur zwei gültige Läufe). Das ist der Preis der neuen Module (Fahrdaten der zwölf Fahrer, Relevanz, Reifen, Welten, Musikplan). Es sind **0,04 bis 0,22 ms je Bild**, 0,4 bis 2 Prozent eines 11-ms-Bildes (`12-performance.md` §16). Die Optimierung A-22 (S4-39) hat im selben Werkzeug −11…−15 % erreicht; diese Serie stellt den Endstand (mit Optimierung) neben den Sprintanfang.
* **Bildrate/Bildzeit:** in AB-01…05, 08, 09, 10 liegen alle Unterschiede **innerhalb der Streuung**. **AB-06 (ein Kart: 141,6 → 128,5 fps, −9,3 %, P99 +15,7 %) und AB-07 (Drifts/Landungen/Kollisionen/Pause: 92,9 → 83,5 fps, −10,1 %) sind außerhalb der Streuung schlechter.** In S4-39 lagen dieselben Szenarien innerhalb der Streuung (AB-06 +5,3 %); die Ursache dieser Abweichung ist **nicht getrennt** (Audio-Modul, Maschinenzustand zwischen den Serien; `NOT MEASURED`). Wer die Rate absichern will, wiederholt AB-06/AB-07 (Befehl in §19 von `13-qa-results.md` Teil III).
* **Stimmen:** verwaltete Spitze 9 bis 23 von 33 (Deckel des Dienstes), gleichzeitige Stimmen 6 bis 19; Details §6.
* **RAM:** +0,4 … +1,5 % (1 … 6 MiB) in allen Szenarien; **Ladezeit** bis Rennstart unverändert (±0,1 s).
* **Fehler:** `audio_problem_lines` 0, `script_errors` 0, `rec_clipped_samples` 0 in jedem gültigen Lauf.
* **Lautheit der Aufnahme im Messfenster** (nachher): −22,3 bis −23,6 LUFS im Rennen, **Final Lap −20,2 LUFS** (lauter; S4-29: die Musik steigt in der letzten Runde), Menü −26,7; True Peak höchstens **−5,2 dBTP** (Final Lap).
* **Nicht gemessen:** AB-11 vorher (das Szenario setzt die Feldprobe von S4-15 voraus, die der Sprintanfang nicht hat: 9 von 9 Versuchen ohne Marker; der Vergleich mit dem Stand `old` von S4-15 steht in S4-39, `12-performance.md` §12); AB-12 (11 Runden, 700-s-Fenster, nur in S4-39 gefahren); Release-Engine, Windows, Web, Steam Deck, kalter Cache (O-24, O-26).
* **Absolute Zahlen** sind mit S4-03 nicht vergleichbar (anderes Fenster, Bildrate nicht gedeckelt; O-25); verglichen wird nur innerhalb einer Serie.

Vollständige Tabelle (12 Messgrößen je Szenario, Min–Max, n, Hashes der Archive): `final/benchmark-final.csv`.

## 5. Assetlisten

**Die Laufzeitklänge des Spiels, Datei für Datei: `final/asset-list.csv`** (132 Zeilen: Bundle-Pfad, Quelle, Klasse, Codec, Dauer, ob in der Basis, SHA-256, Hash gleich Manifest, Lizenzzeile und -stufe, Modell oder Aufnahme, Hörstand, Lizenztext im Repository, Urteil). Zusammenfassung:

| Zeile | Gruppe | Dateien | davon von Sprint 4 | Stufe | Nutzung kommerziell |
|---|---|---:|---:|---|---|
| L20 | Musik, erzeugt mit ACE-Step (MIT) | 21 | 9 | CLEAR | ja (Lizenzlage) |
| L21 | Ambience, erzeugt mit Stable Audio 3 | 5 | 0 | REVIEW | nur nach Klärung von L13 |
| L30 | Motorschleifen (OpenGameArt, CC0) | 3 | 0 | REVIEW | ja (CC0) |
| L31 | Effekte (Brian MacKenzie u. a., CC0) | 53 | 0 | CLEAR | ja |
| L32 | Kenney Impact Sounds (CC0) | 15 | 15 | CLEAR | ja |
| L34 | eigene Effekte der Projektmitwirkenden (CC0-1.0) | 28 | 0 | CLEAR | ja |
| L36 | Publikumsschwälle (Freesound, CC0) | 6 | 6 | REVIEW | ja (CC0) |
| L37 | Kerb-Klang (Freesound, CC0, Rezept) | 1 | 1 | REVIEW | ja (CC0) |

* **Klassen:** long 7, loop 35, music 11, music-loop 10, one-shot 69. Alle 132 sind Ogg Vorbis (44,1 kHz; Effekte mono, Musik stereo; `03-audio-assets.md` §17).
* **Hörstand je Datei:** released before Sprint 4 72, owner approved 2026-11-23 28, provisional 19, no review record 12, owner approved, provisional 1. „Released before Sprint 4“ heißt: von Sprint 3 oder früher ausgeliefert, damals im Vergleich gehört; „owner approved 2026-11-23“: `listening-approvals.json` (7 Publikumsschnitte, 15 Kenney-Einschläge) bzw. die Musik von S4-08; „provisional“: „erstmal freigegeben“ (2026-11-24) oder eingebaut vor dem Hören.
* **Urteil je Datei:** 91 `PASS`, 41 `PARTIAL` (Gründe in `14-licenses.md` §9.2: 5 Lizenzstufe REVIEW bei Stable Audio, 3 bei den Motorschleifen, 6 Publikum, 1 Kerb, 14 Musikstücke ohne Hörurteil, 12 ohne Prüfvermerk). **Keine Datei trägt ein `PASS`, deren Lizenz `REVIEW` oder deren Hören offen ist.**
* **Hash:** alle 132 gleich dem Manifest (`hash_matches_manifest`); Lizenztext im Repository für alle 132.
* **Kapazität:** `./tools/riff-capacity check` im Lauf (`build/s440/b/capacity.log`, Rückgabewert 0): Gesamturteil **`UNKNOWN`**: für `sound.max_sound_instances` (A-01: 48, Belegung nicht durch das Kapazitätsmodell bewiesen; gemessen: höchstens 37 von 48 im ungünstigsten Fall, 23 verwaltete Spitze in dieser Serie), für die Partikel-, Ressourcen- und Rig-Grenzen gibt es keinen Beleg in beide Richtungen; die Prüfung nennt keine Überschreitung. `max_sound_data = 160` (A-13) trägt 131 gleichzeitig ladbare Klangdateien (S4-36, A-02).


## 6. Voice-Spitzen

Grenzen (Beleg `game.project`, `game/core/audio/voices.lua`, `10-mixing.md` §13): Defold `max_sound_instances = 48`; der Dienst verwaltet **höchstens 33** Stimmen (sfx 20, ambience 11, ui 2, music 3), dazu höchstens 4 direkte Aufrufer: **37 von 48** im ungünstigsten Fall; `max_sound_data = 160`.

Gemessen im Endstand (Median der Läufe, vorher → Endstand; `final/benchmark-final.csv`):

| Szenario | Fall | gleichzeitige Stimmen (Max) | verwaltete Spitze (von 33) | Schleifen (Max) |
|---|---|---:|---:|---:|
| AB-01 | twelve drivers, full field | 14 → 15 | 20 → 22 | 14 → 15 |
| AB-02 | other track: Razorline Riot | 17 → 16 | 23 → 22 | 16 → 15 |
| AB-03 | other track: Into the Cathedral | 16.0 → 15 | 21.0 → 20 | 15.0 → 14 |
| AB-04 | other track: Thunderforge | 16 → 17 | 23 → 23 | 16 → 15 |
| AB-05 | other track: Frostfire Run | 21 → 19 | 23 → 20 | 20 → 18 |
| AB-06 | single kart | 10 → 12 | 11 → 13 | 9 → 9 |
| AB-07 | injected drifts, landings, collisions, pause/resume | 14 → 13 | 19 → 16 | 13 → 13 |
| AB-09 | final lap | 16 → 18 | 16 → 18 | 12 → 13 |
| AB-10 | pit stop with crew | 8 → 6 | 9 → 9 | 7 → 6 |

* **Höchster gemessener Wert dieses Laufs: 23 verwaltete Stimmen (Thunderforge)**, 19 gleichzeitige (Frostfire Run); damit **keine Voice-Ablehnung** und kein Erreichen des Deckels (die Lebenszyklus-Läufe zählen 0 Fehlstarts und 0 nicht erfasste Stimmen).
* **Stresstests in der Engine aus den Paketen** (nicht in dieser Serie wiederholt): zwölf Fahrer, elf Rivalen scripted: verwaltet 16 von 33 (`10-mixing.md` §7.3); AB-11 in S4-39: höchstens 21 von 48; 11-Runden-Rennen (AB-12, S4-39): 16.
* **Am Ende jedes Laufs** sind die Stimmen frei: die Journeys enden mit 1 Stimme (Menümusik), 0 nicht erfasst; nach „Entladen“ 0 Stimmen (S4-37, S4-38).

## 7. Fünf-Strecken-Abnahme (Ende-zu-Ende)

**Matrix:** 48 Zellen: 1 FAIL, 47 PASS (`final/acceptance-matrix.csv`, mit Methode und Detail je Zelle; Rohdaten `final/e2e-results.json`). Ausgeführt am 2026-11-29 auf dem Endstand, Debug-Engine, Radeon 890M; alle Läufe durch `build/s440/chain_d.sh` und `rerun.sh` (Skripte nicht im Repository; die Befehle stehen in `13-qa-results.md` Teil III §19).

| Bereich | Anforderung | Ergebnis | Beleg |
|---|---|---|---|
| Strecke Iron Chorus | Rennen mit zwölf Fahrern, Autopilot, 120 s, echte Mischung | **PASS** | final/benchmark-final.csv (series_a) |
| Strecke Iron Chorus | Rennen, Pause, Fortsetzen, Neustart, Verlassen: Lebenszyklus ohne Rest | **PASS** | final/e2e-results.json lifecycle.tour |
| Strecke Iron Chorus | Regeln des Klangprofils der Welt (S4-23) | **PASS** | final/e2e-results.json worlds |
| Strecke Razorline Riot | Rennen mit zwölf Fahrern, Autopilot, 120 s, echte Mischung | **PASS** | final/benchmark-final.csv (series_a) |
| Strecke Razorline Riot | Rennen, Pause, Fortsetzen, Neustart, Verlassen: Lebenszyklus ohne Rest | **PASS** | final/e2e-results.json lifecycle.tour |
| Strecke Razorline Riot | Regeln des Klangprofils der Welt (S4-23) | **PASS** | final/e2e-results.json worlds |
| Strecke Into the Cathedral | Rennen mit zwölf Fahrern, Autopilot, 120 s, echte Mischung | **PASS** | final/benchmark-final.csv (series_a) |
| Strecke Into the Cathedral | Rennen, Pause, Fortsetzen, Neustart, Verlassen: Lebenszyklus ohne Rest | **PASS** | final/e2e-results.json lifecycle.tour |
| Strecke Into the Cathedral | Regeln des Klangprofils der Welt (S4-23) | **PASS** | final/e2e-results.json worlds |
| Strecke Thunderforge | Rennen mit zwölf Fahrern, Autopilot, 120 s, echte Mischung | **PASS** | final/benchmark-final.csv (series_a) |
| Strecke Thunderforge | Rennen, Pause, Fortsetzen, Neustart, Verlassen: Lebenszyklus ohne Rest | **PASS** | final/e2e-results.json lifecycle.tour |
| Strecke Thunderforge | Regeln des Klangprofils der Welt (S4-23) | **PASS** | final/e2e-results.json worlds |
| Strecke Frostfire Run | Rennen mit zwölf Fahrern, Autopilot, 120 s, echte Mischung | **PASS** | final/benchmark-final.csv (series_a) |
| Strecke Frostfire Run | Rennen, Pause, Fortsetzen, Neustart, Verlassen: Lebenszyklus ohne Rest | **PASS** | final/e2e-results.json lifecycle.tour |
| Strecke Frostfire Run | Regeln des Klangprofils der Welt (S4-23) | **PASS** | final/e2e-results.json worlds |
| Zwölf Fahrer | ein ganzes Rennen mit zwölf Fahrern bis zur Flagge, Ergebnisse, Neustart | **PASS** | final/e2e-results.json lifecycle.finish |
| Fahrer mika_blaze | eigenes Motorprofil (heavy, Kart hard_rock_kart), hörbar nach der Rangfolge des Feldes | **PASS** | final/e2e-results.json validate |
| Fahrer kira_pulse | eigenes Motorprofil (light, Kart pulse_kart), hörbar nach der Rangfolge des Feldes | **PASS** | final/e2e-results.json validate |
| Fahrer tex_rivers | eigenes Motorprofil (standard, Kart backroad_kart), hörbar nach der Rangfolge des Feldes | **PASS** | final/e2e-results.json validate |
| Fahrer nia_solara | eigenes Motorprofil (light, Kart indie_pop_kart), hörbar nach der Rangfolge des Feldes | **PASS** | final/e2e-results.json validate |
| Fahrer rhythm_kaur | eigenes Motorprofil (heavy, Kart dance_fusion_kart), hörbar nach der Rangfolge des Feldes | **PASS** | final/e2e-results.json validate |
| Fahrer zoe_volt | eigenes Motorprofil (light, Kart drum_bass_kart), hörbar nach der Rangfolge des Feldes | **PASS** | final/e2e-results.json validate |
| Fahrer jax_monroe | eigenes Motorprofil (standard, Kart punk_rock_kart), hörbar nach der Rangfolge des Feldes | **PASS** | final/e2e-results.json validate |
| Fahrer luca_moretti | eigenes Motorprofil (standard, Kart italo_disco_kart), hörbar nach der Rangfolge des Feldes | **PASS** | final/e2e-results.json validate |
| Fahrer leo_cruz | eigenes Motorprofil (standard, Kart latin_pop_kart), hörbar nach der Rangfolge des Feldes | **PASS** | final/e2e-results.json validate |
| Fahrer sage_chen | eigenes Motorprofil (heavy, Kart lofi_kart), hörbar nach der Rangfolge des Feldes | **PASS** | final/e2e-results.json validate |
| Fahrer valen_koa | eigenes Motorprofil (standard, Kart percussion_kart), hörbar nach der Rangfolge des Feldes | **PASS** | final/e2e-results.json validate |
| Fahrer imani_reed | eigenes Motorprofil (heavy, Kart neo_soul_kart), hörbar nach der Rangfolge des Feldes | **PASS** | final/e2e-results.json validate |
| Menü/Controller | Hauptmenü, Einstellungen, Streckenwahl mit der Tastatur | **PASS** | build/s440/b/s_menu-smoke.log |
| Menü/Controller | dieselben Menüs mit dem Controller | **PASS** | build/s440/b/s_menu-gamepad-smoke.log |
| Menü/Controller | Eingabe im Rennen (Tastatur und Controller) | **PASS** | build/s440/b/s_input-smoke.log |
| Menü/Controller | die drei neuen Audiooptionen bleiben nach einem Neustart bestehen | **PASS** | build/s440/b/s_settings-save-smoke.log |
| Menü/Controller | Menüklänge: Tippen, Halten, gesperrter Eintrag, Zurück: kein Klickspam (Governor) | **PASS** | final/e2e-results.json ui_flow |
| Menü/Controller | Kaltstart: Intro, Titel, Hauptmenü, Einstellungen, Credits, Beenden ohne Rest | **PASS** | final/e2e-results.json lifecycle.boot |
| Boxenstopp | ein echter Stopp des Spielers: Ankunft, Service mit Mannschaft, Ausfahrt, Töne am sichtbaren Vorgang | **PASS** | final/e2e-results.json pit |
| Boxenstopp | Boxenstopp-Probe von Sprint 1 (Tastatur) | **PASS** | build/s440/b/s_pit-probe.log |
| Boxenstopp | Boxenstopp-Probe von Sprint 1 (Controller) | **PASS** | build/s440/b/s_pit-gamepad-probe.log |
| Rewind | Riff-Rewind-Angebot, Wiedergabe, Bedienung | **PASS** | build/s440/b/s_rewind-access-smoke.log |
| Rewind | Rewind-Angebot, Wiedergabe, Speichern im echten Lauf: Töne enden, kein Rest | **PASS** | final/e2e-results.json lifecycle.finish |
| Siegerehrung | Siegerehrung (Podium, Zielfoto, Tastenwiederholung) | **PASS** | build/s440/flows/new |
| Meisterschaft | Finale der Meisterschaft (Rückblick, Überspringen, Serie) | **FAIL** | build/s440/flows/new |
| Siegerehrung | Ergebnis und Tabelle nach dem Rennen | **PASS** | build/s440/flows/new |
| Siegerehrung | je Moment ein Stinger, der Jubel, nichts doppelt, bis zum Überspringen | **PASS** | final/e2e-results.json flows |
| Meisterschaft | Meisterschaft von der Wahl bis zur Wertung | **PASS** | build/s440/b/s_championship-smoke.log |
| Koop | Meisterschaft/Rennen zu zweit (Koop) | **PASS** | build/s440/b/s_coop-smoke.log |
| Rennen | Laufzeit-Probe: Rennen mit Fahrern, Runden, Ziel | **PASS** | build/s440/b/s_smoke.log |
| Gesamt | Vollvalidierung (Lua-Module, Python-Tests, Freeze, Kapazität) | **PASS** | build/s440/b/validate.log |
| Gesamt | Kapazitätsprüfung der Soundlimits (game.project) | **PASS** | build/s440/b/capacity.log |

**Wie die Zellen zustande kamen und was sie nicht belegen:**

* **Fünf Strecken** (je drei Zellen: Rennen, Lebenszyklus, Weltmischung): zwölf Fahrer, Autopilot, 120-s-Fenster mit echter Endmischung; die Lebenszyklus-Tour fährt alle fünf Strecken zweimal (10 Wechsel, 308 Messpunkte), `world_mix.py check` je Strecke („WORLD MIX … PASS“).
* **Zwölf Fahrer:** je Fahrer geprüft, dass sein Kart ein eigenes Motorprofil trägt (`racers.json` `audio_profile`) und die Rangfolge des Feldes (`tests/audio_field_relevance.lua` in `./tools/validate`); **gehört hat keiner einen Fahrer-Klang einzeln.**
* **Menü/Controller:** `menu-smoke`, `menu-gamepad-smoke`, `input-smoke`, `settings-save-smoke` und die Menüklänge mit dem Governor (`ui_flow_probe.py`, 21 Messpunkte). **Boxenstopp:** `pit-probe`, `pit-gamepad-probe` und ein vollständiger Spielerstopp (`pit_stop_run.py`, sechs Klänge, alle Zustände, 0 verweigert). **Rewind:** `rewind-access-smoke` und das Rennen mit Angebot, Wiedergabe und Speichern (`life_journey.py finish`, 12 Bildschirme).
* **Siegerehrung/Finale/Meisterschaft:** `finish_call_probe.py` (9 Fälle, 32 Prüfungen), `results_standings_probe.py` (2 Fälle, 15 Prüfungen), `demo_finale_probe.py` (**recap und skip bestanden; `series` in 4 von 4 Versuchen abgebrochen**), `championship-smoke`; die Stinger werden gegen den Engine-Fixture von S4-31 verglichen (13 Fälle, 0 Abweichungen, 0 verworfen).
* **Zwei Wiederholungen mit Grund** (beide in `build/s440/b/*_try*.log` und `failed_first_try/`): (1) die erste Kette scheiterte an **meinem** Skript (eine Shell-Funktion unter `timeout`; der Radeon-Vulkan-Lader, der unter xvfb nicht präsentieren kann); (2) die Finish-Proben brauchen einen virtuellen Schirm von 1280×720 (`-s "-screen 0 1280x720x24"`, wie `tools/defold`), mit dem Standard von 640×480 bricht `plain` an der Pixelprobe der Plakette ab („image index out of range“). Danach liefen alle bis auf `series`.
* **Nicht getestet:** Co-op und Rewind-Wiedergabe für die Welten S4-22/25/26/27 in der Engine (O-28); Hören (nichts); Release-Engine, Windows, Web, Steam Deck.

## 8. Bugs

**Behoben im Sprint** (Beleg im Paketdokument; vollständige Liste `15-open-issues.md` §7): gespiegelter Stereo-Schwenk aller Positionsklänge (S4-13); `session.seed` fehlte in Proben mit Wetter (S4-E6); die Rennmusik blieb nach dem Verlassen in die Streckenwahl als Menümusik (S4-37 §4, stammt aus Sprint 3); die Fahrerwahl spielte zwei Klänge je Schritt (S4-32 G-09); Stummschaltung startete Stimmen (U-06); der Ergebnis-Chime wurde beim Rückweg ein zweites Mal gespielt (U-08); 7 nie beantwortete Stopps → 0 (S4-14); fünf maskierte Ambience-Ebenen und zwei falsche Warnungen auf Thunderforge (S4-25); die Schmiede lief aus Stimmen (S4-25); Regen und Schnee waren in der Engine nicht messbar (S4-26); der gespeicherte Mute des PipeWire-Stroms machte das Spiel stumm (A-20); eine Methodenlücke der Benchmark-Serie (S4-39).

**In S4-40 gefunden** (nichts davon ist ein Spielfehler, alles ist offen oder Werkzeug):

| ID | Befund | Stand |
|---|---|---|
| B-40-1 | **`demo_finale_probe.py series`** bricht auf dem Endstand in 4 von 4 Versuchen bei den ersten Tasten ab („no engine acknowledgement of Return“ bzw. Zeitüberschreitung der Szene `showcase`); die Probe nennt die Schwäche im eigenen Kopf (2 von 4 erste Versuche) | **offen**, Sprint-2-Probe, nicht geändert; O-31 |
| B-40-2 | **AB-06 und AB-07**: Bildrate −9,3 % und −10,1 % außerhalb der Streuung (in S4-39 innerhalb) | **offen, Ursache nicht getrennt**; O-32 |
| B-40-3 | **`finish_call_probe.py`**: die Pixelprobe der Plakette setzt einen 1280×720-Schirm voraus; mit dem xvfb-Standard von 640×480 bricht `plain` ab | Werkzeug; die Befehle von `presentation-audio-events.md` §9 und Teil III nennen jetzt den Schirm |
| B-40-4 | **`pit_stop_run.py`** startet unter `gamescope --backend headless` kein Xwayland („needs a running Wayland session“); es läuft nur in der Sitzung des Schreibtischs | Werkzeug, dokumentiert (Teil III §17) |
| B-40-5 | Lebenszyklus-Tour mit **10 Wechseln**: die Prozessspeicher-Regel (braucht 9 Zyklen nach dem Aufwärmen) ist nicht anwendbar; der zweite Besuch liegt höher (518 bis 608 MiB, wie in S4-37 §3.1) | `NOT MEASURED` als Trend; O-33 |
| B-40-6 | **Rücknahme einzelner Pakete**: 33 von 40 Paketen konflikten in Code oder Assets mit späteren; nur der ganze Sprint und „zurück auf den Stand vor Paket N“ sind exakt | dokumentiert (`16-rollback.md`), keine Änderung am Spiel |
| B-40-7 | Die **erste Messkette** von S4-40 scheiterte an meinem Skript (Shell-Funktion unter `timeout`, Vulkan-Lader unter xvfb); die Ergebnisse dieses Versuchs sind **nicht** verwendet, die Protokolle liegen in `build/s440/failed_first_try/` | behoben, nichts im Spiel betroffen |

**Offen aus früheren Paketen:** O-18 (Cathedral-Schleife springt am Wrap um 15,9 dB), O-22 (Lautheit der Aufnahme −0,2 LU im Endstand), O-23 (F-13), O-29 (Zählung der Stopps), O-30 (Dokumentetikett).

## 9. Freigaben

Hier steht, **was der Inhaber freigegeben oder entschieden hat**, mit Datum und seinem Wortlaut, wo er ihn gesagt hat (Quelle `00-scope-and-safety.md` §5/§7, `listening-approvals.json`). Nichts davon ist von mir „gehört“.

| Freigabe | Gegenstand | Stand |
|---|---|---|
| A-04, S4-E7 | drei Audio-Optionen in `schema.lua` (Sprint 2), 2026-11-27 („hast meine Freigabe“) | erteilt, übernommen |
| A-09 | GAF-Lizenzdokumentation, lokaler Commit `96e6425` | erledigt (lokal, nicht gepusht) |
| A-11, S4-E1 | „Powered by Stability AI“ im Abspann, 2026-11-22 | angewendet; Sichtprüfung im Spiel offen (O-10) |
| A-13 | `game.project` `max_sound_data = 160`, 2026-11-24 („freigegeben“) | erteilt, angewendet |
| A-17 | `groove_ready` bleibt der Klang der Freigabe aus der Box, 2026-11-25 („überlasse ich dir die entscheidung“) | entschieden |
| A-18, S4-E5 | Mannschaft des zweiten Menschen im Co-op, 2026-11-25 | entschieden, umgesetzt |
| A-20 | Mute des Stroms `dmengine` aufgehoben, 2026-11-28 („ist alles freigegeben“) | erteilt, angewendet; Bestätigung „Ton da“ offen (O-05) |
| A-22 | Optimierung der Audio-Rechenzeit, 2026-11-28 („alles freigabe und wenn du was hast bitte optimieren und fixen“) | erteilt, umgesetzt (−11…−15 %) |
| S4-E2, S4-E3, S4-E4, S4-E6 | erzeugte Dateien der Registry (S4-E2), `audio_profile` der Karts (S4-E3), Klang der Rewind-Wiedergabe (S4-E4, „ja gebe ich frei“ 2026-11-24), Probenseed (S4-E6) | benannte Freeze-Ausnahmen, im Freeze-Audit je Datei zugeordnet |
| Hörfreigaben | 7 Publikumsschnitte, 15 Kenney-Einschläge, 7 Musikstücke (2026-11-23); S4-11 „passt“; S4-13 „ist freigegeben die hörprobe“; vorläufig „erstmal freigegeben“ 2026-11-24 (S4-12, S4-15, Kerb) | `listening-approvals.json`, `approved-assets.csv` |
| **Offen** | A-01/02/03/05/07/08 (`OPEN`, kein Bedarf belegt), **A-10** (Registrierung), **A-12** (Motorschleife), **A-14/15/16/19** (Klänge, Entscheidungen), **A-21** (Hörprotokoll) | siehe §12 |
| **Neu in S4-40** | Bestätigung der fünf Haken von S4-31 und der vier Zeilen von S4-32 (Sprint-2-Dateien, bisher „gemeldet, nicht erfragt“) | **offen** (O-17); kein neuer Freeze-Eingriff in S4-40 |

## 10. Lizenzen

Gesamtstand: **`PARTIAL`** (`14-licenses.md` §9, `final/license-audit.json`). Die erneute Prüfung des Laufzeit-Manifests (132 Klänge) ergab: Herkunft **bekannt** für alle 132 (Quelle, Modell mit Version oder Aufnahme/Rezept), Lizenztext im Repository für alle 132, Hash gleich dem Manifest für alle, kein vor Sprint 4 ausgelieferter Klang verändert.

| Zeile | Quelle / Modell | Stufe | Erlaubte Nutzung | Dateien |
|---|---|---|---|---:|
| L20 | Musik, ACE-Step 1.5 XL turbo (MIT; Ausgaben von der Lizenz nicht eingeschränkt) | CLEAR | kommerziell | 21 |
| L21 | Stable Audio 3 (`sa3.cpp`), Ambience | **REVIEW** | nur nach Klärung von L13 (Registrierung bei Stability AI, A-10) | 5 |
| L30 | Motorschleife `loop_0.wav` (OpenGameArt, CC0, Herkunftskette nicht abschließend belegt) | **REVIEW** | CC0 (A-12 offen) | 3 |
| L31 | Effekte, CC0 (Seite zeigt CC0) | CLEAR | kommerziell | 53 |
| L32 | Kenney Impact Sounds (CC0, License.txt in beiden Archiven) | CLEAR | kommerziell | 15 |
| L34 | Effekte der Projektmitwirkenden (CC0-1.0) | CLEAR | kommerziell | 28 |
| L36 | Publikumsschwälle (Freesound, CC0; Zustimmung des Inhabers) | **REVIEW** | CC0 | 6 |
| L37 | Kerb-Klang (Freesound 62652 u. a., CC0; Rezept `kerb-candidates.json`) | **REVIEW** | CC0, vorläufig | 1 |

* **Nicht im Spiel, bewusst:** L04 (BLOCKED, kein Bestandteil des Spiels), L22 (AceMusic-Nutzungsbedingungen).
* **Pflichten:** „Powered by Stability AI“ im Abspann (A-11, angewendet); Notiz zu Stable Audio 3; `THIRD_PARTY_NOTICES.txt` und `assets/licenses/registry.json` erzeugt (S4-E2).
* **Kein Rechtsrat.** Die urheberrechtliche Bewertung KI-erzeugter Musik (L20) ist nicht Teil der Prüfung (O-12). Alles, was in der Tabelle nicht `CLEAR` heißt, ist hier nicht als freigegeben behauptet.

## 11. Rollback

Vollständig in `16-rollback.md` (Tabelle je Paket mit den Commit-Hashes, Regeln, Zustand außerhalb des Repositorys, Asset-Manifest, funktionaler Versuch). Kern:

* **Der Branch ist nur lokal; nichts ist gepusht oder in `demo`/`main` gemergt. Der sicherste Rollback des Sprints ist, ihn nicht zu mergen.**
* **Ganzer Sprint:** `git revert --no-commit 118b04c..HEAD` nimmt alle 124 Commits sauber zurück; der Baum ist danach **identisch mit der Basis** (0 Dateien weichen ab). Getestet als Text in einem Wegwerf-Klon ohne Arbeitsbaum (`final/rollback-check.json`).
* **Zurück auf den Stand vor Paket N** (alle Commits ab N, neu nach alt): **40 von 40 Paketen exakt** (Baum nach jedem Schritt gleich dem Baum vor dem Commit).
* **Ein einzelnes Paket allein:** nur 2 Pakete sauber (S4-39, S4-40, die letzten), 5 mit Konflikten nur in Dokumenten, **33 mit Konflikten in Code oder Assets** (spätere Pakete bauen auf denselben Dateien). Die Abhängigkeiten stehen je Paket in der Tabelle.
* **Funktionaler Versuch:** S4-39 zurückgenommen, alle 27 Lua-Audio-Tests im zurückgenommenen Baum grün; **für die übrigen 38 Pakete ist nicht getestet, dass das Spiel danach baut und läuft.**
* **Zustand außerhalb des Repositorys:** der aufgehobene Mute des Stroms `dmengine` (A-20), der lokale GAF-Commit `96e6425` (A-09), zwei lokale Master-WAVs (S4-29), `game.project` (eine Zeile; **nur zusammen mit den Klängen** zurücknehmen, sonst überschreitet das Bundle das Standardlimit 128, `16-rollback.md` §4).

## 12. Offene Punkte und was nötig ist, um aus `PARTIAL` ein `PASS` zu machen

Das Dokument mit allen 33 Punkten, Quelle und Zuordnung zu Sprint 5/6/7: **`15-open-issues.md`** (O-01 … O-33). Was nötig ist, um aus `PARTIAL` ein `PASS` zu machen, in der Reihenfolge, in der es am meisten schließt:

| Schritt | Wer | Schließt |
|---|---|---|
| Den Masterplan mit den **22 Kriterien** ablegen; ich ordne jedes einer Zeile der Kriterienliste zu | Inhaber | O-01 (der einzige BLOCKED) |
| **Hörprotokoll** (A-21: Kopfhörer, Lautsprecher, Mono, längere Sitzung) und `listening-answers.json`; je Hörprobe ein Urteil | Inhaber | O-04, O-05, O-06, O-07 (17 der 19 Ohr-Kriterien, 14 ungehörte Musikstücke, Kerb) |
| **A-10** Stability-AI-Registrierung (Datum nennen); **A-12** Motorschleife annehmen oder neu erzeugen | Inhaber | O-03, O-08 (L21, L30 → CLEAR) |
| **A-14/15/16/19** (Klänge für Recovery, Kart gegen Kart, Rewind-Wiedergabe, Boxenlimiter) entscheiden | Inhaber | O-13…O-16 |
| **O-17** die fünf Haken (S4-31) und vier Zeilen (S4-32) in Sprint-2-Dateien bestätigen | Inhaber | O-17 |
| **AB-06/AB-07** wiederholen, Ursache der −9…−10 % trennen; **AB-11** mit dem Stand `old` | ich, mit freiem Rechner | O-32 |
| Stabilen Tastenstart der Probe `demo_finale series` (Sprint 2) und Wiederholung auf dem Endstand | Sprint 2 / ich | O-31 |
| Release-Engine, Windows, Web, Steam Deck, kalter Cache | Sprint 7 | O-24, O-26 |

**Trennung nach Sprint 5 bis 7** (Zuordnung ein Vorschlag, nicht beschlossen): *Sprint 5 (Gameplay)*: O-13, O-15, O-16, die KI, die in natürlichen Rennen nicht zum Boxenstopp fährt; *Sprint 6 (Debugger/Aufnahmen)*: der Recorder nimmt unter Linux kein Audio auf; *Sprint 7 (Demo-Gesamtprüfung)*: das Hören der ganzen Demo, Release-Messung, Plattformen; *Sprint 2/3 (Übergabe)*: H-1…H-3, Probe-Korrektur `settings-save-smoke`, Mono-Mix der Musik. Sprint 4 hat Gameplay, Debugger und Aufnahmen nicht angefasst (Freeze-Audit).
