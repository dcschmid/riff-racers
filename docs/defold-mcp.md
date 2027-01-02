# Defold MCP

One shared, loopback-only [defold-mcp](https://github.com/Fulviuus/defold-mcp) server gives Claude Code
and Codex the real Defold 1.14.2 toolchain for this project: project/resource introspection, the
version-matched API reference, `bob` builds with structured errors, running the game, runtime logs,
engine state, hot reload and profiler toggles. It **augments** normal file editing and the existing
`./tools/defold` wrapper; it does not replace either. Shared agent rules live in
`AGENTS.md`; `CLAUDE.md` imports them and points to the
[3D pipeline](3d-asset-pipeline.md). Installed Blender skills do not change this
server, the engine pin or client configuration.

| | |
|---|---|
| Implementation | `Fulviuus/defold-mcp` v1.0.2, commit `59f4bcbff636`, MIT, 27 tools |
| Install (outside the repo) | `~/.local/share/defold-mcp` (git checkout of the tag, `node_modules`, `dist/`) |
| Toolchain cache | `~/.cache/defold-mcp` (bob.jar, dmengine, API reference per Defold version) |
| Server state | `~/.local/state/defold-mcp/server-9810.{pid,log}` |
| Defold | **1.14.2**, from `tools/defold-version.json` (the only source of truth) |
| Runtimes | Node >= 18 (verified v22.12.0, npm 10.9.0), JDK >= 17 (verified OpenJDK 25.0.4.1; `JAVA_HOME` resolved at start) |
| Transport / endpoint | Streamable HTTP, `http://127.0.0.1:9810/mcp`, health `http://127.0.0.1:9810/health` |

## Daily use

```sh
tools/defold-mcp/start.sh            # detached, idempotent, binds 127.0.0.1 only; sets DEFOLD_PROJECT_ROOT/JAVA_HOME
tools/defold-mcp/status.sh           # exit 0 running, 3 stopped, 1 problem (also checks loopback-only binding)
tools/defold-mcp/stop.sh             # SIGTERM; the server stops any game it launched
tools/defold-mcp/doctor.sh           # environment, pin, bob.jar SHA-256, server, client configs (--setup fetches the toolchain)
tools/defold-mcp/call.sh defold_build '{}'   # call any tool from a shell; adds version=<pin> automatically
```

Start the server before launching Claude Code or Codex; a session that began while it was down needs
a reconnect (`/mcp` in Claude Code) or a restart. `DEFOLD_MCP_PORT`, `DEFOLD_MCP_HOME`, `DEFOLD_MCP_CACHE_DIR` and `DEFOLD_MCP_NODE`
override the defaults (a new port also needs the client configs updated). The bind address is fixed
to loopback on purpose.

## Client configuration

All three files are git-ignored, local, and hold no secrets or machine paths for `defold`.

- **Claude Code** — `.mcp.json` (project scope), created with
  `claude mcp add-json --scope project defold '{"type":"http","url":"http://127.0.0.1:9810/mcp"}'`.
  `.claude/settings.local.json` lists `defold` in `enabledMcpjsonServers`, pre-allows read-only and
  build/run tools, and **denies** `mcp__defold__defold_clean` and `mcp__defold__defold_bundle`.
- **Codex** — `.codex/config.toml`: `[mcp_servers.defold]` with `url`, `startup_timeout_sec = 30`,
  `tool_timeout_sec = 600` (default 60 s kills builds), `disabled_tools = ["defold_clean", "defold_bundle"]`
  and `approval_mode = "approve"` for read-only and build/run tools. The server's own environment
  (`DEFOLD_PROJECT_ROOT`, `JAVA_HOME`) is set by `start.sh`, so Codex's env sanitizing is irrelevant.
- Verify: `claude mcp list` / `claude mcp get defold`, `codex mcp list` / `codex mcp get defold`.

Tools that edit the project (`defold_set_setting`, `defold_create_resource`,
`defold_add_dependency`, `defold_remove_dependency`) keep the default approval prompt in both clients.

## Repo-specific rules (verified, not theoretical)

1. **Always pass `version: "1.14.2"`.** Every tool defaults to the Defold `stable` channel and there is
   no environment pin. `stable` is 1.14.2 today (2026-12-31, equal to the pin) and will
   silently change the day Defold promotes a newer release; `doctor.sh` warns when that happens.
   `call.sh` injects the pin for you.
2. **`defold_clean` and `defold_bundle` are blocked.** `defold_clean` is `rm -rf build/`, which here
   also holds `build/engines` and the evidence/QA directories that `./tools/defold` needs, not just
   disposable output. Bundles go through `./tools/defold bundle` / `tools/release` (the MCP's would
   land in an untracked `bundle/`). Remove the deny rules only deliberately.
3. **Loose files, no archive — the iteration loop is still rebuild and restart.** Since Defold 1.14.2 `bob build`
   ignores `--archive` (it prints a deprecation warning) and writes loose files; only `bundle` packs an archive.
   The engine still prefers `build/default/game.dmanifest` when one is there: one left by a bundle hides the
   newer files, one of 1.14.1 does not start in 1.14.2 (`ERROR:RESOURCE: Empty resource path`).
   `./tools/defold build` removes it before every Bob run, the MCP does not: after a bundle run the wrapper once.
   So use `defold_build`, then `defold_run {"build_first": false}`, and after edits `defold_stop` -> rebuild ->
   `defold_run`. Hot reload works with 1.14.2 (scratch project, below); the engine service needs a free port, see there.
4. **Unattended runs and sound**: pass `extra_engine_args: ["--config=display.fullscreen=0"]` (`game.project` is
   fullscreen). **`--config=sound.device=null` does not silence the game**: the engine still opens the
   'default' OpenAL device (`Initialised sound device 'default'` in the log) and plays through the speakers.
   The project's silent path is the environment variable `ALSOFT_DRIVERS=null` (OpenAL Soft's null backend), which
   `./tools/defold` (every probe and `run --mute`) and `capture.py` set themselves and which the MCP server process
   does **not** have, so a game started with `defold_run` is audible. For a silent OpenGL run launch the same stock
   engine yourself with the variable set (the engine service on port 8001 keeps working for `defold_engine_command`
   and `defold_engine_logs`): `ALSOFT_DRIVERS=null ~/.cache/defold-mcp/engine/1.14.2/x86_64-linux/dmengine <config args> build/default/game.projectc`
   after `defold_build` (found out on 2026-10-14, when a `defold_run` race played through the speakers). The game
   opens on the `DISPLAY` that the process has; to keep windows off your desktop use an Xvfb screen.
