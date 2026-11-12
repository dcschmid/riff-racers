# Sprint 6 — Developer Tools & Gameplay Capture Studio

Stand: 2026-11-12. Branch `sprint-6/dev-tools` (Worktree `.claude/worktrees/sprint-6`), Ausgangspunkt `main @ a228c5e`. **Nichts gemergt, nichts gepusht.** `game.project`, KI, Rivalitäten, Fahrphysik, Reifen,
Boxenstrategie, Wetter, Balance, Meisterschaft, Riff Rewind, Audio, Modelle und Strecken sind unverändert (`git diff a228c5e --stat -- game/core game.project` ist leer).

## Dokumente

| Datei | Inhalt |
|---|---|
| [01-baseline.md](01-baseline.md) | Ausgangszustand, vorhandene Werkzeuge, Engine-Service, Debug-Build |
| [02-dap-debugger.md](02-dap-debugger.md) | Lua-DAP gegen das echte Spiel, Protokollablauf, Debugger-Overhead |
| [03-debug-scenarios.md](03-debug-scenarios.md) | Rennlogik, Boxen, KI, Riff Rewind, Limits — nur lesend |
| [04-mp4-recorder.md](04-mp4-recorder.md) | Zustandsmaschine, Profile, gemessene Aufnahmequalität |
| [05-engine-http-recording.md](05-engine-http-recording.md) | HTTP-Recording-Ablauf, Konflikte, Sicherheit |
| [06-bugreport-system.md](06-bugreport-system.md) | Paketformat, Bereinigung, Beispiel |
| [07-gameplay-capture.md](07-gameplay-capture.md) | CAP-01…08, Capture-Wege, Videoqualität |
| [08-audio-capture.md](08-audio-capture.md) | Spiel-Audio über temporären Null-Sink |
| [09-performance.md](09-performance.md) | Messgruppen A/B/C/D, Radeon 890M |
| [10-release-verification.md](10-release-verification.md) | Release ohne Entwicklerdienste |
| [11-test-results.md](11-test-results.md) | alle Tests mit Status |
| [12-open-issues.md](12-open-issues.md) | offene Punkte, Freigaben (keine) |
| [13-rollback.md](13-rollback.md) | Rückbau je Paket |

## Neue Entwicklerkommandos (alle im privaten Netz-Namespace, höchstens eine Engine)

```sh
./tools/dev dap-test   [--case race|late-start|ai|pit-state|rewind|pit-stop|all]
./tools/dev record     [--track T] [--seconds N] [--fps F] [--size WxH] [--name N]      # native MP4 per HTTP, Beleg + ffprobe
./tools/dev lua-record --case basic|resize|unwritable|conflict|race-end|all              # Lua-Zustandsmaschine gegen die echte Engine
./tools/dev bugreport  --title T [--step S]... [--expected E] [--actual A] [--classification reproducible|"single observation"]
./tools/dev verify-bugreport DIR     ./tools/dev verify-mp4 FILE [--fps N]
./tools/dev capture    [CAP-01..CAP-08] [--fps 60] [--audio]                              # x11grab-Capture-Studio
./tools/dev perf       --groups A0,A,B30,B60,C0,C1,C2,S0[,D] [--release-dir build/release-check] [--track T]
./tools/dev release-check
```

Im Spiel (nur Debug-Engine mit `--config=racing.devtools=1`): **End** = Aufnahme starten/stoppen, **Entf** = Marker; weitere Schalter `racing.devtools_perf=1` (Bildzeiten), `racing.devtools_dap=<port>` (`debugger.start`
aus Lua), `racing.devtools_dir`, `racing.devtools_profile=bug|trailer`, `racing.devtools_scenario`.

## Ports, Verzeichnisse

* **Debugger:** `127.0.0.1:<frei gewählt pro Lauf>` (Beispiel 8172); nur per Startargument, nie in `game.project`; Standard aus.
* **Engine-Service:** dynamisch (`DM_SERVICE_PORT=dynamic`, Port im Log); 8001 gehört TinyContext. Die Debug-Engine bindet auf `0.0.0.0` → nur im privaten Namespace.
* Ausgaben: `build/dev/<art>/<zeit>-<name>/` (Läufe, Logs, MP4), `bugreports/RR-BUG-NNNN/`, `captures/` — alles in `.gitignore`.

