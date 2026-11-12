# Sprint 6 — Ausgangszustand (Phase A1/A2)

Stand: 2026-11-12. Alle Werte stammen aus Befehlen dieser Sitzung. **Gemessen** = Werkzeuglauf, **gelesen** = Datei/Doku, **NOT MEASURED** = nicht
erhoben. Nicht Teil dieses Sprints: Gameplay, KI, Rivalitäten, Fahrphysik, Riff Rewind, Audio-Crossfades, Modelle, Strecken, `game.project`.

## 1. Git, Branch, Worktree

| Punkt | Wert |
|---|---|
| Ausgangs-Commit | `main @ a228c5e` (= `origin/main`, Arbeitsbaum sauber) |
| Sprint-Branch | `sprint-6/dev-tools` im isolierten Worktree `.claude/worktrees/sprint-6` |
| Andere Worktrees | keine weiteren (`git worktree list` zeigte nur `main`) |
| Fremde uncommittete Arbeit | keine zu Beginn (Status sauber) |
| `game.project` | unverändert (kein Diff in diesem Sprint, siehe `10-release-verification.md`) |

## 2. Toolchain und Plattform

| Punkt | Wert |
|---|---|
| Defold | **1.14.1**, sha1 `ee283d4dad9fa451dd6399d83602e1dc25133681` (`tools/defold-version.json`), Bob-SHA-256 `f47e0d21…b710b45` |
| Engine-Build | Extender-Engine mit `game/render/desktop.appmanifest` (Vulkan + OpenGL); Debug `build/engines/debug/combined/x86_64-linux/dmengine` (7,5 MB), Release (isoliert gebaut) 6,0 MB |
| Java | OpenJDK 25.0.4.1 |
| OS | Fedora Linux 44, **KDE Plasma** unter Wayland (der Sprintauftrag nennt GNOME), Kernel 7.2.15 |
| GPU der Engine | `Vulkan device selected: AMD Radeon 890M Graphics (RADV STRIX1)` (Engine-Log); die RTX 5070 wird nie angesprochen |
| CPU-Deckel | `scaling_max_freq = cpuinfo_max_freq = 2000000` kHz, Governor `powersave` (Benutzereinstellung, nicht verändert; alle Messwerte gelten dafür) |
| ffmpeg/ffprobe | 8.1.3; H.264-Encoder: `libopenh264`, `h264_vaapi`, `h264_amf` (**kein** `libx264`); Geräte: `x11grab`, `pulse` |
| PipeWire | 1.6.11 (`pw-record`, `pw-cli`, `wpctl`, `pactl` vorhanden); **kein OBS** |
| Defold-Editor | **nicht installiert** (`~/.local/share/Defold` enthält nur Absturzprotokoll/HTTP-Cache) |

## 3. Build-Konfiguration (gelesen)

`game.project`: Bullet-3D-Physik, `[model] max_count = 400`, `[factory] max_count = 256`, `[collection] max_instances = 4096`, `[particle_fx] max_count = 256 / max_particle_count = 4096`,
`display 1280×720 fullscreen=1 vsync=1`, kein `[debugger]`-Abschnitt, kein `[engine] service`-Eintrag. Debug-Build: `./tools/defold build` (Variante `debug`, Bob + Extender-Engine,
~22 s Bob-Aufgaben bei warmem Cache). Release: `./tools/defold build --variant release --output build/<dir>`.

**C5-Limits gegen den aktuellen Stand verifiziert** (`./tools/riff-capacity report`, nur lesend): Frostfire Run braucht **310** von `model.max_count = 400` (77,5 %; Rennstart 292),
`factory.max_count` Bedarf 140 (Thunderforge, Maximum) von 256, `collection.max_instances` 2131 von 4096. Die im Sprintauftrag genannten historischen Werte (304 / 306) sind überholt:
die Limits wurden früher mit Freigabe angehoben. **Kein Limit wurde angefasst; kein Debugger-Pfad erhöht ein Limit.** `rig.max_instance_count`: UNBEKANNT (vorbestehend).

## 4. Vorhandene Entwickler-, Test- und Capture-Werkzeuge (vor Sprint 6)

| Bereich | Vorhanden | Bewertung für Sprint 6 |
|---|---|---|
| Build/Run | `tools/defold` (build, run, bundle, ~40 Probe-Aktionen), `tools/validate`, `tools/riff-capacity` | weiterverwendet |
| Lua-Tests | 138 `tests/*.lua` (über `tools/validation/validate.py` gebündelt), 43 `tests/test_*.py`, DefTest-Lane `tests/qa` | `tests/devtools.lua` und `tests/test_dev_tools.py` ergänzt |
| Runtime-Probes | 47 `tools/validation/*probe*.py` (Smoke, Input, Pit, Rewind …) | unverändert |
| QA-Lane | `tools/qa` (doctor, unit, smoke, perf, gpu, release-check) mit Automation Bridge 2.6.0 in separatem `build/bridge`-Engine, immer in privatem Netz-Namespace | Namespace-Konzept übernommen |
| Screenshots | Bridge-`/screenshot`, `tools/render_audit` (Foto-Kamera), `capture.py --real` | ergänzt um `ffmpeg x11grab`-Standbild |
| Capture-Hilfen im Spiel | `game/main/devcap.lua` (`racing.cap_plan`, `racing.cap_log`: Kamerapläne + CAP-Eventzeilen), `photo.lua` | für Kamerapläne der Capture-Szenarien genutzt |
| Telemetrie | Event-Bus der Session (`game.core.audio.events`), `riff_racers.*`-Kanal der Bridge, `RIFF_HUMAN`/`RIFF_AUTO_QUALITY`-Logzeilen, `racing.ai_telemetry` | Bus-Ereignisse passiv mitgelesen (`RR_EV`) |
| Debugger | **nur als Probe** (`benchmarks/defold-1.14.1/probes`, Befund D6) | jetzt gegen das echte Spiel getestet |
| Recorder | **nur als Probe** (Befund D8: 1280×800, 91 Frames in 3,02 s) | jetzt als Lua-Zustandsmaschine + HTTP-Client |
| Engine-Service | Port dynamisch (`DM_SERVICE_PORT=dynamic`; `8001` gehört TinyContext, nie freigeben) | genutzt |
| Controller-Debug | `racing.input_debug`, `show-input`-Probe | unverändert |

