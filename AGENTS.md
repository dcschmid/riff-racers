# Project instructions

Read `docs/qwen-rules.md` and the relevant architecture section before changing systems.
Defold 1.14.2, Lua, custom arcade handling, built-in Bullet 3D. No additional game engine.
Never modify `assets/source`. Register legal assets and preserve license/source checksums.
Edit track JSON; rebuild assets before claiming geometry/collision consistency.
The game is called **Riffcharged Racing** in public (short: Riffcharged; before 0.3.0: Riff Racers). Internal names keep `riff_racers`:
save folder, bundle identifier, automation, skills, repository. Read `docs/rebranding-riffcharged.md` before renaming anything.
Preserve working APIs. Extend existing modules instead of duplicating systems.
Run `./tools/validate` and `./tools/defold build` after code/content changes.
Run `./tools/defold smoke` after rendering/physics/gameplay changes.
Run `./tools/defold input-smoke` after input/controller changes.
Blender work: read `docs/blender-mcp.md` first. The only Blender surface is MCP for Blender (`ahujasid/mcp-for-blender` 2.2.7, MCP server `blender`, add-on in the native Blender 5.3.0 install); bpy code goes through `execute_blender_code` into the live session, never into script files or headless probes.
Defold MCP (server `defold`, `127.0.0.1:9810`, setup and caveats in `docs/defold-mcp.md`; start it with
`tools/defold-mcp/start.sh`): for Defold API/engine behavior, project settings, collection/game object/script/GUI/atlas
structure, dependencies, builds and structured build errors, runtime logs, running-engine state, hot reload and profiler,
check the MCP and the real project instead of model memory (`defold_api_search`/`defold_api_doc` give the 1.14.2 reference).
Ordinary file edits stay ordinary edits. Always pass `version: "1.14.2"` (the tool default is `stable`). Iterate with
`defold_build` then `defold_run {build_first:false, extra_engine_args:["--config=display.fullscreen=0","--config=sound.device=null"]}`;
after edits stop, rebuild, rerun (hot reload needs a free service port, `docs/defold-mcp.md`). Builds are loose files since 1.14.2; only a bundle has an archive, and an old `game.dmanifest` in `build/default` breaks the game (`./tools/defold build` removes it, the MCP does not).
`defold_clean` (deletes `build/`) and `defold_bundle` are disabled; ask before `game.project` or dependency changes.
`./tools/validate` and `./tools/defold` stay authoritative; never run them concurrently with an MCP build.
See `docs/handoff.md` for safe Qwen tasks and tasks requiring stronger-model judgment.
Developer tools (Sprint 6, `docs/engineering/sprint-6/`): `./tools/dev` runs Lua DAP tests, native MP4 recording (HTTP), bug report packages, capture scenarios, perf groups and release checks
against a DEBUG engine inside a private network namespace (the engine service listens on every interface). An attached DAP client slows the race scene ~28x: attach, read, detach.
In-game tools exist only with `--config=racing.devtools=1` (End = record, Delete = marker); `game.project` is untouched.
Recall TinyContext before rediscovering prior project decisions. Prefer srcwalk for
structural navigation. Codex is the explicit stronger worker/planner; Claude review
is optional. Do not delegate automatically.
Plans intended for YOLO execution begin with `[EXECUTION CONTRACT]` and contain a
concrete goal, constraints, ordered files/steps and validation. Execute authorized
implementation work after planning; do not stop at a plan.

Art authority: `docs/art-style.md` — Premium Stylized Low-Poly Anime Racing.
3D production: `docs/3d-asset-pipeline.md`; load `.claude/skills/riff-racers-3d/SKILL.md`
before `blender-director` and task-specific installed Blender skills. Model directly
in live Blender through the existing Blender MCP from supplied reference artwork.
Reference art is the visual source of truth: Front/Side/Back primarily define
geometry/proportions; 3/4/Hero validate visual identity/style. Compare and correct
iteratively. Do not use Local 3D Forge or TripoSR unless explicitly requested again.
Project/pipeline/reference/Defold rules override external skill defaults. Preserve
MCP configurations; no automatic driver/kart/track reworks or roster rebuilds.
Low-poly is a visual style, never a polygon quota. Geometry guidance is advisory;
no automatic LOD0 decimation, source-saving validators or implicit roster rebuild.
Preserve masters, create separate requested LODs, and optimize after visual review
and scene profiling. Mika Blaze, Riff Runner and Metal samples establish the bar.
