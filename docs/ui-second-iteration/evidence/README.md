# Native UI-Belege — zweite Iteration

Aufgenommen am 4. November 2026 mit Defold 1.14.0 über die Projektwrapper unter Linux/Xvfb.
Die PNGs sind unveränderte Kopien nativer Engineaufnahmen; keine generierten Produktionsassets.
Die virtuellen Xbox-Geräte durchlaufen den echten Linux-/Defold-Eingabepfad.

| Datei | Herkunft und Aussage | SHA-256 |
|---|---|---|
| [main-menu-full-hd.png](main-menu-full-hd.png) | Main-Menu-Shots; 1920×1080, primäre Solo-Aktion und fünf stabile Buttons. Quelle: `build/evidence/main-menu/1920x1080/main-menu.png` | `f2b5954838dd90ee34479f253846046e75f9600ea10f9bcd5c74044af032eae3` |
| [main-menu-ultrawide.png](main-menu-ultrawide.png) | Main-Menu-Shots; 2560×1080, FIT-Inhalt und Footer. Quelle: `build/evidence/main-menu/2560x1080/main-menu.png` | `18ed7c0313e208dc1d1f9c6146536fcdfd609ba3255e167a541f535f90ea1268` |
| [track-fresh-4x3.png](track-fresh-4x3.png) | Select-Shots; frisches Profil, 1024×768, Rennstart und Weltwechsel erreichbar. Quelle: `build/evidence/select/1024x768/fresh-track-1-unlocked.png` | `beec19461356957be8fa7a349a517e6f14d36c8ceeebf07178717047c53dcd18` |
| [track-completed-full-hd.png](track-completed-full-hd.png) | Select-Shots; abgeschlossenes Fixtureprofil, 1920×1080, Trophäen-/Auswahlzustand. Quelle: `build/evidence/select/1920x1080/perfect-track-5-gold.png` | `3ae91f256b8f4abde11003f8cc0241b51babd40293147fc59d28b3f25cb77285` |
| [pause-4x3.png](pause-4x3.png) | Shell-Shots; 1024×768, neue Pause-Reihenfolge. Quelle: `build/evidence/shell/1024x768/pause-menu.png` | `f9cc33bae570875a640d51513808cb47f5590a28752e5f22b5fc4c2d7a91d85b` |
| [pause-safe-confirm-ultrawide.png](pause-safe-confirm-ultrawide.png) | Shell-Shots; 2560×1080, sicherer Standardfokus auf KEEP RACE. Quelle: `build/evidence/shell/2560x1080/pause-confirm-retry.png` | `013caeb5aef97540602a50a0f37c49fba73e5b4ad2f09a9f44416909efc139d7` |
| [hud-solo-120.png](hud-solo-120.png) | Settings-HUD-Smoke; tatsächliches Solo-Rennen, 120 % HUD, 67 % Szenen-Renderauflösung, Strong UI Focus. Quelle: `build/evidence/settings/1280x720/hud-solo-120.png` | `3c7d2fbe3705e4fdcb4e09319491d2a1fed54739371823d58ee3ab463f2a5f98` |
| [hud-coop-120.png](hud-coop-120.png) | Settings-HUD-Smoke; tatsächliches Co-op-Rennen mit zwei Viewports, 120 % HUD, 67 % Szene; GUI bleibt nativ. Quelle: `build/evidence/settings/1280x720/hud-coop-120.png` | `f0ea53015518f6562e4537a79243354ff5d93649898af95acfcabd2248326288` |
| [hud-day.png](hud-day.png) | HUD-Shots weather; echte Iron-Chorus-Session, Clear, Autoplay und Wetterseed 731. Quelle: `build/evidence/hud/1280x720/weather-day-clear.png` | `992847c13444dc8d4b2efb5a5cf84ae94e73a41d01990f6ef1b4017567cb2ae9` |
| [hud-rain.png](hud-rain.png) | HUD-Shots weather; echte Iron-Chorus-Session, Heavy Rain, Autoplay und Wetterseed 731. Quelle: `build/evidence/hud/1280x720/weather-rain.png` | `1cc786b07b64294324c78725ce45a948d6f93ca1c9ddb167522275625b5e11dd` |
| [hud-snow.png](hud-snow.png) | HUD-Shots weather; echte Frostfire-Run-Session, Heavy Snow, Autoplay und Wetterseed 731. Quelle: `build/evidence/hud/1280x720/weather-snow.png` | `f01d59a2e5dafa609ce7f5a60372831540011e52a604cb0aaf61cee23e9569bf` |
| [hud-dark.png](hud-dark.png) | HUD-Shots weather; echte Cathedral-Circuit-Session, Clear, Autoplay und Wetterseed 731. Quelle: `build/evidence/hud/1280x720/weather-dark.png` | `10755e66dbc564210badf3e5a9775865949b3abdd678ec6810e0c119c9c79edd` |
| [hud-thunderforge.png](hud-thunderforge.png) | HUD-Shots weather; echte Thunderforge-Session, Heavy Rain. Kein gezielt erfasster Blitzpeak. Quelle: `build/evidence/hud/1280x720/weather-thunderforge-rain.png` | `2487277d21e3e32856cc88db41ee9318b8da4cd17c84b70a1a1df29ea1d23be5` |
| [hud-4x3.png](hud-4x3.png) | HUD-Shots live; tatsächliches Solo-Rennen, 1024×768. Quelle: `build/evidence/hud/1024x768/live-racing-a.png` | `0c082d327563a6b15a009bab22615498bfbdadfb446a738ebe07bf1e1c64f0d4` |
| [hud-ultrawide.png](hud-ultrawide.png) | HUD-Shots live; tatsächliches Solo-Rennen, 2560×1080. Quelle: `build/evidence/hud/2560x1080/live-racing-a.png` | `1d56401475b5b04a3b9f0ff92762376e5f77e3d2286e80dd33204f3251b834e5` |
| [hud-final-lap-fixture.png](hud-final-lap-fixture.png) | HUD-Shots preview; synthetische Präsentations-Fixture für FINAL LAP, kein gefahrener Rundenwechsel. Quelle: `build/evidence/hud/1280x720/preview-callout-final-lap.png` | `51db5e70a78347aac73f2f918f85f8029787a58ffd0d805c8d835dfb8f1a2aed` |

