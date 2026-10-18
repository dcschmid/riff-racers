# Current repository surface

Start with [architecture.md](architecture.md), [art-style.md](art-style.md),
[3d-asset-pipeline.md](3d-asset-pipeline.md) and
[3d-asset-standard.md](3d-asset-standard.md). They own runtime architecture, visual
direction, reference-based production and asset delivery. Dated visual-pass reports preserve measurements and
decisions; their integration claims and old geometry quotas are historical.

## Game and content

- `game.project` boots `game/app/app.collection`: title/menu, settings, track
  selection, garage, race loading and results. `game/ui` contains the native GUI
  and its model-based stage showcase; its atlases, fonts and textures are runtime assets.
- `game/core` owns arcade handling, Bullet queries, AI/difficulty, race rules,
  scoring, rewards, profile migration/storage, input/controllers, local co-op,
  audio and the launcher readiness bridge. Keep all save recovery paths.
- `game/content/tracks.json` registers Iron Chorus, Razorline Riot, Cathedral of
  Ash, Machine Reign and Frostfire Run. `track_paths.py` resolves their JSON,
  generated Lua, collections, chunk models and GLBs. Edit track JSON/layout
  sources and rebuild geometry/collision together.
- `game/content/racers.json` and `assets/presentation.json` register the twelve
  official drivers ([roster.md](roster.md); identities, with figures as `driver_assets`), five kart bodies, shared wheel
  and ambient assets. Difficulty
  supports grids up to twelve racers. Mika/Pulsefire sources, clips, references
  and candidate resources remain development work; their presence does not mean
  they are registered in the shipping roster.
- `game/render` contains the current palette, sky, post and candidate skinned
  materials/shaders. Keep active rendering and opt-in engine verification paths.
  Network code currently serves distribution/updates; gameplay co-op is local.

## Editable assets and pipeline

- `assets/source` is immutable licensed input. `assets/licenses` owns provenance
  and source checksums; never remove a source because it is absent from runtime.
- `assets/blender` holds editable masters and useful reference scenes.
  `assets/blender/references` retains the user-provided Mika/Pulsefire concepts
  and their hashes. Numbered Blender backups are disposable.
- `assets/processed` contains current runtime exports, circuit chunks, skybox
  faces, track thumbnails and generation fingerprints. The older aggregate
  circuit remains a fixture for the existing unchunked generator contract; the
  actual five-track game uses registry chunks. The old aggregate Blender scene
  remains a useful reference scene.
- `assets/audio/source` retains music masters and CC0 SFX inputs;
  `assets/audio/processed` holds runtime OGG/WAV derivatives. JSON audio metadata,
  cue assignments, source/processed hashes and loudness/duration records remain
  part of the pipeline. Mureka WAV masters are intentionally kept locally and ignored.
- `tools/assets`, `tools/asset_import`, `tools/blender`, `tools/audio` and
  `tools/audio_pipeline` are the current generation/import lanes. Older guarded
  reconstruction recipes remain useful for the approved sources they authored;
  they are not the art standard. The existing asset helper supports delivery below
  the project coordinator. `blender-run.sh` remains an implementation detail of the
  established `./tools/assets build` rebuild lane, not an ad hoc modeling or QA surface.

For new Blender work or read-only asset review, load
[`riff-racers-3d`](../.claude/skills/riff-racers-3d/SKILL.md), then use
`blender-director` and the selected specialists through the existing live Blender
MCP. Run `bpy` only through `execute_blender_code`; use `look` for reference
comparisons. Keep masters/runtime untouched during review and write any requested
scratch exports, reports or images under
`build/evidence/art-quality/<category>/<asset>/`. Standalone headless validation
recipes are historical; do not invoke them for new asset work.

No active test/exporter enforces the retired driver 10k, kart 8k or wheel 1.2k
triangle caps. Geometry counts are advisory. Mesh/material/rig/transform checks,
engine capacities and explicit separate LOD preservation remain valid.

## Build, verification and distribution

`tools/defold` and `tools/defold_build.py` use pinned Defold 1.14.0. `tools/validate`
runs content/license/source checks, Lua suites and Python discovery. Native runtime
probes under `tools/validation` exercise the game through the same wrapper.
`tools/render_audit/{capture,benchmark,skybox,skyboxes}.py` remain current visual,
performance and sky-image tools. `tools/editor_http.py` remains the editor adapter.
`tools/defold-mcp` manages the machine-local Defold MCP server shared by Claude Code and
Codex; see [defold-mcp.md](defold-mcp.md).

`launcher` contains Rust/Slint source, the locked dependency graph, signed-manifest
verification, archive checks, install recovery/rollback and updater tests.
`scripts` and `tools/release` own Linux/Windows/HTML5 packages, launchers,
manifest/signature generation and explicit publication. See [launcher.md](launcher.md),
[update-testing.md](update-testing.md), [releases.md](releases.md) and
[ci-release.md](ci-release.md). Remote CI is a documented future integration;
there is no active checked-in CI workflow to delete.

Canonical local checks:

```sh
./tools/validate
./tools/defold build
./tools/defold smoke --backend opengl --probe-timeout 600
./tools/defold input-smoke --backend opengl
./tools/defold menu-smoke --backend opengl
./tools/defold coop-smoke --backend opengl
cargo test --locked --manifest-path launcher/Cargo.toml
cargo test --locked --manifest-path launcher/Cargo.toml --no-default-features
./scripts/test-updater-local.sh --fixtures
```

Generated `build`, `dist`, `.internal`, caches, Rust targets and Python bytecode
are ignored; they can be removed after verification. Source-directory review PNGs
and reports are obsolete and ignored to prevent their return. Keep saved profiles
and migration/recovery backups even when they sit inside a QA cache home. Local
MCP/Codex/credential settings stay on disk and are ignored, never included in a bundle.
