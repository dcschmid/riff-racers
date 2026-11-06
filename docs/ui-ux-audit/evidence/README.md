# Herkunft der Audit-Screenshots

Eigene Aufnahmen des aktuellen Projekts, 3. November 2026, Arbeitsbaum auf `df681fc`.
Defold 1.14.0 (`a81dbb0`), bereits eingerichteter separater Automation-Bridge-Debug-Build.
Journey-/Difficulty-/Results-Bilder: Vulkan. Wetterbilder `weather-*.png`: OpenGL.
Keine Konzeptbilder und keine UI-Implementierung. Pixeldateien unverändert aus nativen Bridge-Captures kopiert.
Isolierte QA-Profile; keine Veränderung des persönlichen Spielstands.

Originale und zugehörige State-/Input-/Focus-Logs: `build/evidence/ui-ux-audit/` (nicht versioniert).
`results.png` und `results-next.png` stammen aus einer isolierten synthetischen Ergebnis-Fixture
über den vorhandenen Ergebnis-/Commitpfad; sie belegen keinen gefahrenen Rennabschluss.
`hud-start.png` zeigt den frühen Rennstart inklusive GO-Übergang, keine dauerhafte HUD-Verdeckung.
1024×768 und 2560×1080 sind echte Fenster-/Capturegrößen.

| Archivbild | Originalname | SHA-256 |
|---|---|---|
| [difficulty-default.png](difficulty-default.png) | `03-difficulty-default.png` | `23fc8112bfd611d4b8f0f3bc1ca67d358c7e11f3db6b43cfdb4ca0c911b3ceb0` |
| [difficulty-preview.png](difficulty-preview.png) | `04-difficulty-preview-opening.png` | `6883d47947aeb1bfc87c0f1d9b9d0de3dfa56a48da0b111910bbbceb496884cc` |
| [difficulty-1024x768.png](difficulty-1024x768.png) | `difficulty-1024x768.png` | `79accfe345a50053a37d45c3d51828bbec411e549c879f86ba3b512b11f18df7` |
| [difficulty-2560x1080.png](difficulty-2560x1080.png) | `difficulty-2560x1080.png` | `28cb99706f66da6c910d498395c9db64fdcd71bbb256a1a571debae91918f27d` |
| [hud-start.png](hud-start.png) | `07-hud.png` | `131eb2c2d35b7adedf197cc78e091eec6d4e64a99d19a9648e40ff929f8bd1a7` |
| [settings-pause.png](settings-pause.png) | `09-paused-settings.png` | `53f567d27b54f1a4cf03054d3a1862c3f9877e4e811c25a1dfcc75d2425a1d98` |
| [results.png](results.png) | `10-results.png` | `5d4a13acb478ba4633911f8122d97d1873f83f936e1d503a80ecc4b4c4ffdf84` |
| [results-next.png](results-next.png) | `12-next.png` | `d9f37684b16417ae4225f51d660e12820512968903e49c519f78fc43240adc17` |
| [weather-clear.png](weather-clear.png) | `weather-clear.png` | `56bda7700533d21235a926137bd208719a9e39323ec5536dafb2bb3d5e2aee2e` |
| [weather-rain.png](weather-rain.png) | `weather-rain.png` | `15866e767ef779cec168f5a39513f6dd37b93226612c20f22a1adc28c256d52d` |
| [weather-snow.png](weather-snow.png) | `weather-snow.png` | `118d776292dd43d1e134ad14de6a44a1f9b0b1fcc1f865c00d486cf4ad56b2d3` |
| [weather-dark.png](weather-dark.png) | `weather-dark.png` | `33dc02b0b6df5405b2edd32dcc517b2ace0dda744b04a1dce1ffa99c771b111c` |
| [weather-thunderforge.png](weather-thunderforge.png) | `weather-thunderforge.png` | `e7ba4f1a4e301152204d41fab4f0fd8ef3be48d0b79d912c5152217fb059fe7f` |

Wetterstichproben: echte Autoplay-Races, Seed 731, Wetter explizit aktiviert;
Clear/Heavy Rain auf Iron Chorus, Heavy Snow auf Frostfire Run, Clear in Cathedral Circuit,
Heavy Rain auf Thunderforge. Die Thunderforge-Aufnahme zeigt keinen nachgewiesenen Blitzpeak.

Zusätzlich enthalten die `.txt`-Protokolle die relevanten Engine-State-/Input-/Focusmarker
und den vollständigen UI-Modelltestlauf. Persönliche absolute Profilpfade wurden verkürzt.