Die Wetterbilder stammen aus echten Autoplay-Rennsessions mit explizit aktiviertem Wetter und Seed 731.
Die Aufnahme wartet auf die Racing-Phase und weitere drei HUD-Sekunden; der Countdown verdeckt das Bild nicht.
Die FINAL-LAP-Fixture prüft die Darstellung mit synthetischen HUD-Daten. Ein echter Rennabschluss wird separat
mit `menu-finish-smoke` geprüft. Freischaltungs-/Trophäenbilder verwenden isolierte, über bestehende Regeln
aufgebaute QA-Profile; Nutzerspielstände werden nicht geändert.

```sh
./tools/defold menu-shots --sizes 1280x720,1024x768,1920x1080,2560x1080
./tools/defold select-shots --sizes 1024x768,1920x1080,2560x1080 --cases fresh,perfect
./tools/defold shell-shots --sizes 1024x768,2560x1080 --cases pause
./tools/defold settings-hud-smoke
./tools/defold hud-shots --sizes 1280x720 --cases live,preview,weather
./tools/defold hud-shots --sizes 1024x768,2560x1080 --cases live
```

Die vorhandene Gerätewarnung im Menüfooter stammt vom nicht gemappten lokalen Laptop-HID-Gerät.
Native Bilder belegen die Darstellung in diesen konkreten Zuständen. Sie beweisen keine vollständige
Hardware-, Lokalisierungs-, GPU-Performance- oder Blitzpeak-Abnahme.
Prüfstand, technische Änderungen und verbleibende Pakete: [zweite UI-Iteration](../../ui-second-iteration.md).

[Befehle und Ergebnisse](qa-checks.txt), [erster gemeinsamer UI-Modellblock](ui-model-tests.txt),
[abschließende HUD-Geometrie-/Zeitprüfung](hud-layout-tests.txt), [echter Rennabschluss/Retry](finish-journey.txt)
und [erneut geladenes Profil](finish-persisted.txt) dokumentieren die Bedien-/Zustandsnachweise.
Der frühe Modellblock enthält den damaligen Assertionstand; der einzelne HUD-Test enthält die späteren
Skalierungs-, Backing- und persönlichen Zielzeitprüfungen. Der [abschließende Gesamtlauf](validator-final.txt) hat den endgültigen Stand erneut erfolgreich geprüft: 333 Lua-Dateien und 244 Python-Tests, Exit 0.

Das Befehlsprotokoll enthält zwei fehlgeschlagene Wetter-Probe-Versuche: zuerst Confirm während Loading,
danach ein READY-Wait, das Autoplay überspringt. Die korrigierte Probe sendet kein unnötiges Confirm,
wartet auf Racing und besteht für alle fünf Wetterfälle. Diese Probe-Korrekturen ändern keine Spielregeln.

[Geprüfter Quellumfang und Hashes](source-scope.txt), [Semgrep-Einordnung](security-review.txt).
[Deterministische Rennwerte im Vergleich zur ersten Iteration](gameplay-baseline-comparison.txt).

[Abschließender Build](final-build.txt), [letzte Settings-/HUD-Wiederholung](final-settings-hud.txt)
und [native Session einschließlich 173/218-Node-Markern](settings-hud-session.txt).

[Vollständiger abschließender Validator](validator-final.txt): Exit 0, einschließlich Gameplay, Wetter, UI,
Lizenzen/Source-Hashes und aller 244 Python-Tests. Der vorhandene Python-ResourceWarning ist kein Testfehler.
