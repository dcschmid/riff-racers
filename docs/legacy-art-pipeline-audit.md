# Legacy art pipeline cleanup audit

> Historical pass/proposal record. Its art rules, quotas and integration claims
> are superseded by [art-style.md](art-style.md) and [3d-asset-standard.md](3d-asset-standard.md).
> Preserve measured evidence; use current code and the migration audit for pipeline behavior.

2026-10-06. Cleanup against the existing dirty working tree, not against HEAD.
The canonical quality policy remains [3d-asset-standard.md](3d-asset-standard.md).

## Outcome and scope

The active shared shader/material is now `riff_stylized`. Its lighting math is
preserved. Eleven unused Iron Chorus model descriptors and the unused `toon_light`
interface were removed. Arbitrary remaining ambient/aggregate triangle rejection
caps were removed. No Blender asset build, track generation or geometry export ran.

Mika Blaze, Pulsefire GT-1, their wheel, all source/processed Blender/GLB assets, track data,
collision resources, gameplay, physics, controllers and progression are unchanged
from the task baseline. Existing user changes were retained.

## Baseline and classification

Before edits, git status, the complete working diff and SHA-256 hashes of 2,004
tracked/nonignored files were recorded. The working tree already contained extensive
code/content/documentation changes and untracked Golden Sample assets/materials.
Only the root `AGENTS.md` exists; nested-instruction discovery found no others.
Project rules, architecture, canonical art standard, Blender pipeline guidance,
rendering docs, `game.project`, every material and render scripts were inspected.

Baseline `./tools/validate` passed, including 126 Python tests, Lua syntax/content
checks and registry-wide gameplay tests. Baseline Defold 1.13.2 build passed.
Default smoke hit its 180-second wall timeout while progressing without script or
resource errors. The unchanged baseline passed `smoke --probe-timeout 900`, with
five drivers, Bullet ground/ramp queries and three valid laps. Baseline Garage
close-ups and the fresh-profile GUI probe passed.

The classification and short cleanup plan were reported before editing:

| Class | Meaning | Treatment |
| --- | --- | --- |
| A | Active technical implementation | Trace consumers; migrate resource references; preserve shading/geometry |
| B | Active documentation | Correct current instructions; refer to the canonical standard |
| C | Legacy but harmless naming | Rename production shader/material resources |
| D | Obsolete/dead | Delete only proven-unreferenced descriptors and unused interface data |
| E | Generated/build artifact | Keep ignored output separate from source; verify archive reachability |
| F | Historical evidence | Preserve pass reports, review assets, archived comparison shaders and provenance |

The initial terminology scan found **176 matching lines in 158 source files** for
case-insensitive `lowpoly`, `low_poly`, `low-poly`, and `low poly`. Every file/line
is listed below. Search covered tracked and untracked nonignored text, hidden
project instructions, plus ignored build/distribution text separately. Git internals,
dependency caches and binary assets were not treated as editable prose. The ignored
baseline outputs contained a further 1,554 build and 21 distribution matching lines
(E); cached outputs do not establish runtime reachability.

The numeric/quality scan returned 223 initial matching lines. Many are coordinates,
hashes, audio metadata, timestamps, ports, screen sizes, package-lock identifiers or
historical measurements rather than quality constraints. Relevant policy/code
findings are described below; the numeric occurrence ledger includes every hit.

## Shader trace and migration decision

**Option A:** obsolete production naming; appropriate existing implementation.

| Before | After |
| --- | --- |
| `game/render/lowpoly.vp` | `game/render/riff_stylized.vp` |
| `game/render/lowpoly.fp` | `game/render/riff_stylized.fp` |
| `game/render/lowpoly.material` | `game/render/riff_stylized.material` |

