# Release-Absicherung (Phase K)

Stand: 2026-11-12. Werkzeug: `./tools/dev release-check` (`tools/dev_lib/release_check.py`); Release-Build: `./tools/defold build --variant release --output build/release-check` (isoliert, `build/default` bleibt der Debug-Stand).
Rohdaten: `build/dev/release/<zeit>-check/release-check.json`, Ergebnis der letzten Ausführung **PASS**.

## 1. Was im Release fehlt oder inaktiv ist

| Prüfung (K1) | Weg | Ergebnis |
|---|---|---|
| Engine enthält keinen DAP-Listener | Zeichenketten im Binary: `Lua DAP debugger`, `debugger.enabled` | Debug 3 / 1 Treffer, **Release 0 / 0** |
| Keine Recording-Endpunkte | `recording/start`, `recording/capabilities`, `X-Recording-Instance`, `openh264` | Debug 2 / 5 / 11 / 4, **Release 0** je Muster |
| Kein Engine-Service | `openapi.json`, `Engine service started` | Debug 4 / 1, **Release 0 / 0** |
| Kein offener Port zur Laufzeit | Release-Engine mit **allen** Dev-Schaltern gestartet (`racing.devtools=1`, `racing.devtools_perf=1`, `racing.devtools_dap=0`, `debugger.enabled=1`, `debugger.port=8172`), `ss -ltnp` im privaten Namespace | **keine einzige** TCP-Listener-Zeile des Prozesses (Debug-Engine: 4 Listener auf `0.0.0.0`: Service, Log-Port, Remotery, ein weiterer Engine-Port) |
| Keine aktive Capture-Logik | Tasten **End**/**Entf** (XTest) an die laufende Release-Engine | Prozess läuft weiter, **keine** MP4-Datei entsteht, keine Skriptfehler |
| Keine Debug-Overlays / Update-Schleifen | Quelltext: `new()` liefert `nil` ohne Debug-Engine + `racing.devtools=1`; `controller.script` hält dann `self.devtools=nil` und prüft pro Bild nur `if self.devtools` | Unit-Test `tests/devtools.lua` (Release = `is_debug=false` → `nil`; Debug ohne Schalter → `nil`); es gibt kein Overlay |
| Keine zusätzlichen Controller-Konflikte | `controls.input_binding`: nur `KEY_END`, `KEY_DEL`, vorher ungebunden; Controller-Bindings unverändert | Diff; `tests/controls_model.lua` unverändert grün (siehe `11`) |
| Debug-Engine **ohne** `racing.devtools=1` und ohne `debugger.enabled` | 40 s Rennen + End/Entf | **0** `RR_*`-Zeilen, **keine** „Lua DAP debugger“-Zeile, keine MP4 |

**Einschränkung, die man kennen muss:** Die Release-Engine schreibt **gar kein Log** (0 Zeilen, geprüft). „Keine `RR_*`-Zeilen im Release“ ist deshalb für sich kein Beweis. Belastbar sind: die fehlenden Zeichenketten im
Binary, das Fehlen jedes TCP-Listeners trotz aller Schalter, das Fehlen von MP4-Dateien und der Unit-Test der Lua-Schranke. Dass die Lua-Module selbst im Release-Archiv liegen (Bytecode von `game/app/devtools*.lua`), ist
gewollt und harmlos: ohne Debug-Engine werden sie nie geladen (`require` erst nach `is_development()`).

## 2. Build-Vergleich (K2)

| | Debug | Release |
|---|---|---|
| Build | Exit 0, Bob-Aufgaben ≈ 22 s | Exit 0, ≈ 22 s |
| Engine-Binary | 7,5 MB (`dmengine`) | 6,0 MB |
| Daten-Archiv `game.arcd` | 179 972 544 B | 179 972 516 B (28 B Unterschied) |
| `game.projectc` | 6604 B | 6604 B |
| Start | Rennen via `racing.boot_mode=race` | bootet in die Shell, ignoriert alle `racing.*`-Schalter (`build_info.dev_config`) |
| Laufzeitfehler (45 s) | keine | keine |
| Entwicklerdienste | Service (HTTP, OpenAPI, Recording, `run_script`), optional DAP, Remotery | keine |
| Leerlauf im Titelbild | CPU 0,021 Kerne, RSS 150 MiB | CPU 0,011 Kerne, RSS 163 MiB (`09-performance.md` §4) |

Rennleistung Release vs. Debug: **NOT MEASURED** (nicht ohne Menüeingabe startbar).

## 3. Sicherheit (K3)

* Die Debug-Engine ist, wie jede Defold-Debug-Engine, offen: Engine-Service auf `0.0.0.0` mit `POST /post/@system/run_script` (kompiliertes Lua) und `/post/@system/exit`; DAP kann Lua auswerten und hat keine Authentifizierung.
  Das ist Engine-Verhalten, nicht Teil dieses Sprints. **Maßnahme:** `./tools/dev` startet nichts außerhalb eines privaten Netz-Namespace (nur Loopback; fehlt `unshare -rn`, endet das Werkzeug mit Exit 2 „BLOCKED“) und
  erzwingt `debugger.address=127.0.0.1`.
* Verteilbare Builds enthalten nichts davon (Release-Engine, Tabelle oben). Debug-Engines gehören nicht in Verteilung.
* Keine geheimen Werte in Logs/Berichten: `bugreport.sanitize` (Unit-getestet). Keine automatische Aufnahme: eine Aufnahme startet nur durch Taste **End** oder durch einen ausdrücklichen `tools/dev`-Aufruf; der Recorder-Code läuft
  nur mit `racing.devtools=1`.
* Offen (nicht Teil dieses Sprints): der Remotery-Port und der Log-Port der Debug-Engine lauschen ebenfalls auf allen Schnittstellen; sie liegen im selben Namespace.

## 4. `game.project`

`git diff a228c5e -- game.project` ist **leer**. Weder Debugger- noch Recording-, Input-, Render-, Komponenten- oder Performance-Einstellungen wurden angefasst; alle `debugger.*`/`racing.*`/`display.*`-Werte werden als
Start-Argumente einer Debug-Engine übergeben. Es wurde keine Freigabe benötigt und keine Ressourcengrenze per Override umgangen (`physics.max_fixed_timesteps`/`engine.max_time_step` wurden nur in zwei verworfenen Pit-Versuchen
als reine Start-Argumente der QA-Lane getestet; sie haben nichts mit Ressourcenlimits zu tun und stehen in keinem Ergebnis).
