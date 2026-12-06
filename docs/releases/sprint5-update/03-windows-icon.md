# S5U-03 — Windows x64: Icon in die Alpha integrieren

Stand: 2026-12-06. Branch `0.2.0-alpha.1`, Start-Commit `56515a83`. **`game.project` ist unverändert, es wurde nichts hochgeladen, die ausgelieferte Alpha und `dist/beta/0.1.0-alpha.1` wurden nicht angefasst.**

**Status: PARTIAL.** Der Icon-Einbau ist gebaut und am Binärfile belegt (BUILD PASS, Icon geprüft); ein Lauf auf **echtem Windows** (Explorer-Symbol, Menü, Controller, Rennen, Speichern/Laden) fehlt (`NOT TESTED`), und der Eintrag in die Konfiguration wartet auf deine Freigabe (§5).

## 1. Ist-Zustand (Schritt 1 und 2)

| Befund | Beleg |
|---|---|
| `game.project` hat **keine** Sektion `[windows]` und keinen `app_icon`-Eintrag; Titel `RIFF RACERS` | `grep -n "^\[" game.project` |
| Windows-Release baut `tools/release/build.py` über `defold_build.build(... platform='x86_64-win32', settings_paths=(release.settings,))`; die Einstellungen kommen als **Overlay-Datei** (`--settings`) aus `tools/release/versioning.py` `settings()` (Version, `[release]`, `[racing]` usw.) | `tools/release/build.py`, `tools/defold_build.py`, `versioning.py` |
| Bob 1.14.1 setzt das Windows-Symbol selbst (Java `IconExe`, Meldung `Failed to set icon for executable`), kein Windows-Werkzeug nötig | `bob.jar` |
| Die ausgelieferte Alpha-`RiffRacers.exe` trägt das **Standard-Defold-Symbol**: 8 Symbolgrößen 16, 24, 32, 48, 64, 96, 128, 256 px (`wrestool -l`) | Archiv `…/0.1.0-alpha.1-final-1db484ef` |

## 2. Befund: die mitgelieferte `.ico` taugt für Defold nicht

Mit `[windows] app_icon = /assets/branding/icon/riff_racers_windows.ico` meldet Bob **`Error - 8 icon(s) not replaced`**, und die `.exe` behält das Standardsymbol (Build läuft trotzdem durch, es ist nur eine Meldung im Log: **ein stiller Fehlschlag**). Ursache (gemessen): Die Datei hat **7 Bilder (16, 24, 32, 48, 64, 128, 256), alle PNG-kodiert**; die Vorlage-`.exe` hat **8 feste Plätze** (16, 24, 32, 48, 64, **96**, 128, 256) mit BMP-Daten bestimmter Größe (1128, 2440, 4264, 9640, 16936, 38056, 67624, 270376 Byte). Bob ersetzt nur Bilder gleicher Größe und Kodierung.

**Behebung (ohne Designänderung):** `assets/branding/icon/riff_racers_windows_defold.ico`, mit `icotool -c` aus den freigegebenen PNGs 16, 24, 32, 48, 64, **96**, 128, 256 erzeugt: 8 Bilder, 32 Bit, **BMP**, Größen **1128, 2440, 4264, 9640, 16936, 38056, 67624, 270376 Byte** (genau die Plätze der Vorlage). SHA-256 `35f71f7d9b8624ffa56cb708406e9183a66f35259841a3f89c5b059731249d56`. Die gelieferte `riff_racers_windows.ico` bleibt unverändert im Ordner (für Windows selbst gültig, nur für Defold nicht passend).

## 3. Test (gemessen)

Isolierter Bundle-Lauf mit `defold_build.build` (`release`, `x86_64-win32`, `resolve build bundle`), **Ausgabe `dist/s5u03-bundle/`** (nicht in die Alpha, nicht in `dist/beta/`), Einstellungs-Overlay außerhalb von `game.project` (`icon-review/s5u03-overlay.settings`):

