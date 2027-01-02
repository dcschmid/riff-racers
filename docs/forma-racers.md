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

Afterwards some SHA-256 entries name the old files: `assets/processed/presentation/manifest.json` (standing clips, trophy clips), `assets/processed/ui/career-art.json` and `coop-previews.json` (what the portraits
were rendered from) and, for those two, `assets/licenses/registry.json`. Renew them only after checking that the picture is the same; otherwise render the portraits again.

`--package DIR` reads the package from another place, `--driver ID` imports one racer. Needs numpy, no Blender. The head of `forma_racers.py` says what the import changes (packaging, and the grip on the wheel below) and what it
does not touch (geometry and normals apart from the four noses below, weights, face shapes, every other motion).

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
clip, `game/core/racers/view.lua` plays it. Why every clip carries tracks for resting bones too, and why the wheels are set in `late_update`:
[skinning-and-sync.md](engineering/defold-1.14.2/skinning-and-sync.md).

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

A clip that leaves a pose far from the wheel is faded out to the end before the next one starts, hits and landings excepted
([why](engineering/defold-1.14.2/skinning-and-sync.md#a-cross-fade-that-is-cut-short-fixed-in-package-6514)).

Defold shows the bind pose (a standing A-pose) after a clip that was played once. So every clip is started as a loop, and the code hands over to the next one 0.08 s before the last frame.

## The grip on the wheel

`tools/asset_import/steering_grip.py` (since 2027-01-01, by the owner's order) runs inside the import, after the clips are written. In the package each hand sits at one fixed angle on the rim. At full lock that bent
wrists by up to 64°, pulled Jax' upper arm through his vest and left thumbs in the air beside the wheel. Now each hand has its knuckles along the rim, fingers and thumb close until they touch it, and
with the turning wheel the hand rolls around the rim while the elbow swings out.

- **What changes:** rotations of upper arm, forearm, hand and fingers in the 17 seated clips and the reactions built on `drive_idle`. Body, head, face, legs, kart and the standing clips stay as supplied.
- **Where:** the table `GRIP` has five wheel positions per driver (full lock right to full lock left), as the left hand sees them; the right hand mirrors them. `HAND` holds measures of each driver's hand.
  Both belong to one pair of driver and wheel: a new driver or another wheel needs new values. The solver that searched them is not part of the repository; the values can be tried by hand, the test tells.
- **When a hand lets go** (victory fist, look back, arms crossed) the supplied motion takes over within 8 frames. `assets/forma-racers.json` lists under `grip` which clips never hold the wheel on a side.
- **The champion's cup:** the trophy clips keep the supplied fist (`grip.cup` in the same file), so the ceremony looks as before.
- **Test:** `tests/test_driver_rig.py` measures every frame of the eleven clips of driving: wrist under 50°, arm not stretched, fingers and thumb on the rim. The supplied clips fail it for seven of twelve drivers.

| Worst value while driving | Package | Now |
| --- | --- | --- |
| Bend of the wrist | 64° (Valen), 63° (Mika) | 47° (Mika and Jax) |
| Thumb off the surface of the rim | 75 mm (Jax), 29 mm (Zoe) | touches in every frame |

Never run the grip twice over the same clips: start from `forma_racers.py`, then `reaction_clips.py`. The co-op pictures show `drive_idle` and have to be rendered again after a change.

## Gestures put right

`tools/asset_import/gestures.py` (since 2027-01-01, by the owner's order) runs right after the grip. All 492 clips were measured and looked at; these needed a correction, everything else stays what the package delivered:

| Driver | Clip | In the package | Now |
|---|---|---|---|
| Mika, Daniel, Tex | `seated_frustration` | the fist or palm that should hit the wheel stops 5 to 12 cm beside it | touches the rim in the frames in which the kart jolts |
| Nia | `victory_jubilation` | half turns within four frames, forearm 58 mm inside the head | ten frames, arms and legs turn with the body, the feet only while they are in the air |
| Jax | `seated_victory`, `victory_jubilation`, `victory_idle` | raised fist bent by up to 67 degrees | fist in line with the forearm |
| Nia | `victory_idle` | both wrists stay at 66 degrees | 31 degrees |
| Mika, Imani, Leo | `seated_defeat`; Imani `seated_victory`; Leo `defeat`, `victory_jubilation` | a hand hangs down for a moment, up to 85 degrees | 40 degrees in those stretches |
| Imani | `victory_idle` | the hand jumps 2.5 cm each time the loop starts | leaves the first pose over 14 frames |
| Daniel | `defeat` | the back of the coat stands off like a tent while crouching | hangs down |
| Rhythm | 15 driving clips | the braid hangs down the back, unseen, up to 41 mm inside her body | flies behind the head, see below |

The numbers are tables at the top of the file, one line for each clip; `assets/forma-racers.json` lists under `gestures` which clips of a driver were changed. Like the grip it never runs twice over the same clip.
The trophy lift is this project's own clip, see [trophies.md](trophies.md).
`tests/test_driver_rig.py` measures the strikes, the wrists, the turn, the start of the loop, the coat and the speed of the arm with the trophy.

## Closer to the reference sheets

Five places where the package differed from its own reference sheet, corrected on 2027-01-01 by the owner's order. The package stays untouched: `tools/asset_import/likeness.py` works on the karts while they are imported, the
braid is part of `gestures.py`, so every later import contains the corrections. `assets/forma-racers.json` notes them (`kart_mesh.likeness`, `gestures`).

| Driver | Place | In the package | Now |
|---|---|---|---|
| Mika Blaze | nose | a small bolt on red | the black panel of the sheet with a larger bolt in it |
| Mika Blaze | exhausts | golden from the seat up | grey pipes with golden ends |
| Daniel Stormforge | nose | winged emblem from a few plates | an electric guitar with waist, cutaways, pickguard, pickups and headstock between two feathered wings |
| Luca Moretti | headlights | narrow, on the side of the nose, hardly seen from the front | two bars in a dark frame on the whole corner of the nose, which was raised by 2 to 4 cm there |
| Imani Reed | nose | wide coral fields | purple, coral only along the outer edge |
| Rhythm Kaur | braid | hangs down behind the seat while driving | flies behind the head with a small wave, rises with boost, falls when braking, swings to the outside of a bend. On the grid, backwards and standing it hangs as before |

The karts are painted, not plated: the triangles of the bodywork are cut along the outline and get another colour, as the package itself does it. Nothing lies on top of the surface, so nothing flickers in the distance. Corners on
the edge of a neighbour are cut in as well (`stitch`), so no pixel of the background shows through. The outlines are tables in the file. If a later export changes a nose, the import stops with a message instead of painting beside it.
In the table above the triangles of these four karts are those of the package. Checked by `tests/test_likeness.py`.

What still differs: Mika's nose is rounder on the sheet and the rims have another pattern.

## Derived clips

`reaction_clips.py` puts short gestures (glance, nod, shake, surprise, confident, disappointed) on the driver's own `drive_idle` and `standing_idle`, face included, and calls `trophy_lift.py` for
the championship ceremony. See [character-reactions.md](character-reactions.md) and [trophies.md](trophies.md).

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
