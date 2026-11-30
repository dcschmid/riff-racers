# ALPHA-06 — Release-Builds, Versionierung & Lizenzprüfung

Datum: 2026-11-30 · Branch `demo` · Basis `0d7ea312` (ALPHA-05, gepusht). **Quell-Commit der Bundles: `dcc468cd0a378e222603061862c17a658cdfdccb`**, Version `0.1.0-alpha.1+rc.1`, Channel `beta`, Verteilung `itch`, sauberer Baum (`dirty=false`). Spätere Commits dieses WP ändern nur Dokumentation unter `docs/` und `CHANGELOG.md`; Bundles enthalten sie nicht.

**WP-Status: Bau und Linux-Test bestanden; die Veröffentlichung bleibt BLOCKED nur noch am echten Windows-Test (B-02, E-5).** *(Nachtrag 2026-11-30: Der Inhaber hat die Rechte-Blocker B-03 und A6-03 freigegeben, siehe unten.)* Beide ZIPs (Linux, Windows) wurden aus demselben Commit gebaut, Prüfsummen und Paketinventar stimmen, das Linux-Bundle wurde entpackt, in Verzeichnissen mit Leerzeichen und auf einem schreibgeschützten Ordner gestartet, ein Rennen wurde mit echten Tastendrücken gefahren, das Spiel beendet sich sauber. **Blocker zum Zeitpunkt des Baus:** (1) **Windows ist nie auf echtem Windows gestartet worden** (keine Hardware, E-5 offen); ein Wine-Rauchtest bestand, ersetzt aber keinen Windows-Test → bleibt BLOCKED; (2) **15 Klänge mit ungeklärten Rechten (REVIEW) und 2 Konzeptbilder ohne Registerzeile sind im Bundle** → „ungeklärte Rechte = Blocker“. Die ZIPs sind ein **Kandidat zur Prüfung**, kein Freigabestand. **Nachtrag:** **Entscheidung des Inhabers 2026-11-30: freigegeben** (15 REVIEW-Klänge A-10/A-12 und die zwei Imani-Reed-Konzeptbilder A6-03 bleiben im Bundle). Das ist eine Entscheidung des Inhabers, keine rechtliche Prüfung durch mich; die Registrierung bei Stability AI (L13) bleibt seine Aufgabe. **Nachtrag 2026-11-30: der echte Windows-Test wurde vom Inhaber abgenommen (Windows 11, AMD Radeon 780M iGPU; Umfang nicht erfasst; auf der finalen Fassung zu wiederholen).** Offen für eine Freigabe blieben damals der echte Windows-Test; A6-04, A6-06, A6-11 und die Umformulierung der CC0-Aussagen sind im Repo umgesetzt ([license-audit.md](license-audit.md) §6), **die ZIPs `dcc468cd` enthalten das noch nicht** und müssen neu gebaut werden (Neubau auf dem finalen Commit nach ALPHA-14/15). Copyright-Inhaber: BrimFrame.

Artefakte: [license-audit.md](license-audit.md) (Lizenzinventar, Pflichten, Geheimnis-Prüfung) · [artifacts/alpha06/](artifacts/alpha06/) (Manifest `release.json`, `SHA256SUMS.txt`, Paketinventare beider Plattformen, `sizes.json`, Bob-Optionen, Bau- und Validierungsprotokolle, Lizenz-Audit-Rohdaten, Suchprotokolle, Smoke-Protokoll mit Bildern, Windows-Statikprüfung, Hilfsskripte) · [defects.md](defects.md) Abschnitt H · **ZIPs und Bundle-Ordner:** `dist/beta/0.1.0-alpha.1/{packages,linux,windows}/` (von Git ignoriert).

## 1. Abhängigkeit

ALPHA-05 `PASS mit Auflagen` (gepusht), Scope bestätigt (ALPHA-01). Offene Eingangsreste, die dieses WP **nicht** lösen kann: E-5 (Windows-Gerät), A-10/A-12 (Lizenzentscheidungen), Hören (A-20/A-21). Die Release-Messung aus ALPHA-05 (§7 dort) wurde in diesem WP versucht und ist nur teilweise gelungen (§3, §6).

