# QA integration: repository analysis (2026-11-07)

## Baseline and ownership

The initial branch was `main`, with thirteen modified tracked files and nine new
files: the existing pitstop/input/HUD/launcher work. Before QA implementation,
the owner explicitly requested committing and pushing all of it. It is preserved
in **7648a760e299ca5fa8c50f214ecad2e6ea8d6c7c**, verified on `origin/main`.
QA continues separately on `qa/automated-runtime`. No art/source, tracks,
physics, AI balance, Blender workflow, engine pin or MCP configuration was changed.

The unmodified `tools/defold build` passed on 1.14.0 (`a81dbb0`), with no reported
build errors/warnings. Log: `build/qa/baseline/build.log`. That archive/engine is
preserved in `build/qa/baseline/runtime` with its checksum for the comparison.
An initial full PUC-Lua validation was interrupted after over twenty minutes;
it had progressed through existing gameplay/AI/rivalry/pitstop tests. The entire
final suite is rerun through the existing `RIFF_QA_LUA='luajit -joff'` lane;
the interrupted run is not reported as a complete baseline pass.

`game.project` had **no production dependencies**. Bridge **2.5.0** already
existed as an opt-in overlay, including five read-only states, five commands,
four events and a native contract probe. DefTest/ImGui were absent. There were
already extensive pure Lua/Python suites and `tools/defold` native probes, editor
HTTP helpers, capture tools and a render benchmark. These are retained.

The actual installed Defold MCP was queried via `tools/defold-mcp/call.sh`:
`defold_project_info`, `defold_get_settings`, `defold_api_search` and
`defold_api_doc`, explicitly using version 1.14.0. The editor's HTTP port file is
absent in this session; official wrapper diagnosis records this and uses Bob.

## Existing gameplay, verified against source

| Area | Actual implementation / qualification |
|---|---|
| Shell/start | `game/app/controller.script`, `flow.lua`, `loader.lua`; native GUI, one asynchronous proxy; Solo has no driver/kart selection screen |
| Driver/kart choice | Existing default Solo roster and co-op selection; twelve official driver IDs; placeholder visuals still exist, no new art approval implied |
| Race | `game/core/race/manager.lua`, `difficulty.lua`, `participants.lua`, `game/main/runtime.lua`: ready/countdown/racing/finished, twelve entrants, 3/5/7/9/11 laps |
| Gate validity | Ordered finite directional gates, no recovery credit, no double finish; finish results immutable; route traversal does not grant gate credit |
| Vehicle | `game/core/kart/controller.lua`, tuning, track Bullet queries/contact response; shared arcade controller; no replacement |
| AI | Existing path/navigation, `driver.lua`, `traffic.lua`, mistakes/recovery, quality/personality and seeded random modules; committed passing/abort timeouts, defense/yield, routes/jumps |
| Rivalry | Existing directed grudge/incident/revenge modules with difficulty caps; modifies decisions, not a second physics model |
| Weather | Existing seeded shared weather, rain/snow/wetness/packed snow/slush grip, atmosphere/fog/wind, rendering/audio; not a planned placeholder |
| Pitlane | Existing authored entry/exit/respawn/gates/collision infrastructure on all five tracks |
| Pitstop | Present in the owner's now-committed work: request/entry/bay/queue/service/release/merge, tyres and AI strategy; no additional pit gameplay authored for QA |
| Driver reactions | Existing racer native animation/presentation modules and clips; visual reference fidelity remains a separate unfinished art criterion |
| Damage repair | No damage model/service repair; future hook only, not tested as completed |

The brief's fixed "two shortcuts/two jumps per track" is **not** the current JSON
schema/count. QA preserves actual content and does not regenerate geometry:

| Track ID | Mandatory gates | Grid slots | `shortcuts` entries | `ramps` entries |
|---|---:|---:|---:|---:|
| iron_chorus | 18 | 12 | 2 | 2 |
| razorline_riot | 24 | 12 | 1 | 3 |
| cathedral_of_ash | 25 | 12 | 2 | 5 |
| machine_reign (Thunderforge) | 23 | 12 | 3 | 3 |
| frostfire_run | 23 | 12 | 3 | 3 |

Ramp entries are authored ramps, not proof of a particular number of distinct
risky-jump gameplay opportunities. The Cathedral currently has the source name
Cathedral of Ash, not the brief's Into the Cathedral. IDs/names were not renamed.

## Compatibility findings and warnings

* Bridge latest 2.7.0: Bob rejects it because it requires engine 1.14.1. The
  compatible fixed **2.6.0** archive and matching official Python wrapper are used.
* ImGui 3.1.0: independent compile failure in shader-resource mappings against
  1.14.0. It is not installed; no provisional focus/input/render adapter was added.
* Debug network namespaces produce Defold socket error 19 messages (no external
  network interface). These also occur in the preserved baseline benchmark and
  are recorded separately from script/resource failures.
* The connected Framework keyboard advertises a system-control gamepad with no
  engine mapping. The same raw-fallback warning appears before/after; it is not
  treated as controller hardware validation.
* The first QA attempts exposed runner issues: a summary parser assumed commas,
  Xvfb's fallback binary was missing from PATH, a brief key pulse could fall
  between state publications, direct width/height overrides changed GUI design
  coordinates, and xwininfo was absent. The final runner corrects these with
  native summary parsing, the existing tool PATH, held-input observation and
  explicit cancellation, the existing window-size hook and direct X11 geometry.
  Failed attempt reports remain available; they are not counted as passed tests.

Security scan: `build/qa/semgrep-final.json` / `semgrep-final.log` contains six audit findings from
`p/python`'s tainted-env subprocess rule (four existing/wrapped `tools/defold`
calls, the runtime launcher and the existing contract probe). Reviewed: process
calls use argv lists and `shell=False`; CLI choices/size are validated; the only
shell program is constant `ip link set lo up && exec "$@"`, with arguments passed
separately. They do not interpolate shell source. No Semgrep rule was disabled.
The extension has no declared upstream licence and remains development-only.

See [qa-workflow.md](../qa-workflow.md) for commands, artifacts, limitations and
the proposed next QA cases. The completion evidence is recorded separately.
