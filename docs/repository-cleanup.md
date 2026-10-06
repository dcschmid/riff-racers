# Repository cleanup — 2026-10-06

[Repository guide](repository-guide.md) maps the current game and development
surface. [Art style](art-style.md), [3D asset standard](3d-asset-standard.md) and
[architecture](architecture.md) remain the canonical specifications.

The audit inventoried tracked and local files, inspected the initial dirty working
tree, searched resource/tool/documentation references and hashed image/model/audio
candidates. No byte-identical asset duplicates justified blind deduplication.
Existing art-migration work and candidate sources were preserved.

## Removed

- **Build/package/cache output:** all old and verification-generated `build`, `dist`,
  `.internal` and `launcher/target` output, including Linux/Windows/HTML5 bundles,
  packaged launchers, archives, release/updater staging, local snapshot backups,
  renders, logs and downloaded/build caches. Cache cleanup preserved saved profiles.
  The initial inventory contained 56,134 disposable generated files totalling
  approximately 9.2 GiB. Python bytecode/cache directories were also removed.
- **Generated previews:** 407 PNGs and 103 JSON reports from driver, kart and Metal
  kit reviews. Current read-only review produces scratch evidence under
  `build/evidence/art-quality`, preserving masters and runtime exports.
- **3D leftovers:** 76 numbered Blender backups; 14 GLBs from an unregistered
  alternate Iron Chorus layout and their 14 unused model descriptors. The registered
  five-track chunk set and layout authoring modules remain intact.
- **Dead tooling:** `tools/render_audit/prototype.py` and `restore_style.py`,
  `tools/blender/mcp_bridge.py`, `tools/asset_import/world1_data.py`, and
  `tools/blender/{refine_mika,measure_mika,measure_golden_sample}.py`. These were
  retired comparison/restoration tools, a legacy socket adapter, an unused foundation
  seeder and superseded contour/snapshot tools. Their active replacements remain.
- **Obsolete tests:** four tests covering only the removed style-restoration tool.
  Current mesh, material, skeleton, animation, transform and LOD preservation tests
  remain enabled.
- **Experiments/documentation:** three legacy comparison shaders and their experiment
  README; the completed single-track implementation plan and duplicate Golden Sample
  plan. Historical rendering/art measurements and useful architecture decisions remain.

These source-tree removals total 628 files and approximately 326 MiB. Of those,
520 were tracked; the rest were local/generated leftovers.

## Kept intentionally

- All 87 authoritative/reference Blender scenes, current runtime models/textures,
  animations, Metal tracks, fonts, GUI resources, drivers, karts and ambient assets.
- Mika/Pulsefire candidate sources, animation clips and concept references. They are
  development assets; the shipping registry still contains the original five pairs.
- Immutable licensed sources, source checksums, soundtrack WAV masters, runtime OGGs,
  SFX and audio duration/loudness/cue metadata.
- The aggregate legacy circuit fixture and its Blender reference scene: the generator
  still supports unchunked tracks and existing tests verify that contract.
- Guarded asset reconstruction recipes, explicit separate-LOD tools, dynamic World 1
  imports and security rules. Filename-only searches miss some of these callers.
- Launcher Rust/Slint source, signed-manifest schema/verification, archive defenses,
  recovery/rollback, Stable/Beta and offline-play paths, updater fixtures and
  Linux/Windows release infrastructure.
- Existing saved profiles and their recovery/migration backups, including thirteen
  files inside old QA cache homes. Local tool/credential configuration stays ignored.

## Updated

- README and the repository guide now describe the five-track game, local co-op,
  garage/progression, launcher and current art authority.
- Historical docs no longer instruct developers to invoke retired tools or use old
  source-directory preview output. Large temporary search dumps were removed from
  the earlier pipeline audit while its findings were retained.
- `.gitignore` covers obsolete source-directory reviews, additional Blender backups,
  root diagnostics, Rust targets and local configuration. `.defignore` excludes
  generated/local directories from Defold resource discovery.
- Dependency usage was audited. No confidently unused dependency was found; package
  versions and lockfiles were left unchanged.
- The retired driver 10k/kart 8k/wheel 1.2k caps were already absent from active
  enforcement. Advisory guidance and useful malformed-mesh/material/rig checks stay;
  explicit LOD reduction preserves LOD0.

## Verification

- `./tools/validate`: PASS, content/license/source hashes, all Lua suites and 131
  Python tests, including real Blender preservation/export regressions.
  The pre-cleanup baseline also passed, with 135 Python tests before removal of the
  four obsolete restoration tests.
- `./tools/defold build`: PASS from a freshly cleared build directory.
- Resource audit: 1,605 literal resource references and 939 game Lua imports resolve;
  the compiled graph has 4,836 nodes and no unresolved dependency edges.
- Launcher default and `--no-default-features` locked tests: PASS, five security tests
  in each mode. Locked Rust/Slint development build: PASS.
- `./scripts/test-updater-local.sh --fixtures`: PASS, signed updates, offline play,
  tampering/schema/hash/archive rejection, first-boot recovery, rollback and channel
  confirmation; save bytes unchanged.
- Local documentation link audit: PASS, 290 links resolve. No active reference to a
  removed tool, source file or unregistered export remains.
- Native OpenGL/Xvfb race smoke: PASS on each of the five Metal tracks, with five
  drivers completing three validated laps and no resource/script errors.
- `input-smoke`, `menu-smoke`, `coop-smoke`: PASS. These cover keyboard handling,
  intro/title/menu/loading, settings persistence, virtual controllers, split-screen,
  reconnect and the five-track co-op tour with saved progression.
- `audio-smoke`: PASS, three-lap SFX recording with no silence/clipping and at least
  6 dB headroom. `garage-shots --sizes 1280x720 --cases fresh` and
  `results-shots --sizes 1280x720 --cases gold`: PASS; screenshots reviewed.
- `menu-gamepad-smoke`: PASS, controller navigation, pause/settings, garage tabs,
  locked-equipment refusal and disconnect handling. `menu-finish-smoke`: PASS,
  actual race finish, staged results, retry, restart, persisted fans and expected
  track/reward lock states for the measured sixth-place finish. Gold-result and
  co-op tour fixtures separately verify unlock transitions.
- `foundation-smoke --difficulties legendary_set`: PASS, all twelve racers finished
  with the current driver/kart resources and no script/resource errors.
- `audio-smoke --mode music-menu --test-music 2`: PASS, recorded production menu
  music, all five track previews, menu restoration and race music pause/resume.
- Final preservation check: PASS, all 398 checksummed source/runtime binary assets
  and thirteen saved profile/backup files retain their exact bytes.
- Final Git review: PASS, every deletion accounted for, no further changes to tracked
  gameplay, runtime assets, audio, licensed inputs or launcher source beyond the
  initial dirty tree, no staged changes, no generated output introduced and
  `git diff --check` clean.

Verification logs, reference inventories, deletion records and current screenshots/
recordings are retained outside the repository at `/tmp/riff-racers-cleanup`.
All fifteen native probes passed. Runtime coverage is Linux/OpenGL/Xvfb with virtual
controllers; this is not a physical-GPU, physical-controller or Windows runtime test,
nor critical soundtrack listening acceptance. Source support for those platforms
remains intact. No commit or publication was performed.
