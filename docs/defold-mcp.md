# Defold MCP

One shared, loopback-only [defold-mcp](https://github.com/Fulviuus/defold-mcp) server gives Claude Code
and Codex the real Defold 1.14.0 toolchain for this project: project/resource introspection, the
version-matched API reference, `bob` builds with structured errors, running the game, runtime logs,
engine state, hot reload and profiler toggles. It **augments** normal file editing and the existing
`./tools/defold` wrapper; it does not replace either. Agent rules live in `AGENTS.md` (the one
instruction file both agents read).

| | |
|---|---|
| Implementation | `Fulviuus/defold-mcp` v1.0.2, commit `59f4bcbff636`, MIT, 27 tools |
| Install (outside the repo) | `~/.local/share/defold-mcp` (git checkout of the tag, `node_modules`, `dist/`) |
| Toolchain cache | `~/.cache/defold-mcp` (bob.jar, dmengine, API reference per Defold version) |
| Server state | `~/.local/state/defold-mcp/server-9810.{pid,log}` |
| Defold | **1.14.0**, from `tools/defold-version.json` (the only source of truth) |
| Runtimes | Node >= 18 (verified v22.12.0, npm 10.9.0), JDK >= 17 (verified OpenJDK 25.0.4.1; `JAVA_HOME` resolved at start) |
| Transport / endpoint | Streamable HTTP, `http://127.0.0.1:9810/mcp`, health `http://127.0.0.1:9810/health` |

## Daily use

```sh
tools/defold-mcp/start.sh            # detached, idempotent, binds 127.0.0.1 only; sets DEFOLD_PROJECT_ROOT/JAVA_HOME
tools/defold-mcp/status.sh           # exit 0 running, 3 stopped, 1 problem (also checks loopback-only binding)
tools/defold-mcp/stop.sh             # SIGTERM; the server stops any game it launched
tools/defold-mcp/doctor.sh           # environment, pin, bob.jar SHA-256, server, client configs (--setup fetches the toolchain)
tools/defold-mcp/call.sh defold_build '{"archive":true}'   # call any tool from a shell; adds version=<pin> automatically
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

1. **Always pass `version: "1.14.0"`.** Every tool defaults to the Defold `stable` channel and there is
   no environment pin. `stable` is 1.14.0 today and will silently change the day Defold promotes a
   newer release; `doctor.sh` warns when that happens. `call.sh` injects the pin for you.
2. **`defold_clean` and `defold_bundle` are blocked.** `defold_clean` is `rm -rf build/`, which here
   also holds `build/engines` and the evidence/QA directories that `./tools/defold` needs, not just
   disposable output. Bundles go through `./tools/defold bundle` / `tools/release` (the MCP's would
   land in an untracked `bundle/`). Remove the deny rules only deliberately.
3. **Archive caveat — the iteration loop is rebuild and restart.** `./tools/defold` always builds with
   `--archive`, and an engine started from `build/default` then loads
   `archive:build/default/game.dmanifest`. Verified on a scratch project: against such a game
   `defold_hot_reload` reports `successfully reloaded` yet the edit never appears, because the stale
   archive hides the newer loose files. So use `defold_build {"archive": true}` then
   `defold_run {"build_first": false}`, and after edits `defold_stop` -> rebuild -> `defold_run`.
   `defold_run`'s own `build_first` and `defold_hot_reload`'s `build_first` build **without** archive.
   Hot reload does work (verified `tick v1` -> `tick v2` in one process) for an engine running loose
   files, e.g. a build without any archive in `build/default`; do not delete archive files to get there
   unless asked.
4. **Unattended runs**: pass `extra_engine_args: ["--config=display.fullscreen=0", "--config=sound.device=null"]`
   (`game.project` is fullscreen and the game plays audio). The game opens on the `DISPLAY` that
   `start.sh` had; to keep windows off your desktop start the server with `DISPLAY` pointing at an
   Xvfb screen.
5. **`defold_run` uses the stock 1.14.0 `dmengine`** (OpenGL adapter only), not the project's
   custom Vulkan-enabled engine. For graphics-backend, Vulkan or release-faithful behaviour use
   `./tools/defold run --backend vulkan|opengl`.
6. **Do not overlap with `./tools/defold build|smoke`.** Both write `build/default`; the wrapper
   serialises itself with `build/.defold.lock`, the MCP does not. A bare `defold_build` also
   omits the wrapper's `--settings build/version.settings` and `--binary-output`, and drops the custom
   engine at `build/x86_64-linux/` (ignored build output).
7. `./tools/validate`, `./tools/defold smoke|input-smoke`, probes and bundles remain authoritative.
   The MCP never changes what they check.

## Verified on 2026-10-13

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
  JDK behind `java` on `PATH`. bob 1.14.0 and the repo wrappers run on JDK 25; no JDK 21 is needed.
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
