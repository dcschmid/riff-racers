# S5U-04 — Linux x64: Icon und Desktop-Verhalten

Stand: 2026-12-06. Branch `0.2.0-alpha.1`, Start-Commit `b39af9e0`. **`game.project` nicht angefasst** (Defold kennt keinen Linux-Icon-Schlüssel), nichts hochgeladen, der ausgelieferte Alpha-Ordner und `dist/beta/0.1.0-alpha.1` unverändert (der Test lief auf einer Kopie in einem Scratch-Ordner).

**Status: PARTIAL.** Technisch fertig und gemessen (PNG, `.desktop`-Vorlage, Benutzer-Installer, Paketprüfung, Tests, Start aus der echten Alpha-Ordnerstruktur). Dass KDE/GNOME das Symbol in Menü und Taskleiste **wirklich zeigen**, ist `NOT TESTED` (ich habe nichts in dein Menü installiert); ebenso ein Lauf mit Controller und Speicherstand.

## 1. Ist-Zustand (Schritt 1 bis 3)

| Befund | Beleg |
|---|---|
| Alpha-Linux-Ordner `RiffRacers/`: `riff-racers` (Startskript), `RIFFRACERS.x86_64`, `RIFFRACERS.opengl.x86_64`, `lib/`, `README.txt` („Launch ./riff-racers…“); Rechte `rwxr-xr-x` nur für diese drei | `unzip -Z` des Archivs |
| Es gab **keinen** `.desktop`-Launcher und keinen Installationsmechanismus | `grep -rn desktop tools/linux tools/release docs` |
| **Das Spielfenster trägt kein eigenes Symbol:** `_NET_WM_ICON` fehlt; `WM_CLASS = "RIFF RACERS", "RIFF RACERS"` (Instanz und Klasse = Projekttitel). Gemessen mit `xprop` in einem privaten `Xvfb` für den Entwickler-Engine **und** für die ausgelieferte Alpha-Engine (`RIFFRACERS.x86_64`) | `xprop -id …` |
| Folge: ein `.png` neben den Dateien bestimmt das Fenster-Symbol **nicht** von allein; das Menü- und Taskleistensymbol kommt von einem `.desktop`-Eintrag, der das Fenster über `StartupWMClass=RIFF RACERS` zuordnet | Messung oben |

## 2. Umsetzung (nur Release-Werkzeug und Vorlagen, keine Spiel- oder Konfigurationsdatei)

| Datei | Inhalt |
|---|---|
| `tools/linux/riff-racers.desktop.in` | Vorlage: `Name`, `Exec=@EXEC@`, `Icon=@ICON@`, `Terminal=false`, `Categories=Game;`, `StartupWMClass=RIFF RACERS` (keine absoluten Pfade) |
| `tools/linux/install-desktop-entry` | optionales POSIX-Skript, **nur für den eigenen Benutzer**: schreibt `~/.local/share/applications/riff-racers.desktop` (oder `$XDG_DATA_HOME/applications`) mit dem **tatsächlichen** Ordner; `--remove` löscht den Eintrag; kein `root`, kein Eingriff in die Spieldateien; verweigert unsichere Pfadzeichen (Leerzeichen u. a.) mit klarer Meldung |
| `tools/release/runtime.py` `common_files` (nur Linux) | legt `riff-racers.png` (512 px, aus `assets/branding/icon/png/`), `riff-racers.desktop.in` und `install-desktop-entry` (755) neben die Spieldateien und ergänzt `README.txt` um eine Zeile zum Installer |
| `tools/release/validation.py` `inspect_bundle` (Linux) | prüft, dass PNG (Signatur), Vorlage und ausführbarer Installer da sind |
| `tests/test_releases.py` `LinuxDesktopIntegration` | 3 Tests (Dateien und Modi, Installer in einem Scratch-`XDG_DATA_HOME` schreibt genau eine Datei mit dem echten Ordner und löscht sie wieder, Prüfung lehnt fehlendes Symbol ab). Der erste Lauf deckte einen Fehler in meiner Prüfung auf (fehlende Datei warf `FileNotFoundError` statt `ValueError`); behoben |