The shared material serves **119 model descriptors**: circuit/environment chunks,
track props and world life, existing drivers/karts/shared wheels, core fallback
kart and feedback spark, and the Garage/showcase stage. Mika uses `mika.material`;
Pulsefire body and dedicated wheel use `hero.material`. Both materials use the same
renamed shader pair with distinct constants. Sky/background uses `sky.material`,
not this model shader. All model materials retain the `model` predicate/tag.

The vertex program transforms position to world and clip space and transforms
authored normals with `normalize(mat3(mtx_world) * normal)`. It passes interpolated
normals and vertex color; it does not reconstruct face normals, force flat shading
or quantize normals. The current normal transform is not inverse-transpose;
changing its response to nonuniform instance scaling was deliberately deferred.

The fragment program uses `COLOR_0.rgb` as palette/albedo (including authored
gradients), with alpha as opaque surface-response codes: emissive 0, hair .25,
metal .5, skin .625, paint/satin .75, matte 1. Alpha is not transparency.
There is no surface texture sampling or RGB color quantization. Surface-code `step`
selection does not impose a hard lighting terminator.

Default lighting combines wrapped Lambert volume with a soft cel edge
(`smoothstep(.30, .40, lambert)`, blended with continuous Lambert at .42), colored
hemisphere fill, ground darkening, six light pools and up to twelve kart contact
shadows. Hero constants widen the soft edge, strengthen volume and reduce skin hue
tint. Material highlights, selective rim, music-driven emission, layered distance
haze and gentle grading remain. Lighting is world-space; the optional native-light
integration converts to view space and supports four punctual lights. The reachable
`racing.toon=0` comparison branch retains its earlier fixed lighting/fog response.

The vertex file is byte-identical to the baseline. Restoring the removed unused
`toon_light` declaration makes the fragment byte-identical to the baseline. That
uniform had no shader consumers; its three material defaults and the per-camera
Lua upload were removed together. All other constants and shading calculations
are unchanged. There is no duplicated old/new production shader pair.

## Complete material audit

Five project materials are active; the sixth is a deliberate historical fixture.
No two production materials can be merged without changing their constants or pass.

| File / material name | Vertex / fragment | Tag | Samplers | Usage |
| --- | --- | --- | --- | --- |
| `riff_stylized.material` / `riff_stylized` | `riff_stylized.vp` / `.fp` | `model` | None | 119 shared model descriptors; asset generators |
| `hero.material` / `hero` | `riff_stylized.vp` / `.fp` | `model` | None | Pulsefire body and dedicated wheel; presentation catalog |
| `mika.material` / `mika` | `riff_stylized.vp` / `.fp` | `model` | None | Mika only; restricted presentation-catalog assignment |
| `sky.material` / `iron_night_sky` | `sky.vp` / `.fp` | `sky` | `iron_night`, cubemap, clamp/linear | Five track night-sky models; presentation generator |
| `post.material` / `iron_post` | `post.vp` / `.fp` | `post` | `scene_texture`, render target, clamp/linear | `post.model` → `post.go` → race/showcase collections; optional post pass |

All use `VERTEX_SPACE_LOCAL`. The three model materials have the same constant
interface, with preserved `hero_surface` defaults:

| Material | `hero_surface` (x, y, z, w) |
| --- | --- |
| Shared | (0, .1, .42, 1) |
| Hero | (1, .28, .68, .70) |
| Mika | (1, .38, .82, .50) |

Their vertex constants are `mtx_worldview` (WORLDVIEW), `mtx_proj` (PROJECTION)
and `mtx_world` (WORLD). Fragment constants are `grid`, `paint`, `tint`, `fog_color`,
`concert`, `mtx_view` (VIEW), `native_lighting`, `color_grade`, `hero_surface`,
`toon`, `cam_world`, `key_dir`, `key_color`, `shade_color`, `fill_color`, `haze_warm`,
`haze`, `pool_pos[6]`, `pool_col[6]`, `kart_pos[12]` and `kart_dir[12]`.
All fragment constants except `mtx_view` are USER values. `toon_light` is removed.

