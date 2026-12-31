# Worlds and tracks

Authority: ordered `game/content/worlds.json` and `tracks.json`. Exporter:
`tools/asset_import/shell_assets.py`, invoked by `./tools/assets data` and the full
asset build. Generated outputs: registry Lua imports, scene proxies, app collection,
preview atlas and credit pages. `catalog.lua` offers lookup and `for_world`.
The legacy `game/worlds/catalog.lua` interface remains available.

World entry: `id`, `module`, `preview`, `showcase`, `showcase_camera`, `motif`,
optional `preview_music`. The existing world Lua supplies the display `name` and
`environment.accent`, plus the established handling/music/light configuration.
Track Select uses `environment.sky` as its background, with an optional world
`menu_background = [r,g,b]` override. `stage` / `waveform` motifs draw a quiet
graphic waveform. Other motif names use the neutral racing-line structure.
The first registry world supplies the title showcase; reorder it or replace that
entry's showcase/camera to change the featured environment.
Heavy Metal's ID stays `metal`; Iron Chorus is a track, not a world display name.

Track entry: `id`, `name`, `world_id`, `description`, `difficulty` (1–5), `preview`,
`runtime_module`, `scene`, `camera`, optional `music`, `preview_music`, `intro`.
`intro = {position = [x,y,z], target = [x,y,z]}` frames the landmark briefly.
`laps` is derived from runtime track data, never duplicated in menu definitions.
Preview texture name is its filename stem; stems must be unique across different
images. Supply 16:9 images. Missing assets, duplicate IDs, empty worlds, bad difficulty and unknown
world references fail content validation. The shell contains no track-ID branch.

## Metal World 1 entries

A registry entry may also set `overlay` (module path, deep-merged over the world config) and `mureka` (music id, genre,
bpm, hooks; validated by `shell_assets.validate`). Paths for non-legacy tracks follow the id:
`game/worlds/<world>/<id>/`, `assets/processed/<world>/<id>/` and `game/main/race_<id>.collection`.
The five Metal World 1 tracks and the championship that lists them are documented in
[worlds/metal-world-1.md](worlds/metal-world-1.md); `./tools/assets layout --track <id>` and `./tools/assets build --track <id>`
are the per-track authoring commands.

## Add a world

1. Create its established world Lua config with `id`, display `name`, environment
   accent/palette and existing gameplay settings. Follow current world contracts.
2. Create a lightweight model-only showcase collection with a unique collection
   name, a camera, no race simulation/physics and approved assets. Camera URL is
   `<collection_name>:/camera#camera`. Put its motion script beside the scene.
3. Add a world entry and at least one real track. Supply its preview image and
   register any new external content/license/source hashes.
4. Run `./tools/assets data`, validate/build, then menu-smoke and relevant probes.
   The core screen/loader logic does not change.

## Add a track

1. Create real track JSON/GLBs/collision collection and the existing runtime config.
   New geometry requires a full Blender build through the current authoring tools.
   The Metal procedural builder remains Metal content tooling, not a universal
   generator for all future worlds.
2. Create a race collection reusing bootstrap, camera, HUD and factories with its
   static circuit and appropriate sound. Its bootstrap receives the chosen registry
   runtime/world. Use collection name `main`, GO `/main#bootstrap` and `/camera`
   for the current reusable adapter; never keep two race collections resident.
3. Add a track definition with world ID, scene/runtime paths, text, difficulty,
   HUD-free static preview and optional landmark shot. Add preview provenance.
4. Run asset export, validate/build and the menu/race probes. Test navigation with
   several real entries. No Track Select code edits are needed.

`python3 tools/validation/menu_preview.py [--track ID]` takes the preview pictures again (about a minute for all five;
camera, lead driver and field per track are in its `SHOTS`). It captures native engine output without HUD at double
size and scales it down; no paintover. Run it after a change of drivers, karts or a start straight, look at the
pictures, then build again.
Preview images are small static assets; Track Select never loads a full track.

Future drivers and karts already live in separate `racers.json` definitions.
Selection screens should render those records and update the launch contract;
consult `game-flow.md` before integrating choices into the runtime roster.
