# Defold 1.14.1 integration contract

- Only after Blender visual acceptance. Keep original game asset in place and use staging/version-control; user approval before destructive replacement.
- Export GLB/glTF from LOD0 game geometry, with Blender reference planes/annotations excluded. Ensure proper units, applied transforms, coordinate conversion, normalized weights, materials/UVs and compatible shading.
- Keep edit `.blend` master with high and low source collections; export manifest with object names, triangle counts, materials, textures, rigs/animations, LODs, collision assets, measurements and view QA evidence.
- Reimport export into an empty Blender scene and verify actual exported appearance, silhouette, skinning, animation and texture bindings. Export round trip does not mean Defold rendering will match automatically.
- For 3D Model Components, Defold supports .gltf/.glb scenes/meshes. Use actual compatible Defold materials/shaders, and verify what glTF attributes are available after import. Avoid assuming Blender Principled BSDF's full appearance comes over unchanged.
- Defold can play skeletal and morph target animations, but skeletal animations need baked per-bone matrices at keyframes, not arbitrary unbaked curves; confirm exported format and transitions in engine. A single root bone is required for model skeleton hierarchies.
- For physics, prefer dedicated simplified collision shapes. Verify collision mesh support/limitations and test dynamic/static objects under the actual project physics settings; never automatically treat render mesh as a valid collision hull.
- Check kart anchor points, steering/wheel axes, driver seated/hand steering contacts, camera collision and all 12 race participants with actual gameplay.
- Run build, review logs and record frame time/FPS, rendering errors, missing materials, z-fighting, collisions and LOD switching. Fail delivery if export/render/functional checks fail.
- Public docs: https://defold.com/manuals/model/ and https://defold.com/manuals/model-animation/