## 2. Tatsächliche Änderungen

| Änderung | Datei(en) |
|---|---|
| Version `0.1.0` → **`0.1.0-alpha.1`**; Titel-Label **„Alpha v<Version>“** (statt „Demo v…“, Channel-Suffix entfällt, Candidate als `+rc.N`); RIFF_BUILD-Logzeile um `rc=` und `commit=` ergänzt | `game/core/version.lua`, `game/core/build_info.lua` |
| ZIP-Namen **`RiffRacers-Alpha-v<Version>[-<Channel>]-<Plattform>.zip`**, Manifest-`edition` `alpha`, Schema akzeptiert `Demo` und `Alpha`; `--rc N` für `build-release.sh` (SemVer-Build-Metadaten `+rc.N` in Manifest `rc`/`version_full`, `build-info.txt`, Bob-Einstellungen, Titel); README der Bundles „Alpha … early test build“, Windows-README ohne „QA required“-Floskel jetzt „not tested on real Windows hardware yet“ | `tools/release/{packaging,runtime,versioning,build}.py`, `tools/release/release-manifest.schema.json` |
| Tests: Namen, `rc`-Metadaten, Label | `tests/test_releases.py` (12 Tests), `tests/releases.lua` |
| **Lizenzregister um 9 Zeilen ergänzt** (79 erreichbare, im Projekt belegte Eigenwerke ohne Registerzeile, darunter die Wetter-Meshes aus A4-05) | `assets/licenses/registry.json` |
| **Neues Prüfwerkzeug** `tools/release/license_audit.py` (Inhalte, Register, Verteilungspflichten) | `tools/release/license_audit.py` |
| Dokumentation: Alpha-Bauanleitung, Plattformmatrix, Matrizen, Berichte | `docs/releases.md`, `docs/platform-test-matrix.md`, `docs/releases/alpha/*`, `CHANGELOG.md` |

**Nicht geändert:** Spiellogik, Assets, `game.project`, Launcher (`launcher/` bleibt aus den itch-ZIPs, E-4; er liest weiter das Präfix `RiffRacers-Demo-v` und müsste vor einer Auslieferung angepasst werden). **E-4:** Verteilung `itch` (kein Launcher, kein Updater im Bundle).

## 3. Ausgeführte Befehle und Ergebnisse

Umgebung: Linux (Fedora 44), Java 25.0.5, `bob.jar` Defold **1.14.1** (SHA-256 gegen `tools/defold-version.json` geprüft: gleich), Radeon 890M, `gamescope --backend headless` für die Spieltests.

