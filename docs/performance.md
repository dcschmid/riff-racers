# Frame rate: rules and tools

Goal: **60 fps as the floor**, on every track, dry and wet. A frame may take 16.7 ms. The average says little: what a
player notices are the slow single frames (p99, p99.9, worst). State of the work: Sprint 6 `FPS-01` (2026-12-23).

## What a frame consists of

The simulation (`game/main/runtime.lua`) runs in fixed steps of 1/60 s. At more than 60 fps some frames carry a step and
some do not, so the frames that carry one decide the floor. Everything Lua does shares one state
(`script.shared_state=1`): simulation, presentation, HUD and render script.

## The Lua machine (`game/core/lua_vm.lua`)

Applied in the first line of `game/app/controller.script`, before anything else is loaded.

| Setting | Value | Why |
|---|---|---|
| `maxtrace` | 30000 (default 1000) | A race with twelve drivers needs 6000 to 7600 compiled traces. The default store ran full about three times a second, was emptied, and everything was compiled again: 30 % of the CPU time of a race. |
| `keep` | 15000 | Every race adds 1000 to 3000 traces, because a new race makes new tables and functions: after eight visits of one track 16000 traces were 37 of the 51 MiB of Lua heap, and 14 MiB were left without them. `lua_vm.tidy()` empties the store behind the loading screen of a race as soon as it holds this many, so it never runs full in the middle of a race. |
| `maxmcode` | 65536 KiB | Room for the machine code of those traces. An upper bound, not a reservation. |
| `sizemcode` | 32768 KiB, only on Macs with an Apple processor | One large piece of memory for the machine code instead of many of 64 KiB: macOS often refuses the place for the next piece, and LuaJIT then compiles everything again for the whole run ([macos-metal.md](engineering/defold-1.14.2/macos-metal.md)). |
| `setpause` | 130 % | Collections start earlier, so fewer dead vectors wait for the last step of a collection. |
| `setstepmul` | 300 % | Each collection finishes sooner. |

The settings change the speed of the Lua code, never its result. `tests/lua_vm.lua` guards them.

## Garbage

The last ("atomic") step of a LuaJIT collection cannot be split. It walks over every userdata thrown away since the last
collection: vmath vectors, quaternions, matrices, urls. That is about 1 ms per 20 000 of them, all in one frame. Lua tables
and numbers are cheap by comparison. Rules for code that runs every frame:

1. **No new vector per frame.** Use `game/core/scratch.lua` for arguments of an engine call (`go.set`, `go.set_position`,
   `go.set_rotation` copy the value), or keep one vector per object and write its components. A scratch vector is only valid
   for the very next engine call: never keep it, never ask for two of the same kind in one call.
2. **Send only what changed.** Each `go.set` of a component property leaves garbage in the engine binding even when the value
   is the same, `go.get` more. Compare with the last value first (`life.lua`, `presentation.lua`, `racers/view.lua`). Constant
   buffers of the render script go through `game/render/constants.lua`.
3. **Cache urls and hashes** (`msg.url`, `hash`) once per object.
4. **No option tables per draw call** (`world_pass.lua` keeps them per pass).

## Searching the track (`track/query.lua`)

`query.nearest` is asked many times per kart and step. It looks up a grid of candidate nodes and gives exactly the answer of
the full search. `tests/track_nearest.lua` compares both on all five tracks; it must stay green when the search changes.
`pitlane.close` is the cheap box test in front of the exact pit lane projection.

## Work that comes in bursts

**Put optional work into light frames.** Above 60 fps only some frames carry a simulation step. `bridge.steps`
(`game/core/session.lua`) counts the steps, so a reader that keeps the last value knows whether the frame at hand is a heavy
one. The static shadow map, which nearly doubles the draw calls of a frame, is redrawn in a frame without a step where one
comes within two frames (`shadow.lua` `M.due`, `tests/shadow_rate.lua`); at 60 fps and below nothing waits.

A single expensive decision is as bad as a slow frame. The pit strategy of one AI driver asked for the same forecast about a
hundred times (4 to 7 ms in one frame); each lap ahead is now worked out once per evaluation. Spread or memoise such work.

## Measuring

Measurements are only comparable on the same machine **and in the same power profile**. The figures of this project come
from a laptop (Ryzen AI 9 HX 370, Radeon 890M) in the power-saver profile, where the CPU is held at 2.0 GHz at most. Keep the
machine quiet, the screen unlocked, and compare several figures instead of one run: the averages of equal runs drift.

`game/main/lua_profile.lua` is a development measurement and does nothing unless switched on. The switches are `--config=`
arguments of a debug engine (release builds ignore them):

| Switch | Effect |
|---|---|
| `racing.lua_profile=1` | turns the measurement on |
| `racing.lua_profile_after`, `_seconds` | start (race seconds) and length |
| `racing.lua_profile_spikes=<ms>` | prints every frame slower than this with the parts that took the time (`LUA_SPIKE`) |
| `racing.lua_profile_alloc=1` | garbage per frame and per part; the collector is stopped, keep it short (`LUA_ALLOC_MEAN`) |
| `racing.lua_profile_atomic=1` | length of the collector's last step (`LUA_ATOMIC`) |
| `racing.lua_profile_traces=1` | counts traces over the whole session, one `LUA_SESSION` line per race start with the heap after a full collection; `racing.lua_profile_flush=8` empties the store at the start of race 8, so the heap without compiled code can be read |
| `racing.lua_profile_sampling=0` | without the LuaJIT sampler. Starting and stopping the sampler empties the trace store, so use 0 for frame times |
| `racing.lua_gc=<pause>:<stepmul>` | tries other collector settings |
| `racing.profile_steps=1` | the engine profile dump waits for a frame that carried a simulation step |

A change that is meant to be faster only must not change the race: compare a seeded race before and after, step by step.