5. **`defold_run` uses the stock 1.14.2 `dmengine`**, not the project's own engine with `riff_window`. For graphics-backend, Vulkan or release-faithful behaviour use
   `./tools/defold run --backend vulkan|opengl`.
6. **Do not overlap with `./tools/defold build|smoke`.** Both write `build/default`; the wrapper
   serialises itself with `build/.defold.lock`, the MCP does not. A bare `defold_build` also
   omits the wrapper's `--settings build/version.settings` and `--binary-output`, and drops the custom
   engine at `build/x86_64-linux/` (ignored build output).
7. `./tools/validate`, `./tools/defold smoke|input-smoke`, probes and bundles remain authoritative.
8. **The silent OpenGL run with the MCP's profiler** (verified on 2026-10-14 with 1.14.0; the engine-service part could not be re-verified under 1.14.1, see the 2026-11-11 section): `defold_build {archive: true, version: "1.14.1"}`, then start the stock engine by hand with `ALSOFT_DRIVERS=null` (rule 4) on `build/default/game.projectc`; the engine service on port 8001 then takes `defold_engine_command` (`toggle_profile`, `toggle_physics_debug`, `exit`) and `defold_engine_logs` (`action: "connect"` first, a log stream only holds what comes after the connection). A picture of the game window: `import -window <id>` with the window of the engine's own process group (`tools/validation/graphics_window.find_window(os.getpgid(pid))`). **Never pick the window with `wmctrl -l | grep -i riff`: it matches a browser tab titled "Riff Racers"** (a screenshot of the wrong window was taken once and deleted at once). The physics debug draw logs `Out of debug vertex data (10000)` on a whole track: that is the debug buffer, not a game problem.
   The MCP never changes what they check.

