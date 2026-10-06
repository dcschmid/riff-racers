# Mika Blaze — Player 1, Stage 1

> Historical pass/proposal record. Its art rules, quotas and integration claims
> are superseded by [art-style.md](art-style.md) and [3d-asset-standard.md](3d-asset-standard.md).
> Preserve measured evidence; use current code and the migration audit for pipeline behavior.

Mika replaces Kira's first roster slot, keeps Riff Runner as the default kart, and
uses `mika_blaze` in game data / `mika-blaze` in asset paths. There are still five
drivers. Driver identity does not change kart handling, AI personality values,
seat anchors, input, cameras, collision or render passes.

Golden Sample: under `docs/3d-asset-standard.md` (2026-10-05), Mika Blaze and
Kart 01 **Pulsefire GT-1** are the first pair to be rebuilt and visually approved
at hero LOD0 quality (≈60k–80k driver triangles); the 9,314-triangle geometry
below is the pre-standard Stage 1 build, not the approved Golden Sample yet.

## Asset handoff

| Item | Contract |
| --- | --- |
| Editable source | `assets/blender/drivers/mika-blaze.blend` |
| Runtime | `assets/processed/drivers/mika-blaze.glb` |
| Geometry | 9,314 triangles, closed named parts, complete adult body and boots |
| Authoring rig | 23 deformation bones; normalized vertex weights |
| Actions | `Stand_Confident` and `Drive_Seated`, frame 1 |
| Export selection | Scene `export_action=Drive_Seated`, `export_frame=1` |
| Origin | Seat/hip pivot; metres, exported Y-up / +Z forward |
| Material | One opaque `Surface`; POSITION / NORMAL / COLOR_0, no textures |
| Surface alpha | 0 emissive, .25 hair, .5 metal, .625 skin, .75 satin, 1 matte |

The source retains the rig and both poses. Export evaluates the seated action and
armature modifiers into a temporary static mesh, then restores the artist's
action and frame. The engine continues to use its existing lean-driven driver
object; the GLB has no skeleton, animations, texture payloads or extra draw calls.
Do not export the rest cage directly, or move the origin to the boot soles.

The provided image guides the pink high ponytail, amber eyes, slim adult silhouette,
cropped open jacket, dark crop top and purple/orange/black racing streetwear.
Geometry and vertex colors are original project work, registered in
`assets/licenses/registry.json` and `assets/licenses/ASSETS.md`. No reference raster
or third-party mesh is embedded. `assets/source` stays immutable.

## Files created

- `assets/blender/drivers/mika-blaze.blend`
- `assets/processed/drivers/mika-blaze.glb`
- `tools/blender/mika_driver.py`, `mika_style.py`, `mika_body.py`, `mika_head.py`,
  `mika_hair.py`, `mika_rig.py`
- `tools/blender/posed_meshes.py`
- Generated `game/content/drivers/mika-blaze.model`, `mika-blaze.go`,
  `mika-blaze.factory`
- This handoff document.

## Files updated for this character

- `game/content/racers.json`, `assets/presentation.json`,
  `game/content/foundation/personalities.json`, `progression.json`
- Generated `game/content/racers.lua`, `game/content/foundation/personalities.lua`,
  `progression.lua`, `game/content/credits.lua`
- Generated driver factory references in `game/main/main.collection`,
  `race_cathedral_of_ash.collection`, `race_frostfire_run.collection`,
  `race_machine_reign.collection`, `race_razorline_riot.collection`
- `game/ui/showcase/metal.collection`, `game/ui/garage/stage.lua`
- `game/core/racers/definitions.lua`, `game/core/ai/quality.lua`,
  `game/core/progression/profile.lua`, `coop_save.lua`
- `tools/blender/racer_assets.py`, `racer_style.py`, `refine_roster.py`,
  `anime_forms.py`, `anime_polish.py`, `validate_anime_assets.py`,
  `validate_roster_assembly.py`
- The historical disposable renderer comparison has since been retired.
- `tests/racers.lua`, `foundation.lua`, `coop.lua`, `tracks.lua`, `zones.lua`
- `assets/licenses/registry.json`, `assets/licenses/ASSETS.md`

The normal full rebuild also refreshes processed manifests. Pre-existing Iron
Chorus work is independent of this character change and must be preserved.
Historical Kira source files are retained but are no longer referenced by the
runtime roster or Garage. Old `kira_volt` entries resolve to Mika. Profile load
normalizes driver unlocks, equipped driver IDs, and active/completed co-op tour
humans and standings without resetting points, Fans or progression. The save
schema remains version 4 because its structure is unchanged.

## Rebuild and verification

Explicit regeneration replaces only Mika's working asset:

```sh
.agents/skills/riff-racers-blender-asset/scripts/blender-run.sh --background --factory-startup --python-exit-code 1 --python tools/blender/refine_roster.py -- drivers/mika-blaze
.agents/skills/riff-racers-blender-asset/scripts/blender-run.sh --background --factory-startup --python-exit-code 1 --python tools/blender/validate_anime_assets.py -- drivers/mika-blaze
.agents/skills/riff-racers-blender-asset/scripts/blender-run.sh --background --factory-startup --python-exit-code 1 --python tools/blender/validate_roster_assembly.py
BLENDER=.agents/skills/riff-racers-blender-asset/scripts/blender-run.sh ./tools/assets build
./tools/validate
./tools/defold build --cache /tmp/kart-tools
./tools/defold smoke --cache /tmp/kart-tools
```

Normal builds export approved `.blend` files; they do not regenerate the character.
Mesh review and GLB round-trip evidence goes to
`build/evidence/anime-arcade/assets/mika-blaze/`. Assembly evidence goes to
`build/evidence/roster-streetstyle/assembly.json` (25 combinations).

## Stage 1 limits and Stage 2

Stage 1 uses broad closed hair clumps and vertex-colored facial artwork, simplified
gloved hands, cloth folds and accessories. The seated pose is static apart from
the game's existing whole-driver lean. There is no facial animation, finger rig,
hair simulation or authored steering animation. The standing pose is available
in Blender; the current Garage presents the seated character in her kart.

Stage 2 should refine the eyelids, nose and lips, soften jaw/cheek contours,
sculpt more flowing asymmetric hair clumps, improve shoulder/elbow skinning and
boot/pants construction, and add authored idle/steering motion only through a
deliberate extension of the current animation pipeline.
