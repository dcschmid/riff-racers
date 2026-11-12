# Blender versions, exporter options and compression — measured contract (2026-11-11)

Authority: [3d-asset-standard.md](../../../../docs/3d-asset-standard.md), [defold-export.md](defold-export.md). Evidence and raw data:
`docs/engineering/blender-5.3/` and `benchmarks/blender-5.3/`. Nothing here changes the shipped export contract; it records what was **measured** so agents do not guess.

## Which Blender

| Launcher (`~/.local/bin`) | Build | Status |
|---|---|---|
| `blender`, `blender-5.3` | 5.3.0 (released 2026-11-10) | the **only** installed build since 2026-11-11 (5.2.2/5.2.4 removed at the owner's request) and the production build: live MCP session, modelling, export and the headless `./tools/assets build` (pipeline patch applied, all five tracks rebuilt with it) |
| *(removed)* | 5.2.2 LTS, 5.2.4 LTS | 5.2.2 built the shipped assets before the rebuild (exporter v5.2.40); both re-downloadable from `download.blender.org/release/Blender5.2/` for any comparison run |

Equivalence evidence (5.2.2 = 5.2.4 = 5.3.0): 11 re-exported assets (driver mesh, kart body, 4 driver clips, pit crew mesh + clips) have **bit-identical binary chunks**; the 4 Mika clips are bit-identical to the shipped
`assets/processed/drivers/mika-blaze-animations/*.glb`; the established `./tools/assets build --track <id>` reproduces the shipped chunk GLBs bit-for-bit in the binary chunk with 5.2.2 and 5.2.4 (only the generator string and
`blender_version` in the build manifest change) and, with the patch below, with 5.3.0 for **all five tracks: 110/110 GLBs** (`benchmarks/blender-5.3/track-rebuild/`; verify any rebuild with `tools/blender_upgrade/verify_rebuild.py`);
309/309 masters open without error and with identical scene sums; the Defold 1.14.1 build output differs in 1 of 29 254 files (see below). Use these checks (`tools/blender_upgrade/`) before trusting a new Blender build.

## Exporter options (glTF I/O 5.2.40/41 → 5.3.43)

The project's option base (`tools/blender/mika_export.py::_export` plus the vertex-colour contract) works unchanged in 5.3: `export_format='GLB', use_selection=True, use_active_scene=True, export_yup=True, export_apply=False,
export_def_bones=False, export_draco_mesh_compression_enable=False, export_materials='EXPORT', export_vertex_color='NAME', export_vertex_color_name='Color'`; clips: `export_skins=False, export_animations=True,
export_animation_mode='ACTIVE_ACTIONS', export_force_sampling=True, export_frame_range=True` (scene range = the action's range), `export_optimize_animation_size=False`.

| Change in 5.3 | Detail | Project impact |
|---|---|---|
| removed | `at_collection_center`, `export_image_add_webp`, `export_image_webp_fallback` | none (not used anywhere; `_export` asserts all keys exist) |
| added | `collection_center_mode` (`WORLD_ORIGIN`, `CENTER_MASS`, `OBJECT_POSITION`, `INSTANCE_OFFSET`), `collection_center_object` | not needed; collection export is not part of the contract |
| added | `export_image_add_compressed_images`, `export_compressed_images_type` (`WEBP`/`KTX2`), `export_compressed_images_fallback`, `export_use_ktx_compression`, `export_ktx_zstd_level` | KTX2 evaluated below; no project asset has textures |
| added | `export_pointclouds`; importer `import_ktx_texture` | none |
| defaults | **no changed default** of any shared option | none |

## Traps found while measuring

* **Blender 5.3's glTF importer makes an `Attribute` node (`attribute_name`) where 5.2 made a `Color Attribute` node (`layer_name`)** and `tools/blender/circuit_chunks.py` used to set `layer_name` on whatever it found (`AttributeError`, exit 1 after ~87 s). The 5-line patch (`5796a91`, copy `docs/engineering/blender-5.3/patches/0001-circuit_chunks-blender-5.3.patch`) is **applied**; it changes `modules_sha256`, so the five tracks were rebuilt (`98f5a5d`) and `./tools/validate` sees fresh manifests. Other scripts create `ShaderNodeVertexColor` themselves and are unaffected.
* A collection with `hide_viewport=True` blocks selection: `use_selection=True` writes an empty 140-byte GLB without an error.
* The glTF image name follows the *file name* of an external image (`src_<name>`); Defold's virtual image path derives from it (`<file>.glb/images/<name>_<occurrence>.<ext>`).
* The shipped kart GLB carries `baseColorFactor 0.8` (a fresh Principled material in the live session) while a master re-export has none: 9 bytes in the compiled `hard-rock-kart.meshsetc`. Not a version effect.
* A headless re-export of the Mika mesh has the standing rest pose as bind pose; the shipped delivery uses the seated pose as bind pose (playbook). Clips only animate the shipped mesh. Never replace the shipped driver mesh with a headless re-export.

## Compression and textures — evaluated, not adopted

| Feature | Blender 5.3 | Defold 1.14.1 | Measured result | Policy |
|---|---|---|---|---|
| **Draco** | built in (`export_draco_*`) | imports it; **decompressed at build time** | source size −85 % (Mika 610→82 KB, kart 470→49 KB); position error ≤ 0.15 mm (hi: 0.01 mm), normals ≤ 0.22°, skin weights ≤ 6·10⁻⁵, colour/alpha codes exact; **compiled `.meshsetc` byte-identical in size**, engine frames differ in 0.05–0.14 % of pixels (edges) | not enabled (`3d-asset-standard.md` keeps "no Draco/quantization"); runtime memory and load time do not improve |
| **Meshopt** | only via external `gltfpack` (1.3, vendor zip sha256 `0666d9dc…d06017`, run with the owner's approval) | imports it (`EXT_meshopt_compression`, decoded by Bob at build time, 0 warnings) | lossless variant (no quantization): source −70 % (Mika 610→181 KB, kart 470→174 KB, crew −72 %), **Defold frames pixel-identical (max difference 0)**, compiled `.meshsetc` within ±0.3 %, load time unchanged; quantized variant (`KHR_mesh_quantization`) −85 % but **changes the image** (max 78–206/255, 1.3–1.6 % of pixels > 2) | not in the pipeline: it is an extra non-Blender step on an unsigned external binary and gains nothing at runtime; it would only shrink the repository (`benchmarks/blender-5.3/meshopt/`) |
| **KTX2 (BasisU)** | built-in encoder (ETC1S colour, UASTC data, optional Zstd) | imports KTX2 incl. Zstd-UASTC; Bob transcodes to **RGB8/RGBA8** (no GPU-compressed format without a texture profile) | GLB gets *larger* (PNG kept next to KTX2: 1.38→1.96 MB for 3×512²); compiled texture 786 478 B (RGB8) vs 1 048 622 B (RGBA8 PNG), i.e. only the dropped alpha; colour ETC1S deviates 0.43/255 mean (0.5 % of pixels > 8) from PNG; RSS/GTT and load time unchanged within noise | not enabled; any KTX2 use needs a texture-profile decision (`game.project`) |
| **WebP** | `EXT_texture_webp` | ignored (*unsupported image MIME type*), PNG fallback used | bigger GLB, identical image | do not use |
| glTF PBR virtual materials | — | Bob mounts `<file>.glb/materials/<name>_<n>.material` | compiles and loads; shows black without explicit sampler bindings and scene lighting | the project binds its own materials explicitly; nothing is auto-replaced |

## Run the qualification yourself

(The 5.2.x builds were removed on 2026-11-11; for a cross-version run download the official tarballs of 5.2.2/5.2.4 again, unpack them to `~/.local/opt/` and link them as `blender-5.2.2` / `blender-5.2`.)

```bash
python3 tools/blender_upgrade/run_matrix.py --variants A0=blender-5.2.2 A=blender-5.2 B=blender-5.3 --report build/scratch/blender53/matrix.json
python3 tools/blender_upgrade/compare_matrix.py A0 A B --shipped
python3 tools/blender_upgrade/open_all.py blender-5.2 blender-5.3 --report build/scratch/blender53/open-all.json
BLENDER=$HOME/.local/bin/blender-5.3 ./tools/assets build --track <id>     # then compare with `git diff`/glbinfo; restore `assets/` afterwards
```
