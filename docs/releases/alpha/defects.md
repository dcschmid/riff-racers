# ALPHA-01 — Priorisierte Defekt- und Blockerliste

Stand: 2026-11-29, Baseline `18fc682a`. Schweregrade nach Master-Prompt: **P0** Start/Crash/Datenverlust/Sicherheit, **P1** Kernfunktion unbrauchbar / falsche Wertung / Softlock / schwerer Performancefehler, **P2** begrenzte, dokumentierbare Einschränkung, **P3** kosmetisch. P0/P1 bleiben Release-Blocker.

Dieses WP hat **keinen neuen Spielfehler** gefunden und keinen Code geändert: nichts hier ist in ALPHA-01 reproduziert worden, was nicht ausdrücklich als `RAN` markiert ist. Die Liste fasst zusammen, was die Aktenlage (Sprint 2, 3, 4) offen lässt, und ordnet es den Release-Gates (`RELEASE-GATE.md`, G01–G20) zu. **Es gibt keinen belegten offenen P0 und keinen belegten offenen P1-Spielfehler**; offen sind Gates, für die der Nachweis fehlt (NOT RUN) — sie blockieren die Freigabe genauso, bis sie laufen.

## A. Blocker des Pakets und Release-Gate-Lücken (blockieren, bis Nachweis oder Entscheidung vorliegt)

