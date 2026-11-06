# Native UI-Belege — dritte Iteration

Aufgenommen am 4. November 2026 mit Defold 1.14.0 über die Projektwrapper und vorhandenen nativen QA-Helfer
unter Linux/Xvfb. Die PNGs sind unveränderte Engine-/Fensteraufnahmen. Keine neuen Produktionsassets.
Virtuelle Xbox-Geräte durchlaufen den echten Linux-/Defold-Eingabepfad. Fortschritt, Präferenzen und Fehlerfälle
verwenden eigene temporäre Profile; vorhandene Nutzerspielstände werden nicht verändert.

| Datei | Herkunft und Aussage | SHA-256 |
|---|---|---|
| [audio-full-hd.png](audio-full-hd.png) | 1920×1080, native Settings-Shots; ausgewählte Kategorie, separater Zeilenfokus und Audio-Presets. Quelle: `build/evidence/settings/1920x1080/audio.png` | `be4ec09c387f847b569dc0778e9d796e60f3e04de721ba0d2646172184ee6241` |
| [controls-live.png](controls-live.png) | 1280×720, letzter nativer Gamepad-/Mauslauf; tatsächlich gemappter virtueller Xbox-Controller neben unbekanntem HID, echte Achsenwerte. Quelle: `build/evidence/settings/1280x720/pad-live-axes.png` | `19487b6d4ac1a2efad6273de6996bfd7ececdedb8093ddf24c14e149e56f77e6` |
| [graphics-4x3.png](graphics-4x3.png) | 1024×768, native Graphics-Ansicht mit gemessenem Beschreibungstext. Quelle: `build/evidence/settings/1024x768/graphics-auto.png` | `c01ea51475b0dc70db98b74616aa94959cc1a0e4517652147effb05b8cd163a5` |
| [accessibility-ultrawide.png](accessibility-ultrawide.png) | 2560×1080, native Accessibility-Ansicht; zentrale Panels und Footer. Quelle: `build/evidence/settings/2560x1080/accessibility.png` | `6c6ea34901c55eabd82d87098629c08e60bf78f0588b8cbc8dce558fc30f27c1` |
| [binding-conflict.png](binding-conflict.png) | 1280×720, echter Tastatur-Bindingkonflikt; KEEP BINDINGS als Standard. Quelle: `build/evidence/settings/1280x720/binding-conflict.png` | `9b664cd5ddbf5be64d965463a42f6c121b030a175a56a8c74d1e997fb79c91d7` |
| [reset-all-safe.png](reset-all-safe.png) | 1280×720, Reset-All-Dialog aus dem nativen vollständigen Settings-Lauf; KEEP SETTINGS als Standard. Quelle: `build/evidence/settings/1280x720/reset-all-default-keep.png` | `10f0a409798d9f3bc102678fa9ddbb83b1620d39ac8f9f29480376be3fc7dec9` |
| [display-later.png](display-later.png) | 1280×720, tatsächlicher Displaywechsel mit LATER als Standard. Quelle: `build/evidence/settings/1280x720/display-restart-later.png` | `cdb4ae2913ba4f74c719a076a6f6d2e85055ef8d78674d83d22be4d3fac837d7` |
| [display-modal-resized.png](display-modal-resized.png) | 980×650, über Xlib anhand exakter Engine-PID vergrößertes/verkleinertes Fenster bei offenem Dialog; natives Fensterbild, danach sicherer Cancel. Quelle: `build/evidence/settings/1280x720/display-dialog-resized.png` | `22429dc679e5f3e060b394cb7f0f22e2ccd7742b13814218a096011c2ab11443` |
| [save-failed-reentry.png](save-failed-reentry.png) | 1280×720, tatsächlicher Schreibfehler im isolierten QA-Profil; NOT SAVED bleibt nach Settings-Rückkehr erhalten. Quelle: `build/evidence/settings/1280x720/save-failure-after-reentry.png` | `7af92998d9815dd05bf7c5fdf766dac4b3e4cb421b74a15003b1ad5f78f16d0c` |
| [save-retry-success.png](save-retry-success.png) | 1280×720, vorhandener Save-Befehl über RETRY SAVE erfolgreich; anschließend Neustart/Profilvergleich bestanden. Quelle: `build/evidence/settings/1280x720/save-retry-success.png` | `e2fdf46421546c9bb6142d36122283e620d7795b84f727c7698d9db403a56c09` |
| [profile-protected.png](profile-protected.png) | 1280×720, absichtlich unlesbares isoliertes QA-Profil; Profil bleibt geschützt, geänderte Lautstärke wirkt in der Sitzung. Quelle: `build/evidence/settings/1280x720/profile-protected.png` | `513e24497c5f73b0d2109bd9d2693b927b9a5951a040bf2a9ef07ade7f451eac` |
| [reconnect.png](reconnect.png) | 1280×720, tatsächlicher verlorener Co-op-Controller und pausierte Session. Quelle: `build/evidence/shell/coop-reconnect.png` | `30c8c302fb52ac756ebc1f5d4b02b20bde6a165495ed062436af96ca445507a7` |
| [reconnect-keep-race.png](reconnect-keep-race.png) | 1280×720, Reconnect-Back mit KEEP RACE als Standard; Abbruch/Cancel und spätere Geräteübernahme geprüft. Quelle: `build/evidence/shell/coop-reconnect-keep-default.png` | `591a8f9d048e9235c895d22dc354c11f9c98e6297f72bc49b35f2c2283ed5ecc` |

