# Automation Bridge

The current reproducible workflow, DefTest integration, evidence and release checks
are documented in [qa-workflow.md](qa-workflow.md). Updated 2026-11-07.

The Defold **Automation Bridge** (`defold/extension-automation-bridge`, **2.6.0**) is installed as a **debug-only, opt-in development aid**. It lets a local client
read the running game (scene, state, events), send input, take screenshots and call a few named, read-only commands. It is *not* part of the game: no release,
bundle, web or ordinary debug build contains it, and `game.project` is unchanged.

This reverses the "REJECTED" row of the dependency table in [weather.md](weather.md) section 12 on the owner's instruction (2026-10-18). That row's
objections are answered below: it is kept out of release by a `bob --settings` overlay (the way that row itself suggested), the control surface is isolated, and the
licence question is recorded rather than ignored.

## What is installed

| | |
| --- | --- |
| Extension | `https://github.com/defold/extension-automation-bridge/archive/refs/tags/2.6.0.zip` (a tag, never a branch) |
| Pin | `tools/automation-bridge.json` (version, URL, SHA-256 `549da35decee08c530c38dd9fd60c2de4e1e0e9d3177bfaec4dcc82015bc755e`); `automation-smoke` fails if the archive Defold fetched into `.internal/lib` is not these bytes |
| Defold | needs 1.13.1 or newer; the project is on 1.14.2 (engine built by the Defold extender, like the existing custom engine) |
| Overlay | `tools/automation-bridge.settings`: the dependency and `[automation_bridge] application_api = 1` (the Lua channel) |
| Build | `./tools/defold build --bridge` → `build/bridge/` (own archive **and** engine). Every other build, probe and `smoke` keeps using the bridge-free engine |
| Licence | **the repository declares none** (GitHub reports no licence, the archive has no LICENSE file; only the bundled `fpng` is marked unlicense). It is an official Defold-organisation repository and is used here for development only, never shipped. Decide before ever putting it in `game.project` |

Nothing in `game.project`, `tools/defold-version.json`, the app manifest or any release path changed. `tests/test_automation_bridge.py` pins that: the overlay is
the only place the dependency appears, `bridge=True` is refused for release, web, Windows and the OpenGL rescue engine, and release/bundle builds never receive it.

## Using it

```sh
./tools/defold build --bridge                       # builds build/bridge (archive + engine); ~25 s with the extender
./tools/defold automation-smoke                     # native contract check, inside a private network namespace (below)
./tools/defold run --bridge --boot race --difficulty legendary_set --track iron_chorus --race-seed 918273
```

The engine prints `Engine service started on port N`; then

```sh
BASE=http://127.0.0.1:N/automation-bridge/v2
curl -fsS $BASE/health | python3 -m json.tool
curl -fsS "$BASE/state?name=riff_racers.balance" | python3 -m json.tool
curl -fsS -X POST -H 'Content-Type: application/json' --data '{"name":"riff_racers.balance.ladder","data":"{}"}' $BASE/commands   # then GET $BASE/commands?id=<command_id>
curl -fsS "$BASE/screenshot"                                                                                                     # then /screenshot/status?capture_id=...
```

The extension ships a dependency-free Python wrapper (`automation-bridge-python`, installed with its `install.py`, or `project.update_automation_bridge()`); it is extracted from the exact pinned archive by `tools/qa_lib/common.py` into the ignored `.cache/qa/` directory. The new QA runner uses it. The older endpoint-contract probe retains its direct HTTP checks. The endpoint reference is the extension's own
`automation_bridge/README.md` (2.6.0).

## Security: read this before `run --bridge`

* The engine service of **every** Defold debug engine listens on **all interfaces** (measured with `ss -ltn`: `0.0.0.0:<port>`; the Remotery profiler port likewise). The
  bridge hangs its HTTP API on that server, so while a bridge engine runs, anyone who can reach the machine can inject input, take screenshots and read the scene. There is no
  authentication and no loopback option in the extension or the engine service.
* That is why the bridge is a **separate engine**: ordinary probes and smoke runs never carry it, and `automation-smoke` starts the engine and its client inside
  `unshare -rn` (a private network namespace with only loopback), where nothing outside can connect. (If `unshare` is unavailable, launch is BLOCKED.) Inside such a namespace the engine logs a few `SOCKET: Unknown result code 19` lines (no real network device): harmless.
* `./tools/defold run --bridge` is interactive and also isolated. Clients must enter that private namespace; `tools/qa smoke` launches its client there automatically.
* The HTTP side cannot be switched off at run time (`RegisterWebEndpoint` is unconditional); `racing.automation=0` only switches the project's Lua channel off.
* There is **no endpoint that evaluates Lua** (the extension documents this and the probe tries `/eval`, `/lua`, `/execute`, `/script` and non-existent command names). The Lua
  side can only call functions this project registered.

## The project's Lua channel (`game/main/automation.lua`)

Registered only when the global `automation_bridge` exists (a bridge engine with `application_api = 1`), wired into `game/main/bootstrap.script` next to the other development
recorders. Everything is read-only and under the project prefix `riff_racers.`:

