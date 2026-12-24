# Lighting, audio and effects: integration contract

For Sprint 6 track work: use these owners, add no second copy of any of them. `tests/test_av_contract.py` checks the owner lists,
`tests/hazard_contract.lua` the warnings.

## Owners

| Concern | Owner | Data a track may change |
|---|---|---|
| Light rig and light pools (shader only, no light components) | `game/render/lighting.lua`, `shadow.lua` | `lighting.lua` / track `overlay.lua` rules, `light_pools` |
| Animated scenery, hazard visuals, crowd | `game/core/environment/life.lua` | `life.json` (`environment_animation`) |
| Track particles (embers, smoke, sparks, steam) | `game/core/environment/fx.lua` (`life.lua`: falling dust, `racers/start_fx.lua`: grid) | life assets, `game/content/foundation/vfx.json` |
| Flash, motion and brightness settings | `game/core/environment/comfort.lua` | none: warnings are never dimmed |
| Sound playback and voices | `game/core/audio/service.lua`, `voices.lua` | `game/content/audio` |
| World beds, emitters, hazard cues | `game/core/audio/ambience.lua` | `game/content/audio/worlds/<track>.lua` |
| Race events between systems | the session bus (`game/core/audio/events.lua`) | none |

## Music

The "beat" is the race clock times the track's BPM (`game/core/audio/clock.lua`). Nothing reads what the music component is playing, so a
muted or late song changes nothing. `presentation.values` is the single source of energy and pulse for materials and light pools.

Decoration may use the existing data switches (`bpm_sync`, light `music={energy,pulse}`). Sprint 6 adds no new code that follows the tempo,
the sections or the audio, and no beat-synchronised track geometry. The spectators follow the tempo as their stands did before 2026-12-23;
`life.lua` hands it to `crowd.move`, which reads no music itself. The one gameplay use of the tempo is the pulse boost lanes
(`game/core/track/gimmicks.lua`).

## Warnings

Hazard timing comes from the race clock only. A warning shows the same lamps, shadows and movement in any musical state, and works without
sound. The music does shade a lit lamp (section energy and pulse); a lit lamp stays at least four times brighter than a dark one.

## Night readability

`python3 tools/validation/warning_shots.py --out DIR` (after `./tools/defold build`) photographs every distinct warning build from about 30 m,
quiet against warning, and writes a table and a contact sheet. It is a measurement for a person to judge, not part of `./tools/validate`.
Run it after changing a track's lighting, sky, haze or warning objects.

## Later sprints

The Sprint 6 package names Sprint 14/15/17 (day and night, race-day atmosphere, adaptive music). The repository holds no specification for
them, so their interfaces are unknown. The places they would extend are the owners above; this document promises nothing further.
