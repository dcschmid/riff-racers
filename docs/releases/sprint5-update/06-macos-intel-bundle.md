# S5U-06 — macOS Intel (x86_64) lokal unter Fedora bundlen

Stand: 2026-12-06. Branch `0.2.0-alpha.1`, Quellstand `ed7e4897` (Version `0.2.0-alpha.1`, `[osx]` aus S5U-05). Gebaut aus einem **`git archive`-Export von `HEAD` in einem Scratch-Ordner** (kein Worktree, kein zusätzlicher Branch), Bob 1.14.1 (`ee283d4d…`, derselbe wie in S5U-01/05), Java 25.0.5.

**Status: BUILD PASS** (Build-Artefakt). Bob lief durch, das `.app` mit einer Mach-O-Datei der erwarteten Architektur existiert. Ein Cross-Build ist **kein** Laufzeitnachweis: **Start, Rendering, Eingabe, Audio und Gatekeeper auf macOS sind `NOT TESTED`** (S5U-09). Keine Aussage über Kompatibilität oder FPS.

## 1. Freigaben (Schritt 1)

| Freigabe | Beleg |
|---|---|
| `[osx]` in `game.project`, Bundle-ID `brimframe.riffracers` | erteilt und angewandt (S5U-05, `7e518f33`) |
| Icon-Verweis | `/assets/branding/icon/riff_racers_macos.icns` (S5U-02, Design freigegeben) |
| Version `0.2.0-alpha.1` als Release-Nummer | Eigentümer, 2026-12-06; Commit `ed7e4897` |
| Senden von Quelltext/Erweiterung an `build.defold.com` | Eigentümer, 2026-12-06 („genau so“) |
| Butler-Push | **nicht** erteilt, nichts hochgeladen |

## 2. Befehl und Build-Ablauf (Schritte 2 bis 4)

```
java -jar .cache/defold/bob.jar --platform x86_64-macos --architectures x86_64-macos --variant release --archive \
  --settings <scratch>/release.settings --bundle-output <scratch>/intel/bundle --build-report-json <scratch>/intel/report.json resolve build bundle
```

* Die Einstellungs-Überlagerung `release.settings` stammt aus `versioning.settings()` (Kanal `beta`, Verteilung `itch`, `architecture = x86_64`, Release-Standardwerte); Build-ID `0.2.0-alpha.1-beta-ed7e489-a403dc957876`. Die Mac-Plattform kennt `versioning.settings()` noch nicht: `PLATFORMS` in `tools/release/versioning.py` enthält nur `linux`/`windows`/`html5`; ich habe die Linux-Variante verwendet und nichts am Werkzeug geändert (das gehört in S5U-08).
* Kein `distclean`: der Scratch-Export hat keinen `build/`-Ordner; der zweite Lauf hat `build/` vorher gelöscht.
* **Erster Lauf scheiterte** (`bob-run1-failed-log.txt`): mit `--binary-output <Ordner>` legt Bob die Engine dorthin, sucht aber beim Bündeln `build/x86_64-osx/Info.plist` im Projekt (`Source '…/build/x86_64-osx/Info.plist' does not exist`). Zweiter Lauf **ohne** `--binary-output` (im Wegwerf-Export unproblematisch) lief durch. Die Linux-/Windows-Pipeline nutzt `--binary-output`; das ist für macOS **keine** Option.
* **Native Erweiterung auf dem Defold-Build-Server (`https://build.defold.com`):** Der erste Lauf stellte zwei asynchrone Anfragen (`arm64-osx` und `x86_64-osx`, SDK `ee283d4d…`), beide „completed successfully“ nach 11,6 s Engine-Bau; der zweite Lauf nutzte das zwischengespeicherte Ergebnis (keine neue Anfrage). Das **App-Manifest wurde unverändert angenommen**, die Metal-Zeilen aus 1.13.2 haben **nicht** gestört (offener Punkt aus S5U-05 damit geklärt). Der Server-Log zeigt, dass **nur `riff_window.cpp` kompiliert wurde** (Clang, `-arch x86_64`, `-mmacosx-version-min=12.0`, SDK MacOSX 27.0); gesendet werden die Erweiterungsquellen (`native/riff_window`), das App-Manifest und die Projekteinstellungen, **nicht** die Spieldaten (`game.arcd` entsteht lokal).
* **Bob baut für macOS beide Architekturen** (Engine arm64 und x86_64 liegen nach dem ersten Lauf vor). `--architectures x86_64-macos` begrenzt das Bundle auf Intel: es gibt **kein Universal-Binary**. Der arm64-Teil gehört zu S5U-07 und wird dort aus eigener Bundle-Ausgabe geprüft, nicht aus dieser.

## 3. Geprüftes Bundle (Schritte 5 und 6)

Ablage: `dist/s5u06-macos-intel/RIFF RACERS.app` (ignoriert von Git, 194 MB), Prüfsummen `macos-intel/SHA256SUMS.txt`, bereinigter Bob-Log `macos-intel/bob-build-log.txt`.

