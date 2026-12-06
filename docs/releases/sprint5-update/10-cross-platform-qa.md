# S5U-10 — Plattformübergreifende QA (4-Ziel-Matrix)

Stand: 2026-12-06. Branch `0.2.0-alpha.1`, Start-Commit `9705f1b5`. Gebaut und geprüft mit der Version **`0.2.0-alpha.1`**. **Nichts hochgeladen, `game.project` unverändert, kein Butler-Aufruf, keine Spieländerung.**

**Status: PARTIAL.** Linux ist auf dieser Maschine vollständig geprüft (PASS). Windows ist nur unter Wine geprüft und **nicht auf echter Windows-Hardware** (`NOT TESTED`). macOS Intel und Apple Silicon sind **`NOT TESTED`**. Fehlende Mac- und Windows-Tests dürfen kein volles PASS ergeben, deshalb PARTIAL.

## 1. Version und Buildidentität (Schritt 1)

| Ziel | Quelle | Build-ID | Beleg |
|---|---|---|---|
| Linux x64 | `9705f1b5` | `0.2.0-alpha.1-beta-9705f1b-d28cef83dcd5` | `dist/beta/0.2.0-alpha.1/linux`, ZIP SHA-256 `ca9b1db6…043d` |
| Windows x64 | `9705f1b5` | `0.2.0-alpha.1-beta-9705f1b-d28cef83dcd5` | `dist/beta/0.2.0-alpha.1/windows`, ZIP SHA-256 `02403c5f…7815` |
| macOS Intel | `ed7e4897` | `0.2.0-alpha.1-beta-ed7e489-a403dc957876` | S5U-06/08 |
| macOS Apple Silicon | `ed7e4897` | `0.2.0-alpha.1-beta-ed7e489-a403dc957876` | S5U-07/08 |

**Befund:** Die Build-IDs sind **nicht** identisch, weil die Mac-Bundles aus einem früheren Commit stammen. Der Spielinhalt ist aber derselbe: `git diff ed7e4897 9705f1b5 -- game assets game.project input launcher scripts` ist **leer**; verändert wurden nur `tools/` und `tests/` (Staging-Werkzeug), die in den Quell-Fingerabdruck eingehen. Für eine Veröffentlichung gilt: **alle vier Ziele aus demselben Freeze-Commit neu bauen** (Mac je rund eine Minute, Linux und Windows je einige Minuten), damit die Build-ID auf allen Plattformen gleich ist. Das gehört in S5U-11. `build.py` lief je Plattform einzeln (`--distribution itch`, Kanal `beta`); die volle Validierung lief dabei einmal durch (598 s) und wurde für Windows wiederverwendet (gleicher Baum); `checksums/SHA256SUMS.txt` des Release-Ordners: 2 von 2 OK; Release-Manifest nennt genau Windows und Linux.

## 2. Matrix

Status je Zeile: PASS / PARTIAL / NOT TESTED / N/A. „Wine“ heißt: Windows-Programm unter Wine 11.21 mit der Radeon über winevulkan (Wine ist nicht Windows).