| ID | Schwere | Befund | Beleg | Gate | Auflösung / Zuständigkeit |
|---|---|---|---|---|---|
| B-01 | P1 (Gate G01, mit Auflagen übernommen) | **Sprint 04 ist `PARTIAL`, nicht abgeschlossen.** 80 Kriterien: 57 PASS, 22 PARTIAL, 1 BLOCKED, 0 FAIL; die 22 ursprünglichen Abnahmekriterien des Masterplans fehlen im Repository (S4 O-01), das Hörprotokoll ist offen (O-04, O-05). Der Merge in `demo` (PR #3, 2026-11-29 10:30) ist kein Abschluss der QA | `docs/engineering/audio-sprint-4/sprint-4-final-report.md` §1, `15-open-issues.md` | G01 | **Entschieden 2026-11-29 (E-1):** Sprint 4 gilt als „PARTIAL, Reste in die Alpha-Gates übernommen“; ALPHA-01 `PASS` mit Auflagen |
| B-02 | P1 (Gate) | **Windows nie getestet.** Windows-ZIP wurde gebaut (`7b67993`), aber nie auf Windows gestartet; Wine zählt nicht | `docs/platform-test-matrix.md`, `docs/release-checklist.md` | G07, G15, G19 | reale Windows-Hardware oder ausdrückliche Scope-Änderung samt Store-Seite (README: nicht still verschieben). `NOT RUN` **Stand ALPHA-06:** ZIP gebaut (`dcc468cd`), Statikprüfung, kein Lauf: weiter BLOCKED. **Stand 2026-11-30: echter Windows-Test vom Inhaber abgenommen (Windows 11, AMD Radeon 780M iGPU; Umfang nicht erfasst); Gate G07 erfüllt für den Kandidaten, Wiederholung auf der finalen Fassung nötig.** |
| B-03 | P1 (Gate) | **Lizenzstand nicht geklärt:** fünf Stable-Audio-Ambience-Dateien `REVIEW` (Registrierung des Inhabers A-10 offen, S4 O-03), sechs Publikumsklänge und Kerb `REVIEW` (L36/L37), Motorschleife L30 offen (A-12), Urheberrecht KI-Musik L20 nicht bewertet (O-12, kein Rechtsrat) | `docs/engineering/audio-sprint-4/14-licenses.md` | G09 | Inhaber: A-10 ausführen, A-12 entscheiden; sonst Dateien aus der Alpha nehmen. ALPHA-06 prüft `THIRD_PARTY_NOTICES.txt` **Stand ALPHA-06:** Lizenzinventar vollständig; 15 REVIEW-Klänge und 2 Konzeptbilder (A6-03) im Bundle. **Vom Inhaber am 2026-11-30 freigegeben** (Entscheidung, keine Rechtsprüfung; Registrierung bei Stability AI bleibt seine Aufgabe). |
| B-04 | P1 (Gate, bedingt) | **Kein physischer Controller getestet** (Xbox, PlayStation, Hot-Unplug). Alle Läufe virtuell | `platform-test-matrix.md`, U2-P19 „Not run: real controller hardware“ | G04 | wenn Controller in der Alpha-Beschreibung stehen: Hardwaretest in ALPHA-03; sonst nur „Tastatur“ ankündigen und Controller als unbestätigt ausweisen |
| B-05 | P1 (Gate) | **Performance nur mit Debug-Engine unter Linux/Radeon 890M gemessen**; keine Release-Engine, keine zweite GPU, kein Windows, keine Schwellenwerte vereinbart | S4 O-24, `README.md` der Alpha: „Schwellenwerte vor WP05 festlegen“ | G06 | ALPHA-05; Schwellenwerte vor Beginn mit dem Inhaber festlegen. **Stand ALPHA-05 (2026-11-30): teilweise gemessen** (Radeon 890M, Debug-Engine, 3 Profile, Dauerprobe; [performance-report.md](performance-report.md)); Schwellenwerte nur als Vorschlag; Release-Engine im Rennen, Windows, andere Hardware **NOT RUN**, daher weiter offen (Release-Messung in ALPHA-06, Windows E-5) |
| B-06 | P2, **geschlossen (E-7)** | **`./tools/validate` ist auf der Baseline rot:** `tests/test_audio_final.py::test_every_commit_of_the_sprint_has_a_package` scheitert am Squash-Merge-Commit `18fc682a` („belongs to no package“). Content und Lua (141 Module, 514 Dateien) **PASS**, 1437 von 1438 Python-Tests PASS | VAL, [ALPHA-01.md](ALPHA-01.md) §3 | G15 | Testproblem, kein Spielfehler: der Test zählt Einzel-Commits, der Merge kollabiert sie. Anpassung (Merge-Commit ausnehmen) ist Test-Code unter `tests/` und gehört in ein eigenes, freigegebenes Paket (ALPHA-02 oder -06); Test angepasst: Squash-Commit ausgenommen, Paket-Test dort übersprungen; `tests.test_audio_final` OK (35 Tests, 1 übersprungen). Voll-Validierung danach noch nicht neu gelaufen |

## B. Defekte und Einschränkungen (nach Schwere)

| ID | Schwere | Befund | Beleg | Bereich / WP |
|---|---|---|---|---|
| D-01 | P2 → **berichtigt in ALPHA-02** | Die Aussage „die KI fährt in natürlichen Rennen nicht zum Boxenstopp“ (S4, drei Rennen) war falsch verallgemeinert: die KI stoppt in Rennen über drei Runden (Cathedral headliner 4 Karts, Thunderforge 1–2). Der eigentliche Befund war ein P1: in Thunderforge hing die KI dabei endlos in der Boxengasse, siehe A2-01 (behoben). Offen bleibt: Co-op-Boxenstopp nur gestellt gemessen; KI-Stopp auf Frostfire in drei Rennen nicht beobachtet | `race-matrix.md` §1/§2; S4 `07-pitstop-audio.md` §5.6 | Race Core, ALPHA-02 |
| D-02 | P2, **Entscheidung E-8 (2026-11-29): bleibt Englisch** | **Deutsch fehlt vollständig.** Kein Sprach-Schalter, kein Übersetzungs-Modul; nur Englisch. Die Alpha-Beschreibung (README: „DE/EN … entsprechend dem existierenden Stand“) trifft damit nur EN. Lokalisierung nachbauen wäre ein Roadmap-Feature und ist **nicht** Teil der Alpha | `game/core/preferences/schema.lua` ohne Sprache | Scope, ALPHA-03 / -08 |
| D-03 | P2 | **Eigener Launcher/Updater existiert** (`launcher/`, Rust + Slint, signierte Manifeste, `scripts/build-launcher.sh`), der Alpha-Scope schließt einen eigenen Launcher/Update-Server aus. Entscheidung nötig: Launcher aus den itch-ZIPs heraushalten (`build.py --with-launcher` nicht verwenden) und den Update-Hinweis in WP14 als Lua-Check gegen itch neu bauen | `docs/launcher.md`, `docs/updater*.md`, `tools/release/build.py` | ALPHA-06 / -14 |
| D-04 | P2 | **Versionsschema `0.1.0-alpha.1-rc.1` ordnet falsch:** nach SemVer §11 ist die Kennung `1-rc` alphanumerisch und größer als die numerische `1`, also sortiert `0.1.0-alpha.1-rc.1` **über** dem finalen `0.1.0-alpha.1`. Ein Update-Check, der Versionen vergleicht, hielte den RC für neuer als die Veröffentlichung. Empfehlung: RC-Identität als Build-Metadaten `0.1.0-alpha.1+rc.1` (für die Rangfolge ohne Wirkung, vom Build-Werkzeug erlaubt) und die Version erst am unveränderten RC festschreiben (G14). Entscheidung des Inhabers | `tools/release/versioning.py` (Regex erlaubt Pre-Release und `+`-Metadaten) | ALPHA-06 / -14 |
| D-05 | P2 | **Das Spiel nennt sich „Demo“:** Titel zeigt `Demo v<Version>` (`game/core/build_info.lua:20`), Paketnamen `RiffRacers-Demo-v…`. Für eine Alpha muss „Alpha“ in Titel, ZIP-Namen und Store stehen; bei `beta`-Channel und Pre-Release-Version entstünde `Demo v0.1.0-alpha.1-beta` | `game/core/build_info.lua`, `tools/release/packaging.py` | ALPHA-06 / -08 |
| D-06 | P2, **geschlossen (ALPHA-02)** | `demo_finale_probe.py series` bricht auf dem Sprint-4-Stand bei den ersten Tasten ab (S4 O-31, 4 von 4). In ALPHA-02 auf dem Alpha-Stand: `demo-finale-smoke` PASS, Fall `series` 22 PASS, 0 FAIL — nicht wieder aufgetreten (Ursache der früheren Abbrüche weiter unbekannt: Maschinenzustand oder Probe) | `race-matrix.md` §4 | — |
| D-07 | P2 | **Zwei Szenarien (`AB-06`, `AB-07`) liegen im Endstand −9,3 % / −10,1 % fps**, in S4-39 innerhalb der Streuung; Ursache (Modul oder Maschinenzustand) nicht getrennt. Dazu: Prozessspeicher beim zweiten Besuch einer Strecke höher (Razorline 480 → 608 MiB, Trend nicht messbar) | S4 O-32, O-33 | ALPHA-05 |
| D-08 | P2 | **Audio ungehört:** 14 Musikstücke, Hörproben je Paket (19 von 80 Kriterien Urteile des Ohrs, 2 gehört), A-20 „Spiel gibt jetzt Ton“ unbestätigt, Cathedral-Schleife springt am Wrap um 15,9 dB (O-18) | S4 O-04…O-07, O-18 | ALPHA-04 (nur der Inhaber kann hören) |
| D-09 | P2 | **REDUCED BRIGHT EFFECTS wirkt nicht auf Strecken-Partikel** (Shader lesen `comfort` nicht; Freigabe F-3 offen); REDUCED STAGE FLASHES und Blitz-Scans (AP-21) sind PASS | S3 `11-open-issues.md` F-3 | ALPHA-03 / -04 |
| D-10 | P2 | **`NOT TESTED` in der Engine:** Co-op-Tour-Finale, Rewind-Wiedergabe-Klänge im Co-op für vier Welten (S4 O-28), 2560×1440 und 2560×1600, Ultrawide, Ubuntu-22.04-Hardware, Steam Deck | U2-P15/P19, S4 O-28, `platform-test-matrix.md` | ALPHA-02/-03/-05 |
| D-11 | P3 | **Streckennamen uneinheitlich:** Katalog `Cathedral Circuit` (ID `cathedral_of_ash`) und `Thunderforge` (ID `machine_reign`) gegen das Alpha-Paket „Into the Cathedral“; `release-checklist.md` nennt noch „Cathedral of Ash, Machine Reign“. „Into the Cathedral“ ist nur der Musiktitel. IDs sind dauerhaft (Speicherstände) und werden **nicht** geändert; nur die Anzeigenamen in Store/Doku festlegen | `game/content/tracks.json`, `docs/release-checklist.md` | ALPHA-08 |
| D-12 | P3 | **Veraltete Release-Artefakte und Dokumente:** `dist/{beta,stable}/0.1.0` stammt aus `7b67993`; `docs/releases.md` nennt Speicherschema 4, `version.lua` hat 5; `docs/platform-test-matrix.md` beschreibt Build `a8e24f4` (2026-10-04); `docs/audio.md` nennt Defold 1.14.0 (Pin ist 1.14.1, S4 O-30) | `dist/`, `docs/releases.md`, `docs/platform-test-matrix.md` | ALPHA-06 |
| D-13 | P3 | **Kein CI vorhanden** (`.github/workflows/` fehlt). Voraussetzung für G17 | Dateisystem | **entschieden 2026-11-30: kein GitHub-CI, lokal bauen und hochladen (ALPHA-13)** |
| D-14 | P3 | **Shader-/Look-Entscheidungen offen:** S3 F-2 (Premultiplied-Tint), F-3, F-4 (Alpha-Blend), acht Designfragen D-01…D-08 des Sprint 3 | S3 `11-open-issues.md` §2 | nicht Alpha (Sprint 3 follow-up) |
| D-15 | P3 | **Entwicklungsumgebung:** der NVIDIA-Treiber hängte am 2026-11-22 (Radeon-only-Loader nötig); `build/default` ist älter als 8 Race-Eingaben (Kapazitätswarnung, nur Warnung) | Sprint-3-Notizen, VAL-Log | ALPHA-05 (Messhardware) |

## C. Geschlossen / kein Handlungsbedarf (zur Kenntnis)

| ID | Befund | Beleg |
|---|---|---|
| C-01 | **P0 R-01 behoben:** Esc im 1,9-s-Auslaufen nach dem Ziel verlor das Ergebnis; Back tut dort nichts, im Engine-Lauf 741 Fans festgeschrieben | U2 `11-open-issues.md` N-12 |
| C-02 | In einer sauberen `git archive`-Kopie von `118b04c6` (Sprint 3) lief die Validierung bis auf einen Archiv-Artefakt-Test (kein `.git`) grün: Content/Lua PASS | [ALPHA-01.md](ALPHA-01.md) §3 |
| C-03 | Auf `118b04c6` mit lokal liegenden, ignorierten Sprint-4-Audio-Masters meldete die Validierung 9× „unregistered audio source“ und einen Kapazitätstest (`sound components: scan 112, Bob 139`): Umgebungsrest, mit dem Merge von Sprint 4 verschwunden | VAL (Lauf 1) |

## D. ALPHA-02 (Race Core QA, 2026-11-29)

| ID | Schwere | Befund | Stand |
|---|---|---|---|
| A2-01 | **P1** | **Endlose Rücksetzschleife der KI in der Thunderforge-Boxengasse.** Die Route in die Boxen 1 und 2 verlief bis 0,8–0,9 m an der Boxenmauer (Mauer-Mittellinie; ein Kart ruht ab 2,05 m an der Mauer): zwei KI-Karts blieben stehen, wurden nach 20 s zurückgesetzt und blieben am selben Punkt wieder stehen; das Feldrennen endete nie (Saat 303 und 304, deterministisch). Gleiche Geometrie auf Frostfire Run; auf den anderen Strecken streifend (1,95–1,98 m), jeweils letzte Box 1,45 m auf dem Rückweg | **behoben** (`game/core/pit/bay_path.lua`), Regressionstest `tests/pit_bay_route.lua` (rot ohne Fix, grün mit Fix), Engine bestätigt (Thunderforge 303/304/306 PASS mit 2/2/1 Stopps) — Details in [race-matrix.md](race-matrix.md) §2 |
| A2-02 | P3 | Das Feldrennen-Fixture wertete KI-Karts, die nach einem abgeschlossenen Stopp den Ausfahrtsbogen (`merge` bis `exit`, 93 m) auf Boxengassenboden fahren, als Eindringlinge. Dieser Pfad war vorher nie erreicht worden | **angepasst** (`game/main/foundation_probe.lua`, Zähler `exit_run`); Karts ohne abgeschlossenen Stopp bleiben Eindringlinge |
| A2-03 | P3 | Frostfire Run: in der letzten Runde verfehlen je Rennen 1–2 KI-Karts den Hellfire Leap, fallen unter die Straße und werden zurückgesetzt (`reason=fell below road`, Knoten 179; Saat 303, 404, 505) | beobachtet, kein Fehler im Sinn des Pakets: keine Schleife, kein Stillstand, Rennen enden normal; Teil des Strecken-Risikos der letzten Runde |
| A2-04 | P3 (Werkzeug) | Mehrere `xvfb-run -a` gleichzeitig wählen gelegentlich dieselbe Anzeigenummer; der Xvfb-Server eines Laufs stirbt (`X connection to :100 broken`), der Lauf endet ohne Spielfehler. 3 von etwa 60 Läufen betroffen, jeweils wiederholt | dokumentiert; parallele QA-Läufe mit festen Anzeigenummern oder höchstens drei gleichzeitig starten |
| A2-05 | P3 (Werkzeug) | `collision_probe` überschreitet seine 900-s-Grenze, wenn mehrere Proben gleichzeitig laufen (Cathedral 449, Frostfire 402 Versuche, keine Fehler bis dahin) | mit `--timeout 2700` bestanden; Grenze bei parallelen Läufen anheben |
| A2-06 | P2 | **KI fährt nach abgelaufener Boxenanforderung die Boxengasse ohne Maschine.** Läuft eine Anforderung ab (6 s, Verkehr), setzt die Maschine das Kart auf `RACING` zurück, die KI behielt aber die Boxenroute und fuhr sie mit Rennspeed (Frostfire Run, encore, Saat 606: 943 Eindringlingstakte). Keine Wertungsfolge | **behoben** (`game/core/pit/manager.lua`, 3 Zeilen), `tests/pitstop.lua` +4 Prüfungen (rot ohne Fix); Engine: Encore und Legendary auf Frostfire, Cathedral, Thunderforge bestehen mit 0 Eindringlingstakten — [race-matrix.md §2b](race-matrix.md) |
| A2-07 | P3 | Knick von etwa 60° in der Route zu Box 1 und 2 (Thunderforge, Frostfire) an der Mauerecke vor der Garagenöffnung, eine Folge des Fixes von A2-01 (die Verschiebung kann erst dort nachgeholt werden, wo die Mauer sich öffnet). Die KI bedient die Boxen fehlerfrei; Eindruck im Bild nicht beurteilt | offen, beobachten ([artifacts/alpha02-pit-route-before-after.png](artifacts/alpha02-pit-route-before-after.png)) |
| A2-08 | P3 (Werkzeug) | Die Sprint-4-Historientests (`tests/test_audio_final.py`) prüften `118b04c..HEAD` und scheiterten bei jedem Commit nach dem Merge; Bereich jetzt bis `18fc682a` | **behoben** |
| A2-09 | P3 (Werkzeug) | Parallele `./tools/defold`-Aufrufe bauen gleichzeitig und kollidieren (`Permission denied` auf `dmengine`, 1 Lauf); Läufe mit zu vielen gleichzeitigen Engines (≥ 11) scheitern am Zeitbudget des Feldrennen-Fixtures (`laps × 130 s`), obwohl alle Karts normal fahren | dokumentiert; höchstens fünf gleichzeitige Engines, einen Bau vor dem Start |

Offene P0/P1 im Rennumfang nach ALPHA-02: **keine bekannten**. Nicht geprüft (NOT RUN): Handtests, echte Controller, Windows, Release-Engine, Wetterrennen über die volle Distanz und mit Zufallswetter, Rennen mit anderen Spielerfahrern als Mika Blaze (Feld) und Imani Reed (Meisterschaft).

## E. ALPHA-03 (UI, Input & Accessibility QA, 2026-11-29)

Kein P0/P1. Kein Spielcode geändert.

| ID | Schwere | Befund | Stand |
|---|---|---|---|
| A3-01 | P3 | Pause-Dialog, Tastatur, Fall `P7-retry-double-confirm`: in einem von vier Läufen blieb ein doppeltes Bestätigen auf RETRY ohne Wirkung (`state=PAUSE`, Retry nicht gesendet) unter Last; Folgefall P8 erreichte die Aktion nicht. Nicht wiederholbar (P7+P8 einzeln 2/2, volle Matrix 1/1 PASS, Pad 26/26 PASS). Kein Softlock | offen, beobachten; Hinweis: ein erneutes Bestätigen wirkt |
| A3-02 | P3 (Werkzeug) | Tastenproben nur belegt, wenn sie einzeln laufen: bei zwei gleichzeitigen Engines scheiterten `driver-select-smoke`, `intro-pause-smoke` (Tastatur 13, Pad 11 von 26 Fällen), `settings-smoke`, `menu-smoke` und `settings-save-smoke` (Engine-Datei gleichzeitig überschrieben, vgl. A2-09) | dokumentiert, Wiederholung einzeln PASS |
| A3-03 | P2 | **Controller nur an einem echten Gerät geprüft** (8BitDo Ultimate 2C, USB, Linux, Handtest des Inhabers ohne Aufzeichnung); Xbox, PlayStation, Bluetooth, Windows nur virtuell oder gar nicht. Beschreibung nur mit „getestet mit einem 8BitDo Ultimate 2C unter Linux“ (siehe B-04) | teilweise erledigt, Rest offen (E-5), [controller-matrix.md](controller-matrix.md) |
| A3-04 | P3 | HUD-Texte über dem 3D-Bild melden in der Messhilfe 2,2–4,3:1 (Startkarte `HEAVY METAL`/Fahrername 2,2/2,7:1, `AMPLIFY READY` 3,5:1, Final-Lap 2,9:1, Wrong-Way 3,2:1, Rivalität 3,1:1); die Messung ist laut Sprint 2 S-13 über dem Rennbild nicht belastbar. Auf den Bildern lesbar, kein menschliches Urteil | offen: Sichtprüfung durch einen Menschen |
| A3-05 | P3 | Toter Rückfall „COMING SOON / GARAGE“ in `game/ui/race/screen.lua:34` (erreichbar nur für einen Zustand ohne Bildschirm; keiner vorhanden) und Zusatz „(placeholder)“ an Kartnamen (nur ohne eigenen Kart; alle zwölf haben einen) | kein Fix nötig; bei Erweiterung des Zustandsraums beachten |
| A3-06 | P3 | Titel nennt „Demo v0.1.0…“ (siehe D-05) | ALPHA-06 |
| A3-07 | P3 | Wird das Spiel im Fenster gestartet, während die Einstellung Vollbild will (`racing.project_arg` gesetzt, Entwicklungsstart `./tools/defold run`, ebenso jeder Start mit abweichendem gespeicherten Anzeigemodus), startet es sich selbst neu (`sys.reboot`, `game/core/preferences/display.lua`); der erste Start schreibt dabei zwei Skriptfehler ins Log (`input_router.lua:227: attempt to index field 'nav'`, `navigation.lua:104: attempt to index local 'self'`): während des Neustarts werden Eingabe und Update eines nicht fertig initialisierten Skripts aufgerufen. Reproduziert 3/3 (ohne `project_arg` 0 Fehler). Folge: nur Lograuschen, die neu gestartete Sitzung ist fehlerfrei. Der Neustart verwirft außerdem die Entwickler-Schalter (`racing.menu_probe`), deshalb fehlte dem Controller-Handtest das Eingabeprotokoll | offen, P3; Schutz im Skript (`if self.nav`) oder Neustart vor der Skript-Initialisierung wäre eine kleine Korrektur, in diesem WP nicht gemacht |

## F. ALPHA-04 (Audio, Musik, Partikel-FX QA, 2026-11-29)

Kein P0/P1 gefunden, kein Spielcode geändert. Die Lizenz-REVIEWs bleiben Release-Blocker (G09, vgl. B-03).

| ID | Schwere | Befund | Stand |
|---|---|---|---|
| A4-01 | P3 | Lebenszyklus-Reise `finish`: in einem von drei Läufen meldete die Regel `CROSSFADE_REST` (Siegesfanfare, 3,59 s lang, beim Messpunkt wenige Sekunden nach dem Ergebnisbild noch aktiv; das Fenster der Regel ist 2,5 s). In den beiden Wiederholungen 0 Befunde, im nächsten Messpunkt nichts übrig. Kein Leck, ein zu enges Regelfenster für die Fanfare | dokumentiert, keine Änderung |
| A4-02 | P3 (Werkzeug) | `tools/vfx_flash_scan.py` unter `gamescope --backend headless`: `x11grab` nimmt nur schwarze Bilder auf (alle Werte 0), die Auswertung meldet dann „0 Flashes“ — ein falsches Ergebnis. Die Werkzeuge der Sprint-3-Messungen brauchen den privaten Xwayland der echten Sitzung (sichtbares Fenster). Das Ergebnis dieses Laufs wurde verworfen | NOT RUN; Wiederholung im sichtbaren Fenster mit Zustimmung des Inhabers |
| A4-03 | P3 (Werkzeug) | `bench_ab.py` verlangt eine ruhige Maschine (≤ 12 % fremde Last) und lehnt jeden Lauf sonst ab; lokale LLM-Last (`llama-server`) und Browser verhinderten das. Mit `--max-wait-h 0` laufen die Aufnahmen ungated: Lautheit/Spitze sind brauchbar, Zeitwerte nicht | dokumentiert |
| A4-04 | P2 | **15 von 132 Laufzeitklängen auf Lizenzstufe REVIEW** (L21 ×5, L30 ×3, L36 ×6, L37 ×1); 41 von 132 Dateien haben Hörstatus PARTIAL (14 vorläufig/ungehört, 12 ohne Prüfvermerk, 15 wegen REVIEW) | offen: Entscheidung des Inhabers (A-10, A-12), siehe [rights-inventory.md](rights-inventory.md) |
| A4-05 | P3 | Die vier Wetter-Meshes `assets/processed/weather/wx_*.glb` (Projekteigenwerk, per Skript erzeugt) haben keine Zeile in `assets/licenses/registry.json` | ALPHA-06 |
| A4-06 | P2 | Hören ist vollständig offen (A-20, A-21); die Messungen belegen Technik, nicht Klang | offen (Inhaber) |

## G. ALPHA-05 (Performance & Hardwarekompatibilität, 2026-11-30)

Kein P0/P1 neu gefunden, kein Spielcode geändert. B-05 und B-02 bleiben offen (nur ein Gerät, kein Windows, keine Release-Engine im Rennen).

| ID | Schwere | Befund | Stand |
|---|---|---|---|
| A5-01 | P1 (Gate, = B-02/B-05) | **Keine Leistungsmessung auf Windows und keine auf zweiter Hardware.** Gemessen nur Linux, Radeon 890M (echte iGPU), CPU mit 2,0 GHz begrenzt; schwächere iGPUs, andere GPU-Hersteller, 4-Kern-CPU, 8 GiB RAM **NOT RUN** | offen: E-5 (Windows-Gerät/Person); iGPU-Aussage höchstens „gemessen auf Radeon 890M“ |
| A5-02 | P2 | **Strenger Kandidat nicht erreicht:** „60 fps auch als 1 %-Low“ (P99 ≤ 16,7 ms) gelingt weder in 1080p/HIGH (P99 21,1–25,2 ms, 1 %-Low 40–47 fps) noch in 720p/LOW (P99 17,0–20,1 ms, 50–59 fps). Der Vorschlag (Mittel ≥ 60 fps, 1 %-Low ≥ 30 fps) ist erfüllt. Haupt-Thread 0,97 Kerne ist der Engpass, GPU 18–49 % | Entscheidung des Inhabers (E-9); keine Optimierung ohne Ziel |
| A5-03 | P2 | **Empfindlich gegen Fremdlast:** unter dem lokalen Modellserver (500–900 % CPU) fiel 720p/LOW von 118–133 auf 60–67 fps, 2,5–5,3 % der Bilder > 33 ms, ein Bild 376 ms (ruhig: ≤ 0,01 %). Der Haupt-Thread teilt sich einen vollausgelasteten Kern mit allem anderen | dokumentiert; keine Korrektur; Hinweis in der Beschreibung nach Entscheidung des Inhabers |
| A5-04 | P3 (Werkzeug) | `bench_ab.py` misst nur Debug-Engines und verlangt eine ruhige Maschine (≤ 12 % fremde CPU-Last, Wartezeit bis 1 h je Lauf); bei 6 von 37 gewerteten Läufen lieferten die GPU-Zähler nichts (`gpu_proof`), Bildzeiten gültig. Ein Lauf mit 64 % Fremdlast wurde ausgeschlossen und ersetzt | dokumentiert |
| A5-05 | P3 | Profil AUTO (Ende HIGH, eine Umstellung) misst höher als festes HIGH (94–103 gegen 81–93 fps) bei gleicher Auflösung; n = 1 je Strecke, Ursache nicht untersucht | offen, beobachten |
| A5-06 | P3 | Streuung zwischen Läufen gleicher Einstellung bis 15 % (Iron Chorus 71–82 fps in 1080p/HIGH); 3 Läufe je Strecke sind eine Größenordnung, kein Konfidenzintervall | dokumentiert |
| A5-07 | P2 | **Release-Engine im Rennen nicht gemessen** (Entwicklungsschalter in Release wirkungslos). Machbarer Weg: Release-Build des Kandidaten + `gamescope --mangoapp`/MangoHud-Log + Menüeingabe über XTest | ALPHA-06 nach Neubau; E-6 bleibt bis dahin offen |

## H. ALPHA-06 (Release-Builds, Versionierung & Lizenzprüfung, 2026-11-30)

Kein Spielcode-Fehler gefunden. Beide ZIPs gebaut (Commit `dcc468cd`), Linux getestet. **B-02 (Windows) und B-03 (Rechte) bleiben offen und blockieren die Veröffentlichung.**

| ID | Schwere | Befund | Stand |
|---|---|---|---|
| A6-01 | P1 (= B-02) | **Windows-ZIP gebaut, auf echtem Windows nie gestartet** (keine Hardware); Statikprüfung der PE-Dateien und **Wine-11.21-Rauchtest PASS** (Start, Menüs, Rennen, Pause, Beenden mit Exitcode 0), kein Windows-Nachweis | **erledigt:** echter Windows-Test vom Inhaber abgenommen 2026-11-30 (Windows 11, AMD Radeon 780M iGPU; Umfang nicht erfasst); auf der finalen Fassung wiederholen |
| A6-02 | P1 (= B-03) | **15 REVIEW-Klänge im Bundle (seit dem Audio-Austausch 10, siehe Abschnitt J)** (L21 ×5, L30 ×3, L36 ×6, L37 ×1); ungeklärte Rechte = Blocker; keine Datei entfernt | **freigegeben durch den Inhaber 2026-11-30** (A-10, A-12) |
| A6-03 | P2 | **Zwei Konzeptbilder im Bundle** (`presentation/concept/imani_reed*.png`): Ausschnitte KI-erzeugter Referenzkunst „ohne Lizenzaussage“, ungenutzter Rückfall (`concept.lua` leer), liegen entgegen `ASSETS.md` doch im Laufzeitarchiv (Atlas `concept.atlas`, Textur `concept_art` in `shell.gui`) | **freigegeben durch den Inhaber 2026-11-30** (Bilder bleiben im Bundle, nichts geändert) |
| A6-04 | P2, **im Repo umgesetzt** | Lizenztext der erzeugten Musik (`docs/audio-production/licenses/GENERATED_OUTPUTS.md`, von 25 Registerzeilen genannt) liegt nicht im Bundle; `THIRD_PARTY_NOTICES.txt` führt ACE-Step und Stable Audio nicht (Credits nennen „Powered by Stability AI“) | offen, mit B-03 |
| A6-05 | P3 | 79 erreichbare Projekt-Eigenwerke hatten keine Registerzeile (u. a. Wetter-Meshes, A4-05) | **behoben:** 9 Zeilen in `registry.json` |
| A6-06 | P3, **im Repo umgesetzt** | Keine `LICENSE`/EULA für das Spiel selbst (Assets CC0, Code ohne Aussage) | offen: Inhaber, vor der itch-Seite |
| A6-07 | P3 | Keine Reproduzierbarkeitsprüfung: derselbe Commit wurde nicht zweimal gebaut; keine Behauptung byteidentischer Builds | dokumentiert |
| A6-08 | P3 (Werkzeug) | **Bildzeiten der Release-Engine nicht messbar:** `MANGOHUD=1` lässt die Defold-Engine beim Start abstürzen (`free(): invalid pointer`); `gamescope --mangoapp` schrieb kein Log. Ersatz: Rennuhr = Wanduhr (Echtzeit), Haupt-Thread 0,66–0,75 Kerne bei 60 fps | offen (E-6 bleibt offen) |
| A6-09 | P3 | Unter einem X-Server ohne DRI3 (Xvfb) beendet sich die Vulkan-Engine sofort (`MESA: info: vulkan: No DRI3 support detected`), der Starter `riff-racers` fällt nicht auf OpenGL zurück und meldet nichts; `--backend=opengl` mit `RIFF_ALLOW_SOFTWARE=1` läuft | dokumentiert, betrifft nur exotische X-Server |
| A6-10 | P3 (Werkzeug) | Ein Teilbau nach neuem Commit scheitert mit „Partial rebuild provenance differs; run a full build“ (ein „voller Bau“ baut HTML5 mit); Abhilfe `rm -rf dist/beta/<Version>` | dokumentiert in `docs/releases.md` |
| A6-11 | P3, **im Repo umgesetzt** | SDL_GameControllerDB (zlib) in Defolds Bordmitteln: Zusatzhinweis nicht geprüft | offen |
| A6-12 | P3 | Dateiname enthält „alpha“ und „beta“ (`RiffRacers-Alpha-v0.1.0-alpha.1-beta-…`); Launcher liest weiter das Präfix `RiffRacers-Demo-v` | Entscheidung E-10; Launcher nicht im Alpha-ZIP |
| A6-13 | P3 | Spieltests liefen ohne Stummschaltung (Standard-Audiogerät): Ton war möglicherweise hörbar | dokumentiert (kein Schaden) |
| A6-14 | Positiv | `gamescopectl screenshot` liefert unter `gamescope --backend headless` echte Bilder der Radeon (nicht schwarz): Lösung für die schwarzen Aufnahmen von A4-02 | nicht ausgeführt |
| A6-15 | P2 | **CC0-Widmung eigener Werke stand in jedem Bundle** (`ASSETS.md`, Textdateien, 37 Registerzeilen); die Vollversionen sollen verkauft werden | **im Repo behoben** (alle Rechte vorbehalten, BrimFrame); im Bundle erst nach Neubau; früher veröffentlichte CC0-Kopien bleiben CC0 |

## I. ALPHA-07 (Feedback, Known Issues & Triage, 2026-11-30)

Kein Spielcode geändert; kein P0/P1 gefunden.

| ID | Schwere | Befund | Stand |
|---|---|---|---|
| A7-01 | P2 (Gate, bedingt) | **Der Feedbackweg ist noch nicht bestätigt erreichbar:** die itch-Seite `https://brimframe.itch.io/riff-racers` ist öffentlich (Dev-Log, „Currently in development“, kein Download), ob Kommentare/Community aktiv sind, ist von außen nicht ablesbar | **Inhaber 2026-11-30: Kommentare sind eingeschaltet** (von mir nicht geprüft); zweites Konto zur Probe offen |
| A7-02 | P3 | Die itch-Seite trägt noch keinen Alpha-Text, keinen Download und keinen Hinweis „Powered by Stability AI“ (Text-Vorschlag in [feedback-template.md](feedback-template.md)) | Inhaber, vor Veröffentlichung |
| A7-03 | P3 | **Windows schreibt keine Logdatei** (im Wine-Lauf weder im Programmordner noch unter `%APPDATA%\riff_racers\` gefunden); Berichte von Windows-Spielern bestehen nur aus Version, Beschreibung und Bild. Eine lokale Logdatei (ohne Übertragung) wäre eine Änderung am ausgelieferten Spiel | **umgesetzt 2026-11-30 (Freigabe des Inhabers):** Desktop-Release-Builds setzen `write_log_file = 2` (Bob-Einstellung aus `tools/release/versioning.py`, `game.project` unverändert); Windows schreibt `log.txt` neben die `RiffRacers.exe` (bei jedem Start überschrieben), unter Wine geprüft; keine Übertragung, keine Telemetrie. Wirksam erst im nächsten Bau |
| A7-04 | P3 | Die Version (`Alpha v…+rc.N`) steht nur auf dem Titelbild; Pause, Einstellungen und Credits zeigen sie nicht, Spieler müssen zum Titel zurück oder `build-info.txt` lesen | **umgesetzt 2026-11-30 (Freigabe des Inhabers):** die Version steht jetzt auch über der Überschrift von **Settings** und **Credits** („YOUR MIX / ALPHA V0.1.0-ALPHA.1+RC.1“); `layout-shots --strict` für beide Bildschirme bei 1280×800, 1280×720 und 1920×1080 ohne Befund. Wirksam erst im nächsten Bau |

## J. Audio-Austausch nach ALPHA-07 (2026-11-30): Stability-AI-Klänge ersetzt

Auf Wunsch des Inhabers (nur die fünf Stable-Audio-Klänge; ACE-Step bleibt). Spielcode unverändert; Inhalte, Register, Credits und Prüfdaten angepasst.

| ID | Schwere | Befund | Stand |
|---|---|---|---|
| A8-01 | P2 → erledigt | Fünf Ambience-Schleifen (L21, Stable Audio 3, REVIEW) | **ersetzt** durch CC0-Aufnahmen plus eigenes Rauschen; REVIEW 15 → 10; keine Stability-Pflichten mehr |
| A8-02 | P2 | **Neue Schleifen nicht gehört** (Klang, Natürlichkeit, Wiederholung nach 16 s); gemessen sind nur Lautheit und Bandverteilung | **erledigt:** die fünf neuen Schleifen vom Inhaber gehört und abgenommen 2026-11-30 |
| A8-03 | P3 | Beim Austausch fand die Laufzeitprüfung bei zwei tiefen Schleifen (Cathedral, Forge) einen **Nahtknacks nach der Vorbis-Kodierung** (Verhältnis 13,2 und 7,8 gegen Grenze 6); vor der Kodierung ist die Naht glatt. Behoben mit einer sehr leisen Zischschicht aus derselben CC0-Quelle (Verhältnis danach 1,7 und 1,0) | behoben; die Prüfung bleibt im Gate |
| A8-04 | P3 | Historische Maskierungstests (`tests/test_world_mix.py`, zwei Aussagen über das alte Profil) und die Toleranz der Publikums-Profilprüfung (`test_audio_crowd.py`, 0,0051 → 0,0071, Cathedral-Finish 0,470 → 0,476, 0,1 dB) wurden an die neuen Betten angepasst; die ausgelieferten Profile und die aktuellen Maskierungsprüfungen bestehen unverändert | dokumentiert |
| A8-05 | P3 | Die Inventarregel (`tools/audio_pipeline/inventory.py`) schrieb jede Datei unter `processed/gaf/` dem Generator zu; jetzt nur noch Dateien, die aus einem GAF-Master geschnitten sind | behoben |

## K. ALPHA-08 (itch.io Project Page, 2026-11-30)

Kein Spielcode geändert; kein P0/P1 gefunden. Nichts auf itch.io geändert oder hochgeladen.

| ID | Schwere | Befund | Stand |
|---|---|---|---|
| A8-06 | P2 (Gate, bedingt) | **Kein autorisierter itch.io-Zugang:** weder Entwurf noch Restricted-Seite konnten angelegt werden; es gibt keinen Entwurfslink. Die Seite `brimframe.itch.io/riff-racers` ist öffentlich (Dev-Log, „In development“, kein Download). Hochgeladene Dateien wären sofort öffentlich; ob das Dashboard Dateien einzeln versteckt, ist ohne Zugang nicht geprüft | Inhaber führt den Klickpfad **selbst** aus (2026-11-30) |
| A8-07 | P2 | **Reale Bilder fehlen:** die Bilder kommen aus ALPHA-09, das noch nicht existiert; keine Konzeptbilder als Gameplay. Es wurde kein Bild ausgewählt | blockiert bis ALPHA-09 |
| A8-08 | P2 | **KI-Offenlegung braucht die Bestätigung des Inhabers:** gesichert sind Sound (ACE-Step-Musik), Graphics (Karriere-Key-Art mit MOSS erzeugt; 3D-Modelle mit KI-Assistenz in Blender; zwei ungenutzte Konzept-Ausschnitte aus KI-Vorlagen in den Dateien) und Code (KI-Codierassistenten); **Text & Dialog** und die Herkunft des Logos sind unbekannt | **Inhaber 2026-11-30: alle KI-Angaben im Formular ausgefüllt** (Antworten nicht gezeigt); Seitentext „How AI was used“ muss dazu passen |
| A8-09 | P3 | Die Windows-EXE ist **nicht signiert** (kein Signaturverzeichnis in der PE-Datei); Windows kann beim Start warnen; die Seite sagt es | dokumentiert; Signierung wäre eine eigene Entscheidung |
| A8-10 | P3 | Dateinamen, Größen und Prüfsummen auf der Seite sind die des Kandidaten `dcc468cd`; nach dem finalen Neubau ungültig | der Test `test_the_itch_page_drafts_name_the_files_of_the_recorded_manifest` erzwingt die gemeinsame Erneuerung |
| A8-11 | P3 | Die bestehende Seite trägt noch keinen Alpha-Text, keine Downloads, kein „How AI was used“ | Inhaber, vor Veröffentlichung |

## L. ALPHA-09 (Gameplay media & release communication, 2026-11-30)

Kein Spielcode geändert; kein P0/P1 gefunden. Nichts veröffentlicht oder hochgeladen.

| ID | Schwere | Befund | Stand |
|---|---|---|---|
| A9-01 | P2 | **Bilder von vier Strecken und vom Zielablauf stammen aus der Entwicklungs-Engine** (derselbe Spielinhalt, Entwicklerschalter für Strecke, Saat und Autopilot, kein Overlay): die Release-Engine ignoriert die Schalter, ein frisches Profil schaltet nur Iron Chorus frei, und ein Rennen lässt sich blind nicht zu Ende fahren. Quelle je Bild in `media/shots.json` | offen: nach dem finalen Neubau die Bilder, die geänderte Oberfläche zeigen, erneut aus der Release-Engine aufnehmen |
| A9-02 | P3 | Nicht abgebildet: ein laufender Boxenstopp (im Autopilot fährt der Spieler nicht in die Box; die Boxenempfehlung ist im HUD zu sehen), Co-op-Lobby, Credits, Barrierefreiheit | dokumentiert (`media/shotlist.md`) |
| A9-03 | P2 | **Der Ton des Teasers ist der Ton des Spiels** (Soundtrack, Motoren, Ambience); der Soundtrack ist als Ganzes nicht abgehört (A-20/A-21); die ersetzten Ambience-Schleifen und die 10 REVIEW-Klänge sind vom Inhaber abgenommen | **entschieden 2026-11-30: Fassung mit Ton** (Soundtrack-Hören A-20/A-21 bleibt offen) |
| A9-04 | P3 (Werkzeug) | GStreamer dieses Rechners hat keinen H.264-Kodierer: Aufnahme als Motion-JPEG (35 MB/s), danach Umwandlung mit ffmpeg/OpenH264; Videos bleiben außerhalb von Git (65 MB je Datei) | dokumentiert (`tools/release/media_capture.py`) |
| A9-05 | P3 | Die Settings-Aufnahme stammt vom Kandidaten `dcc468cd` und zeigt die Versionszeile oben noch nicht (A7-04) | beim Neubau erneut aufnehmen |
| A9-06 | P3 | Devlog: Abschnitte „How AI was used“ und „What comes next“ brauchen den Inhaber (keine Termine, keine Zusagen in den Unterlagen); Entwurf mit `publish: draft`, Website-Repository unverändert | Inhaber |
| A9-07 | P3 | Alle Links in den Entwürfen sind Platzhalter (`[ITCH_URL]`); die Seite `brimframe.itch.io/riff-racers` ist öffentlich, ob der Alpha-Download dort liegt, ist offen; keine URL im Teaser | Inhaber bestätigt den Link |

## M. ALPHA-10 (Release Candidate & Final GO/NO-GO, 2026-11-30)

Kein Spielcode geändert; nichts gebaut oder veröffentlicht. Entscheidung: **BLOCKED, nicht GO** ([ALPHA-10.md](ALPHA-10.md), [release-gate.md](release-gate.md)).

| ID | Schwere | Befund | Stand |
|---|---|---|---|
| A10-01 | P1 (Gate) | **WP12–15 sind nicht ausgeführt** (Butler-Pipeline, GitHub Actions, Ingame-Update-Hinweis, Savegame-Migration); das WP verlangt das Einfrieren nach WP14/15. Gate G16–G20 BLOCKED | Inhaber: WP12–15 beauftragen oder ausdrücklich aus dem Umfang nehmen |
| A10-02 | P1 (Gate) | **Der vorhandene Kandidat `dcc468cd` ist veraltet** (16 Commits, 20 Spiel-/Asset-Dateien weiter: Audio-Austausch, Lizenztexte, Versionszeile) und passt nicht zum Rechteinventar; `LICENSE.txt` und `FEEDBACK.txt` fehlen im Bundle. Darf nicht veröffentlicht werden | finaler Bau nach WP14/15 |
| A10-03 | P3 (Werkzeug) | `publish_itch.py` schiebt die geprüfte ZIP, WP12 verlangt Bundle-Verzeichnisse als Payload | **behoben in ALPHA-12:** das Skript schiebt Bundle-Ordner |
| A10-04 | P3 | `defects.md` führt erledigte Punkte teils noch als offen (z. B. A8-07 durch ALPHA-09, A9-01 bleibt offen); vor dem GO zu bereinigen, damit die P2-Liste stimmt | vor GO |

## N. ALPHA-11 (Publish, Verify & Hotfix Workflow, 2026-11-30)

Nichts veröffentlicht, nichts hochgeladen. Status **BLOCKED** ([ALPHA-11.md](ALPHA-11.md)).

| ID | Schwere | Befund | Stand |
|---|---|---|---|
| A11-01 | P2 (Werkzeug, behoben) | **Mein Aufnahmewerkzeug aus ALPHA-09 hat 706 Laufzeitdateien in das entpackte Linux-Bundle geschrieben** (`RiffRacers/build/alpha09/…`: Datenbanken, Logs, Einstellungen): relativer `--out`, die Release-Engine lief mit dem Bundle als Arbeitsverzeichnis. Die ZIPs waren nie betroffen; das erste RC-Manifest von ALPHA-10 nannte deshalb 800 statt 94 Linux-Dateien | behoben: `media_capture.py` löst `--out` absolut auf, der Fremdordner ist gelöscht, `rc_manifest.py` prüft Bundle-Ordner und ZIP-Inhalt Datei für Datei und lehnt Abweichungen ab (Test); Zahlen in ALPHA-10 und Gate korrigiert |
| A11-02 | P1 (Gate) | **Keine Veröffentlichung möglich:** Voraussetzung ist ein GO aus ALPHA-10 und die ausdrückliche Freigabe; beides liegt nicht vor (ALPHA-10 BLOCKED). Zusätzlich fehlen WP12 (Butler, Testseite) und der finale RC | Inhaber |
| A11-03 | P3 | Kanalnamen: `publish_itch.py` hängt `-beta` an (`linux-beta`), WP12 verlangt stabile Kanäle `windows` und `linux` ohne Version/Kanal im Namen | **behoben in ALPHA-12:** stabile Kanäle `windows`/`linux`, kein Suffix |

## O. ALPHA-12 (Butler & itch.io Deployment Pipeline, 2026-11-30)

Kein Upload, kein Login, kein öffentlicher Push. Status: Skript PASS, **Testseiten-Abnahme BLOCKED** ([ALPHA-12.md](ALPHA-12.md)).

| ID | Schwere | Befund | Stand |
|---|---|---|---|
| A12-01 | P1 (Gate G16, bedingt) | **Teilweise erledigt:** Testseite und Login stehen, ein echter Upload beider Kanäle ist bestätigt. **Offen (NOT RUN):** zweite Version, Installieren und Aktualisieren mit der itch-App, manueller Download, Delta-Größe | Inhaber ([itch-deploy-runbook.md](itch-deploy-runbook.md) §4) |
| A12-02 | P2 | butler v15.32.0 ist nur durch die beim Download berechneten Hashes gepinnt; broth veröffentlicht keine Prüfsumme | dokumentiert (`butler-lock.json`) |
| A12-03 | P2 | **Teilweise belegt am 2026-11-30:** Statusformat (Tabelle) und `+rc.N` in `--userversion` funktionieren. **Weiter unerprobt gegen itch.io:** `--hidden`, Tags aus den Kanalnamen, Rollback-Push; das öffentliche Projekt `brimframe/riff-racers` ist aus der Seiten-URL abgeleitet; **Login und `butler status` (Inhaber, 2026-11-30): „No channel found“ = Projekt aufgelöst, noch keine Kanäle (Teilbeleg)** | erste Probe auf der Testseite |
| A12-04 | P3 | Der alte Kandidat `dcc468cd` besteht die Prüfung für `public` nicht (`LICENSE.txt`, `FEEDBACK.txt` fehlen); gewollt, der finale Bau muss sie enthalten | finaler Bau |
| A12-05 | P2 (behoben) | **Erster echter Upload:** das Skript meldete nach dem Windows-Push UNCONFIRMED, weil `butler status` direkt nach dem Push (Build noch in Verarbeitung) „No channel found“ druckte und das Tabellenformat nicht bekannt war. Der Upload war erfolgreich | behoben: Tabelle gelesen, begrenzt gewartet, Test |

## P. ALPHA-13 (GitHub Actions Release Automation, 2026-11-30)

**Nicht umgesetzt auf Entscheidung des Inhabers** (kein GitHub-CI; gebaut und hochgeladen wird lokal). Die gebauten Workflows sind wieder entfernt ([ALPHA-13.md](ALPHA-13.md)).

| ID | Schwere | Befund | Stand |
|---|---|---|---|
| A13-01 | P3 | **Erster und einziger Lauf von `ci.yml` (Run 46453430645) schlug nach 49,8 min fehl;** `release-build.yml` und `release-verify.yml` liefen nie | erledigt durch Rückbau; Gate G17 N/A (Inhaber-Entscheidung) |
| A13-02 | P3 | Auf diesem Konto fehlen geschützter Branch (API 403) und Prüfer-Umgebung (Doku: erst Pro/Team für private Repositories); ein CI-Upload wäre nach dem WP ausgeschlossen | dokumentiert; hinfällig |
| A13-03 | P2 (behoben) | **Frischer Klon von `origin`: sechs Tests in `tests/test_audio_final.py` schlugen fehl** (Sprint-4-Historie `118b04c..18fc682a` fehlt, seit `demo` auf dem Squash-Commit sitzt; sie existiert nur als `refs/pull/2/head`) | Tests werden bei fehlender Historie übersprungen |
| A13-04 | P2 (behoben) | **Bitgenauer Vergleich der Reaktions-Clips mit den eingecheckten Dateien** scheiterte auf anderer Hardware an den letzten Float-Bits | Vergleich mit Toleranz 1e-5, Lauf-zu-Lauf bleibt bitgenau |
| A13-05 | P3 | **Die Audio-Tests brauchen `ffmpeg` und `ffprobe`** (11 Testdateien); auf einer neuen Maschine ohne sie schlägt `./tools/validate` fehl | auf neuen Maschinen installieren (dokumentiert in ALPHA-13.md §4) |
| A13-06 | P3 | `origin/demo` enthält die Workflows bis zum Push des Rückbaus (jeder Push mit ihnen startet 50 Minuten Freikontingent) | Push des Abschlusses |

## Q. ALPHA-14 (Ingame Update Notification, 2026-11-30)

Funktion gebaut und getestet; nichts veröffentlicht. Status **PASS mit Auflagen** ([ALPHA-14.md](ALPHA-14.md)).

| ID | Schwere | Befund | Stand |
|---|---|---|---|
| A14-01 | P2 | **Windows ungeprüft:** Defold-`http.request`, TLS und die Karte dort NOT RUN | E-5 (Windows-Gerät) |
| A14-02 | P2 | **Die echte Antwort mit `latest` ist nicht belegt:** die öffentliche Seite hat noch keinen Kanal (404 „invalid channel“), die Testseite antwortet „invalid game“ wie eine nicht existierende; belegt sind Status 404, 400 und Status 0 in der echten Engine und die Auswertung durch Mock-Tests | **teilweise belegt 2026-11-30:** die echte Antwort `{"latest":"0.1.0-alpha.1"}` kommt jetzt von der öffentlichen Seite (gleiche Version, keine Meldung); eine neuere Version noch nicht |
| A14-03 | P2 | **Standard AN** der Einstellung UPDATE CHECK: itch.io sieht die IP-Adresse; Entscheidung des Inhabers | **entschieden 2026-11-30: standardmäßig AN** |
| A14-04 | P3 | Release-Paket, Sichtbarkeit der Einstellung im Release, `update_target` im Paket, Controller und andere Auflösungen NOT RUN | finaler Bau |
| A14-05 | P3 | Build-Metadaten werden ignoriert: eine neue RC-Nummer derselben Version zeigt keine Meldung; keine dauerhaft übersprungene Version | dokumentiert (Vorgabe des WP) |
| A14-06 | P3 | `sys.open_url` nur mit Attrappe belegt (kein Browserstart in der Engine) | dokumentiert |

## R. ALPHA-15 (Savegame Compatibility & Migration, 2026-11-30)

Nichts veröffentlicht. Status **PASS mit Auflagen** ([ALPHA-15.md](ALPHA-15.md), [save-compat.md](save-compat.md)).

| ID | Schwere | Befund | Stand |
|---|---|---|---|
| A15-01 | P2 (behoben) | **Im Schutzmodus (neuere/beschädigte Datei, gescheiterte Migration) sah nur der Einstellungsbildschirm den Hinweis:** der Fortschritt der Sitzung ging still verloren | Karte im Hauptmenü mit Grund, Grund auch in den Einstellungen; Test begrenzt die Textlänge |
| A15-02 | P3 (behoben) | Zerrissene Datei nach einer Migration ohne `.backup`: die frische `.migration-backup` wurde nicht als Quelle gesucht | zweite Quelle der Wiederherstellung (Test S11) |
| A15-03 | P3 (behoben) | Keine bewusste Wiederherstellung für eine beschädigte Datei mit lesbarer Kopie | RESTORE BACKUP (behält die beschädigte Datei), nativ bis zum Klick geprüft |
| A15-04 | P2 | **Windows ungeprüft:** Speicherpfad `%APPDATA%\riff_racers`, `sys.save` und Umbenennen, Migration mit zwei Builds | Inhaber (E-5), nach dem finalen Bau |
| A15-05 | P3 | Dauerhaftigkeit bei Stromausfall nicht gemessen; Atomarität nur unter Linux belegt (temporäre Datei + Umbenennen), die Behauptung in `storage.lua` war vorher unbelegt | dokumentiert |
| A15-06 | P3 | Profil (`riff_racers`) und Rewind-Highlights (`riff-racers`) liegen in zwei Ordnern; nicht angeglichen, weil ohne Migration jeder Stand verwaisen würde | im Pfadvertrag |
| A15-07 | P3 (behoben) | Kein bewusster Neuanfang im Schutzmodus | **NEW PROFILE** (2026-11-30, Entscheidung des Inhabers): Rückfrage, Dateien werden umbenannt (`*.kept-<Zeit>`), nichts gelöscht; nativ in der Oberfläche geprüft. Zurück zum alten Stand nur von Hand |
| A15-08 | P3 | `.migration-backup` ist inhaltsgleich, aber nicht byte-gleich zur alten Datei (Defold schreibt Tabellenschlüssel in wechselnder Reihenfolge) | dokumentiert, native Prüfung über einen Start von der Sicherung |
| A15-09 | P3 | Itch-App-Update und zwei hochgeladene Versionen NOT RUN | nach dem finalen Bau |

## S. Final build 0.1.0-alpha.1 (2026-11-30)

Gebaut aus `1db484ef`, geprüft, **GO des Inhabers** ([release-gate.md](release-gate.md)). Belege: [artifacts/final/](artifacts/final/README.md).

| ID | Schwere | Befund | Stand |
|---|---|---|---|
| A16-01 | P2 (behoben) | **Die Standard-Rechteliste von `license_audit.py` war veraltet** (`artifacts/alpha04/audio-runtime-asset-list.csv`, 15 REVIEW vor dem Audio-Austausch): das Audit meldete die fünf ersetzten Schleifen noch als REVIEW | für den Release mit der neu erzeugten Liste gelaufen (`final_audit.py assets`): 122 CLEAR / 10 REVIEW. **Erledigt 2026-12-01:** Standardwert von `license_audit.py` ist jetzt `artifacts/final/audio-runtime-asset-list.csv` (132 Klänge, 122 CLEAR, 10 REVIEW, 0 Funde); ein Test prüft, dass die Standardliste existiert, nicht aus `alpha04` stammt und zum Manifest passt. **Vor jedem Release neu erzeugen** (`final_audit.py assets --out …`) |
| A16-02 | P2 | **Java nicht gepinnt für diesen Bau** (System-JDK Fedora OpenJDK 25.0.5); der gepinnte Temurin-Installer wurde nicht benutzt. Ein Neubau hätte die Windows-Abnahme entwertet | G15 FAIL, vom Inhaber im GO übernommen |
| A16-03 | P3 | `final_audit.py assets` überschreibt beim Aufruf den Sprint-4-Bericht `docs/engineering/audio-sprint-4/final/license-audit.json` (Nebenwirkung; zurückgesetzt) | dokumentiert |
| A16-04 | P3 | `publish_itch.py` druckte `None` als Version bei einem Bau ohne `+rc`; behoben. Neu: `--waive-rehearsal REASON` (nur öffentlich, mit Grund, im Ledger vermerkt, ersetzt nie das GO) | behoben, getestet |
| A16-05 | P3 | In `licenses/assets/registry.json` steht dreimal die URL `github.com/dcschmid/game-audio-forge` (Ihr Werkzeug) | **Entschieden 2026-12-01: bleibt** (Inhaber) |
| A16-06 | P3 | Die Datumsangabe „2026-12-01“ in Berichten von ALPHA-14/15 war falsch (richtig: 2026-11-30) | korrigiert |

