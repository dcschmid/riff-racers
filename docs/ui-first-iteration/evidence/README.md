# Native UI-Belege — erste Iteration

Aufgenommen am 4. November 2026 mit Defold 1.14.0 über die Projektwrapper unter Linux/Xvfb.
Die PNGs sind unveränderte Kopien nativer Engineaufnahmen. Keine generierten Produktionsassets.
Controllerprüfungen verwenden virtuelle Xbox-Geräte über den echten Linux-/Defold-Eingabepfad.

| Datei | Herkunft und Aussage | SHA-256 |
|---|---|---|
| [difficulty-full-hd.png](difficulty-full-hd.png) | Setup-Shots; 1920×1080, normale Palette. Quelle: `build/evidence/setup/1920x1080/difficulty-default.png` | `201da2e0bcc957fcce531e8351e0740555b8f52d8a0c762881fe5209fa09a6d7` |
| [difficulty-legendary.png](difficulty-legendary.png) | Setup-Shots; 1920×1080, Legendary Set, zwölf Fahrer / elf Runden. Quelle: `build/evidence/setup/1920x1080/difficulty-selected-legendary-set.png` | `56b8c06554af2406f7f56f471f71dcef018341eb597437e32dbd12df560c77a8` |
| [difficulty-4x3.png](difficulty-4x3.png) | Setup-Shots; 1024×768, FIT mit zusätzlicher vertikaler Fläche. Quelle: `build/evidence/setup/1024x768/difficulty-default.png` | `05b27bd651b259913edadbcc15532ab7c32fd5597e2a300548093a77f4555da5` |
| [difficulty-ultrawide.png](difficulty-ultrawide.png) | Setup-Shots; 2560×1080, stabiler zentraler Inhalt. Quelle: `build/evidence/setup/2560x1080/difficulty-default.png` | `fbed5aee633df5217d11e6dbebf6b7a30ecd4042297389d3bb331cf187252ef1` |
| [difficulty-strong-focus.png](difficulty-strong-focus.png) | Settings-HUD-Smoke; 1280×720, Strong UI Focus aktiv. Quelle: `build/evidence/settings/1280x720/difficulty-strong-focus.png` | `cf8987860bc743b90f19e810b24c604b4c230483f96154ec3f0f0d7451c532b3` |
| [results-twelve-racers.png](results-twelve-racers.png) | Results-Shots; synthetische zwölf-Fahrer-Fixture, Platz vier, Legendary Set. Quelle: `build/evidence/results/1280x720/fail12-p1-final.png` | `bafee6b708570d464c7ea63884aaa48455e6d5771c3d33cc6abe60d426f36d35` |
| [results-save-pending.png](results-save-pending.png) | Results-Shots; isoliertes nicht beschreibbares QA-Profil. Frühe Aufnahme nach Freigabe der Aktionen; Details animieren noch. Quelle: `build/evidence/results/1280x720/save-pending.png` | `1d4a3707b5459674d3b7eb5c9a675d78d938f338dd571377d5f82c70c710d308` |

Befehle:

```sh
./tools/defold setup-shots --sizes 1024x768,1920x1080,2560x1080 --cases difficulty
./tools/defold settings-hud-smoke
./tools/defold results-shots --cases gold,fail12,skip,pad,persist,save_failure
```

Results-Fixtures übernehmen synthetische Ergebnisse durch die bestehenden Commit-/Kampagnenregeln.
Sie beweisen die Darstellung und Navigation; der separat gefahrene Menu-Finish-Smoke belegt den realen Rennabschluss.
Die Gerätewarnung im Footer ist der vorhandene Mappinghinweis des lokalen Laptop-HID-Geräts.
Die vollständige HUD-/Footer-Überarbeitung bleibt ein späteres Paket.

Prüfstand und Grenzen: [erste UI-Iteration](../../ui-first-iteration.md).

Prüfprotokolle: [Befehle und Ergebnisse](qa-checks.txt), [UI-Modelle](ui-model-tests.txt),
[echter Rennabschluss / Retry / Persistenz](finish-journey.txt). Das Befehlsprotokoll enthält auch die
ersten fehlgeschlagenen Probe-Versuche; die korrigierten Wiederholungen sind anschließend als bestanden aufgeführt.

Validator-Diagnose: [erster Gesamtlauf](validator-first-attempt.txt), [Wettertest mit JIT](weather-jit.txt),
[ohne JIT](weather-nojit.txt), [PUC Lua 5.4](weather-puc54.txt); Wettertest und produktiver Wettercode sind unverändert.
[244 Python-Tests](python-tests.txt) bestanden separat.

[Abschließender vollständiger Validator](validator-final.txt): Exit 0; 330 Lua-Dateien, Gameplay, Wetter, UI,
Lizenzen und Source-Hashes sowie 244 Python-Tests bestanden. Laufzeit etwa 70 Minuten 37 Sekunden.
