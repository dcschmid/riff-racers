# S5U-07 — macOS Apple Silicon (arm64) bundlen

Stand: 2026-12-06. Branch `0.2.0-alpha.1`, gleicher Quellstand wie S5U-06: **`ed7e4897`**, in einem **frischen** `git archive`-Export (eigener Ordner, kein Worktree, nichts vom Intel-Lauf wiederverwendet), Bob 1.14.1 (`ee283d4d…`), Java 25.0.5.

**Status: BUILD PASS** (Build-Artefakt, nachgewiesene arm64-Mach-O-Ausgabe). **Start, Rendering, Eingabe, Audio, Gatekeeper und jede Kompatibilitäts- oder FPS-Aussage auf Apple Silicon sind `NOT TESTED`** (S5U-09). Ein erfolgreicher Cross-Build beweist nichts davon.

## 1. Befehl und Ablauf (Schritte 1 bis 3)

```
java -jar .cache/defold/bob.jar --platform arm64-macos --architectures arm64-macos --variant release --archive \
  --settings <scratch>/arm64/release.settings --bundle-output <scratch>/arm64/bundle --build-report-json <scratch>/arm64/report.json resolve build bundle
```

* Die Einstellungs-Überlagerung ist die aus S5U-06 mit **genau einer** Änderung: `architecture = arm64` statt `x86_64` (geprüft per `diff`; Build-ID und Quellfingerabdruck identisch: `0.2.0-alpha.1-beta-ed7e489-a403dc957876`). Dadurch gibt es keine unterschiedlichen `game.project`-Konfigurationen zwischen den Architekturen.
* **Eigene Erweiterungs-Prüfung für arm64:** Der Build-Server wurde in diesem Lauf **einzeln für `arm64-osx`** angefragt (1 Anfrage, „completed successfully“, 11,3 s) und hat `libRiffWindow` für arm64 gebaut; der unveränderte App-Manifest-Stand wurde auch hier angenommen. Der Intel-Lauf hatte arm64 nur nebenbei mitgebaut: dieser Nachweis stützt sich **nicht** darauf.
* Nichts zwischen den Architekturen gemischt: eigener Export, eigener `build/`-Ordner, eigene Ausgabe; das Intel-Bundle (`dist/s5u06-macos-intel`) blieb unangetastet (Prüfsummen danach erneut geprüft: 8 von 8 OK).
* Gesendet an `build.defold.com` wurden wie in S5U-06 die Erweiterungsquellen und das App-Manifest (Freigabe vom 2026-12-06), nicht die Spieldaten.

## 2. Geprüftes Bundle (Schritte 4 und 6)

Ablage: `dist/s5u07-macos-arm64/RIFF RACERS.app` (ignoriert von Git), Prüfsummen `macos-arm64/SHA256SUMS.txt` (reproduzierbar mit `sha256sum -c`), bereinigter Bob-Log `macos-arm64/bob-build-log.txt`.

| Prüfung | Ergebnis |
|---|---|
| `file` | `Mach-O 64-bit arm64 executable` |
| Mach-O-Kopf | `cpu 0x100000c` (ARM64), Dateityp Programm, Mindest-macOS **12.0**, SDK 27.0 |
| Verknüpfte Bibliotheken | Metal, OpenGL, IOSurface, QuartzCore, AppKit, GameController, AVFoundation u. a.; kein MoltenVK; `GraphicsAdapterMetal` und `GraphicsAdapterOpenGL` vorhanden, `GraphicsAdapterVulkan` nicht; `RiffWindow` vorhanden |
| `Info.plist` | `brimframe.riffracers`, `RIFF RACERS`, `0.2.0-alpha.1`, `CFBundleVersion` 1, `icon.icns`, `RIFFRACERS`, `LSMinimumSystemVersion` 12.0 |
| Eingebettete Einstellungen | `architecture = arm64` (einziger Unterschied der Einstellungen zum Intel-Bundle) |
| Inhalt | dieselben 8 Dateien wie beim Intel-Bundle; keine Logs, keine Testdateien |
| Icon, Datenschutz-Manifest, `Info.plist` | bitgleich mit dem Intel-Bundle (`icon.icns` auch mit `assets/branding/icon/riff_racers_macos.icns`) |
| Entwicklerspuren | keine Treffer für `/home/` oder den Benutzernamen in Binary, `game.projectc`, `game.arci` |
| Rechte der Startdatei | `rwxr--r--`, **dasselbe Problem wie beim Intel-Bundle** (siehe S5U-06); wird in S5U-08 beim Staging für diese eine Datei auf `755` gesetzt |

## 3. Vergleich mit dem Intel-Bundle (Schritt 5)

| Punkt | Ergebnis |
|---|---|
| Dateiliste | identisch (8 Dateien) |
| Mach-O | verschieden wie erwartet: arm64 6 280 680 Bytes, Intel 7 161 640 Bytes (Größenunterschied plausibel: kleinerer Maschinencode, keine TLV-Deskriptoren); **kein Universal-Binary**, keine Vermischung |
| `Info.plist`, `icon.icns`, `PrivacyInfo.xcprivacy` | bitgleich |
| `game.projectc` | unterscheidet sich **nur** in der Zeile `architecture` (`arm64` gegenüber `x86_64`), Länge 6804 gegenüber 6805 Bytes |
| `game.arcd`, `game.arci`, `game.dmanifest` | Bytes unterscheiden sich; erwartbar, weil das um 1 Byte kürzere `game.projectc` im Archiv die folgenden Einträge verschiebt (`game.arcd` ist 32 Bytes kürzer) und das Manifest den Hash der `game.projectc` trägt. **Nicht Eintrag für Eintrag verglichen:** die Gleichheit der Spielinhalte ist deshalb eine begründete Annahme (gleicher Quellstand, gleiche Einstellungen außer einer Zeile), kein Messwert |

## 4. Ehrliche Grenzen

* **NOT TESTED:** alles zur Laufzeit auf Apple Silicon, auch Rosetta/Intel-Betrieb; dass der Intel-Build unter Rosetta starten könnte, ist ausdrücklich **kein** Nachweis für diesen nativen Build und umgekehrt.
* Unsigniert und nicht notarisiert, wie in S5U-06 (Gatekeeper-Hinweis in S5U-08/09).
* Kein Universal-Binary (laut Paket nicht versprochen); zwei unabhängig prüfbare Bundles.
* Übergabe an S5U-08: `dist/s5u07-macos-arm64/RIFF RACERS.app` plus Prüfsummen; nichts in `dist/beta/`, nichts hochgeladen.

## 5. Freigaben und Rücknahme

| Freigabe | Stand |
|---|---|
| (a) Design, (b) `game.project` (`[windows]`, `[osx]`) | erteilt und angewandt (S5U-02/03/05) |
| (c) Butler-Push | offen, nicht Teil dieses Pakets |

Rücknahme: `git revert <Commit>` (nur Dokumente und Prüfsummen); `dist/s5u07-macos-arm64/` bei Bedarf löschen (nicht versioniert).