Kein `chmod -R`; nur `install-desktop-entry` ist zusätzlich ausführbar, die Vorlage und das PNG nicht.

## 3. Tests (gemessen)

| Prüfung | Ergebnis |
|---|---|
| `desktop-file-validate` auf dem vom Installer erzeugten Eintrag | **OK** |
| Installer in Scratch-Datenordner: Eintrag mit echtem `Exec=`/`Icon=`, kein `@` übrig, genau eine Datei; `--remove` löscht sie; fehlendes PNG, Vorlage oder Startskript → Rückgabe 2; Pfad mit Leerzeichen → Rückgabe 2 | **PASS** |
| `tests.test_releases` (25 Tests) und `tests.test_validate_suite` | **OK** |
| **Echter Alpha-Ordner (Kopie)** + die drei neuen Dateien: Installer ausgeführt, die `Exec=`-Zeile des erzeugten Eintrags gestartet (privater `Xvfb`), Spiel lief 20 s (`RIFFRACERS.x86_64`), `WM_CLASS` = `RIFF RACERS` = Wert von `StartupWMClass` | **PASS** (Start über den Eintrag) |
| Start per Terminal ohne Eintrag | unverändert (`./riff-racers`, kein Skript der Alpha wurde geändert) |
| Offline und Speicherstände | unverändert (kein Spielcode, kein Pfad des Spielstands berührt) |
| `./tools/validate --quick` | **PASS** (Rückgabe 0) nach der Korrektur in §3a |

## 3a. Nebenbefund aus S5U-03: ein Sprint-4-Wächter schlug auf `HEAD` an (behoben)

Der Test `tests/test_audio_final.py::Freeze::test_the_real_sprint_keeps_the_freeze` vergleicht `game.project` zwischen dem Sprint-4-Start und **`HEAD`** und verlangt genau die eine Zeile `+max_sound_data = 160`. Mit dem Commit `b39af9e0` (S5U-03, `[windows]`) schlug er an. In S5U-03 lief `./tools/validate --quick` **vor dem Commit** (die Änderung war noch nicht Teil von `HEAD`) und war grün; der Stand `b39af9e0` selbst war also **nicht** grün, das hatte ich nicht bemerkt. Korrektur in diesem Paket: `final_audit.game_project_diff(end='HEAD')` bekommt einen Endpunkt, der Test fragt den tatsächlichen Sprint-4-Endcommit `18fc682a` ab (wie die Zeilen darüber im selben Test). Damit prüft er weiter, dass **Sprint 4** nur diese eine Zeile geändert hat, und späteren genehmigten Änderungen kommt er nicht in die Quere. Der CLI-Befehl `final_audit.py freeze` zeigt auf `HEAD` weiterhin den Gesamtunterschied zum Sprint-4-Start (er war schon durch Sprint 5 nicht mehr „sauber“ und ist ein Sprint-4-Bericht, kein Gate).

## 4. Was **nicht** geprüft ist

* Dass Plasma/GNOME das Symbol in Menü und Taskleiste anzeigen (**NOT TESTED**): dafür müsste der Eintrag in dein echtes Menü. Wenn du ihn sehen willst: im entpackten Ordner `./install-desktop-entry`, entfernen mit `--remove`.
* Wayland-native Zuordnung (`app_id`): das Spiel läuft über XWayland/X11, die Zuordnung hängt an `WM_CLASS`; bei Wayland-Sitzungen **nicht** getestet.
* Controller und Rennen aus dem neuen Ordner: nicht gefahren (kein Spielcode geändert).
* Ein fertiges Linux-Release-ZIP wurde **nicht** gebaut (gleiche Begründung wie in S5U-03: Version und Gate gehören in S5U-10/S5U-11).

## 5. Freigaben und Rücknahme

| Freigabe | Stand |
|---|---|
| (a) Design | erteilt (S5U-02) |
| (b) `game.project` | nicht nötig und nicht angefasst |
| (c) Butler-Push | offen, nicht Teil dieses Pakets |

Rücknahme: `git revert <Commit>` (Vorlage, Installer, drei Zeilen in `runtime.py`/`validation.py`, Tests, Dokument, die Wächter-Korrektur in `final_audit.py`/`test_audio_final.py`).
