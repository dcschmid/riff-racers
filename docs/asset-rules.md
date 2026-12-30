# Asset rules

The visual authority is [art-style.md](art-style.md); the non-destructive export
contract is [3d-asset-standard.md](3d-asset-standard.md).
Production follows [3d-asset-pipeline.md](3d-asset-pipeline.md), coordinated by
`riff-racers-3d` above external Blender skills. Supplied references guide direct
live Blender MCP modeling and iterative correction; target is Defold 1.14.1.

1. Never edit or overwrite anything under `assets/source/`.
2. Store original downloads unchanged. Extract into temporary storage or a separate
   working directory; do not normalize source files in place.
3. Stage new/reconstructed candidates under `build/scratch`. Publish approved Blender
   masters to `assets/blender/`, game-ready GLB/audio to `assets/processed/`, and
   provenance/license metadata to `assets/licenses/`.
4. Register every external pack in `assets/licenses/registry.json` with creator,
   original URL, license, license file, original archive, SHA-256 and modification notes.
5. Prefer CC0/public domain. Clearly permissive alternatives require their attribution
   and redistribution conditions to be preserved. Unknown/ripped assets are forbidden.
   This repository is public: a licence that forbids passing the assets on as assets is
   excluded, original or modified (e.g. the Quaternius Asset License). Quaternius licenses
   each kit as CC0 or QAL, so check the `License.txt` in the download.
6. Keep the pack's original license text alongside the readable `ASSETS.md` index.
7. Match the pipeline contract: metre scale, Y-up/+Z forward in GLB, ground-level origin,
   sane authored normals, named `Surface` material and authored palette `COLOR_0`.
   Vertex alpha is opaque surface data: 0 emissive, .25 hair, .375 brake disc, .5 metal, .625 skin,
   .75 satin/paint, 1 matte;
   never enable material transparency on this binding. Existing 0/1 assets remain
   compatible. New materials/textures require explicit runtime bindings; do not
   automatically discard or palette-bake them to fit the legacy contract.
8. Never replace finished content with placeholder cubes. Structural mesh construction
   is allowed for original authored props that have intentional silhouettes/detail.
9. Rebuild and validate when registering assets or changing track content.

`./tools/assets build` exports authored working masters on independent copies and
builds track derivatives. The legacy starter-pack fallback has a separate explicit
palette conversion; it is not a general optimizer for new assets. Masters and LOD0
retain intended quality. Blender dependencies are external tooling; no runtime package is added.
Source archive hashes are checked by `./tools/validate`. New ZIPs without registry
entries fail validation. Non-ZIP packs must also be registered and hash-checked; update
the validator when introducing a different source-pack storage format.