## Abschlussbericht

| Bereich | Ergebnis | Status |
|---|---|---|
| Debug-Build | Build Exit 0; Spiel startet, Vulkan (Radeon 890M), Rennstart, `smoke` und `input-smoke` bestanden | **PASS** |
| Lua-DAP | Verbindung, Handshake, Reconnect, Spätstart per `debugger.start` | **PASS** |
| Breakpoints | reproduzierbar (Start, bedingt, KI, Box, Rewind); Step Over/Into/Out | **PASS** |
| Variableninspektion | Locals, Stack, `evaluate` (nur lesend) | **PASS** |
| Rennlogik-Debugging | Initialisierung, Countdown, Start, Runden, Ziel; Foto-Finish und Meisterschaft nicht | **PARTIAL** |
| Pitstop-Debugging | Box-Zustand gelesen; Stopp-Service nicht prüfbar (kein Stopp tritt auf) | **PARTIAL** (Service NOT TESTED) |
| KI-Debugging | KI-Entscheidung gelesen, keine KI-Änderung | **PASS** |
| MP4-Aufzeichnung | Datei gültig (H.264, dekodierbar, Inhalt, Größe/SHA-256) — **aber nur ≈ 5–15 fps** | **PASS** (Datei) |
| 30-FPS-Capture | angefragt 30, geliefert ≈ 5–10 (nativ) | **FAIL** (Einschränkung dokumentiert) |
| 60-FPS-Capture | nativ ≈ 9 fps; Ersatzweg `x11grab` liefert 60,00 fps, 100 % eindeutige Bilder | **FAIL** nativ / **PASS** `x11grab` |
| HTTP-Recording | voller Zyklus, Konflikt (409), Download verifiziert | **PASS** |
| Bugreport-Paket | vollständig, bereinigt, Prüfsummen, Beispiel aus echtem Lauf | **PASS** |
| Trailer-Capture | CAP-01…05 PASS (60 fps); CAP-06 BLOCKED; CAP-07 nicht; CAP-08 teilweise | **PARTIAL** |
| Audio-Capture | Spielton über Null-Sink, Standardgerät unverändert; Marker-Sync-Test fehlt | **PARTIAL** |
| Radeon-890M-Performance | Gruppen A/B/C/S0/D gemessen, einmalig, Grenzen dokumentiert | **PASS** (gemessen) |
| Release-Build | keine Dienste/Listener/Recording, Tools inaktiv | **PASS** |

## Geänderte Dateien

`git diff a228c5e --stat` (siehe Branch): Spiel — `game/app/controller.script` (4 Hook-Zeilen), `game/main/controls.input_binding` (+2 Trigger), neu `game/app/devtools.lua`, `devtools_recorder.lua`, `devtools_events.lua`,
`devtools_perf.lua`; Werkzeuge — `tools/dev`, `tools/dev_lib/*.py`; Tests — `tests/devtools.lua`, `tests/test_dev_tools.py`, 1 Zeile in `tools/validation/validate.py`; `.gitignore`; `AGENTS.md` (1 Absatz); diese Dokumente.

## Relevante Commits (Branch `sprint-6/dev-tools`, lokal)

`396083b` Grundgerüst (Lua-Recorder, Marker, Perf-Sampler, `./tools/dev`) · `453ba5e` Werkzeuge, Messungen, Dokumente · `2b9281c` Validierungsergebnis · dieser Stand = Branch-Kopf.

## Beispiele und Rohdaten (lokal, nicht eingecheckt)

* Beispiel-Bugreport: `bugreports/RR-BUG-0001/` (mit `recording.mp4`, ≈ 5 MB).
* Beispiel-Trailer-Material: `build/dev/capture/<zeit>-studio/CAP-0x_*_60fps.mp4` (60,0 fps, ≈ 75 MB je 40 s) und `CAP-0x-still.png`.
* Messdaten: `build/dev/perf/*/perf-results.json`, DAP: `build/dev/dap/*`, Lua-Recorder: `build/dev/lua-record/*`, Release: `build/dev/release/*`.

## Benötigte Freigaben

**Keine.** Es gibt keinen offenen Vorschlag, der `game.project` oder eine Ressourcengrenze berührt.