Sky has USER vertex constants `sky_inverse_view`, `sky_inverse_projection`, and
fragment `cubemap_enabled`. Post has USER fragment constant `post_settings`
(inverse viewport size, bloom strength, grade flag). The archived material retains
`mtx_worldview` (WORLDVIEW), `mtx_proj` (PROJECTION), `mtx_normal` (NORMAL), and
USER `tint`, `fog_color`, `concert`. Exact material definitions and each direct
consumer are also recorded in ignored `build/evidence/art-pipeline-cleanup/materials.json`.

## Render pipeline

`game.project` still boots `game/app/app.collectionc` through `racing.renderc`.
The renderer's `model`, `sky`, `post`, `gui` and `text` predicates all have draw
sites/consumers. Sky renders without depth or frustum restriction; opaque models
retain depth testing, back-face culling and camera frustum culling. There is no
separate transparent-model pass to remove. GUI/text retain premultiplied-alpha
blending and stencil handling. Normal backbuffer 4× MSAA is preserved.

The optional post target, adapter-limit fallback, resize handling, direct/graded
world paths, two-camera co-op passes, debug geometry draw and graphics/input
diagnostics are reachable. They were retained. Native lights, cubemap fallback,
comparison shading and surface-detail switches remain. Only the proven-unused
`toon_light` upload was removed from `world_pass.lua`; the render script and
project settings are byte-identical to the baseline.

## Asset pipeline and quality constants

The earlier actor caps (driver 10k, kart 8k, wheel 1.2k) and 30k-roster/100k–110k
grid ceilings were already absent from active enforcement at baseline. Historical
reports/deprecation tables retain them as evidence, not instructions.

| Remaining constraint/default | Decision |
| --- | --- |
| `refine_roster.py`: worker ≤900, silhouettes ≤2500 | Removed arbitrary `AMBIENT_LIMITS` and rejection assertion; reporting remains |
| `test_anime_assets.py`: worker 900, crowd rows 3000 each, silhouettes 2500 | Replaced rejection budgets with nonempty geometry, NORMAL/COLOR_0 and one-opaque-material checks |
| Old aggregate `metal-circuit.glb` ≤150016×1.2 (≈180019 triangles) | Removed obsolete aggregate cap/test dependency; no aggregate asset deleted |
| Landmark 11,444 triangles and existing dimensions | Retained exact opening-preservation check; it is an existing-asset contract, not a global budget |
| Kit beam 6 sides, disk/ring 12 sides, bevel 1 segment | Values preserved and named `KIT_TUBE_SIDES`, `KIT_RING_SIDES`, `KIT_BEVEL_SEGMENTS`; shared ring arithmetic now uses its named value |
| `anime_forms.sweep` 8 sides; circuit cylinders/annuli 8; circuit tube 6/drum 8; explicit simple crowd/prop calls | Retained recorded reconstruction settings; documentation says they are not new-asset quality targets |
| Existing hero `HERO_TUBE_SIDES=24`, `HERO_BEVEL_SEGMENTS=5` and scoped hero settings | Preserved; no hero construction edits or new LOD assets |
| Model/collider/life pools, array capacities, index bounds, UI/voice budgets | Retained technical resource/structural limits; these are not geometry-quality caps |

No speculative global quality configuration or fabricated LOD tiers were added.
New quality decisions continue to use the canonical standard and camera role.
Normal approved-source export, explicit roster selection, legal provenance,
collision separation and source checksums remain. Older oriented/profile-specific
geometry helpers have different caller contracts; merging them was not justified.

Generator resource paths and the rendering-audit native fixture were migrated.
The archived legacy fixture still copies its original shader pair into its disposable
project. Both fixture material paths were validated without running Blender.
The Mika preservation checker now selects fragment paths from its recorded manifest,
so historical baselines still check renamed/missing shaders instead of losing that check.

