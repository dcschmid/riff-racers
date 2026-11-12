# Nativer Lua-DAP-Debugger (Phase B)

Stand: 2026-11-12. Defold 1.14.1 Debug-Engine (Extender-Build des Spiels), echtes Spiel (nicht das Probe-Projekt), Iron Chorus, Seed 731. Werkzeug: `./tools/dev dap-test`
(`tools/dev_lib/dap.py` = Client, `dap_scenarios.py` = Fälle). Rohdaten: `build/dev/dap/<zeit>-<fall>/*.json` (inkl. DAP-Transkript des Race-Falls).

## 1. Start und Sicherheit

```sh
# von Hand (innerhalb des privaten Namespace: unshare -rn sh -c 'ip link set lo up && exec "$@"' x CMD)
dmengine --config=debugger.enabled=1 --config=debugger.address=127.0.0.1 --config=debugger.port=8172 --config=debugger.wait=1 build/default/game.projectc
```

| Punkt | Befund |
|---|---|
| Aktivierung | nur per Startargument; kein `[debugger]`-Eintrag in `game.project`, Standard `debugger.enabled=0` (Engine-Log ohne „Lua DAP debugger listening“, gemessen) |
| Bindung | `INFO:DEBUGGER: Lua DAP debugger listening on 127.0.0.1:<port>`; das Werkzeug erzwingt `127.0.0.1` und läuft zusätzlich im privaten Netz-Namespace |
| Authentifizierung | keine (Engine-Eigenschaft); die DAP-Schnittstelle kann Lua auswerten (`evaluate`) → nur lokal, nur Debug-Engine |
| Abschalten | es gibt **keine** API zum Schließen des Listeners: er bleibt nach `disconnect` offen (gemessen: `listener_after_disconnect: listening`). Abschalten = Engine ohne `debugger.enabled` starten bzw. neu starten |
| Release | Release-Engine enthält 0 Debugger-Zeichenketten und öffnet bei `debugger.enabled=1` keinen Port (`10-release-verification.md`) |
| Port | frei gewählt pro Lauf; `8172` nur im Beispiel |

## 2. Protokollablauf (gemessen, wichtig für eigene Clients)

`initialize` → `attach` (die Antwort folgt erst nach `configurationDone`) → Event `initialized` → `setBreakpoints` je Quelle → `configurationDone`. Quellpfade sind Projektpfade mit führendem `/`
(`/game/core/race/manager.lua`); Stack-Frames liefern `game/core/race/manager.lua`. Breakpoints melden zunächst `verified:false, "Pending an executable Lua line"` und treffen trotzdem.
Capabilities der Engine: bedingte Breakpoints, Hit-Conditions, Logpoints, `setVariable`, `setExpression`, Completions, Exception-Info, Delayed Stack Trace, Evaluate-for-Hovers.

## 3. Ergebnisse gegen das echte Spiel

| Fall (`dap-test --case`) | Gezeigt | Ergebnis |
|---|---|---|
| `race` | Breakpoint `race/manager.lua:16` (`M.start`) | Treffer; Stack `start` ← `restart` (bootstrap.script:86) ← `Lua` (:124, init); Locals sichtbar; `evaluate race.phase` = `"ready"`, `race.countdown + 1` = `4` |
| | Step Over | Zeile 17, `race.phase` = `"countdown"` |
| | bedingter Breakpoint `race.countdown <= 0` an Zeile 33 | Treffer mit `countdown = -1.56e-07` (Gleitkomma-Rest nach 180 Schritten) und `phase = "countdown"` (vor der Zuweisung); Stack `step` ← `runtime.step` (:164) ← `bootstrap.script` (:151) |
| | Step Into / Step Out / Continue | `manager.lua:35` / `runtime.lua:165` / läuft weiter |
| | Disconnect, Spiel läuft weiter, **Reconnect** an dieselbe Engine | zweiter Client mit neuem Breakpoint `runtime.lua:164` trifft; Listener nach dem zweiten Disconnect weiter offen |
| `late-start` | `debugger.start(port, "127.0.0.1")` aus Lua (`racing.devtools=1 racing.devtools_dap=<port>`) | vorher geschlossen (`closed`), danach `listening`; Client, Breakpoint, Stack, Evaluate funktionieren; kein dauerhafter Listener ohne diesen Schalter |
| `ai` | Breakpoint in `ai/pit.lua` `M.decide` (nur lesen) | Fahrer 2: `ai.state = "YIELD"`, `kart.speed = 0`, Platz 3, Reifenzustand 1, `ai.pit = nil`, Rennzeit 0,033 s — **kein Schreibzugriff, keine KI-Änderung** |
| `pit-state` | Breakpoint in `pit/manager.lua` `M.step` (jeder Kart, jeder Schritt) | Kart 1: `p.state = "RACING"`, `p.bay = 0`, `p.s = 0`, Reifenzustand 1, `P.enabled = true`, Platz 2, Runde 0, Wetter `clear` |
| `rewind` | Breakpoint in `rewind/recorder.lua` `M.event` (Highlight-Bewertung) | Ereignis `multi_pass`, Wertung 60, Fahrer 11, Puffer 62 Bilder, 1 Clip, Minimum 55; **Riff Rewind unverändert** (nur lesen) |

