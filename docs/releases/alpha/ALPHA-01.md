# ALPHA-01 — Scope, Audit & Feature Freeze

Datum: 2026-11-29 · Branch `demo` · **Baseline-Commit `18fc682a07bdef6d9d1607eae2e2c8bde5d4600d`** („Sprint 4: Game Audio Forge & immersive racing audio (S4-01 to S4-40) (#3)“, Eltern `118b04c6` = Sprint 3).

**WP-Status: PASS mit Auflagen** (zuvor BLOCKED an G01). Der Inhaber hat die sieben offenen Entscheidungen am 2026-11-29 an Claude zurückgegeben („wenn du da selbstständig was machen kannst, dann mach das“); sie sind unten (§7) **gemäß Vorschlag übernommen**, soweit Claude sie treffen kann. E-5 (Windows-/Controller-Tester) braucht einen Menschen und bleibt offen; Sprint 4 ist weiterhin `PARTIAL` und seine Reste laufen als Alpha-Gates weiter (B-01…B-05 in [defects.md](defects.md)). Das Einfrieren (§5) gilt damit als beschlossen. Geändert wurde nur `tests/test_audio_final.py` (E-7); sonst nur Dokumentation. Nichts committet.

Artefakte in diesem Ordner: [scope-matrix.md](scope-matrix.md) · [defects.md](defects.md) · dieser Bericht.

## 1. Zusammenfassung

- Der Stand ist funktional breit und gut belegt: fünf Strecken, zwölf Fahrer mit eigenen Karts, Einzelrennen mit KI, Meisterschaft, Pitstop (Spieler), Riff Rewind, lokaler Co-op, Tastatur und virtueller Controller, Speicher mit Migration, Audio- und FX-Systeme. Die Scope-Matrix hat 55 Zeilen: 36 READY, 8 LIMITED, 5 NOT TESTED, 5 NOT IMPLEMENTED, 1 DISABLED.
- **Was die Alpha nicht belegen kann:** Windows (nie gestartet), physische Controller, Release-Engine, andere GPUs, Hören des Audios. Das sind Gate-Lücken (B-02…B-05), keine bekannten Fehler.
- **Was die Alpha nicht hat:** Deutsch (nur Englisch), Menü-Textgröße, Farbenblind-Modus, itch-Seite, CI, Ingame-Update-Hinweis gegen itch.
- **Bekannte Einschränkungen:** die KI fährt in natürlichen Rennen nicht zum Boxenstopp; Co-op, Rewind-Wiedergabe-Klänge in vier Welten und das Co-op-Tour-Finale sind in der Engine nicht getestet.
- **Kein belegter offener P0/P1-Spielfehler.** P0 R-01 (Ergebnis ging beim Esc im Auslaufen verloren) ist behoben und in der Engine bestätigt.
- **Die Validierung der Baseline ist rot, aber nur wegen eines Testproblems** (B-06): 1 Test von 1438 scheitert am Squash-Merge-Commit; Content und alle 141 Lua-Module bestehen.

## 2. Ist-Zustand (aus echten Dateien und Befehlen)

| Punkt | Wert | Quelle |
|---|---|---|
| Engine | **Defold 1.14.1**, Engine-SHA1 `ee283d4dad9fa451dd6399d83602e1dc25133681`, `bob.jar`-SHA-256 `f47e0d21fee84c3c1f56adfe5feb1c328f83df9e4fe26f2616a5392b9b710b45` | `tools/defold-version.json` |
| Bob-Cache | `.cache/defold/bob.jar` vorhanden (Pin nicht erneut verifiziert, siehe §3) | Dateisystem |
| Java (Build-Host) | OpenJDK **25.0.5** (Build 25.0.5+8, Red Hat); `docs/releases.md` verlangt Java 25+ | `java -version` |
| Host | Linux 7.3.4 (Fedora 44), AMD Radeon 890M (iGPU, Vulkan) | `uname`, Notizen früherer Läufe |
| `game.project` | `fullscreen = 1`, 1280×720, Physik 3D (Bullet), `max_instances 4096`, `[model] max_count 400`, `[factory] 256`, `[collection_proxy] 12`; `[racing] boot_mode = shell`, `track = iron_chorus` | `game.project` (unverändert) |
| Native Extensions | `native/riff_window` (echtes Fenster-Fullscreen); `app_manifest = /game/render/desktop.appmanifest` (Vulkan); OpenGL-Manifest nur über `tools/graphics-opengl.settings` | `native/`, `game.project` |
| Exportpresets | Defold kennt keine Preset-Datei; Bundles entstehen über `tools/release/build.py` / `scripts/build-release.sh` mit aus `game/core/version.lua` erzeugten Bob-Einstellungen. Plattformen im Werkzeug: `linux` = x86_64-linux, `windows` = x86_64-win32, `html5` = wasm-web | `tools/release/versioning.py` |
| Spiel-/Speicherversion | `GAME_VERSION = "0.1.0"`, `SAVE_VERSION = 5`, `BUILD_CHANNEL = "dev"` | `game/core/version.lua` |
| Vorhandene Release-Artefakte | `dist/beta/0.1.0` (Linux + Windows ZIP) und `dist/stable/0.1.0` (Linux), gebaut aus `7b67993` (2026-11-12), **veraltet gegenüber der Baseline**; beta-Linux-ZIP SHA-256 `5e572368…ee5d`, 135,6 MB | `dist/beta/0.1.0/manifests/release.json` |
| CI | **keine** (`.github/` fehlt) | Dateisystem |
| Tests im Repo | 172 Lua- und 70 Python-Testdateien unter `tests/`; 109 Dateien unter `tools/validation/`; Engine-Smokes über `./tools/defold <aktion>` (mehr als 40 Aktionen); Entwicklerwerkzeuge `./tools/dev` | Dateisystem |
| Git | `demo` = `origin/demo` = `18fc682a`; `main` = `origin/main` = `6694af57` (Sprint 3, PR #2); `feat/sprint4-audio-forge` = `5c852ca7` (gleicher Baum wie `18fc682a`); Arbeitsbaum außer `docs/releases/` sauber | `git status`, `git diff --stat 5c852ca7 origin/demo` (leer) |
| Sprint-Stände | UI Sprint 2 (Paket 19: Gesamt-QA, kein P0/P1 neu), Sprint 3 (24 Pakete, 8 `PARTIAL`, kein offenes `FAIL`), Sprint 4 (40 Pakete, 20 PASS / 19 PARTIAL / 1 BLOCKED) | siehe Quellen in der Matrix |

**Lokaler Zustand:** Beim Start stand `demo` auf `118b04c6`, `origin/demo` in meinem Klon noch auf demselben Commit. `git fetch` zeigte, dass `origin/demo` inzwischen `18fc682a` (Sprint 4, PR #3, heute 10:30) ist; ich habe `demo` per `git merge --ff-only` darauf gesetzt (Arbeitsbaum war sauber, kein Verlust). Zuvor auf `118b04c6` liegende, ignorierte Sprint-4-Audio-Masters (`assets/audio/source/gaf/w01_*.wav`, `global_*.wav`) sind jetzt registriert und keine Altlast mehr; sie wurden nicht angefasst.

## 3. Ausgeführte Befehle und Ergebnisse

Alle Läufe `./tools/validate` (Vollprüfung), kein `--quick`.

| # | Stand | Ergebnis |
|---|---|---|
| 1 | `118b04c6` (Sprint 3), Arbeitsbaum mit lokalen, ignorierten Sprint-4-Dateien | **FAIL.** Stufe Content brach nach dem Audio-Check ab (9× `unregistered audio source …/w01_*.wav`, alle ignoriert/ungetrackt), Python: `test_audio_pipeline` (gleiche Ursache) und `test_riff_capacity::test_scan_matches_bob_when_built` (`sound components: scan 112, Bob 139`, veralteter Build in `build/default` aus dem Sprint-4-Zweig) rot. Ursache: Umgebung, nicht der eingecheckte Stand. 101 s |
| 2 | `118b04c6` als saubere `git archive`-Kopie (nur getrackte Dateien), `.cache` verlinkt | **Content/Lua PASS** (`LUA SUITE PASS: 141 modules`, `VALIDATION PASS … 494 Lua files`); Python 622 von 623 PASS, 1 Fehler `test_validation_stamp::test_key_is_a_stable_sha256` weil die Kopie kein `.git` hat (`git ls-files` Exit 128) — Artefakt der Kopie. 638 s |
| 3 | **Baseline `18fc682a`**, echter Baum | **Content/Lua PASS** (`LUA SUITE PASS: 141 modules in 608 s wall`; `VALIDATION PASS: track, licenses, source hashes, 514 Lua files, world config and gameplay`). **Python 1437 von 1438 PASS, 1 FAIL:** `tests/test_audio_final.py::Packages::test_every_commit_of_the_sprint_has_a_package` — der Squash-Merge-Commit `18fc682a` gehört keinem Paket (Sprint-4-Test, der Einzel-Commits zählt). Gesamt `VALIDATE: 629 s`, Exit 1. Nur Warnung: 8 Race-Eingaben neuer als `build/default` |

Aussage: **Die Baseline ist auf Code- und Inhaltsebene grün; die Gesamtvalidierung ist wegen eines Testproblems rot.** Der Test wurde danach angepasst (E-7, §7); die Voll-Validierung ist **nach** der Anpassung nicht erneut gelaufen (nur `tests.test_audio_final`: OK, 1 übersprungen) — ein Neulauf gehört an den Anfang von ALPHA-02.

**NOT RUN in diesem WP** (Begründung, keine Auslassung ohne Grund):
- `./tools/defold build`, `smoke`, `input-smoke`, `coop-smoke` und alle anderen Engine-Smokes: sie sind Teil von ALPHA-02 bis -05; ALPHA-01 hat keinen Code geändert, und ein Build würde `build/` verändern und mit der nächsten Messung kollidieren (AGENTS.md: nie parallel zu MCP-Builds).
- Bundles (`scripts/build-release.sh`): ALPHA-06.
- Windows jeder Art, physische Controller, Release-Engine, manuelles Spielen: `NOT RUN` (Hardware/Zugang fehlt bzw. gehört in spätere WPs).
- Semgrep: ALPHA-06/10; hier keine sicherheitsrelevante Änderung.

Die gesamte Matrix stützt sich deshalb auf **dokumentierte** Engine-Läufe früherer Sprints (Belegstufe `DOC`); die Belegstufe steht in jeder Zeile. Nur der Validierungslauf (Lua-Module, Content, Python-Unit-Tests, inklusive Sprint-4-Audio-Regressionen) ist in diesem WP `RAN`.

## 4. Version, Plattformen, Test- und Messplan

**Versionsschema (Vorschlag, mit der Historie abgeglichen):** Es gibt keinen Release-Tag und keinen veröffentlichten Stand (`CHANGELOG.md`: „No release has been published“); `0.1.0` ist die Demo-Kandidatenzeile, `dist/*/0.1.0` entstand nur lokal. Der Vorschlag `0.1.0-alpha.1` ist damit kollisionsfrei und wird vom Werkzeug akzeptiert (`SEMVER` erlaubt Pre-Release und `+`-Metadaten). Zu entscheiden (E-2, E-3):
- **RC-Benennung:** `0.1.0-alpha.1-rc.1` sortiert nach SemVer **über** `0.1.0-alpha.1` (D-04). Besser: die Version bleibt `0.1.0-alpha.1`, der RC wird als `+rc.1` in den Build-Metadaten geführt.
- **Channel:** Alpha-Builds als `BUILD_CHANNEL = "beta"` (Release-Engine, Entwickleroptionen ignoriert); `stable` erst für die spätere offizielle Demo. Der Titel muss „Alpha“ zeigen statt „Demo“ (D-05). `SAVE_VERSION` bleibt 5; kein Anheben ohne getestete Migration.
- itch.io-Channels `windows` und `linux` (README); Beta/Demo später auf denselben Channels.

**Zielplattformen:** Windows x86_64 und Linux x86_64 (Ubuntu 22.04+ Baseline laut `runtime-lock.json`), je ein Release-ZIP; **kein** HTML5, Steam, macOS, kein Engine-Upgrade (README). Defold bleibt 1.14.1.

**Testplan** (Befehle aus dem Repository; Ergebnisse gehören in `docs/releases/alpha/` je WP):

| WP | Prüft | Befehle / Arbeit |
|---|---|---|
| 02 Race Core | alle fünf Strecken bis zur Flagge, KI, Wertung, Neustart/Verlassen, Meisterschaft; **zuerst `demo_finale_probe.py series` neu** (D-06) | `./tools/defold build`, `smoke`, `foundation-smoke`, `championship-smoke`, `lap-probe`, `cut-probe`, `pit-probe`, `coop-smoke`, `rewind-access-smoke`; Fixture-Läufe auf Release-Engine nur wenn ALPHA-06 sie liefert |
| 03 UI/Eingabe/A11y | Menü, HUD, Controller (**physisch**, B-04), Tastatur, Anzeigegrößen, Hinweis „nur Englisch“ | `menu-smoke`, `menu-gamepad-smoke`, `input-smoke`, `settings-*-smoke`, `layout-shots`, `calm-smoke`; manuell mit Xbox- und PlayStation-Controller |
| 04 Audio/FX | Hörprotokoll A-21, A-20, Lizenz-REVIEWs, Partikel | `audio-smoke`, Hörproben aus `build/s438/listening/` (nur der Inhaber hört), Lizenz-Audit aus S4 |
| 05 Performance | Release-Engine, Schwellenwerte, Speichertrend | `bench_ab.py`-Szenarien AB-01…AB-12, `./tools/dev perf`; zweite GPU/Windows falls vorhanden; **Schwellenwerte vor Beginn vom Inhaber** (Vorschlag: keine Zahlen, bevor Release-Engine-Messung vorliegt) |
| 06 Builds | beide Release-ZIPs, Hashes, Lizenzen, Secret-/Debug-Scan | `scripts/build-release.sh 0.1.0-alpha.1 beta`, `tools/release/*`, Semgrep, `THIRD_PARTY_NOTICES.txt` |

Messmaschine (bisher): Linux, AMD Radeon 890M, Vulkan, Debug-Engine; Referenzwerte S4 `final/benchmark-final.csv` (AB-01…05: 84,5–101,2 fps, p99 20,9–25,2 ms bei 12 Fahrern).

## 5. Scope-Freeze (Vorschlag, wirksam nach Entscheidung E-1)

**Release-Kern** (muss stabil sein, Blocker bei Fehlern): Start und Intro, Hauptmenü, Einzelrennen mit zwölf Fahrern und KI, faire Runden- und Zielwertung, Neustart und Verlassen ohne Datenverlust, Speichern/Laden, Audio mit Einstellungen, stabile Tastatur-Eingabe. Fünf Strecken und zwölf Fahrer sind **Ziele**, keine erzwungene Fertigstellung (Auftrag): ist eine Strecke oder ein Fahrer in ALPHA-02 nicht stabil, wird sie/er sichtbar deaktiviert (nur mit konsistenten Menüs, Store-Texten und erneuter Prüfung).

**Optional, mit Einschränkung ankündigen:** Meisterschaft, Pitstop (nur Spieler-Stopp), Riff Rewind, lokaler Co-op, Controller (virtuell geprüft, Hardware offen), FX, Wetter.

**Ausgeschlossen aus der Alpha** (nicht implementieren, nicht bewerben): Deutsch/Lokalisierung, Menü-Textgröße, Farbenblind-Modus, Screenreader, Wunschlisten-/Steam-Hinweis, Vorschau kommender Welten, eigener Launcher/Update-Server (D-03), HTML5, Steam, macOS, alle Sprint-5-bis-14-Funktionen (README: nichts vorziehen).

**Änderungsregel ab Freeze:** erlaubt sind P0/P1-Korrekturen minimaler Größe, Deaktivierung instabiler optionaler Funktionen, Dokumentation, Versions-/Namens-/Build-Anpassungen aus ALPHA-06. Nicht erlaubt: neue Features, Asset- oder Gameplay-Umbauten (auch kein automatischer Fahrer-/Kart-/Strecken-Rework nach Projektregeln), Engine- oder Abhängigkeits-Upgrades, `game.project`-Änderungen ohne Freigabe.

Die einzige bekannte Streichung aus dem Scope: **Deutsch** (nicht vorhanden) — Auswirkung: Store-Seite (ALPHA-08) nennt nur Englisch, Marketing-Texte bleiben konsistent. Alles andere bleibt im Umfang.

## 6. Manuelle Tests

| Test | Ergebnis |
|---|---|
| Spiel starten, Menü, Rennen fahren (manuell, mit Bildschirm) | **NOT RUN** (kein Handtest in diesem WP; Alpha-WP02/03) |
| Windows-Start | **NOT RUN** (keine Windows-Hardware) |
| Physischer Controller | **NOT RUN** |
| Hörtest | **NOT RUN** (nur der Inhaber kann hören) |

## 7. Risiken, offene Entscheidungen, Folgeaufgaben

**Verbleibende Risiken:** Windows ist ein Unbekannter für das gesamte Release (B-02); Lizenz-REVIEWs (B-03) können Dateien aus dem Bundle zwingen; ohne Release-Engine-Messung gibt es keine belastbaren Performanceaussagen (B-05); die Aktenlage der `READY`-Zeilen stammt aus Läufen auf zwei Tage bis zwei Wochen altem Code und muss in ALPHA-02 bis -05 auf dem Kandidaten wiederholt werden; ein Teil der Belege (U2/S3) wurde unter einer zeitweise gesperrten Anzeige mit gedrosselter Bildrate gewonnen und wurde dort ausgesondert und wiederholt (siehe `CHANGELOG.md`).

**Entscheidungen** (2026-11-29, vom Inhaber an Claude delegiert; Umsetzung dort, wo es hingehört):

| ID | Entscheidung | Stand |
|---|---|---|
| E-1 | Sprint 4 gilt als Eingangsnachweis **mit** den Resten O-01…O-33 als Alpha-Gates (Hören → ALPHA-04, Lizenz-REVIEWs → ALPHA-04/06, Release-Engine/Windows → ALPHA-05/06). Die 22 Masterplan-Kriterien bleiben ein Dokumentationsmangel, kein Alpha-Blocker | übernommen; **G01 = PASS mit Auflagen** |
| E-2 | RC-Identität als Build-Metadaten (`0.1.0-alpha.1+rc.N`); Version bleibt `0.1.0-alpha.1`; Channel `beta` für die Alpha, `stable` erst für die offizielle Demo | übernommen; Umsetzung ALPHA-06 (`game/core/version.lua`, Build-Skript). Version noch **nicht** geändert |
| E-3 | Wortmarke „Demo“ → „Alpha“ in Titel (`game/core/build_info.lua:20`), ZIP-Namen und Manifest-`edition` (`tools/release/packaging.py:62`) | übernommen; Umsetzung ALPHA-06 (berührt Release-Tests und Paketnamen, daher nicht im Audit-WP) |
| E-4 | Launcher/Updater nicht in die itch-ZIPs (`--with-launcher` aus); Update-Hinweis in WP14 als Lua-Check gegen itch | übernommen; Umsetzung ALPHA-06/-14 |
| E-5 | Wer testet auf Windows und mit physischen Xbox-/PlayStation-Controllern? | **OFFEN, braucht den Inhaber** (Gerät und Person). Ohne Antwort bleiben G07 und G04 `NOT RUN`; Controller-Hardware darf dann nicht beworben werden, Windows nicht ohne Test als Ziel ausgeliefert werden |
| E-6 | Performance-Schwellenwerte erst nach der Release-Engine-Messung (ALPHA-05) festlegen, transparent dokumentiert | übernommen |
| E-8 | (2026-11-29, ALPHA-03) Sprache: das Spiel bleibt englisch (kein DE, keine Lokalisierung) | **vom Inhaber entschieden**; Store, Menüs, Marketing nur Englisch |
| E-7 | `test_audio_final` für den Squash-Merge anpassen | **erledigt**: `tests/test_audio_final.py` nimmt den Squash-Commit „Sprint 4: … (#N)“ aus und überspringt den Paket-Test mit Begründung, weil die 40 Paket-Commits nur auf `feat/sprint4-audio-forge` liegen; auf einer nicht gesquashten Historie prüft er unverändert. Befehl `.cache/ui-qa/bin/python -m unittest tests.test_audio_final` → 35 Tests, OK (1 übersprungen). B-06 geschlossen |

**Folgeaufgaben:** (1) E-5 beantworten (Windows-Gerät, Controller); (2) ALPHA-02 beginnt mit Neulauf von `demo_finale_probe.py series` und `championship-smoke` auf `18fc682a`; (3) Baseline-Tag (`alpha-baseline`) erst auf ausdrücklichen Wunsch; (4) `docs/releases.md`, `platform-test-matrix.md`, `release-checklist.md` in ALPHA-06 auf den Alpha-Stand bringen.

## 8. Commit-Referenz

Baseline: `18fc682a07bdef6d9d1607eae2e2c8bde5d4600d`. Die drei Dokumente dieses WP (`docs/releases/alpha/`) und die Testanpassung `tests/test_audio_final.py` liegen **uncommittet** vor (kein Spielcode, keine Konfiguration, keine Assets); ich committe nicht ohne Auftrag.