Der Display-Dialog wurde im laufenden Prozess über ein Fenster mit verifizierter Engine-PID auf 980×650
geändert; kein Bild wurde nachträglich skaliert oder zugeschnitten. Die übrigen Aufnahmen stammen aus dem
jeweils passend dimensionierten Xvfb-Root. Die Fehlerszenarien ersetzen ausschließlich das jeweilige QA-Profil
vorübergehend durch ein leeres Verzeichnis und räumen es anschließend auf.

Es handelt sich um native UI-/Interaktionsnachweise. Sie ersetzen keine physischen Controllerfamilien,
anderen Betriebssysteme, vollständige Lokalisierung oder GPU-Performance-Abnahme.
Quellumfang, vollständige Prüfmatrix und restliche Roadmap: [dritte UI-Iteration](../../ui-third-iteration.md).

[Prüfmatrix und Befehle](qa-checks.txt), [gemeinsamer UI-Modellblock](ui-model-tests.txt),
[finale Settings-Modelle](settings-model-final.txt), [wirklicher Display-Neustart](restart-check.txt)
und dessen [native Session](display-restart-session.txt), [Reconnect-/Tour-Session](reconnect-session.txt).
Der frühe gemeinsame UI-Block hat den damaligen Modellstand; der [finale Gesamtvalidator](validator-final.txt)
wiederholt den endgültigen Stand mit Settings 62 und Lobby-Router 45 Assertions.

Der erste Zusatzprobe-Lauf scheiterte am fehlenden `xwininfo` für die Resize-Prüfung. Der korrigierte Helfer
nutzt die vorhandene X11-Bibliothek und prüft die exakte Engine-PID; die Fenstergrößenprüfung bestand anschließend.
Ein erster isolierter Lobby-Router-Aufruf hatte keinen Engine-`hash`-Stub; der gemeinsame Projekt-Testkontext und
der vollständige Validator bestanden. Keine Produktprüfung wurde dafür abgeschwächt.

[Geprüfte Quellen und Hashes](source-scope.txt), [deterministische Rennwerte](gameplay-baseline-comparison.txt),
[Semgrep-Einordnung](security-review.txt). Vollständiger Validator: Exit 0, 336 Lua-Dateien und alle 244 Python-Tests.