| Prüfung | Ergebnis |
|---|---|
| Bob-Lauf mit der BMP-`.ico` | Bundling 100 %, **keine** Meldung „icon(s) not replaced“ |
| Symbole in `RIFFRACERS.exe` (`wrestool -l`, `icon-review/s5u03-exe-resources.txt`) | 8 Bilder + Gruppe `100` wie die Vorlage |
| Pixel der eingebetteten Bilder gegen die freigegebenen PNGs | mittlere Abweichung **0,00 bis 0,03** (nur RGB transparenter Pixel) für alle 8 Größen; gegen die **Alpha-Exe** 54 bis 64: das Symbol ist wirklich ausgetauscht |
| Bundle-Inhalt | `RIFFRACERS.exe`, `game.arcd`, `game.arci`, `game.dmanifest`, `game.projectc` (194 MB), kein Spielinhalt fehlt |
| `./tools/validate --quick` mit den neuen Dateien | **PASS** (Lizenz- und Inventarprüfungen kennen `assets/branding/icon/`) |
| Wine 11.21 (nur Hinweis, **kein Windows-Test**) | die `.exe` startete im isolierten Wine-Prefix und lief 40 s ohne Absturz (Zeitüberschreitung des Tests, rc 124); das beweist nichts über Windows, Controller oder Speichern. Das Fenster liegt auf dem Desktop (`DISPLAY :0`), ich habe es nicht beobachtet |

**Nicht gebaut:** das fertige Release-ZIP (`build.py` → `dist/beta/<Version>`). Es würde ohne neue Versionsnummer `dist/beta/0.1.0-alpha.1` leeren (`clean()`), und eine neue Version braucht eine Entscheidung (S5U-10/S5U-11, `0.1.0-alpha.2`). Der Spielstand `SAVE_VERSION 5`, Titel, Kanal und Dateiname `RiffRacers.exe` wurden nicht verändert (der Dateiname entsteht erst im Release-Builder, `RIFFRACERS.exe` → `RiffRacers.exe`).

## 4. Änderungsvorschlag für die Konfiguration (nicht ausgeführt)

**Variante A (empfohlen): nur im Release-Overlay, `game.project` bleibt unberührt.** `tools/release/versioning.py` `settings()` ergänzt für `platform == 'windows'` die Zeilen

```ini
[windows]
app_icon = /assets/branding/icon/riff_racers_windows_defold.ico
```

(Dieselbe Stelle nimmt in S5U-05 den macOS-Eintrag auf.) Vorteil: kein Eingriff in `game.project`, Dev-Builds und Editor unverändert. Tests, die den Inhalt des Overlays festnageln, wären bei der Umsetzung anzupassen (nicht geprüft). Nachteil: ein Build ohne den Release-Builder (z. B. direkt im Defold-Editor) hat kein Symbol.

**Variante B: `game.project`.**

```diff
+[windows]
+app_icon = /assets/branding/icon/riff_racers_windows_defold.ico
```

neue Sektion `[windows]` (es gibt keine), sonst nichts. Braucht deine ausdrückliche Zustimmung (Regel für `game.project`).

## 5. Freigaben

| Freigabe | Stand |
|---|---|
| (a) Design | erteilt für den Entwurf unverändert (S5U-02); die BMP-Fassung ist dieselbe Grafik, andere Verpackung |
| (b) `game.project` / Konfiguration | **offen**: A (Release-Overlay, kein `game.project`) oder B (`game.project`) wählen; bis dahin ist **nichts** eingetragen |
| (c) Butler-Push | offen, nicht Teil dieses Pakets |

## 6. Dateien und Rücknahme

Neu: `assets/branding/icon/` (Satz aus S5U-02 plus `riff_racers_windows_defold.ico`), `docs/releases/sprint5-update/03-windows-icon.md`, `icon-review/s5u03-*`. Geändert: `assets/licenses/registry.json` (Zeile `riff-racers-game-icon`), `assets/licenses/ASSETS.md`. Rücknahme: `git revert <Commit>` (keine Spiel-, Konfigurations- oder Release-Datei betroffen).

## 7. Offene Punkte

* Windows-Lauf (Explorer-Symbol, Taskleiste, 1280×720 und 1280×800, Controller, Spielstart, Speichern/Laden, Savegame der Alpha) auf echtem Windows: **NOT TESTED**.
* SmartScreen/Defender: das Programm ist nicht signiert; keine Aussage über eine Signatur.
* Der Wine-Lauf öffnete ein Spielfenster auf dem Desktop; ein weiterer Lauf würde das wiederholen.