The five track manifests fingerprint `generate.py`. Its only byte change is the
shared material-path literal; all generated track Lua, collision collections and
current chunk model resources were compared read-only. The material migration
updates each `generator_sha256` and adds `generator_resource_migrations`, preserving
the original digest and explaining the resource-only change. Every other manifest
field is unchanged. This is recorded metadata migration, not an asset rebuild.

## Proven dead resources and deliberately retained files

Eleven obsolete `.model` descriptors were deleted (full paths below). No repository
resource, Lua/config, collection/factory, tool or build script referenced their
complete paths; they were also absent from registry-driven `model_resources()` and
presentation outputs. Same-basename resources in other track directories are
distinct and were retained. No GLB, `.blend`, license entry or historical report
was deleted.

| Retained candidate | Why |
| --- | --- |
| Retired comparison fixture shaders | Retained in that historical audit; removed by the later repository cleanup |
| `assets/processed/metal-circuit.glb`, old circuit source and `layout_legacy.json` path | Legacy generation fallback/provenance/reconstruction; no unused proof sufficient for deletion |
| Core `kart.glb`, `kart.model`, factories | Active fallback factory paths |
| Riff Runner source/model and shared old wheel | Active other-driver/fallback/comparison uses and save-ID migration; Pulsefire uses its override |
| `amp-tunnel-segment.glb` | Dynamic name/stem lookup and approved-source pipeline; literal-reference absence alone is insufficient |
| `tools/blender/racer_forms.py` and earlier kit/polish/readability scripts | Historical source provenance and reconstruction evidence; no automatic deletion based on import absence |
| `review_mika.py`, Golden Sample measurements/reviews, render audits and development probes | Documented review/verification workflows; not abandoned temporary files |
| Source-directory review screenshots/stats | Retained in that historical audit; later removed as regenerable output |
| Ignored build-local backups, historical build logs/distribution artifacts | Deleted in the follow-up at the user's explicit request to retain no archive; authoritative source assets and committed evidence unchanged |

Unused code removed: `toon_light` uniform/defaults/upload, `AMBIENT_LIMITS` enforcement,
obsolete aggregate-cap test logic and the unused roster-test `triangles=0` local.
No gameplay module was refactored. Production prototype/placeholder/test-like names
were checked through actual consumers; active fallback and opt-in test names describe
their role and were retained.

## Documentation, comments and artifact hygiene

Current architecture/pipeline references use the new shader paths and world-space
`key_dir`; contact-shadow capacity is corrected to twelve. The canonical standard
now accurately records enforcement cleanup and pending Golden Sample approval.
Kit README distinguishes historical measurements and reconstruction settings from
policy. Blender helper descriptions and review/skybox comments use current names.
The asset skill's simplification instruction now requires profiling and separate LODs.
The completed soundtrack-integration TODO was removed; controller glyphs and target
hardware QA remain open. Historical pass reports retain their original shader names
and measurements.

`.gitignore` already excludes build/dist/cache/internal outputs, Python caches
and numbered Blender backups. Observed logs reside under ignored build output.
No build/cache/log/backup/temp artifacts were tracked.
No ignore rule or committed source asset needed removal. The initial source audit
left ignored local outputs in place. The follow-up below removes those local
outputs at the user's request; committed review evidence is preserved. `git diff --check` passes.

### Follow-up: physical build-directory cleanup

The user requested cleanup of the remaining local build outputs. `build/` contained
10.254 GiB, with no tracked files or running processes using its outputs. The
Defold/release locks were acquired before housekeeping.

- Removed 2.413 GiB of regenerable outputs: the old `build/default` and
  `build/launcher/target` Cargo cache. Both producer paths were verified in the tools.
- Removed another 7.709 GiB of old build-local QA, audio captures, isolated builds,
  release outputs, experimental files and local backups. These were initially moved
  outside the repository; the user explicitly requested no archive, so that temporary
  archive was deleted as well. Old local `build/evidence/...` paths are no longer
  available. Committed evidence and authoritative source/processed assets were untouched.
