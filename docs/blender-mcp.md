# Blender and the Blender MCP on this machine

Rewritten 2026-11-11 from measurements (the previous version still described a Flatpak Blender 5.2 and `mcp-for-blender@2.1.9`; neither exists
here any more) and updated the same evening after the owner approved the follow-up requests (MCP 2.2.7, pipeline patch, five track rebuilds).
Evidence and raw data: [docs/engineering/blender-5.3/](engineering/blender-5.3/) and `benchmarks/blender-5.3/`.

Production entry point: [3d-asset-pipeline.md](3d-asset-pipeline.md) and `.claude/skills/riff-racers-3d/SKILL.md`, above `blender-director` and selected
specialists. Reference art is visual truth; no Local 3D Forge / TripoSR base-mesh step. **The only Blender automation surface for modelling is
MCP for Blender** (`ahujasid/mcp-for-blender`, MIT): bpy code goes through `execute_blender_code` into the live session, `look` shows the result.

## What is installed

| Item | State (verified 2026-11-11) |
|---|---|
| Blender build | **one native official tarball: `~/.local/opt/blender-5.3.0-linux-x64`** (5.3.0 stable, released 2026-11-10). 5.2.2 and 5.2.4 were removed on 2026-11-11 at the owner's request (re-download: `download.blender.org/release/Blender5.2/`). No Flatpak Blender, no RPM. |
| Launchers (`~/.local/bin`) | `blender` and `blender-5.3`, both → 5.3.0 |
| Profiles | `~/.config/blender/5.3/` (add-on file, `userpref.blend` present since 2026-11-11 17:40, generated cache) and the kept `~/.config/blender/5.2/` (old profile, harmless; the live 5.3 session started on the 5.3 profile and the add-on auto-started) |
| Python in Blender | 3.13.13 |
| glTF exporter | 5.3.0: v5.3.43 (measured bit-identical to 5.2.2/5.2.4 for all re-exported assets) |
| MCP server | PyPI `mcp-for-blender` **2.2.7** (released 2026-11-04; wheel sha256 `2fd2ad6f9304f8217167c08dc61c18642bc08a9f43fb2c3988eee4851640472c`, unpacked and diffed, never executed before the pin), run by `uvx` on demand, speaks the add-on's JSON-over-TCP protocol **15** |
| MCP add-on | `blender_mcp.py` (bl_info "MCP for Blender" 1.8, protocol 15, sha256 `a7b3873aed8405bd2785292ab9b916a4392129f82a02a336b62ac14aa121828b` = the file bundled in the 2.2.7 wheel) as a **legacy add-on** in `~/.config/blender/5.3/scripts/addons/` (the 5.2 profile still holds the old protocol-13 file; it is not used) |
| Port | `127.0.0.1:9876`, loopback only (verify: `ss -ltnp | grep 9876`) |
| Tools (9) | `get_addon_status`, `get_scene_info`, `execute_blender_code`, `look`, `search_assets`, `import_asset`, `generate_3d`, `disable_telemetry`, `record_trajectory_feedback` |

## How the clients get it

```
claude-private  --mcp-config ~/.local/share/frontend-ai-stack/mcp/private-blender.json   (Claude Code)
codex-private   -c mcp_servers.blender={command=uvx, args=[mcp-for-blender@2.2.7], env=…}  (Codex)
omp-private     profile `private`: ~/.omp/profiles/private/agent/mcp.json                 (OMP)
                              \
                               uvx mcp-for-blender@2.2.7 --stdio--> TCP 127.0.0.1:9876 --> add-on in the live Blender
```

* Server environment (identical in all three): `BLENDER_HOST=127.0.0.1`, `BLENDER_PORT=9876`, `BLENDER_MCP_SAFE_MODE=1`, `DISABLE_TELEMETRY=true`.
* **The pin lives in the stack repository** `dev-setup/frontend-ai-optimized-stack` (`payload/bin/codex-private`, `setup-global-mcps.sh`, `scripts/migrate_*`);
  the three files above are generated from it. Do not hand-edit the generated copies: the stack setup asserts the exact pin and rewrites them.
  The 2.2.0 → 2.2.7 change was made as stack release **v3.15.1** (commit `dea04a3` in `dev-setup/frontend-ai-optimized-stack`, pushed to `origin/main` on 2026-11-12; the OMP configurator recognises `2.2.0` as a previous pin of this stack and upgrades it, every other user value is kept). It is applied to the three runtime files and
  verified through the real clients (`claude-private -p` and `codex-private exec` both report Blender 5.3.0, protocol 15, `up_to_date: true`). See
  [blender-mcp-upgrade](engineering/blender-5.3/blender-mcp-upgrade.md).