| Prüfung | Linux x64 | Windows x64 | macOS Intel | macOS Apple Silicon |
|---|---|---|---|---|
| Paket entpacken, Struktur, README | **PASS** (ZIP wie ein Spieler entpackt, Startdateien `rwxr-xr-x`) | **PASS** (Inhalt/README geprüft) | PASS Paketstruktur (S5U-08) | PASS Paketstruktur (S5U-08) |
| Start und Beenden | **PASS** (Release-Bundle über `riff-racers`, Beenden aus dem Menü, Prozess endet 0,1 s nach der Bestätigung) | **PARTIAL** (Wine: Start, Beenden, Exitcode 0; echtes Windows `NOT TESTED`) | NOT TESTED | NOT TESTED |
| Menüs | **PASS** (Titel, Hauptmenü, Pause, Leave-/Quit-Bestätigung; Hauptmenü und Titel pixelgleich zum ausgelieferten 0.1.0-alpha.1) | PARTIAL (Wine, Bilder in `qa-s5u10`) | NOT TESTED | NOT TESTED |
| World-1-Rennen (Iron Chorus, Quick Race, Fahren, HUD, Pause) | **PASS** | PARTIAL (Wine: gleiches Rennen, 12 Fahrer, HUD, Fahren) | NOT TESTED | NOT TESTED |
| HUD bei 1280×720 und 1280×800 | **PASS** (beide Größen gesehen: Position, Runde, Zeit, Minikarte, Rangliste, Tempo; kein Abschneiden) | PARTIAL (nur 1280×720 unter Wine) | NOT TESTED | NOT TESTED |
| Controller | **PASS (nicht erneut gefahren):** das Pad-Regressionspaket S5-34 (virtuelles Xbox-Pad, 40 Boxenstopp-Läufe) gilt, denn seit `952c9c64` hat sich **keine Eingabe-Datei** geändert (31 Dateien in `game`/`assets`, keine mit Eingabe, Pad oder Belegung). Echter Controller: nur der 8BitDo (Inhaber), kein Xbox-/PS-Gerät | NOT TESTED (keine Windows-Hardware, kein XInput-Test) | NOT TESTED | NOT TESTED |
| Fahrerauswahl und Karts, Boxenstopps, Shortcuts, Sprünge | **PARTIAL:** Quick-Race-Fluss mit dem Standardfahrer gesehen; die Stichproben der Spielinhalte kommen aus den Sprint-5-Paketen (S5-xx, Entwicklungs-Engine), **nicht** neu aus dem Release-Bundle | NOT TESTED | NOT TESTED | NOT TESTED |
| Speichern/Laden und Upgrade aus Sprint-4-Alpha-Ständen | **PASS** (28 von 28 native Szenarien gegen das neue Linux-Bundle, darunter 12 Upgrade-Fälle, beschädigte/geschützte/schreibgeschützte Ordner, Kill beim Schreiben, manuelle Wiederherstellung, Build A schreibt / Build B liest und zurück; `SAVE_VERSION` bleibt 5, kein Schemawechsel) | NOT TESTED mit echten Windows-Ständen; unter Wine entsteht das Profil im `AppData`-Pfad des Präfix und wird beim zweiten Lauf gelesen | NOT TESTED | NOT TESTED |
| Audio | **PASS** (OpenAL-Aufnahme des Releases: Mittel −25,6 dB, Spitze −7,8 dB, kein Stummlauf; der alte Build −25,6 / −8,1 dB) | NOT TESTED (Wine ohne Audiogerät, `mmdevapi` bewusst aus) | NOT TESTED | NOT TESTED |
| Icon sichtbar | PARTIAL: `.desktop`-Eintrag gültig und Fenster-Klasse passt (S5U-04); Anzeige in Menü/Taskleiste NOT TESTED | PARTIAL: acht Icon-Slots und Gruppen-Icon im Exe (`wrestool`), Anzeige im Explorer NOT TESTED | NOT TESTED (`icon.icns` im Bundle bitgleich, Finder/Dock nicht gesehen) | NOT TESTED |
| README je Plattform korrekt | **PASS** (Linux: Start, Installer, Speicherhinweis) | **PASS** (Hinweis „nicht auf echter Hardware getestet“ steht drin und stimmt) | PASS Text (Gatekeeper-Hinweis, Architektur) | PASS Text |
| Mac-Signaturhinweise und Rechte verständlich | – | – | Text vorhanden, auf einem Mac **nicht** gelesen/befolgt | wie links |

## 3. Messungen (Linux, Release-Bundle `9705f1b5`)

* **Ablauf (identisch zum Alpha-QA-Plan, echte Tastendrücke per XTest):** Titel, Intro-Überspringen, Hauptmenü, Quick Race, Rennstart, Fahren, Pause, Rückkehr ins Hauptmenü, Beenden. 9 Bildschirmfotos je Größe, keine Lua-Fehler im Log (`ERROR:SCRIPT` 0), Build-Zeile im Log `RIFF_BUILD version=0.2.0-alpha.1 … platform=Linux … commit=9705f1b53414`.
* **Vorher/nachher (Schritt 8):** der gleiche Plan auf dem ausgelieferten **0.1.0-alpha.1**: Titel 0,01 % und Hauptmenü 0,0 % der Pixel unterschiedlich, Laufzeit bis zum Beenden 145,3 s gegenüber 145,4 s, Audiopegel wie oben. Die Rennbilder unterscheiden sich erwartungsgemäß (laufendes Rennen mit Zufall, und Sprint 5 hat das Fahrgefühl bewusst geändert); **das ist kein Gameplay-Vergleich**, sondern der Nachweis, dass Menü- und Lebenszyklus-Pfad unverändert funktionieren.
* Das Gamepad-Log der Maschine zeigt wie im Alpha „No gamepad map found … Framework Laptop 16 Keyboard Module“ (kein Controller, das Tastaturmodul meldet sich als Gamepad): unverändert gegenüber 0.1.0-alpha.1, kein Befund.