| Befehl / Prüfung | Ergebnis |
|---|---|
| `.cache/ui-qa/bin/python -m unittest tests.test_releases`, `luajit tests/releases.lua` | **PASS** (12 Tests; `RELEASE CONTRACT PASS`, Label-Prüfungen) |
| `./scripts/build-release.sh 0.1.0-alpha.1 beta linux --distribution itch --rc 1` | **PASS**: volle Validierung im Lauf (1438 Python-Tests OK, 514 Lua-Dateien, 586 s), Bob `--variant release --archive resolve build bundle`, OpenGL-Rettungsengine, Laufzeitbibliotheken, Inventar |
| dasselbe `… windows …` (gleicher Commit; Validierung wiederverwendet: gleicher Baumschlüssel) | **PASS**: `x86_64-win32`, Vulkan-Lader eingebettet, Inventar |
| `sha256sum -c checksums/SHA256SUMS.txt` nach der Archivierung | **beide ZIPs OK** |
| Entpacken in `fresh dir/Linux Test/` und `…/Windows Test/` (Leerzeichen im Pfad) und **Gegenprüfung des Inventars** (`package-files.json`: Größe und SHA-256 jeder Datei) | Linux 93 Dateien, Windows 50 Dateien, **0 Abweichungen, 0 Dateien außerhalb des Inventars**; `riff-racers` und Engines `0755` im ZIP |
| `ldd` der Linux-Engines mit `lib/` | **0 „not found“**; höchste glibc-Version `GLIBC_2.34` (Ubuntu 22.04 hat 2.35). Ohne `lib/` findet dieser Rechner alle Bibliotheken im System, **der Fall „Runtime fehlt“ ist deshalb nicht erzwungen geprüft** |
| `tools/release/license_audit.py` | 508 Inhaltsdateien, **506 abgedeckt, 2 nicht** (A6-03); 132 Klänge = Inventar, 117 CLEAR / **15 REVIEW**; 35 Lizenztexte im Bundle gefunden, 0 fehlen; 7 Linux-Pakete mit Hinweisen, 20 Quellarchive mit SHA-256 geprüft (0 Abweichungen) |
| Suche nach Geheimnissen und persönlichen Daten in beiden Bundles | **keine eigenen Pfade, Tokens, Schlüssel, Zugangsdaten**; Treffer sind Defold-/Bibliotheks-Zeichenketten und Betreuer-Adressen in vorgeschriebenen Quellen ([license-audit.md](license-audit.md) §5) |
| **Linux-Spieltest (Release-Engine, `channel=beta`)**, frisches Profil, 1920×1080 auf der Radeon, echte Tastendrücke (XTest) | **PASS:** Start (`RIFF_BUILD version=0.1.0-alpha.1 channel=beta … dirty=false rc=1 commit=dcc468cd0a37`, entspricht Manifest und `build-info.txt`), Titelbild mit **„Alpha v0.1.0-alpha.1+rc.1“**, Hauptmenü, Streckenwahl, Intro, Grid, Rennstart, Fahren (4 × 20 s mit gedrücktem Gas, Fahrzeug bewegt sich, Boxen-/Schadenshinweise, Wetter Regen+Nebel), Pause, Zurück ins Hauptmenü mit Bestätigung, Beenden mit Bestätigung: **Exitcode 0**. Bilder: [smoke/linux-release-1080p-flow.jpg](artifacts/alpha06/smoke/linux-release-1080p-flow.jpg) |
| **Rennuhr gegen Wanduhr** (Ersatz für Bildzeiten, siehe §6) im 80-s-Fenster bei 1920×1080 | Rennzeit 0:28,03 → 1:50,18 über 82,2 s Wanduhr: **Verhältnis 1,000** in vier 20-s-Schritten (20,00 s je 20 s): das Spiel lief mit 60 Hz in Echtzeit, ohne Zeitlupe, mit 12 Fahrern und Regen+Nebel |
| Prozesswerte Release-Engine im selben Fenster | Haupt-Thread **0,75 Kerne** bei 60 fps (klares Wetter, früherer Lauf: 0,66), Tonthread 0,03; RSS 423–438 MiB (Debug-Messung ALPHA-05 Iron Chorus: 407 MiB) |
| **Entwickler-Schalter im Release**: F1, End, Entf im Rennen | **nichts Sichtbares** (kein Overlay, keine Aufnahme/Marker, Bild unverändert) |
| **Schreibgeschütztes Installationsverzeichnis** (`chmod -R a-w`), eigener `HOME` | **PASS:** Start, Menü, Beenden mit Exitcode 0; **0 Dateien im Programmordner verändert**; Speicherstand nur unter `~/.local/share/riff_racers/` |
| **OpenGL-Rettungsengine** (Xvfb, Software-GL, `--backend=opengl`, `RIFF_ALLOW_SOFTWARE=1`) | **PASS:** startet, Titel und Hauptmenü sichtbar, `RIFF_BUILD` gleich. Unter Xvfb **ohne** diese Schalter beendet sich der Start sofort mit Exitcode 1, im Startprotokoll steht nur `MESA: info: vulkan: No DRI3 support detected - required for presentation`; der Starter fällt **nicht** automatisch auf OpenGL zurück und zeigt keine Meldung (A6-09, betrifft nur X-Server ohne DRI3) |
| **Windows-Bundle unter Wine 11.21 (Staging)**, isolierter Wine-Präfix, 1280×720, Ton abgeschaltet, echte Tastendrücke | **PASS (nur Wine):** `RiffRacers.exe` startet, Vulkan-Swapchain auf der Radeon, Titel mit „Alpha v0.1.0-alpha.1+rc.1“, Menüs, Rennen auf Iron Chorus, Fahren, F1/End/Entf wirkungslos, Pause, Hauptmenü, Beenden mit **Exitcode 0**; Rennuhr = Wanduhr (0:09,26 → 0:29,28 → 0:49,28 in 2 × 20 s); Speicherstand unter `%APPDATA%\riff_racers\`, Programmordner unverändert. Wine-Fehlerzeilen nur wegen des bewusst abgeschalteten Audiogeräts. Bilder und Protokoll: [smoke-wine/](artifacts/alpha06/smoke-wine/). **Wine ist nicht Windows** (kein echter Windows-Treiber, kein XInput, kein Windows-Ton, kein Defender) |
| Windows-Bundle: Statikprüfung | `RiffRacers.exe` PE32+ x86-64 (GUI), importiert nur Windows-Systembibliotheken (kein VC-Runtime-Import), `vulkan-1.dll` beiliegend, Lizenztexte, README mit Hinweis „not tested“ ([windows-static-check.txt](artifacts/alpha06/windows-static-check.txt)). **Das ist kein Lauf.** |
| `./tools/validate --quick` nach den Änderungen | **PASS** (1387 Tests, kein Release-Gate; die volle Validierung lief im Bau, s. o.) |
| **MangoHud** (Bildzeiten der Release-Engine) | **fehlgeschlagen:** mit `MANGOHUD=1` stürzt die Defold-Engine beim Start ab (`free(): invalid pointer`); `gamescope --mangoapp` schrieb keine Logdatei. **Bildzeiten der Release-Engine: NOT RUN** (A6-08) |

Einmalig entdeckt und behoben (Werkzeugfehler, kein Spielfehler): ein zweiter Teilbau (`linux`) nach einem neuen Commit bricht mit „Partial rebuild provenance differs; run a full build“ ab, solange `dist/beta/<Version>/` noch das Manifest des alten Commits enthält; ein „voller Bau“ würde HTML5 mitbauen (außerhalb des Alpha-Umfangs). Abhilfe: `rm -rf dist/beta/<Version>` und beide Plattformen nacheinander bauen (in `docs/releases.md` vermerkt).

## 4. Prüfsummen, Größen, Manifest (Kandidat `0.1.0-alpha.1+rc.1`)

| Paket | Bytes | SHA-256 |
|---|---:|---|
| `RiffRacers-Alpha-v0.1.0-alpha.1-beta-Linux-x86_64.zip` | 148 098 489 (141,2 MiB; entpackt 213 158 192, 94 Dateien) | `49e35056a3b8d021c948f82e4d2856c4a4d0af6029800121256a1da843d763cb` |
| `RiffRacers-Alpha-v0.1.0-alpha.1-beta-Windows-x86_64.zip` | 141 765 453 (135,2 MiB; entpackt 204 448 157, 51 Dateien) | `3196a3897c48f18d4217875936cbef76ea1e08a3f2d85061337e57754115214d` |

Manifest ([release.json](artifacts/alpha06/release.json)): `version 0.1.0-alpha.1`, `rc 1`, `version_full 0.1.0-alpha.1+rc.1`, `channel beta`, `distribution itch`, `edition alpha`, `save_version 5`, Build-ID `0.1.0-alpha.1-beta-dcc468c-a5fcc335a19f`, Quellfingerabdruck `a5fcc335…`, Engine Defold 1.14.1 (`sha1 ee283d4d…`), Quell-Commit `dcc468cd…`, `dirty false`. **Version in Spiel (Titelbild, RIFF_BUILD-Zeile), `build-info.txt` und Manifest sind konsistent.** Bob-Optionen: [bob-options.json](artifacts/alpha06/bob-options.json) (`--variant release --archive`, `defoldsdk ee283d4d…`, `shader-adapters opengl,vulkan`, Linux zusätzlich OpenGL-Engine). Bekannte Abhängigkeiten: Linux 7 Ubuntu-22.04-Pakete (unverändert, mit Quellen), Windows LunarG Vulkan Runtime 1.4.357.0.

**Keine Behauptung byteidentischer Builds.** Derselbe Commit wurde **nicht** zweimal gebaut; ein Probebau am Vorgänger-Commit `331e8b70` (nur Registerzeilen/Werkzeug anders) liefert andere Archive und Engine-Dateien, weil Commit und Fingerabdruck in `game.projectc` stehen — das ist kein Reproduzierbarkeitstest. Gesichert ist nur die deterministische ZIP-Serialisierung bei gleichen Bundle-Bytes (Tests `tests/test_releases.py`). Der Bau holt Engines aus dem Zwischenspeicher bzw. dem Defold-Bauserver (`Engine build took 1,9 s` im Protokoll, kein Hochladen beobachtet).

## 5. Abnahmekriterien

| Kriterium | Stand |
|---|---|
| Beide angekündigten ZIPs aus demselben freigegebenen Commit | **gebaut aus demselben Commit** (`dcc468cd`); **„freigegeben“ nein** (B-03/A6-03 offen) |
| Tatsächliche Start-/Spieltests auf nativen Zielsystemen | **Linux: erfüllt** (ein Gerät, Radeon 890M, Fedora 44; **nicht** Ubuntu 22.04). **Windows: NOT RUN → BLOCKED** (B-02) |
| Lizenzinventar komplett und Verteilungspflichten erfüllt | **Inventar vollständig** ([license-audit.md](license-audit.md)); **Pflichten erfüllt, soweit Rechte geklärt**: Texte, Hinweise und Quellarchive liegen bei; **ungeklärt:** 15 Klänge (L21/L30/L36/L37), 2 Konzeptbilder, Texte der erzeugten Musik (A6-04) |
| Keine Secrets | **erfüllt** (Suche, kein eigener Fund) |
| Checksummen nach Archivierung geprüft | **erfüllt** (`sha256sum -c` und Dateiinventar) |
| Version in Spiel und Manifest konsistent | **erfüllt** |
| Nicht getestete Plattform bleibt BLOCKED | **Windows BLOCKED** (Wine-Rauchtest PASS, kein Ersatz) |

## 6. Manuelle Tests (PASS / FAIL / NOT RUN)

| Test | Ergebnis |
|---|---|
| Linux-Release: Start, Menüs, Rennstart, Fahren, Pause, Beenden (Tastatur) | **PASS** (automatisiert mit echten Tasten, nicht von Hand) |
| Linux-Release: **ein Rennen bis zum Ziel** | **NOT RUN** (die Release-Engine kennt kein Autoplay; ein Rennen über sieben Runden ließ sich nicht blind steuern); Ziel, Ergebnisse, Meisterschaft nur in der Debug-Engine (ALPHA-02) |
| Linux-Release: **Bildzeiten, 1 %-Low, vsync** | **NOT RUN** (MangoHud-Absturz); Ersatz: Rennuhr = Wanduhr (Echtzeit bei 60 Hz) und Haupt-Thread 0,66–0,75 Kerne |
| Linux auf **Ubuntu 22.04** (Zielplattform des Bundles) | **NOT RUN** (kein Gerät) |
| Linux-Release mit **Controller**, **echtem Bildschirmfenster/Vollbild**, **hörbarem Ton** | **NOT RUN** (Tests liefen unter `gamescope headless` mit Tastatur; Ton nicht beurteilt) |
| Windows (echtes Windows): Start, Spiel, Controller, Speicherstand, Anzeige | **NOT RUN → BLOCKED** (keine Windows-Hardware) |
| Windows-Bundle unter **Wine** (Start, Menüs, Rennen, Pause, Beenden) | **PASS** (Rauchtest, siehe §3; kein Gate) |
| Itch.io-Seite, `butler`-Push, Update-Hinweis | **NOT RUN** (bewusst nicht ausgelöst; WP-Regeln: keine Veröffentlichung ohne Freigabe) |
| Fresh-Install durch einen Fremden / Fehlende Runtime / fremde Distribution | **NOT RUN** |

**Hinweis zum Ton:** Die Spieltests liefen ohne ausdrückliche Stummschaltung (`ALSOFT_DRIVERS=null` fehlte, anders als in ALPHA-04); die Engine nutzte das Standard-Audiogerät (PipeWire). Dadurch kann während der Läufe Spielton über die Lautsprecher des Inhabers hörbar gewesen sein (etwa 15 Läufe von 30 s bis 3 min). Das war nicht beabsichtigt.

## 7. Verbleibende Risiken

- **Windows ist auf echtem Windows ungeprüft.** Das ZIP ist gebaut, statisch plausibel und läuft unter Wine (Start, Menüs, Rennen, Beenden); ob es unter Windows Vulkan/OpenGL findet, Controller, Ton und Speicherstände nutzt, ist unbekannt. Ohne Test bleibt die Plattform BLOCKED (E-5).
- **Rechte:** B-03 (15 REVIEW-Klänge) und A6-03 (2 Konzeptbilder, KI-Vorlage ohne Lizenzaussage) verhindern die Veröffentlichung. Die Musik-/Klangherkunft KI-erzeugter Stücke ist urheberrechtlich nicht bewertet (O-12).
- **Die Release-Leistung ist nur indirekt belegt** (Echtzeit bei 60 Hz, 0,66–0,75 Kerne im Haupt-Thread). Auf schwächerer CPU oder GPU nicht gemessen; E-6 (Schwellenwerte) bleibt offen.
- **Ein Linux-Rechner, Fedora statt Ubuntu 22.04.** Die glibc-Obergrenze (2.34) und die mitgelieferten Ubuntu-Bibliotheken sprechen dafür, dass 22.04 reicht; getestet ist es nicht.
- **Kein Reproduzierbarkeitsnachweis**, kein zweiter Bau desselben Commits.
- **Dateinamen:** `…-Alpha-v0.1.0-alpha.1-beta-…` enthält „alpha“ und „beta“; ob der Channel-Suffix im itch-Namen bleiben soll, ist Geschmackssache (E-10).
- **Nach WP14/15** muss derselbe Prozess auf dem finalen Commit wiederholt und jedes Artefakt neu geprüft werden (Vorgabe des WP).

## 8. Folgeaufgaben

1. **Inhaber:** E-5 (Windows-Gerät und Person); A-10/A-12 und Entscheidung zu B-03 (15 Klänge behalten, ersetzen oder entfernen); **A6-03** (2 Konzeptbilder: Rechte bestätigen oder Rückfall entfernen — ich kann das als eigenes kleines Paket umsetzen, es berührt `shell.gui` und fünf UI-Skripte); A6-04, A6-06, A6-11; Entscheidung E-9 (Bildraten-Ankündigung), E-10 (Dateinamen); Namensnennung des Inhabers bestätigen.
2. **Nächstes WP (auf Anweisung):** ALPHA-07; danach nach WP14/15 der erneute Bau auf dem finalen Commit (`rm -rf dist/beta/<Version>`, Linux dann Windows, `license_audit.py`, Suchlauf, Smoke).
3. **Release-Messung nachholen**, sobald ein Weg zu Bildzeiten der Release-Engine existiert (Vorschlag: Vulkan-Layer ohne Injektion in die Defold-Engine oder ein von Defold unterstütztes Messfenster im Release; MangoHud-Injektion fällt aus).
4. Optional: `gamescopectl screenshot` funktioniert unter `gamescope headless` mit der Radeon und löst damit das Problem der schwarzen Aufnahmen aus A4-02 (Flackerprüfung `vfx_flash_scan.py` könnte damit statt `x11grab` laufen; nicht ausgeführt).

## 9. Commit-Referenz

Bundles aus **`dcc468cd`** (davor `331e8b70`: Version/Wortmarke/`--rc`). Berichte, Artefakte und Anleitung stehen im Commit dieses WP (`git log --oneline -4`). Rollback der Code-Änderungen mit `git revert dcc468cd 331e8b70`; die ZIPs sind erzeugte Dateien unter `dist/` (nicht in Git).
