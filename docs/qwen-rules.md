# Qwen / YOLO-auto development rules

**DO NOT CREATE A NEW SYSTEM IF AN EXISTING SYSTEM CAN BE EXTENDED CLEANLY.**

1. Never modify `assets/source`.
2. Never add assets with unknown licenses; register provenance and hashes first.
3. Never replace a working core system without a clear reason and migration plan.
4. Prefer extending existing systems.
5. Do not duplicate systems.
6. Keep gameplay code in Lua.
7. Keep vehicle physics arcade-oriented and gameplay-owned.
8. Do not implement realistic wheel, tyre, suspension, gearbox or drivetrain physics.
9. Do not hard-code genre behavior in core modules.
10. Prefer configuration files for world differences; register content in the catalog.
11. Do not use placeholder cubes as finished world content.
12. Keep modules small, explicit and readable; split by responsibility before 200 lines.
13. Preserve public APIs unless intentionally migrating all callers and tests.
14. Add content validation when adding content; preserve negative validation cases.
15. Run `./tools/validate` and `./tools/defold build` after modifications.
16. Document non-obvious architectural changes.
17. For gameplay/render/physics changes, run `./tools/defold smoke`; inspect screenshots.
18. Edit `track.json`, not generated track Lua/collision collections. Rebuild full
    assets after geometry changes. Use `./tools/assets data` only for data-only changes.
19. Use `kart/tuning.lua` for handling. Preserve checkpoint order, directional crossing,
    finite gate width, recovery without credit and immutable finish results.
20. Keep event payloads explicit; scope listeners to one session. Remix requests activate the configured paid timed ability through a session listener.
    Preserve phase/pause/finish/resource guards; do not add track mutation implicitly.
21. Read the relevant module, its callers and docs before editing. Avoid repository-wide
    rewrites or dependencies to solve a small change.
22. Do not claim a graphical/hardware test passed if it was only a pure Lua test.
23. Defold is pinned to 1.14.1. Consult current official docs before an intentional upgrade;
    typed sys config getters, graphics color-buffer constants and vertex color semantics
    have already caused compatibility failures. Do not reintroduce legacy APIs.
24. Preserve source/processed/licensing separation and the GLB `Surface`/`color` contract.
25. Escalate novel rendering, engine physics changes and nontrivial race invariants to
    Codex/Claude. Ordinary data, docs, bounded UI and established API additions are safe.

26. Special routes never grant checkpoint credit. Keep their entry/exit between the
    same mandatory gates, ordered on-deck traversal, timeout and once-per-lap reward.
    Run `./tools/defold polish-smoke` after route, Groove or Remix changes.
27. See `docs/worlds/iron-chorus.md` for the route schema, reward table and extension
    examples. Camera, AI, Groove, Remix and concert energy values live in world config.
28. Preserve archive refresh in `tools/defold`; inspect actual engine screenshots.
    A successful loose-resource build can otherwise leave an old bundle running.

Art authority: `docs/art-style.md` — Premium Stylized Low-Poly Anime Racing.
3D production follows [3d-asset-pipeline.md](3d-asset-pipeline.md), coordinated by
`.claude/skills/riff-racers-3d/SKILL.md` above the external Blender Director/skills.
Supplied reference art is visual truth; Front/Side/Back guide geometry/proportions,
3/4/Hero validate identity/style. Model and compare iteratively in live Blender MCP.
Local 3D Forge / TripoSR are deprecated unless explicitly requested again. External
skill defaults never replace project/reference/Defold rules or MCP configuration.
Low-poly is a visual style, never a polygon quota. Geometry guidance is advisory;
no automatic LOD0 decimation, source-saving validators or implicit roster rebuild.
Preserve masters, create separate requested LODs, and optimize after visual review
and scene profiling. Mika Blaze, Riff Runner and Metal samples establish the bar.