| Prüfung | Ergebnis |
|---|---|
| Inhalt | `Contents/Info.plist`, `MacOS/RIFFRACERS`, `Resources/{game.arcd, game.arci, game.dmanifest, game.projectc, icon.icns, PrivacyInfo.xcprivacy}` (8 Dateien), keine Logs, keine Testdateien, kein `build_input_data.json` im Bundle |
| `Info.plist` | `CFBundleIdentifier` `brimframe.riffracers`, `CFBundleName`/`DisplayName` `RIFF RACERS`, `CFBundleShortVersionString` `0.2.0-alpha.1`, `CFBundleVersion` `1`, `CFBundleIconFile` `icon.icns`, `CFBundleExecutable` `RIFFRACERS`, **`LSMinimumSystemVersion` 12.0**, kein `NSHighResolutionCapable` (`high_dpi` bleibt aus) |
| `file` und Mach-O-Kopf | `Mach-O 64-bit x86_64 executable`, `cpu 0x1000007`, Dateityp Programm; **Mindest-macOS 12.0, SDK 27.0 aus dem Mach-O-Kopf der selbst gebauten Engine** (schließt die Frage aus S5U-05 §5) |
| Verknüpfte Systembibliotheken | u. a. Metal, OpenGL, IOSurface, QuartzCore, AppKit, GameController, AVFoundation; **kein MoltenVK**; Symbole `GraphicsAdapterMetal` und `GraphicsAdapterOpenGL` vorhanden, `GraphicsAdapterVulkan` nicht |
| Erweiterung | `RiffWindow` im Binary vorhanden (Stub-Pfad, siehe S5U-05) |
| Icon | `icon.icns` ist **bitgleich** mit `assets/branding/icon/riff_racers_macos.icns` (SHA-256 `90eaa246…2e8b`) |
| Eingebettete Einstellungen | `game.projectc` trägt `version = 0.2.0-alpha.1`, `channel = beta`, `architecture = x86_64`, `update_target = brimframe/riff-racers`, `write_log_file = 2`, Build-ID wie oben |
| Entwicklerspuren | keine Treffer für `/home/` oder den Benutzernamen in Binary, `game.projectc`, `game.arci`, `game.dmanifest`; keine Zugangsdaten gesucht oder gefunden (es gibt keine im Bundle) |

## 4. Befunde

| Befund | Folge |
|---|---|
| **Die Startdatei hat `rwxr--r--`** (nur der Eigentümer darf sie ausführen). Das Defold-Handbuch verlangt für die Weitergabe `chmod +x` für alle | in S5U-08 beim Staging genau diese eine Datei auf `755` setzen und im ZIP erhalten; das ist der dokumentierte Schritt, kein Workaround |
| Bob legt neben das `.app` ein `build_input_data.json` | gehört nicht in die Auslieferung; nicht ins Staging übernehmen |
| Das Bundle ist **unsigniert** und nicht notarisiert (kein Developer-ID-Konto) | Gatekeeper blockiert den ersten Start auf einem Mac; Spielerhinweis und Test in S5U-08/09 |
| `PLATFORMS`/`versioning.settings()` kennen macOS nicht | S5U-08 (Staging) muss die Überlagerung für `macos-intel`/`macos-arm64` mit `architecture = x86_64`/`arm64` sauber erzeugen; ich habe hier nichts am Werkzeug geändert |

## 5. Übergabe an S5U-08 und was nicht geprüft ist

* Übergabe: `dist/s5u06-macos-intel/RIFF RACERS.app` plus `SHA256SUMS.txt` (nicht in `dist/beta/`; kein Release-Ordner angelegt, nichts überschrieben).
* **NOT TESTED:** Start, Menü, Rennen, Controller, Audio, Speicherstände auf macOS; Rosetta; Gatekeeper-Verhalten; Fenster-/Dock-Symbol im Finder. Kein Mac in diesem Auftrag.
* Nicht gebaut: Linux- und Windows-Release mit `0.2.0-alpha.1` (gehört in S5U-10/S5U-11, weil Version und Gate dort festgelegt werden), arm64 (S5U-07).
* Die Scratch-Dateien unter dem Scratchpad (Export, Bob-Cache, Logs) sind Wegwerf; der Stand ist aus `ed7e4897` reproduzierbar.

## 6. Freigaben und Rücknahme

| Freigabe | Stand |
|---|---|
| (a) Design | erteilt (S5U-02) |
| (b) `game.project` | `[windows]`, `[osx]` erteilt und angewandt; weiter nichts nötig |
| (c) Butler-Push | offen, nicht Teil dieses Pakets |

Rücknahme: `git revert <Commit>` (nur Dokumente und Prüfsummen); `dist/s5u06-macos-intel/` bei Bedarf löschen (nicht versioniert).
