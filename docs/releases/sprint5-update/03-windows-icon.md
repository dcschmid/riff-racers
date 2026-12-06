# S5U-03 — Windows x64: Icon in die Alpha integrieren

Stand: 2026-12-06. Branch `0.2.0-alpha.1`, Start-Commit `56515a83`. **`game.project`: genau eine neue Sektion `[windows]` mit einer Zeile (Variante B, vom Inhaber am 2026-12-06 ausdrücklich gewählt, §4); sonst nichts geändert. Es wurde nichts hochgeladen, die ausgelieferte Alpha und `dist/beta/0.1.0-alpha.1` wurden nicht angefasst.**

**Status: PARTIAL.** Der Icon-Einbau ist über `game.project` gebaut und am Binärfile belegt (BUILD PASS, Icon geprüft, `./tools/validate --quick` und `./tools/defold build` PASS); ein Lauf auf **echtem Windows** (Explorer-Symbol, Menü, Controller, Rennen, Speichern/Laden) fehlt (`NOT TESTED`).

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

Isolierter Bundle-Lauf mit `defold_build.build` (`release`, `x86_64-win32`, `resolve build bundle`), **Ausgabe `dist/s5u03-bundle/`** (nicht in die Alpha, nicht in `dist/beta/`), Einstellungs-Overlay außerhalb von `game.project` (Zwischenstand; für die gewählte Variante B siehe §4):

| Prüfung | Ergebnis |
|---|---|
| Bob-Lauf mit der BMP-`.ico` | Bundling 100 %, **keine** Meldung „icon(s) not replaced“ |
| Symbole in `RIFFRACERS.exe` (`wrestool -l`, `icon-review/s5u03-exe-resources.txt`) | 8 Bilder + Gruppe `100` wie die Vorlage |
| Pixel der eingebetteten Bilder gegen die freigegebenen PNGs | mittlere Abweichung **0,00 bis 0,03** (nur RGB transparenter Pixel) für alle 8 Größen; gegen die **Alpha-Exe** 54 bis 64: das Symbol ist wirklich ausgetauscht |
| Bundle-Inhalt | `RIFFRACERS.exe`, `game.arcd`, `game.arci`, `game.dmanifest`, `game.projectc` (194 MB), kein Spielinhalt fehlt |
| `./tools/validate --quick` mit den neuen Dateien | **PASS** (Lizenz- und Inventarprüfungen kennen `assets/branding/icon/`) |
| Wine 11.21 (nur Hinweis, **kein Windows-Test**) | die `.exe` startete im isolierten Wine-Prefix und lief 40 s ohne Absturz (Zeitüberschreitung des Tests, rc 124); das beweist nichts über Windows, Controller oder Speichern. Das Fenster liegt auf dem Desktop (`DISPLAY :0`), ich habe es nicht beobachtet |

**Nicht gebaut:** das fertige Release-ZIP (`build.py` → `dist/beta/<Version>`). Es würde ohne neue Versionsnummer `dist/beta/0.1.0-alpha.1` leeren (`clean()`), und eine neue Version braucht eine Entscheidung (S5U-10/S5U-11, `0.1.0-alpha.2`). Der Spielstand `SAVE_VERSION 5`, Titel, Kanal und Dateiname `RiffRacers.exe` wurden nicht verändert (der Dateiname entsteht erst im Release-Builder, `RIFFRACERS.exe` → `RiffRacers.exe`).

## 4. Umgesetzt: Variante B (`game.project`)

Der Inhaber hat am 2026-12-06 **Variante B** gewählt. Der gesamte Diff von `game.project`:

```diff
@@ -79,3 +79,6 @@ audio_debug = 0
 
 [collection_proxy]
 max_count = 12
+
+[windows]
+app_icon = /assets/branding/icon/riff_racers_windows_defold.ico
```

Neue Sektion `[windows]` (es gab keine), keine andere Zeile berührt. Variante A (nur im Release-Overlay) wurde nicht gebaut.

**Nachprüfung der gewählten Variante** (ohne jedes Overlay, nur `game.project`): erneuter isolierter Windows-Bundle-Lauf nach `dist/s5u03-bundle/` (danach gelöscht): **keine** Meldung „not replaced“; die 8 eingebetteten Bilder weichen von den freigegebenen PNGs um 0,03 / 0,03 / 0,03 / 0,01 / 0,01 / 0,00 / 0,00 / 0,00 ab (16, 24, 32, 48, 64, 96, 128, 256 px; nur RGB transparenter Pixel); `icon-review/s5u03-exe-resources.txt` neu geschrieben. Danach `./tools/validate --quick`: **PASS** (inklusive Kapazitätsprüfung, die `game.project` liest) und `./tools/defold build`: **PASS**. `./tools/defold smoke` wurde nicht gefahren: die Änderung betrifft nur das Windows-Bundling, kein Rendering, keine Physik, keine Rennlogik.

Folge: ein Windows-Build **ohne** den Release-Builder (z. B. direkt aus dem Defold-Editor) trägt ebenfalls das Symbol. Linux-Builds und der Editor ändern sich nicht.

## 5. Freigaben

| Freigabe | Stand |
|---|---|
| (a) Design | erteilt für den Entwurf unverändert (S5U-02); die BMP-Fassung ist dieselbe Grafik, andere Verpackung |
| (b) `game.project` | **erteilt und umgesetzt**: Variante B, nur die Sektion `[windows]` (§4). Für macOS (`[osx]`, S5U-05) ist eine **eigene** Freigabe nötig |
| (c) Butler-Push | offen, nicht Teil dieses Pakets |

## 6. Dateien und Rücknahme

Neu: `assets/branding/icon/` (Satz aus S5U-02 plus `riff_racers_windows_defold.ico`), `docs/releases/sprint5-update/03-windows-icon.md`, `icon-review/s5u03-*`. Geändert: `game.project` (Sektion `[windows]`), `assets/licenses/registry.json` (Zeile `riff-racers-game-icon`), `assets/licenses/ASSETS.md`. Rücknahme: `git revert <Commit>` (entfernt die Sektion `[windows]` wieder; kein Spielcode betroffen).

## 7. Offene Punkte

* Windows-Lauf (Explorer-Symbol, Taskleiste, 1280×720 und 1280×800, Controller, Spielstart, Speichern/Laden, Savegame der Alpha) auf echtem Windows: **NOT TESTED**.
* SmartScreen/Defender: das Programm ist nicht signiert; keine Aussage über eine Signatur.
* Der Wine-Lauf öffnete ein Spielfenster auf dem Desktop; ein weiterer Lauf würde das wiederholen.