| Kind | Name | Content |
| --- | --- | --- |
| state | `riff_racers.app` | Actual shell screen, loaded proxy, selected track/difficulty, revision and race phase (read-only) |
| state | `riff_racers.race` | track, difficulty, seed, laps, phase, elapsed, countdown, order and per racer: slot, driver, kart, human, position, lap, gates, finished, best lap, speed, boost, drifting, node |
| state | `riff_racers.ai` | per AI driver: state machine, reason, lane, target lane, speed target, planned speed, mistake, route, drift, boost, jump approach, ramp speed, pressure |
| state | `riff_racers.balance` | order by driver, gap in seconds to the car ahead (at the last gate both passed), number of cars within 0.8 s of the car ahead |
| state | `riff_racers.telemetry` | per-driver counters (contacts, wall contacts, resets, shortcuts, boosts, start contacts…) when started with `--config=racing.ai_telemetry=1`; `enabled=false` otherwise |
| state | `riff_racers.rivalry` | the live grudges of the race (holder, target, value, level, incidents, last incident, class), the incident totals by class and the hazard-side pressure count ([rivalry.md](rivalry.md)); `enabled=false` for a session without the layered AI |
| event | `riff_racers.race.session` / `.phase` / `.lap` / `.finish` | a session was attached; the phase changed; a racer finished a lap (once); a racer finished the race (once) |
| command | `riff_racers.race.snapshot` | the `riff_racers.race` value now |
| command | `riff_racers.ai.drivers` | resolved traits and capabilities of every AI driver |
| command | `riff_racers.balance.ladder` | the five authored difficulty rows (a copy) |
| command | `riff_racers.telemetry.report` | the telemetry state now |
| command | `riff_racers.rivalry.report` | the rivalry state now |

Race states are published twice per simulated second; the new `riff_racers.app` shell state publishes every 0.1 simulated seconds. each value is far below the bridge's 32 KiB limit. Invariants (all asserted in `tests/automation_bridge.lua`, 152 assertions):

* **Read-only and parameterless.** Commands ignore their payload completely; there is no name containing eval, exec, lua, set, write, reset, start or run; nothing writes to a kart, an
  AI, the race, a setting or a save; the module's source contains no `load`, `loadstring`, `dofile`, `setfenv`, `os.`, `io.` or `debug.`.
* **No effect on the race.** A 20-second race with the channel attached and every command called each tick is identical, kart by kart and AI random stream by AI random stream, to
  the same race without it. It draws no random number.
* **Clean data.** Published values are strict JSON (no functions, cycles, NaN, sparse arrays).
* **Fails soft.** A registration the bridge refuses, or any error while publishing, switches the channel off with one `AUTOMATION_ERROR` line; the race goes on.

`tools/qa smoke` uses the official wrapper for real Bridge key input and checks the resulting kart movement. Existing `input-smoke` and native probes remain complementary.

## Verification with Defold 1.14.2 (2026-12-31; 2.6.0 unchanged)

`./tools/defold automation-smoke`: PASS (34 capabilities, 15 `riff_racers.*` names, 6 states, 5 commands, screenshot). The compiler marks four old engine calls and the old
declaration in the extension as deprecated; they still work. 2.7.0 exists (needs Defold 1.14.1 or newer) and is not needed.

## Historical verification (2026-10-18; 2.5.0)

* `./tools/defold automation-smoke` on the real engine (Defold 1.14.0, Linux, OpenGL under Xvfb, private network namespace): `AUTOMATION PASS: bridge 2.5.0 (API v2, debug),
  33 capabilities, 12 riff_racers.* names each with a contract, no code-running route, 4 states, 4 commands payload-proof, events and an atomic screenshot`.
* 2026-10-18 (rivalry): the probe now starts its race with a development preset grudge and asserts that `riff_racers.rivalry` reports it natively; `AUTOMATION PASS` with 14 names (5 states, 5 commands, 4 events).
* `tests/automation_bridge.lua` (138), `tests/test_automation_bridge.py` (6), `./tools/validate`, and the ordinary `./tools/defold build` / `smoke` / `input-smoke` on the bridge-free engine
  (its binary contains no `automation-bridge` string).
* The extension's `health.native_version` reads `2.0.0` in 2.5.0 (a constant in its source, not the release tag); the pin is the archive hash.

## Putting it in `game.project` instead

Not recommended, and not needed. If the editor or the Defold MCP should run the bridge: add `dependencies#0 = <url from tools/automation-bridge.json>` under `[project]` and
`[automation_bridge] application_api = 1`. Then **every** build contains the extension (release builds compile a stub with no HTTP and no Lua module, per its source), web builds
get a native extension the extension does not support, and the licence question above applies to everything you ship. The overlay exists to avoid all three.

## Updating the pin

Pick a tag, download its zip, `sha256sum` it, change `tools/automation-bridge.json` and the URL in `tools/automation-bridge.settings` together
(`tests/test_automation_bridge.py` fails otherwise), run `./tools/defold automation-smoke`, and read the extension's `automation_bridge/README.md` for changed endpoints.