Das Skript der `evaluate`-Ausdrücke enthält nur Lesezugriffe (`id`, `p.state`, `tostring(...)`); `setVariable`/`setExpression` wurden bewusst **nicht** ausgeführt (würden Spielzustand ändern).

## 4. Leistung unter dem Debugger (wichtigster praktischer Befund)

Gemessen mit dem Bild-Sampler (`RR_PERF`), Iron Chorus, 12 Fahrer, 60 s-Fenster (`09-performance.md`):

| Zustand | fps | Median-Bildzeit |
|---|---:|---:|
| Listener an, **kein** Client (C0) | 110 | 9,2 ms |
| Client **angehängt, ohne Breakpoint** (C1) | **3,6** | **279 ms** |
| Client getrennt (Disconnect) | nach ≈ 10 s wieder 100–160 | 5–9 ms |
| Client erneut angehängt | wieder 3,5 | 280 ms |
| Client angehängt, ein nie getroffener Breakpoint (C2) | Rennstart in 240 s nicht erreichbar | – |

Ein leeres `setBreakpoints` ändert das nicht (gemessen). Folgen: (1) Debuggen **nur gezielt**: anhängen, Zustand lesen, **trennen** — danach ist das Spiel sofort wieder schnell. (2) Eine angehängte Sitzung dehnt die
Simulationszeit (max. 2 feste Schritte je Bild): lange Szenarien (z. B. auf einen Boxenstopp warten) vorher **ohne** Client laufen lassen und erst dann anhängen. (3) Das ist Engine-/LuaJIT-Verhalten (Zeilen-Hook),
kein Spielfehler und kein Release-Thema.

## 5. Nicht oder nur teilweise geprüft

| Punkt | Status | Grund |
|---|---|---|
| Defold-Editor starten/anhängen (B2) | **BLOCKED** | Editor ist auf dieser Maschine nicht installiert (`~/.local/share/Defold` enthält nur Absturzprotokoll/Cache). Manuell: Editor 1.14.1 öffnen, *Debug ▸ Start/Attach*, Breakpoint setzen. |
| Externer Client (VS Code `lua-debug`) | **NOT TESTED** | nicht installiert. Der eigene Minimal-Client (`dap.py`) ist ein vollständiger DAP-Client für diese Engine; Konfiguration für VS Code: `address 127.0.0.1:8172`, `localRoot` = Projektordner (Handbuch). |
| Koroutinen im echten Spiel | **N/A** | `grep coroutine game/` findet keine Verwendung; Koroutinen-Haltepunkte sind in der Probe (`benchmarks/.../probe-results-debugger.json`, Thread 5) belegt, hier nicht wiederholt |
| Pit-Service (Stopp läuft, `PIT_SERVICING`) | **NOT TESTED** | siehe `03-debug-scenarios.md`: in 15 min Rennzeit kam kein KI-Stopp, die QA-Fixtures `ai_pitstop`/`pitstop` rückten in diesem Start nicht vor |
| `setVariable` / `setExpression` | **NOT TESTED** (bewusst) | ändert Spielzustand; nur in einem Wegwerf-Lauf sinnvoll |