## 4. Messungen (Windows unter Wine)

* Bundle aus dem ZIP entpackt, `wine RiffRacers.exe` in einem privaten Wine-Präfix, innerhalb von **headless gamescope** (kein Fenster auf dem Desktop), mit denselben Tasten wie unter Linux: Titel, Hauptmenü, Rennen, Fahren (44 km/h, Rang 12 von 12 beim Anfahren), Pause, Zurück, Beenden mit Exitcode **0**; `log.txt` neben der Exe wird geschrieben (Build-Zeile `platform=Windows … commit=9705f1b53414`). Das Windows-Programm trägt die 8 Icon-Slots und das Gruppen-Icon aus S5U-03.
* Die Wine-Zeilen zu Audio (`WASAPI … 0x80040154`) sind die Folge des bewusst abgeschalteten Audiogeräts und stehen genauso im alten Build.

## 5. Befunde und Bugs (Schritt 6)

| # | Befund | Einordnung |
|---|---|---|
| F-1 | In **einem von zwei** vollständigen Wine-Läufen des neuen Windows-Builds stand am Ende im `log.txt`: `ERROR:GAMESYS: The collection /game/main/main.collectionc could not be disabled since it is not enabled.` Der zweite identische Lauf, der Boot-Lauf und alle Linux-Läufe zeigen die Zeile **nicht**; der alte Windows-Build (0.1.0-alpha.1) unter Wine ebenfalls nicht. Spielablauf, Speichern und Exitcode waren unauffällig. | **Nicht reproduzierbar, keine sichtbare Wirkung.** Ursache offen (`game/app/loader.lua` sendet beim Entladen `disable`/`final`/`unload` an den Proxy). Auf echtem Windows beobachten, vor einem Windows-Release erneut prüfen. Kein Blocker aus meiner Sicht, aber **nicht erklärt** |
| F-2 | Die Mac-Bundles tragen eine andere Build-ID als Linux/Windows (Quelle `ed7e4897`) | Kein Spielunterschied (§1), aber vor dem Release alle vier aus demselben Commit neu bauen |
| F-3 | Controller, Fahrer/Karts-Stichproben, Boxenstopps und Sprünge wurden im **Release-Bundle** nicht neu geprüft | Abgedeckt nur durch die Sprint-5-Pakete auf der Entwicklungs-Engine; für ein öffentliches Release wäre ein Lauf aus dem Release-Bundle mit dem Standardfahrer plus einer Stichprobe sinnvoll |
| F-4 | Ein echter Windows-Lauf (Explorer-Icon, XInput, Audio, Defender/SmartScreen) und alle Mac-Läufe fehlen | `NOT TESTED`, Blocker für ein „getestet auf Windows/macOS“ |

Kritische Abstürze: **keine** gefunden (in 3 Linux- und 4 Wine-Läufen jeweils sauberer Start, Rennen und Beenden). Das beweist nichts über echte Windows-Rechner.

## 6. Freigaben und Rücknahme

| Freigabe | Stand |
|---|---|
| (a) Design, (b) `game.project` | erteilt und angewandt (S5U-02/03/05) |
| (c) Butler-Push | offen, **nicht** Teil dieses Pakets |

Beleg-Dateien: `qa-s5u10/` (sechs Bilder als JPEG, `linux-save-scenarios-results.json`). Die Release-Ordner `dist/beta/0.2.0-alpha.1/` und die Mac-Staging-Ordner liegen nur lokal (ignoriert von Git).
Rücknahme: `git revert <Commit>` (nur Dokumente und Belege); `dist/beta/0.2.0-alpha.1/` löschen (neue Version, überschreibt nichts vom ausgelieferten `0.1.0-alpha.1`).
