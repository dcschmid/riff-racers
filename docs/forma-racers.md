# The twelve drivers and karts (since 2026-12-30)

All twelve drivers and their twelve karts come from the project's own Forma/Blender production package, approved on 2026-12-22. They replaced the models of November 2026.
Kira Pulse and the Pulse Kart (slot 2) made way for **Daniel Stormforge** and the **Iron Valkyrie**; the other eleven drivers and karts kept their ids and names.

The package lies outside this repository (`forma-test/drivers/NN-slug/`) and is only ever read. `assets/forma-racers.json` names the export every model was built from, with its SHA-256.

| Slot | Driver | Kart | Triangles driver / kart with wheels |
| ---: | --- | --- | --- |
| 01 | `mika_blaze` | `hard_rock_kart` | 5,927 / 3,936 |
| 02 | `daniel_stormforge` | `iron_valkyrie` | 8,126 / 4,462 |
| 03 | `tex_rivers` | `backroad_kart` | 6,289 / 9,540 |
| 04 | `nia_solara` | `indie_pop_kart` | 6,666 / 3,932 |
| 05 | `rhythm_kaur` | `dance_fusion_kart` | 8,962 / 4,570 |
| 06 | `zoe_volt` | `drum_bass_kart` | 7,334 / 3,266 |
| 07 | `jax_monroe` | `punk_rock_kart` | 10,674 / 5,892 |
| 08 | `luca_moretti` | `italo_disco_kart` | 8,394 / 4,392 |
| 09 | `leo_cruz` | `latin_pop_kart` | 10,248 / 5,072 |
| 10 | `sage_chen` | `lofi_kart` | 7,572 / 6,258 |
| 11 | `valen_koa` | `percussion_kart` | 11,364 / 3,846 |
| 12 | `imani_reed` | `neo_soul_kart` | 11,648 / 3,476 |

Nothing was reduced. Every driver is a fixed pair with their kart (`fixed_kart`, `fixed_driver`): the seated clips are made for that one cockpit.

## Importing again

```sh
python3 tools/asset_import/forma_racers.py --check   # does the package still match the registered exports?
python3 tools/asset_import/forma_racers.py           # drivers, karts, clips, racers.json, presentation.json
python3 tools/asset_import/reaction_clips.py         # reactions, podium gestures, trophy lift
./tools/assets data                                  # game resources
```

`--package DIR` reads the package from another place, `--driver ID` imports one racer. Needs numpy, no Blender. The head of `forma_racers.py` says what the import changes (packaging only) and what it does
not touch (geometry, normals, weights, face shapes, motion).

Per racer the import writes:

| File | Content |
| --- | --- |
| `drivers/<driver>.glb` | One skinned model. Triangles that a facial expression moves are a mesh of their own (`face`); Luca's lenses are glass. |
| `drivers/<driver>-animations/*.glb` | The 25 clips, 30 keys a second, face weights included, plus the derived reaction clips. |
| `karts/<kart>.glb`, `karts/<kart>-animations/*.glb` | Kart body on five bones (`root`, `chassis`, `steering_column`, `steer_fl`, `steer_fr`) and its 17 clips. |
| `karts/<kart>-wheel-{fr,fl,rr,rl}.glb` | Four wheels. The game spins, steers and swaps them. |

Colours are display-space vertex colours with the surface code in alpha ([3d-asset-standard.md](3d-asset-standard.md)). Headlights and rear lights are part of the kart body; the lit slots have code 0
and glow like every other light surface. No light source was added.

## Which clip plays when

One driver model and one kart model play the clip of the same name from the same frame on, so hands, steering wheel, front wheels and chassis stay together. `game/core/racers/driver_motion.lua` chooses the
clip, `game/core/racers/view.lua` plays it.

| Clip | Plays |
| --- | --- |
| `drive_idle` | driving straight, and the base of every reaction |
| `steer_left`, `steer_right` | steering; the clip follows the input, so the hands, the steering wheel and the front wheels stand where the kart steers |
| `accelerate`, `brake` | a clear change of speed |
| `drift_left`, `drift_right` | drift |
| `bump_left`, `bump_right` | a hit from that side by a wall or a kart |
| `jump_airborne`, `jump_landing` | more than 0.1 s off the ground, and touching down |
| `boost`, `reverse` | boost, driving backwards |
| `seated_pre_race` | on the grid before the start |
| `seated_frustration` | after being rammed by a rival |
| `seated_victory`, `seated_defeat` | after the finish line, by result |
| `character_select` | once when a driver is chosen in the driver selection, then the driver's select idle |
| `standing_idle` | podium and hub |
| `victory_jubilation`, `victory_idle` | the winner on the podium; second place, happy |
| `defeat`, `defeat_idle`, `angry_reaction` | second and third place, or a retirement, by result |
| `victory_podium` | **not used by the game.** In this clip the driver climbs a podium block of the package's own; the game's podium is another one. It is registered for every driver and can be looked at with `racing.show_clip=victory_podium`. |

The old hand brake and pedal parts are gone: the new karts have no separate models for them, and the package has no clip for pulling a hand brake. Hand-braking shows the brake or drift clip.

Defold shows the bind pose (a standing A-pose) after a clip that was played once. So every clip is started as a loop, and the code hands over to the next one 0.08 s before the last frame.

## Derived clips

`reaction_clips.py` puts short gestures (glance, nod, shake, surprise, confident, disappointed) on the driver's own `drive_idle` and `standing_idle`, face included, and derives the trophy lift of the
championship ceremony. See [character-reactions.md](character-reactions.md).

## Names in narrow fields

`Daniel Stormforge` is too long for name plates, the driver tile, the pit line and the rival line. A driver may carry a `short_name` in `racers.json` (`Stormforge`); `definitions.short_name(id)` returns it, and
the full name for everyone else.

## Saves

What a profile holds about `kira_pulse` or `pulse_kart` (unlocks, statistics, a championship in progress) is carried over to `daniel_stormforge` and `iron_valkyrie` when it is loaded (`RENAMED` in
`game/core/progression/profile.lua`, `tests/save_compat.lua`). Saved highlights belong to one game version, as before.

## Portraits

`python3 tools/asset_import/portrait_poses.py OUT_DIR` writes the posed models. The render recipe is in `assets/processed/ui/career-art.json` and `coop-previews.json`.

## Going back

The state before the replacement carries the git tag `baseline/pre-forma-racers`.

## Engine voices

The three engine profiles (`light`, `standard`, `heavy`) were dealt out by the rear wheel radius of the former models. The new wheels have other sizes; the rule applied to them would change the sound of eight
karts. The replacement was meant to leave the game as it is, so every slot kept its approved voice (The Iron Valkyrie took over that of the Pulse Kart). `tests/test_engine_tuning.py` pins the assignment.