- Kept the current cleanup evidence, the engine variants supported by the wrapper,
  lock files and generated version settings. Fresh-profile Garage screenshots were
  also copied into the cleanup evidence before archiving the previous GUI runs.
- Rebuilt `build/default` from current sources successfully. The new resource graph
  references `riff_stylized` and contains no old production shader/material names.
- Re-ran `garage-shots --sizes 1280x720 --cases fresh` against the fresh build:
  PASS, maximum 198 GUI nodes; the new kart/driver/environment screenshot was inspected.

`build/evidence/art-pipeline-cleanup/build-directory-cleanup.json` records the deleted
directories and sizes, and confirms that no archive was retained. Source/asset hashes
and retained QA hashes were verified
unchanged during housekeeping. The smaller `build/` now contains only the current
build, engine variants, current QA evidence and small build metadata (approximately
0.53 GiB after rebuilding, down from 10.25 GiB). Normal builds will continue to
regenerate outputs. In total, 10.12 GiB of old local outputs were deleted; the new
build was then generated from the unchanged current source.

## Validation and limits

| Check | Baseline | After cleanup |
| --- | --- | --- |
| `./tools/validate` (Lua/content/source/legal/pipeline + Python discovery) | PASS; 126 Python tests | PASS; 265 Lua files, gameplay/pipeline checks and 126 Python tests |
| Independent Python discovery | PASS; 126 tests | Included in final validator |
| `./tools/defold build` | PASS | PASS; all five project material programs compile |
| `./tools/defold smoke --probe-timeout 900` | PASS after default 180s timeout | PASS; five drivers, three valid laps, Bullet probes |
| Garage close-ups: assembly, face, wheel | PASS | PASS |
| Garage fresh-profile GUI probe, 1280×720 | PASS; max 198 nodes | PASS; max 198 nodes |
| Read-only presentation generator comparison | Baseline validator | PASS; 287 resources match |
| Read-only track/model/manifest migration checks | Baseline validator | PASS; no track/collision regeneration |
| Edited Python compilation; native/legacy fixture resource resolution | Existing workflows inspected | PASS |
| Shader equivalence, asset/gameplay SHA-256 comparison | Snapshot recorded | PASS; 628 protected files, including 87 blends and 181 GLBs |
| Compiled Defold resource graph | Original names active | PASS; no old production shader/material references |
| `git diff --check`, tracked artifact scan | Baseline captured | PASS |

Final Garage images show Mika, Pulsefire, wheels, palette/materials, environment and
GUI rendering without missing-resource fallback. Idle animation/capture timing makes
the screenshots nonidentical; source-level shading equivalence and asset hashes
are the preservation proof. One close-up capture initially overlapped engine setup
and failed to locate the executable; its retry after setup passed. These Xvfb runs
are rendering/function checks, not hardware-GPU performance measurements.

No input implementation changed, so input-specific smoke was not required. Broader
physical-controller, Windows and hardware-performance work remains outside this cleanup.

## Deferred cleanup / visual work

Normal-transform changes, new shading, new geometry tiers/LODs, near-prop rebuilds,
Mika/Pulsefire approval/rebuilds and track regeneration require separate visual tasks.
Historical/provenance asset deletion requires stronger ownership/reference evidence.
No new visual-asset task was started. The repository's active art naming and
enforcement now align with the canonical standard; the working tree remains dirty
because the user's prior work and this uncommitted cleanup are both present.

## Later repository cleanup

The file-by-file terminology/numeric ledgers were disposable search output and
were removed along with the generated previews they enumerated. Architectural
findings and historical measurements above remain. This report describes an
earlier snapshot, including candidate integrations; the current shipping surface
and commands are mapped in [repository-guide.md](repository-guide.md).