* Plain `claude` / `codex` / `omp` (without the `-private` wrappers) have **no** Blender server by design; the Working profiles never get it.
* The old project-local `.mcp.json` / `.codex/config.toml` / `.omp/mcp.json` files described earlier no longer exist.

## Start it (each Blender session)

1. Start Blender (any of the launchers). The add-on is enabled in the profile and **auto-starts its server** when Blender loads.
2. `ss -ltnp | grep 9876` shows the loopback listener. If another Blender already owns 9876, a second instance logs *"port 9876 is already in use;
   auto-start skipped"* and stays unreachable — only one Blender may own 9876.
3. In the client: `get_addon_status` (Blender version, `up_to_date: true`, protocol 15), then `get_scene_info`. (A client session that was started **before** the pin change keeps its
   old 2.2.0 server process until it is restarted; it then reports `expected_protocol_version: 13` and the call may need a second try while the add-on is still starting.) A Blender restart needs no client restart:
   the server reconnects on the next call (measured: a call while Blender is down returns *"Not connected to Blender"*; the first call after the restart succeeds).

Check in Preferences → Add-ons that **Interface: MCP for Blender** is enabled (it is, and it auto-starts). Do not click the add-on's *Update addon* button (it downloads
upstream `main` and replaces the pinned file). A first call right after the start can fail with *"Connection closed before receiving any data"* while the add-on is still initialising; repeat it.

## Safe mode (set on purpose)

Every script is AST-checked before it reaches the socket. Allowed: `bpy`, `bmesh`, `mathutils`, pure-Python stdlib (`math`, `json`, …), rendering, saving/opening
`.blend`, all import/export operators (GLB export works). Blocked: `os`/`sys`/`subprocess`/`socket`/`numpy` imports, `open`/`eval`/`exec`, `bpy.app.handlers`/`timers`,
drivers, `register_class` and **every `class` statement**, text datablocks, `wm.append`/`wm.link`, `bpy.ops.script|text|preferences|extensions|console`. If a legitimate script is
rejected, rewrite it with bpy/bmesh; do not turn safe mode off to get around it without asking the owner. Consequences (all measured): no numpy-based helpers from external skills,
no file writes from scripts (print JSON and paste it), helper functions must be resent in every call, no lambdas / functions as arguments / `__import__`.
The add-on's socket has no authentication and executes raw `execute_code` from any local process: keep it on loopback.