## Verified on 2026-12-31 (Defold 1.14.2)

`doctor.sh --setup` against the new pin: `bob.jar` 1.14.2 and the stock `dmengine` 1.14.2 downloaded, API reference indexed (3737 elements),
`defold_doctor` clean; the 1.14.0 and 1.14.1 files stay in the cache. Also run on that day: `defold_build` and `defold_run` on this project, and on a
scratch project `defold_run`, `defold_engine_info` (1.14.2, `6e41e89`), `defold_hot_reload` of a changed script (`on_reload` ran with the new code), `defold_game_logs`, `defold_stop`.
**Port 8001 belongs to `tinycontext` on this machine**, so by default the engine has no service and hot reload fails with HTTP 404. Start the server with another port and pass it on:
`DM_SERVICE_PORT=8077 tools/defold-mcp/start.sh`, then `defold_hot_reload {"resources": ["/main/x.script"], "port": 8077}`. A silent run off the desktop: add
`ALSOFT_DRIVERS=null DISPLAY=:98` (own Xvfb) to the same command; the game inherits the server's environment. **Not verified under 1.14.2:** profiler toggles. The three git-ignored client files (above) do not exist in the main checkout, `doctor.sh` warns about it.

## Verified on 2026-11-11 (Defold 1.14.1)

The pin file was already 1.14.1 (engine migration, `docs/engineering/defold-1.14.1/`); the MCP toolchain cache and these notes were still 1.14.0. Now:

- `tools/defold-mcp/doctor.sh --setup` (run in the main checkout, whose server is the one on 9810): `bob.jar` SHA-256 equals the repo pin, `dmengine` 1.14.1 downloaded, API reference indexed (3428 elements), `defold_doctor` clean (cache now holds bob 1.14.0 + 1.14.1, engine 1.14.1, refdoc 1.14.0 + 1.14.1). Run from a git **worktree** the doctor reports a false `FAIL … DEFOLD_PROJECT_ROOT` (the server belongs to the main checkout) and warns about missing local client files; that is expected.
- `defold_api_search` returns the 1.14.1 reference; `defold_build {archive: true}` through the MCP: *Build succeeded in 40.2s (bob 1.14.1)*, main tree stays clean (`build/` is ignored).
- The stock 1.14.1 `dmengine` started silently by hand (`ALSOFT_DRIVERS=null`, private nested Xwayland) on that build prints `Defold Engine 1.14.1 (ee283d4)` — the pinned SHA.
- **Not verified under 1.14.1:** `defold_run`, `defold_hot_reload`, profiler toggles, `defold_engine_info/command/logs`. **Trap found:** the engine service port **8001 is occupied on this machine by `tinycontext`** (the memory MCP server, pid 2044 at the time), so a hand-started engine logs `Unable to create engine web-server (-1)` and `defold_engine_info` answers *HTTP 404 for /info* (it is talking to TinyContext). Rules 4 and 8 describe a flow that needs a free 8001; free it or start the engine with a different `DM_SERVICE_PORT` and expect the `defold_engine_*` tools not to find it.
- `.mcp.json`, `.codex/config.toml` and `.claude/settings.local.json` (the git-ignored client files, see above) do not exist in the main checkout right now; `doctor.sh` warns about them. They were not recreated here.

## Verified on 2026-10-13 (Defold 1.14.0, kept as history)

