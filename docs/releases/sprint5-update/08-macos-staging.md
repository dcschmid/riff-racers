# S5U-08 — macOS-Staging, Rechte und Metadaten

Stand: 2026-12-06. Branch `0.2.0-alpha.1`, Start-Commit `1ad797e8`. Eingaben: die beiden Bob-Bundles aus S5U-06/07 (Quellstand `ed7e4897`, Build-ID `0.2.0-alpha.1-beta-ed7e489-a403dc957876`). **Nichts hochgeladen, `game.project` unverändert, kein Butler-Aufruf.**

**Status: PASS** (Abnahme des Pakets: beide Staging-Ordner enthalten eine vollständige `.app` mit korrekten Rechten und Metadaten, keine kaputten Symlinks). Das sagt **nichts** über einen Start auf macOS: **NOT TESTED** (S5U-09).

## 1. Neues Werkzeug (nur Release-Werkzeug, kein Spielcode)

| Datei | Zweck |
|---|---|
| `tools/release/stage_macos.py` | stellt **eine** Bob-`.app` zusammen mit den Hinweisdateien der anderen Desktop-Pakete bereit, prüft sie vorher, schreibt Prüfsummen und ein ZIP mit Unix-Rechten; lädt nichts hoch und ist **nicht** in `build.py`/`publish_itch.py` eingehängt (deren Windows/Linux-Wege bleiben unberührt) |
| `tools/release/runtime.py` | `common_files()` bekommt den Parameter `architecture` und README-Texte für `macos-intel`/`macos-arm64` (Linux/Windows-Ausgabe unverändert, per Test belegt) |
| `tests/test_releases.py` `MacosStaging` | 3 Tests: gutes Bundle (nur die Startdatei 0755, ZIP behält das Recht, ein `.app`, kein Überschreiben), 4 Ablehnungsgründe plus kaputter Symlink, unveränderte Linux/Windows-`build-info` |

Die Einstellungen werden aus der `.app` selbst gelesen (`game.projectc`), nicht aus dem Arbeitsbaum neu berechnet: der Arbeitsbaum hat sich seit dem Build geändert (u. a. dieses Werkzeug liegt in `tools/`, das in den Quell-Fingerabdruck eingeht), die Build-Identität soll aber die des gebauten Bundles bleiben.

## 2. Vorprüfungen (Schritte 1 bis 4)

Das Werkzeug lehnt ab, wenn eines davon nicht stimmt; für beide Bundles ohne Befund:

| Prüfung | Intel | arm64 |
|---|---|---|
| tatsächlicher App-Name (ausgelesen, nicht angenommen) | `RIFF RACERS.app` | `RIFF RACERS.app` |
| `CFBundleIdentifier` = `[osx] bundle_identifier` aus `game.project` | `brimframe.riffracers` | `brimframe.riffracers` |
| `CFBundleShortVersionString` = `version.lua` = `game.projectc` | `0.2.0-alpha.1` | `0.2.0-alpha.1` |
| Programmdatei aus `CFBundleExecutable` und Icon-Datei vorhanden | ja | ja |
| `game.projectc` `architecture` | `x86_64` | `arm64` |
| Mach-O-CPU der Programmdatei | `0x01000007` | `0x0100000C` |
| gebaut aus sauberem Baum (`dirty = 0`) | ja | ja |
| Symbolische Links im Bundle (`find -type l`) | **0** | **0** |
| ungewöhnliche Rechte außer der Startdatei | keine (Dateien `0644`) | keine |

Weil es **keine** Symlinks gibt, ist eine ZIP-Archivierung verlustfrei möglich; das Werkzeug verweigert Symlinks im ZIP, falls spätere Bundles welche enthalten sollten. Für Butler gilt der Staging-Ordner selbst (siehe §5).

## 3. Rechte (Schritt 3)

Genau **eine** Rechteänderung: `Contents/MacOS/RIFFRACERS` von `rwxr--r--` auf `rwxr-xr-x` (Befund aus S5U-06/07, Defold-Handbuch: `chmod +x` für alle). Alle Daten bleiben unverändert (`0644`). Gemessen nach dem Staging und nach dem Entpacken des ZIP: Startdatei `rwxr-xr-x`; Entpacken in ein leeres Verzeichnis ergibt **dieselbe Baumstruktur** wie der Staging-Ordner (`diff -rq` ohne Unterschied).

## 4. Ergebnis (Schritte 1, 5 bis 7)

Je Architektur ein **eigener** Ordner, nichts gemischt, keine `.dmg`, kein Installer:

| Ablage (nicht versioniert, `dist/`) | Inhalt |
|---|---|
| `dist/s5u08-macos-intel/` | `RIFF RACERS.app`, `README.txt`, `LICENSE.txt`, `THIRD_PARTY_NOTICES.txt`, `FEEDBACK.txt`, `build-info.txt`, `licenses/`, `SHA256SUMS.txt` (56 Dateien) |
| `dist/s5u08-macos-arm64/` | dasselbe für Apple Silicon (56 Dateien) |
| `dist/RiffRacers-Alpha-v0.2.0-alpha.1-beta-macOS-Intel.zip` (150 MB) | Tester-ZIP des Intel-Ordners |
| `dist/RiffRacers-Alpha-v0.2.0-alpha.1-beta-macOS-AppleSilicon.zip` (150 MB) | Tester-ZIP des arm64-Ordners |

Prüfsummen als Belege: `macos-staging/{intel,arm64}-folder-SHA256SUMS.txt` (je 55 Dateien, mit `sha256sum -c` geprüft: alle OK) und `macos-staging/zip-SHA256SUMS.txt`. **Hinweis:** das Datum im ZIP folgt dem Commit-Zeitpunkt (`SOURCE_DATE_EPOCH`, wie bei den anderen Paketen); die ZIP-Prüfsummen ändern sich daher mit jedem neuen Commit. Maßgeblich für eine Veröffentlichung ist der in S5U-10/S5U-11 eingefrorene Stand, nicht diese Zwischenstände.

Der Ordner enthält neben der `.app` Text- und Lizenzdateien (wie bei Linux/Windows). Das README sagt dem Spieler, **für welche Architektur** der Download ist und dass er **unsigniert und nicht notarisiert** ist (Gatekeeper-Schritte: macOS 15 und neuer „Open Anyway“ unter Datenschutz & Sicherheit, ältere Versionen Control-Klick > Öffnen; die Formulierung stützt sich auf die Quellenliste des Auftragspakets (Apple-Hinweis zu Gatekeeper unter macOS Sequoia, Defold-macOS-Handbuch), **nicht** auf einen eigenen Mac-Test). Es verspricht weder Rosetta noch Leistung.

## 5. itch.io-Vorbereitung (Schritt 7), nur Planung

| Punkt | Stand |
|---|---|
| Kanalnamen | `macos-intel` und `macos-arm64` (enthalten `mac`, itch erkennt die Plattform daran); der Name trägt **keine** verlässliche Architekturangabe, die Beschriftung muss auf der Projektseite stehen (S5U-11) |
| Was gepusht würde | der Staging-**Ordner** (Butler verarbeitet die `.app` darin), nicht die nackte Mach-O-Datei und nicht das ZIP |
| Skript | `publish_itch.py` kennt nur Windows und Linux (`KEYS`, Reihenfolge, Prüfung „exactly Windows and Linux“) und ist der **einzige erlaubte Push-Weg**. Für macOS ist dort noch **nichts** vorbereitet: das ist ein offener Punkt für S5U-11 und braucht deine Freigabe, nicht ein Aufruf per Hand |
| Entkopplung vom Buildsystem | die Staging-Ordner sind Kopien; kein Build-Prozess schreibt dort. Beim späteren Push dürfen sie sich nicht ändern (Butler-Hinweis aus der Quellenliste); das Einfrieren übernimmt der RC-Manifest-Schritt in S5U-10/11 |

## 6. Was nicht geprüft ist

* Start, Menü, Rennen, Controller, Audio, Speicherstände, Gatekeeper-Verhalten und die README-Schritte auf einem **echten Mac** (kein Mac im Auftrag): `NOT TESTED`.
* Das Verhalten des itch-Clients und der Web-Seite mit den Mac-Kanälen; Butler-Vorschau (`push-preview`) wurde **nicht** ausgeführt.
* Die Aussage, dass die Intel-Datei unter Rosetta läuft: nicht gemacht, nicht geprüft.

## 7. Freigaben und Rücknahme

| Freigabe | Stand |
|---|---|
| (a) Design, (b) `game.project` | erteilt und angewandt (S5U-02/03/05) |
| (c) Butler-Push | offen, nicht Teil dieses Pakets |

Rücknahme: `git revert <Commit>` (Werkzeug, Tests, `runtime.py`-Parameter, Dokumente); `dist/s5u08-macos-*` und die beiden ZIPs bei Bedarf löschen (nicht versioniert).
