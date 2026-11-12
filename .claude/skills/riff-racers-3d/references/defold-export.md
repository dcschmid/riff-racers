# Confirmed Riff Racers delivery contract — Defold 1.14.1

This reference records project bindings, not generic glTF or engine ceilings.
Authority: [3d-asset-standard.md](../../../../docs/3d-asset-standard.md),
[asset-rules.md](../../../../docs/asset-rules.md),
[Blender MCP](../../../../docs/blender-mcp.md) and
[Defold MCP](../../../../docs/defold-mcp.md). Check actual files when they change.

| Area | Confirmed project rule |
| --- | --- |
| Engine | Defold **1.14.1**, pin in `tools/defold-version.json`; Lua/custom arcade handling/Bullet 3D. No new engine. |
| Format | Current runtime delivery is GLB (glTF 2.0). Validate other glTF layouts against actual importer/runtime before adopting them. |
| Units / axes | Metres; Blender Z-up / -Y forward becomes glTF Y-up / +Z forward. Compare a working asset and engine placement. |
| Transforms | Preserve authored master transforms; apply required export transforms on independent evaluated copies. Check scale, rotation, location, orientation and footprint in Defold. |
| Names / hierarchy | Retain existing resource paths, attachment names, rig hierarchy and anchor contracts. Lowercase kebab-case delivered filenames follow existing assets. No automatic `SM_`, `COL_`, UCX or engine-specific rename. |
| Origin / pivots | Ground/snap origin for static modules as appropriate; centered kart physics reference and individual wheel/steering pivots; hinges/attachments where functional. Actual runtime anchors win over proposed names. |
| Material | Current opaque `Surface` binding uses GLB `COLOR_0` mapped to shader `color`. RGB is palette; alpha is response, never transparency: 0 emissive, .25 hair, .375 brake disc (wheel models only), .5 metal, .625 skin, .75 satin/paint, 1 matte. Garage recoloring uses .75. |
| New materials / textures | Preserve authored UVs/normals/materials. New textures/slots need explicit Defold model/material/sampler integration and runtime verification. Do not silently discard them or bake arbitrary textures to palette colors. |
| Texture limits | No project resolution cap is configured. Inspect decoded dimensions, bindings, target hardware and memory. Create separate derivatives when justified; do not downscale masters by default. |
| Modifiers | Evaluate intended static modifiers on copies. Resolve viewport/render subdivision mismatch explicitly. No automatic Decimate/Remesh/Weld on LOD0. Geometry Nodes need an explicit reviewed bake. |
| Skinning | Production drivers need valid normalized weights, compatible model vertex space and one skeleton root. The current GPU shader supports four influences per vertex; this is a binding constraint, not a bone quota. |
| Animation | Mika's verified delivery uses a mesh GLB without clips and ten separate action GLBs, one animation id each, including `stand_idle`. Preserve rig/action state; use baked frame sampling with animation-size optimization disabled. Check the requested actor's actual clip/runtime mapping. |
| Collision | Visual and collision meshes can differ. Simplify only as gameplay permits; no UCX importer assumption. Existing track JSON/builders and Bullet collision resources own road/boundary/pitlane/route collision. Preserve interfaces. |
| Performance / LOD | No fixed triangle/vertex/bone/GLB-byte ceiling. Measure 12 drivers + 12 karts plus environment, animation, weather, VFX, UI and gameplay. LOD distance switching is not yet implemented; separate requested derivatives/manifests do not imply runtime support. |

For confirmed animation delivery see
[Mika rebuild](../../../../docs/mika-blaze-premium-rebuild.md), and inspect
`game/render/mika_skinned.vp`, `game/render/mika_skinned.material` and the relevant
`.model` / `.animationset` / Lua callers before changing a contract.

For engine uncertainties use the existing Defold MCP, version **1.14.1** on every
versioned tool, plus [official model documentation](https://defold.com/manuals/model/).
Record unverified capabilities as unknown, never as requirements. Changes to
`game.project` or dependencies retain their existing owner-approval rule.

Validate GLB buffers/indices/finite transforms/nonempty primitives, normals,
materials, skin indices/weights and positive-duration animation. Review gameplay,
garage, multi-angle and deformed poses in Blender and Defold. Use
`./tools/validate`, `./tools/defold build`, and `./tools/defold smoke` for affected
runtime visuals/physics/gameplay; input changes also require input-smoke.
Only the established asset rebuild pipeline may run headless Blender; modeling,
ad-hoc inspection, validation queries and export iteration use live Blender MCP.

Never overlap wrapper and MCP builds. MCP iteration is archive build → run,
then stop → rebuild → rerun after edits; archive hot reload can falsely report
success. Follow `docs/defold-mcp.md` for silent runs (`ALSOFT_DRIVERS=null`),
backend selection and runtime evidence. A software-rendered smoke pass is not a
target-hardware performance result.