doctor clean; `defold_setup` fetched bob/dmengine/API docs for 1.14.0 and bob.jar SHA-256 equals the
repo pin; `defold_project_info`, `get_settings`, `parse_resource` (`/game/app/app.collection`, `controller.script`
outline cross-checked against the file), `api_search`/`api_doc` for `go.animate`; `resolve_dependencies`
(0 libraries); `defold_build` debug+archive succeeded in 13 s; `defold_run` started Defold Engine 1.14.0
(`a81dbb0`), `game_logs`, `engine_info` (version/sha1 match the pin), `engine_command toggle_profile`,
`hot_reload` of an unchanged script, `defold_stop` left no process or port behind. Claude Code and
Codex each called the tools from a fresh session; both refuse `defold_clean`.

## Troubleshooting

- **Client shows `defold` failed/needs auth**: `tools/defold-mcp/status.sh`; start the server, then
  restart or reconnect the client (`/mcp` in Claude Code).
- **`start.sh`: port occupied**: it names the owner; stop it or set `DEFOLD_MCP_PORT` and update both configs.
- **Java**: `doctor.sh` prints the resolved `JAVA_HOME`; a bad `JAVA_HOME` is ignored in favour of the
  JDK behind `java` on `PATH`. bob 1.14.0 to 1.14.2 and the repo wrappers run on JDK 25; no JDK 21 is needed.
- **Node**: `start.sh` falls back to the newest `~/.nvm/versions/node/*/bin/node` when `node` is not on
  `PATH` (systemd, cron); override with `DEFOLD_MCP_NODE`.
- **HTTP 403 from `/mcp`**: the server rejects non-loopback `Host` headers (DNS-rebinding guard); use
  `127.0.0.1` or `localhost`, not a proxy or LAN name.
- **Build timeouts**: Codex needs `tool_timeout_sec = 600`; first builds download platform packages.
- `defold_screenshot` is macOS-only upstream and `defold_editor_logs` needs a running Defold editor.
- Server log: `~/.local/state/defold-mcp/server-9810.log` (one line per tool call).

## Security

Loopback only (verified unreachable on every LAN address), `Host`-header allowlist enforced, no
credentials anywhere, no `eval`-style tool, no sudo. The tools can still build, launch processes and
edit `game.project`, so keep it local. `npm audit` reports advisories in the MCP SDK's transitive
packages (express/qs/hono/OAuth client); this server uses plain `node:http` and none of those code
paths, and `npm audit fix` is deliberately not run so the install stays on upstream's lockfile.

## Updating

```sh
cd ~/.local/share/defold-mcp
git fetch --tags && git log --oneline HEAD..origin/main   # read what changed first
git checkout <tag> && npm ci --ignore-scripts && npm run build && npm test
cd - && tools/defold-mcp/stop.sh && tools/defold-mcp/start.sh && tools/defold-mcp/doctor.sh
```

Then update the revision in the table above. A Defold upgrade is separate: change
`tools/defold-version.json` (through the usual upgrade pass), run `doctor.sh --setup`, and the pin
carries over to the MCP. Fresh machine: clone the repo to `~/.local/share/defold-mcp`, check out the tag,
run the two npm commands above, then `start.sh`, `doctor.sh --setup`, and add the client configs.

## Optional: systemd user service (not installed)

The scripts are enough; use a unit only if you want the server up at every login. `start.sh --foreground`
works under systemd's minimal environment (tested, including `Restart=on-failure` after `kill -9`).

```ini
# ~/.config/systemd/user/riff-racers-defold-mcp.service
[Unit]
Description=Defold MCP for Riff Racers (127.0.0.1:9810)
[Service]
ExecStart=%h/dev/github/racing-game/tools/defold-mcp/start.sh --foreground
Restart=on-failure
RestartSec=3
TimeoutStopSec=15
[Install]
WantedBy=default.target
```

`systemctl --user daemon-reload && systemctl --user start riff-racers-defold-mcp`; add `enable` only
for autostart, and `systemctl --user import-environment DISPLAY XAUTHORITY` if games should open windows.
Do not use `start.sh` and the unit at the same time.
