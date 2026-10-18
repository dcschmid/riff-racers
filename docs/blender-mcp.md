# Blender MCP on this machine: MCP for Blender + Flatpak Blender

Production entry point: [3d-asset-pipeline.md](3d-asset-pipeline.md) and
`.claude/skills/riff-racers-3d/SKILL.md`, above `blender-director` and selected
specialists. The external collection complements this existing MCP; its old
tool names/setup examples do not replace this configuration. Use `look` for
external screenshot examples and `execute_blender_code` for direct modeling.
Reference art is visual truth; no Local 3D Forge / TripoSR base-mesh step.

Read this before touching Blender in a new session. Decision of 2026-10-08 (owner, supersedes the earlier decision of the same day for
`blender-ai-mcp`): **MCP for Blender** (`ahujasid/mcp-for-blender`, MIT, formerly `blender-mcp`) is the one Blender automation surface for Claude
Code, Codex and OMP. Reason: it is the most actively maintained Blender MCP (release 2.1.9 on 2026-10-06, pushed the same day, ~30k stars, a
matched server + add-on pair from one repository). It replaces `blender-ai-mcp` (deleted), the Blender Lab MCP and the old Ahuja 1.x add-on. Work happens in the
live Blender session; bpy code goes through the `execute_blender_code` tool, never into script files, `/tmp` helpers or `--python-expr` probes.

## How it is wired

```
Claude Code / Codex / OMP --stdio--> uvx mcp-for-blender@2.1.9 --TCP localhost:9876--> add-on "MCP for Blender" in Flatpak Blender 5.2
```

- **Blender** is the Flatpak `org.blender.Blender` 5.2 LTS, profile `~/.var/app/org.blender.Blender/config/blender/5.2/`. It shares the host
  network, so the add-on's port is a host port. Upstream says Blender 3.0+; 5.2 is not named upstream, but the legacy add-on route (an older
  add-on from the same project) has worked in this Flatpak 5.2 since 2026-10-03.