Also keep off: telemetry consent in Blender, the asset libraries/generators in the N-panel (the tools `search_assets`, `import_asset`, `generate_3d` are always listed but this project
registers legal assets with licence and source checksum; call them only on the owner's request, `generate_3d` can cost credits), and never run
`uvx mcp-for-blender setup` or `curl … | sh` (they write into every client's global config).

## Using it

Inspect before changing (`get_scene_info`, then targeted `execute_blender_code` queries for dimensions, bounding boxes, triangle counts, materials). Verify with measurements, not by eye alone:
`look` with `mode=angles` (auto-framed multi-view), `camera`, `viewport`, `shading` `wireframe`/`xray`/`material`/`rendered`; a smaller `max_size` keeps long sessions cheap. Save the `.blend` after milestones.
Look shader nodes up by type, never by name; read enum identifiers instead of hardcoding them. The native Blender shares the host `/tmp` with the server, so `look` needs no `TMPDIR` workaround.
**Camera direction of review renders is recorded, not assumed:** `.agents/skills/riff-racers-reference-to-3d/references/CAMERA_CAPTURE.md`.

Version: **5.3.0 is the only installed build.** Modelling, `look`, exports, the live MCP session and the established headless rebuild are qualified on it (docs/engineering/blender-5.3). The pipeline patch for 5.3
(`tools/blender/circuit_chunks.py`, commit `5796a91`, copy in `docs/engineering/blender-5.3/patches/`) is applied and **all five tracks were rebuilt with 5.3.0**: 110/110 chunk GLBs have a byte-identical BIN chunk
compared with the committed 5.2.0 LTS output (`benchmarks/blender-5.3/track-rebuild/`, `tools/blender_upgrade/verify_rebuild.py`).

## Version qualification probes (owner-authorised exception)

`AGENTS.md` keeps modelling in the live session. The 2026-11-11 sprint explicitly authorised **headless qualification probes** (open masters read-only, re-export with the
unchanged option set, render, compare); they live in `tools/blender_upgrade/`, use isolated `BLENDER_USER_CONFIG/SCRIPTS/EXTENSIONS` profiles, write only below `build/scratch/` and never
save a master. Isolated GUI+MCP test instances run on **port 9877** (`tools/blender_upgrade/launch_test_instance.sh`, `mcp_selftest.py`), never on 9876.

## Traps that cost time before

* **Two protocols on one port.** An old add-on and the Blender Lab MCP both used 9876 and did not understand each other. Only MCP for Blender may listen on 9876.
* **Server and add-on must match.** They are released together; `get_addon_status` reports `up_to_date`. Server ≥ add-on protocol works (2.2.0 server + 2.2.7 add-on: 21/21 checks), an older add-on only warns
  (2.2.7 server + 2.2.0 add-on: 21/21 checks, `up_to_date:false`).
* **Safe mode rejects every `class` statement**: author a module with plain functions and one state dict (`S = {}`), and repeat helper functions in every call.
  A `bmesh` loop layer named `Color` created with `bm.loops.layers.float_color.new('Color')` becomes the FLOAT_COLOR corner attribute the kit contract wants; build in glTF axes and write the vertex as `(x, -z, y)`.
* **`look` of a vertex-colour module:** `shading='material'` shows the colours, `'rendered'` is black in a fresh scene (no lights), `'solid'` is grey. Free orphan meshes (0 users) before an export, otherwise the primitive is named `ff-name.003`.
* **Re-exporting an existing GLB:** import it (`bpy.ops.import_scene.gltf`), `bpy.ops.geometry.color_attribute_convert(domain='CORNER', data_type='FLOAT_COLOR')` (the importer writes BYTE_COLOR), edit, replace the imported material by the session's `Surface`, export with the same options as a new module.
* **Hidden collections block export selection:** an object in a collection with `hide_viewport=True` cannot be selected; `use_selection=True` then writes an empty GLB (140 bytes) without an error. Unhide in the session or use a copy.
* **Image names:** the glTF image name follows the *file name* of an external image (`src_…`), and Defold derives the virtual resource path from it (`<file>.glb/images/<name>_<n>.<ext>`).
* **The glTF importer of 5.3 creates an `Attribute` node, not `Color Attribute`:** for `COLOR_0` the importer makes a `ShaderNodeAttribute` (`attribute_name='Color'`, `attribute_type='GEOMETRY'`) in 5.3 but a `ShaderNodeVertexColor` (`layer_name`) in 5.2. `tools/blender/circuit_chunks.py` used to find the node by type and set `layer_name`, so **`./tools/assets build` failed under 5.3** (`AttributeError … 'layer_name'`). The 5-line patch (`attribute_type='GEOMETRY'`, `attribute_name='Color'` for `ATTRIBUTE` nodes) is **applied** (`5796a91`); because it changes the module hash, the five build manifests were regenerated by the rebuild (commit `98f5a5d`). In your own scripts set `attribute_name` for `ATTRIBUTE` nodes and `layer_name` for `VERTEX_COLOR` nodes, or create the node yourself.
* **Existing generator scripts in `tools/blender/`** are history from before the live-session rule; do not add new ones. Only `./tools/assets build` rebuilds headless (and never models).

## Rollback

Before the 2026-11-11 changes everything relevant was copied to `~/.cache/blender-upgrade-sprint-20261111/backup/` (5.2 profile, stack MCP configs, wrapper scripts, the former `blender` symlink target).
Step-by-step recovery: [rollback](engineering/blender-5.3/rollback.md). History: Flatpak + 2.1.9 (2026-10-08) → native 5.2.2 + 2.2.0 via the stack launchers (2026-10-21/31) → side-by-side 5.2.4/5.3.0 (2026-11-11 afternoon) → 5.3.0 only + MCP 2.2.7 + patched pipeline (2026-11-11 evening).