## 5. Gemessener Engine-Service (Debug-Engine, echtes Spiel)

`GET /ping` → `PONG`; `/info` → `{"version":"1.14.1","platform":"x86_64-linux","sha1":"ee283d4…"}`; `/state`; `/openapi.json` (OpenAPI 3.0.3, 29 KB) mit den Pfaden
`/`, `/gameobjects_data`, `/info`, `/openapi.json`, `/ping`, `/post/@render/resize`, `/post/@resource/reload`, `/post/@system/exit`, `/post/@system/reboot`, `/post/@system/run_script`,
`/post/{socket}/{message_type}`, `/recording/capabilities`, `/recording/files/{id}`, `/recording/start`, `/recording/status`, `/recording/stop`, `/resources_data`, `/scene_graph`, `/state`.
`/recording/capabilities` → `supported:true, backend:openh264, format:mp4, codec:h264, audio:false, max_fps:60`.

**Sicherheitsbefund (gemessen mit `ss -ltnp`):** Service-Port, Log-Port (`39225`), Remotery (`17815`) und ein weiterer Engine-Port (`8002`) lauschen auf **`0.0.0.0`**. Der Service enthält
`/post/@system/run_script` (kompilierte Lua-Module an die laufende Engine) und `/post/@system/exit`. Konsequenz: alle `tools/dev`-Befehle starten die Engine **und** ihren Client in einem
privaten Netz-Namespace (`unshare -rn`, nur Loopback); ohne Namespace wird nichts gestartet (BLOCKED, Exit 2).

## 6. Baseline-Debug-Build (A2)

| Prüfung | Ergebnis |
|---|---|
| Debug-Build im Worktree (`./tools/defold build`) | Exit 0 (Bob-Aufgaben 21,9 s; Engine vom Extender) |
| Engine-Version im Log | `Defold Engine 1.14.1 (ee283d4)` |
| Vulkan | `Installed graphics device 'ADAPTER_FAMILY_VULKAN'`, `Vulkan API 1.4`, Radeon 890M |
| Spielstart + Rennstart | Rennen (Iron Chorus, Warm-Up, Seed 731, Autoplay) startet und läuft; `RIFF_BUILD … channel=dev` |
| Shader-Kompilierung | keine `ERROR:`/`WARNING:`-Zeilen außer den bekannten (siehe unten) |
| Tastatur/Controller-Input | Tastatur: XTest-Tasten End/Delete erreichen das Spiel (Lua-Recorder-Test); Controller: **nicht erneut geprüft** (siehe `11`, `input-smoke`) |
| Neue kritische Warnungen | keine; nur `WARNING:INPUT: No gamepad map found …` (vorbestehend, Hardware) und `ERROR:DLIB … SOCKET: Unknown result code 19` (bekanntes Rauschen im Netz-Namespace ohne Netzgerät, harmlos) |
| Release-Build erhalten | `build/default` (Debug) und `build/release-check` (Release) sind getrennt; kein bisheriger Release-Ablauf wurde verändert |

## 7. Vorhandene Fehler / Grenzen (übernommen, nicht neu bewertet)

PRE-1 (`validate`: atmosphere iron_chorus bank overlaps), PRE-2/PRE-3 (kosmetisch), ENV-1 (CPU 2 GHz), ENV-2 (zweite Sitzung teilt die Maschine), ENV-3 (nested-X-Display-Kollisionen
zwischen Sitzungen) — Details in `docs/engineering/defold-1.14.1/09-open-issues.md`. Neu in Sprint 6 dokumentiert: `12-open-issues.md`.

## 8. Fehlende Entwicklerwerkzeuge vor Sprint 6 (Ziel dieses Sprints)

1. Kein Debugger-Test gegen das echte Spiel, kein Lua-Spätstart, keine Reconnect-Prüfung.
2. Kein Lua-Recorder, keine Zustandsmaschine, keine Fehlerbehandlung, keine Dateinamenskonvention.
3. Kein HTTP-Aufnahme-Client (nur Probe).
4. Kein Bugreport-Paket, keine passiven Ereignis-Marker (`RR_EV`), keine Frametime-Statistik im Spiel.
5. Kein Capture-Studio (Szenarien, Standbilder, Audio).
6. Kein Editor-basiertes Debugging (Editor nicht installiert) — bleibt BLOCKED.