- **Server** PyPI package `mcp-for-blender`, **pinned to 2.1.9** (released 2026-10-06), started on demand by each client through
  `uvx --python 3.12 mcp-for-blender@2.1.9`. There is nothing to launch or keep running. The machine has a conda base Python 3.13 on `PATH`, so the
  config pins `--python 3.12` plus `UV_PYTHON_PREFERENCE=only-managed` (uv's own Python 3.12, as upstream recommends for conda machines). Start time
  about 1 s with a warm uv cache; the first run downloads about 30 packages.
- **Add-on** `blender_mcp.py` (bl_info "MCP for Blender" 1.8, `ADDON_PROTOCOL_VERSION` 13), bundled in the 2.1.9 wheel, sha256
  `eb0facf69781a30e69792532087d8d41c6a14fcd323353250abe7988ee297fa5`, installed as a legacy add-on in `.../5.2/scripts/addons/blender_mcp.py`. It
  serves a JSON-over-TCP socket on port **9876** and binds `localhost` (upstream default; it has no authentication, see below).
- **Nine tools:** `get_addon_status`, `get_scene_info`, `execute_blender_code`, `look`, `search_assets`, `import_asset`, `generate_3d`,
  `disable_telemetry`, `record_trajectory_feedback`. The 1.x tools (`get_object_info`, `get_viewport_screenshot`, `set_texture`, the per-library
  `get_polyhaven_*`/`get_sketchfab_*` tools) are gone; the model writes bpy through `execute_blender_code` and sees the result with `look`.
  The craft guides in the package (animation, rigging, retopology, ...) are switched off in 2.1.9 and not exposed.

## Switches that are set on purpose

All three client configs carry the same environment:

| Variable | Value | Why |
|---|---|---|
| `DISABLE_TELEMETRY` | `true` | Upstream sends a minimal anonymous usage record by default (install id, tool name, duration). This project is private; keep it off. |
| `BLENDER_MCP_SAFE_MODE` | `1` | Every script is AST-checked before it crosses the socket. Allowed: bpy/bmesh/mathutils and pure stdlib, rendering, saving/opening `.blend`, all import/export operators (so GLB export works). Blocked: `os`/`sys`/`subprocess`/`socket`/`numpy` imports, `open`/`eval`/`exec`, `bpy.app.handlers`/`timers`, drivers, `register_class`, text datablocks, `wm.append`/`wm.link`, `bpy.ops.script|text|preferences|extensions|console`. If a legitimate script is rejected, rewrite it with bpy/bmesh; do not turn safe mode off to get around it without asking the owner. |
| `UV_PYTHON_PREFERENCE` | `only-managed` | Keeps uv off conda/system Python. |
| `BLENDERMCP_ADDONS_DIR` | the Flatpak 5.2 `scripts/addons` path | Makes the server's startup check (`Blender addon on disk is current (protocol 13)`) look at the Flatpak copy; by default it only scans `~/.config/blender/*` and would report on the unrelated 4.0 copy. |
| `TMPDIR` | `/home/daniel/.cache/mcp-for-blender/tmp` | **Required for `look`.** The server picks `<tmpdir>/blender_look_<pid>.png`, Blender writes it, the server reads it back. With the default `/tmp` the Flatpak add-on writes into the sandbox's private `/tmp` and the call fails with `Couldn't capture the view: [Errno 2] No such file or directory: '/tmp/blender_look_...png'`. The folder must exist (`mkdir -p`); the Flatpak has `filesystems=host`, so both sides see it. |

Safe mode guards what the model can be talked into through the MCP path only. The add-on's socket accepts a raw `execute_code` from any local
process and has no authentication, so it must stay on loopback. It does (`localhost`); confirm after every add-on change:

```bash
ss -ltnp | grep 9876     # expect 127.0.0.1:9876 (or [::1]:9876) owned by blender; never 0.0.0.0 or *
```

Also keep these off or untouched:

- **Telemetry consent** in Blender (Preferences → Add-ons → MCP for Blender) stays unticked. If a client shows the one-time data-collection
  question, answer decline (the answer is remembered in `~/.config/blender-mcp/consent_prompt.json`).
- **Libraries and generators** in the N-panel (Poly Haven, Sketchfab, Poly Pizza, Hyper3D, Hunyuan3D, Tripo) stay unticked. The tools
  `search_assets`, `import_asset` and `generate_3d` are always listed, but this project registers legal assets with license and source checksum
  (`AGENTS.md`), so call them only when the owner asks for an external asset, and then record it like any other third-party asset. `generate_3d` can
  cost credits.
- **"Update addon" button** in the add-on panel downloads the add-on from upstream `main` and would replace the pinned copy. Do not click it. The
  add-on also checks that URL once when Blender starts; to stop the check run
  `flatpak override --user --env=BLENDERMCP_NO_UPDATE_CHECK=1 org.blender.Blender` (not applied here, it is a per-user Blender change).
- Never run `uvx mcp-for-blender setup` or the `curl ... | sh` installer: they write into the global config of every client they find (Claude
  Desktop/Code, Codex, Cursor, VS Code, ...) and would make the Blender server global. The upstream Codex plugin is global too; do not install it.

## Start it (each Blender session)

1. In Blender 5.2: Preferences → Add-ons → search "MCP for Blender" → enable **Interface: MCP for Blender** (once; Blender remembers it).
   Restart Blender once after the switch: the running session may still have the deleted **Blender AI MCP** add-on loaded (port 8765) until then.
2. The add-on starts its server when Blender loads (**Auto-Start Server** is on by default). Otherwise N panel → **MCP for Blender** → **Start MCP Server**.
3. `ss -ltnp | grep 9876` shows the loopback listener (above).
4. In the client the server `blender` starts on demand. First calls: `get_addon_status`, then `get_scene_info`. The server connects on the first
   tool call and reconnects after a dead socket, so a Blender restart needs no client restart; if the first call afterwards fails, repeat it once.

## Using it

Inspect before changing (`get_scene_info`, then targeted `execute_blender_code` queries for dimensions, bounding boxes, triangle counts,
materials). Verify with measurements, not by eye alone: `look` with `angles` (auto-framed multi-view sheet), `camera`, `viewport`, `wireframe` or
`xray`, and `rendered` when materials matter. A smaller `max_size` keeps long sessions cheap. Save the `.blend` after meaningful milestones. Look
shader nodes up by type, never by name; read enum identifiers instead of hardcoding them (the server's own instructions). Flatpak Blender cannot read
or write the host's `/tmp` (its own `/tmp` is private); put renders, reference images, exports and any file you hand to `look` under `build/scratch/`
or another path below the home folder. The server's own capture files use `TMPDIR` (table above).
The project coordinator is `riff-racers-3d`; `riff-racers-blender-asset` remains
its subordinate delivery helper. User-level Blender skills and the external
collection follow this project's reference, MCP and Defold rules.

## Client configuration

All three files are git-ignored and machine-local (`/home/daniel/.local/bin/uvx` is spelled out because GUI-launched clients do not inherit
`PATH`). The server key is `blender`, so Claude Code lists the tools as `mcp__blender__*`. Changing the pin means editing all three files.

Claude Code: `.mcp.json` in the repo root; `.claude/settings.local.json` lists `"enabledMcpjsonServers": ["blender"]`. `claude mcp get blender`
reports `Connected`. A new Claude Code session is needed to pick up a change.

```json
{ "mcpServers": { "blender": { "type": "stdio", "command": "/home/daniel/.local/bin/uvx",
  "args": ["--python", "3.12", "mcp-for-blender@2.1.9"],
  "env": { "DISABLE_TELEMETRY": "true", "BLENDER_MCP_SAFE_MODE": "1", "UV_PYTHON_PREFERENCE": "only-managed",
           "BLENDERMCP_ADDONS_DIR": "/home/daniel/.var/app/org.blender.Blender/config/blender/5.2/scripts/addons",
           "TMPDIR": "/home/daniel/.cache/mcp-for-blender/tmp" } } } }
```

Codex: `.codex/config.toml` in this repo (the repo is `trusted` in `~/.codex/config.toml`). Project-local on purpose: a global entry would start a
Blender server in every Codex session of every project. `codex mcp list` in the repo shows `blender` as enabled.

```toml
[mcp_servers.blender]
command = "/home/daniel/.local/bin/uvx"
args = ["--python", "3.12", "mcp-for-blender@2.1.9"]
startup_timeout_sec = 120
tool_timeout_sec = 120

[mcp_servers.blender.env]
DISABLE_TELEMETRY = "true"
BLENDER_MCP_SAFE_MODE = "1"
BLENDERMCP_ADDONS_DIR = "/home/daniel/.var/app/org.blender.Blender/config/blender/5.2/scripts/addons"
TMPDIR = "/home/daniel/.cache/mcp-for-blender/tmp"
UV_PYTHON_PREFERENCE = "only-managed"
```

OMP: `.omp/mcp.json` (OMP-native project file, same server, `timeout` 120000). **Start OMP through `omp-private`** (profile `private`). The default
profile (`omp`) has `mcp.enableProjectConfig: false` and its doctors expect exactly `tinycontext` + `tinysearch`, so it never loads project MCP on
purpose; the `private` profile has project config on, and the `working` profile denylists `blender`. Leave `~/.omp/agent/mcp.json` alone.

```json
{ "mcpServers": { "blender": { "type": "stdio", "command": "/home/daniel/.local/bin/uvx",
  "args": ["--python", "3.12", "mcp-for-blender@2.1.9"],
  "env": { "DISABLE_TELEMETRY": "true", "BLENDER_MCP_SAFE_MODE": "1", "UV_PYTHON_PREFERENCE": "only-managed",
           "BLENDERMCP_ADDONS_DIR": "/home/daniel/.var/app/org.blender.Blender/config/blender/5.2/scripts/addons",
           "TMPDIR": "/home/daniel/.cache/mcp-for-blender/tmp" },
  "timeout": 120000 } } }
```

To upgrade: read the upstream changes for the new version, bump `@2.1.9` in the three files, run
`UV_PYTHON_PREFERENCE=only-managed uvx --python 3.12 mcp-for-blender@<new> install-addon --addons-dir ~/.var/app/org.blender.Blender/config/blender/5.2/scripts/addons`,
re-check `ss -ltnp | grep 9876`, restart Blender and the clients, and update this file. **Always pass `--addons-dir`** when you run it from a
shell (the env var above only exists inside the client-started server): without it `install-addon` updates the first existing install it finds,
and that is the unrelated Blender 4.0 copy in `~/.config/blender/4.0/scripts/addons/`. Do not use `uvx mcp-for-blender@latest update` for the
same reason (it rewrites every installed copy).

## Checked on 2026-10-08, and what is not

- **Server:** a stdio handshake against the pinned command returns 9 tools in about 1 s, logs `Telemetry disabled via environment variable`, and
  starts without Blender running (it only warns that the add-on is not reachable).
- **Claude Code:** `claude mcp get blender` → `Connected`, scope "Project config (shared via .mcp.json)".
- **Codex:** `codex mcp list` in the repo shows `blender` enabled with the pinned args and masked env; `blender-ai-mcp` is gone.
- **OMP:** an RPC session under `--profile private` in this repo has a `### blender` block ("MCP for Blender drives the user's live Blender...")
  in its system prompt, i.e. the server is discovered and connected. Under the default profile it is not loaded (see above).
- **Add-on file:** installed into the Flatpak 5.2 profile only; sha256 matches the wheel's bundled copy; the Blender 4.0 copy was not touched.
- **Live, from Claude Code, after a Blender restart (default scene: cube, camera, light):** the add-on listens on `127.0.0.1:9876` only (nothing on
  8765); `get_addon_status` → `up_to_date: true`, protocol 13, add-on 1.8, Blender 5.2.0 LTS, libraries and generators off, `telemetry_consent: false`;
  `get_scene_info` and a read-only `execute_blender_code` work; a script with `import os` is rejected by safe mode with a clear message; a GLB export
  (`bpy.ops.export_scene.gltf`) of the default scene through safe mode wrote a valid GLB (magic `glTF`, v2, 1 mesh, no textures) that the host could
  read, and left the scene unchanged. `look` with `angles` first failed on `/tmp` (see `TMPDIR` above), then returned an image once `TMPDIR` pointed
  to a host path, tested through a second server process. The Claude Code session that made the live calls still ran the server without `TMPDIR`;
  reconnect it (`/mcp`) or start a new session before relying on `look`.
- **Not checked:** `look` through the final client configs, a real modelling script with materials, a live tool call from inside Codex or OMP, and
  an export of a real project asset.

## Traps that cost time before

- **Two protocols on one port.** The Ahuja add-on and the Blender Lab MCP both used 9876 and did not understand each other
  (`mika-blaze-golden-sample.md`, tooling note). The Blender Lab extension `mcp` 1.0.0 was deleted on 2026-10-08, so nothing competes for the port
  any more. Do not reinstall it: if both ran, a tool call would hit the wrong protocol and time out. MCP for Blender is the only thing that may
  listen on 9876.
- **`look` fails with `No such file or directory: '/tmp/blender_look_...png'`.** The client's server process runs without `TMPDIR`, so it and the
  Flatpak add-on use different `/tmp` folders. Fix: `TMPDIR` in the client config (table above), then reconnect the server.
- **Removed Lab extension still listed.** Blender keeps the preference entry `bl_ext.user_default.mcp` after its files were deleted; it shows up
  in `bpy.context.preferences.addons` and as a missing add-on. It is harmless; remove the entry in Preferences if it bothers you.
- **Server and add-on must match.** They are released together; the server logs `Blender addon on disk is current (protocol 13)` or tells you how to
  update. A mismatch (for example an old `blender_mcp.py`) shows up as odd tool errors, not as a clean failure.
- **Old add-on copies:** `scripts/addons/` now holds only the current `blender_mcp.py` (plus Blender's `__pycache__`). The old
  `blender_mcp.py.ahuja-disabled` / `.bak` files and the retired `blender_ai_mcp/` add-on were deleted on 2026-10-08. If Blender's add-on list still
  shows "Blender AI MCP" or the Lab "MCP" extension as missing after the next start, remove that entry. The unrelated host copy in
  `~/.config/blender/4.0/scripts/addons/` is not touched by this setup.
- **Flatpak sandbox paths:** `/tmp` is private to the sandbox, and relative script paths resolve from Blender's own directory
  (`golden-sample-pipeline.md`). The project's headless **rebuild** pipeline
  (`BLENDER=$PWD/.agents/skills/riff-racers-blender-asset/scripts/blender-run.sh ./tools/assets build --track <id>`) is the only allowed headless
  Blender run and it never models.
- **Existing generator scripts in `tools/blender/`** are history from before the live-session rule; do not add new ones.

- **Safe mode rejects every `class` statement** ("class definitions are the registration path for persistent bpy types"): author a module with plain functions and one state dict (`S = {}`), and repeat the helper functions in every call, because nothing survives between calls. A `bmesh` with a `float_color` loop layer named `Color` (created with `bm.loops.layers.float_color.new('Color')`) becomes the FLOAT_COLOR corner attribute the kit contract wants; build in glTF axes (x right, y up, z front) and write the vertex as `(x, -z, y)`.
- **`look` of a vertex-colour module**: `shading='material'` shows the colours, `'rendered'` is black in a fresh scene (no lights), `'solid'` is grey. Free the orphan meshes (`bpy.data.meshes` with 0 users) before an export, otherwise the primitive is named `ff-name.003` (the node name is right, the mesh name is cosmetic).
- **Re-exporting an existing GLB** (a recolour or an inset of an existing module): import it (`bpy.ops.import_scene.gltf`), `bpy.ops.geometry.color_attribute_convert(domain='CORNER', data_type='FLOAT_COLOR')` (the importer writes BYTE_COLOR), edit the loops, then replace the imported material by the session's `Surface` (the importer names it `Surface.001` and the contract is exactly one material called `Surface`) and export with the same options as a new module.

## Rollback

Copies of every file changed for this switch are in `~/.cache/mcp-for-blender/backup-20261008-193338/` (`mcp.json`, `codex-project-config.toml`,
`settings.local.json`, the previous `blender-mcp.md`, `AGENTS.md`, skill files and `mm-stack-audit`); the backup of the Blender Lab era configs is
next to it in `backup-20261008-183013/`.

`blender-ai-mcp` was **deleted** on 2026-10-08 on the owner's instruction: the container, the Docker image `ghcr.io/patrykiti/blender-ai-mcp:v3.3.0`
(13.8 GB), the `blender_ai_mcp/` add-on in the Flatpak profile and `~/.cache/blender-ai-mcp/`. Its setup (add-on on 8765 with a loopback patch,
Docker server, exchange folder) is described in git commit `ecdc9f8`. Restoring it means `docker pull` of that tag, reinstalling the add-on from
release `v3.3.0` and re-applying the loopback patch; there is no reason to, MCP for Blender is the only supported Blender MCP here. Before
`blender-ai-mcp` the setup was the Blender Lab MCP v1.0.0 on `localhost:9876` (`uvx --with 'mcp<2' --from
git+https://projects.blender.org/lab/blender_mcp.git@v1.0.0#subdirectory=mcp blender-mcp`).
